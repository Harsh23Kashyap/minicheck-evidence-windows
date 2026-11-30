"""Execute sealed, unique saved-input scoring; never select cases from outputs."""
import hashlib
import json
import math
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def check_seals():
    for manifest, base in [('registration.json', HERE), ('baseline-seal.json', ROOT)]:
        for name, expected in json.loads((HERE / manifest).read_text())['files'].items():
            assert sha(base / name) == expected, name


def main():
    from fixtures import calls
    from oracle import verify
    import torch
    import transformers
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    check_seals()
    rows = json.loads((HERE / 'cases.json').read_text())
    oracle_receipt = verify(rows)
    assert platform.python_version() == '3.11.14'
    assert torch.__version__ == '2.15.0' and transformers.__version__ == '5.24.1'
    checkpoint = ROOT / 'data/checkpoint'
    expected_weight = '41291881e13c6235ed47149cec903bee9493e45d9d7325587a9fa2e266c526c0'
    assert sha(checkpoint / 'pytorch_model.bin') == expected_weight
    assert torch.backends.mps.is_available()
    torch.manual_seed(20261130)
    torch.set_num_threads(4)
    out = HERE / 'run-01'
    out.mkdir(exist_ok=True)
    provenance = {'registration_sha256': sha(HERE / 'registration.json'),
                  'checkpoint_sha256': expected_weight,
                  'model_revision': '96eafd01cee2d16cf81aaa2fb226b14f422a37b3',
                  'python': platform.python_version(), 'torch': torch.__version__,
                  'transformers': transformers.__version__, 'device': 'mps',
                  'precision': 'float32', 'oracle': oracle_receipt}
    p = out / 'provenance.json'
    if p.exists():
        assert json.loads(p.read_text()) == provenance
    else:
        p.write_text(json.dumps(provenance, indent=2) + '\n')
    inputs = calls(rows)
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True)
    tokenized = {}
    for item in inputs:
        text = 'predict: ' + item['document'] + tokenizer.eos_token + item['claim']
        tokens = tokenizer(text, truncation=False, return_tensors='pt')
        assert tokens.input_ids.shape[1] <= 2048, item['key']
        tokenized[item['key']] = tokens
    print(f'PREFLIGHT {len(rows)} cases; {len(inputs)} unique calls; max tokens {max(t.input_ids.shape[1] for t in tokenized.values())}', flush=True)
    output = out / 'scores.jsonl'
    done = {}
    if output.exists():
        for line in output.read_text().splitlines():
            row = json.loads(line)
            assert row['key'] not in done
            done[row['key']] = row
        assert set(done) <= {c['key'] for c in inputs}
    if (out / 'terminal.json').exists():
        assert len(done) == len(inputs)
        print('Already terminal; refusing to rerun', flush=True)
        return
    started = time.perf_counter()
    model = AutoModelForSeq2SeqLM.from_pretrained(checkpoint, local_files_only=True).eval().to('mps')
    assert model.dtype == torch.float32
    torch.mps.synchronize()
    load_seconds = time.perf_counter() - started
    print('MODEL LOADED', flush=True)
    for index, item in enumerate(inputs):
        if item['key'] in done:
            continue
        tokens = tokenized[item['key']].to('mps')
        torch.mps.synchronize()
        began = time.perf_counter()
        with torch.inference_mode():
            logits = model(**tokens, decoder_input_ids=torch.zeros((1, 1), dtype=torch.long, device='mps')).logits[0, 0, [3, 209]].float()
            support = torch.softmax(logits, dim=-1)[1].item()
            raw = logits.cpu().tolist()
        torch.mps.synchronize()
        assert math.isfinite(support) and 0 <= support <= 1
        assert all(math.isfinite(x) for x in raw)
        record = {'key': item['key'], 'support': support, 'logits': raw,
                  'tokens': int(tokens.input_ids.shape[1]),
                  'seconds': time.perf_counter() - began}
        with output.open('a') as f:
            f.write(json.dumps(record) + '\n')
            f.flush()
        if (index + 1) % 25 == 0 or index + 1 == len(inputs):
            print(f'PROGRESS {index + 1}/{len(inputs)}', flush=True)
    check_seals()
    final = [json.loads(line) for line in output.read_text().splitlines()]
    assert len(final) == len(inputs) and len({r['key'] for r in final}) == len(inputs)
    terminal = {'status': 'complete', 'unique_calls': len(inputs), 'logical_calls': len(rows) * 8,
                'load_seconds': load_seconds, 'session_seconds': time.perf_counter() - started,
                'completed_utc': datetime.now(timezone.utc).isoformat(),
                'scores_sha256': sha(output), 'max_tokens': max(r['tokens'] for r in final)}
    (out / 'terminal.json').write_text(json.dumps(terminal, indent=2) + '\n')
    print(f'TERMINAL {len(inputs)}/{len(inputs)}', flush=True)


if __name__ == '__main__':
    main()

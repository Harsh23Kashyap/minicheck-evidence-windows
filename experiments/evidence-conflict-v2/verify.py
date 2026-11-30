"""Check raw numerical records and recompute decisions without the analysis code."""
import hashlib
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify():
    import numpy as np
    out = HERE / 'run-01'
    terminal = json.loads((out / 'terminal.json').read_text())
    assert terminal['status'] == 'complete'
    score_bytes = (out / 'scores.jsonl').read_bytes()
    assert digest(score_bytes) == terminal['scores_sha256']
    raw = [json.loads(line) for line in score_bytes.splitlines()]
    scores = {r['key']: r for r in raw}
    assert len(raw) == len(scores) == terminal['unique_calls'] == 1200
    for r in raw:
        assert math.isfinite(r['support']) and 0 <= r['support'] <= 1
        assert len(r['logits']) == 2 and all(math.isfinite(x) for x in r['logits'])
        delta = r['logits'][0] - r['logits'][1]
        expected = 0.0 if delta > 700 else 1 / (1 + math.exp(delta))
        assert abs(expected - r['support']) < 2e-7
        assert 0 < r['tokens'] <= 2048 and r['seconds'] > 0
    source = json.loads((HERE / 'cases.json').read_text())
    analysis = json.loads((out / 'analysis.json').read_text())
    assert len(analysis['rows']) == 192
    lookup = {r['id']: r for r in analysis['rows']}
    state_by_bits = {(True, False): 'supported-only', (False, True): 'refuted-only',
                     (True, True): 'both', (False, False): 'neither'}
    allkeys = set()
    independent = []
    for case in source:
        actual = lookup[case['id']]
        assert {k: actual[k] for k in case} == case
        a, b = case['blocks']
        item = dict(case)
        item['decisions'] = {}
        for method, contexts in [('fragment', [a, b]), ('joined', [a + '\n' + b, b + '\n' + a])]:
            observed = actual['methods'][method]
            bits, keys = [], []
            for polarity in ['positive', 'negative']:
                channelkeys = [digest((doc + '\x00' + case[polarity + '_claim']).encode()) for doc in contexts]
                values = [scores[k]['support'] for k in channelkeys]
                channel = observed['channels'][polarity]
                assert channel == {'keys': channelkeys, 'scores': values, 'max': max(values)}
                bits.append(max(values) > 0.5)
                keys.extend(channelkeys)
                allkeys.update(channelkeys)
            decision = state_by_bits[tuple(bits)]
            assert observed['bits'] == bits and observed['state'] == decision
            assert observed['logical_calls'] == 4
            assert observed['input_tokens'] == sum(scores[k]['tokens'] for k in keys)
            assert observed['scoring_seconds'] == sum(scores[k]['seconds'] for k in keys)
            item['decisions'][method] = decision
        independent.append(item)
    assert allkeys == set(scores)
    assert analysis['unique_calls'] == 1200 and analysis['logical_calls'] == terminal['logical_calls'] == 1536
    states = list(state_by_bits.values())
    for split, mode in itertools.product(['dev', 'test'], ['all', 'direct', 'bridge']):
        selected = [r for r in independent if r['split'] == split and (mode == 'all' or r['mode'] == mode)]
        for method in ['fragment', 'joined']:
            table = analysis['groups'][split + '-' + mode][method]
            confusion = {g: {p: 0 for p in states} for g in states}
            for r in selected:
                confusion[r['gold']][r['decisions'][method]] += 1
            correct = sum(confusion[s][s] for s in states)
            assert table['confusion'] == confusion and table['correct'] == correct
            assert table['n'] == len(selected) and table['accuracy'] == correct / len(selected)
            for s in states:
                assert table['per_state_recall'][s] == confusion[s][s] / sum(confusion[s].values())
            for index, polarity in enumerate(['positive', 'negative']):
                labelbits = {value: key[index] for key, value in state_by_bits.items()}
                accuracy = sum(labelbits[r['gold']] == labelbits[r['decisions'][method]] for r in selected) / len(selected)
                assert table[polarity + '_bit_accuracy'] == accuracy
    primary = [r for r in independent if r['split'] == 'test' and r['mode'] == 'bridge']
    fixed, regressed, ties = [], [], []
    diffs = []
    for r in primary:
        f = r['decisions']['fragment'] == r['gold']
        j = r['decisions']['joined'] == r['gold']
        (fixed if j and not f else regressed if f and not j else ties).append(r['id'])
    for family in sorted({r['family'] for r in primary}):
        group = [r for r in primary if r['family'] == family]
        diffs.append(sum(int(r['decisions']['joined'] == r['gold']) - int(r['decisions']['fragment'] == r['gold']) for r in group) / len(group))
    rng = np.random.default_rng(20261130)
    samples = [sum(diffs[i] for i in rng.integers(0, 16, size=16)) / 16 for _ in range(10000)]
    p = analysis['primary']
    assert p['fixed'] == fixed and p['regressed'] == regressed and p['ties'] == ties
    assert p['n'] == 64 and p['families'] == 16
    assert p['delta'] == sum(diffs) / 16
    assert np.allclose(p['interval95'], np.quantile(samples, [.025, .975]), rtol=0, atol=1e-12)
    assert p['seed'] == 20261130 and p['bootstrap_resamples'] == 10000
    assert analysis['scores_sha256'] == terminal['scores_sha256']
    assert analysis['registration_sha256'] == digest((HERE / 'registration.json').read_bytes())
    for manifest, base in [('registration.json', HERE), ('baseline-seal.json', ROOT)]:
        for name, expected in json.loads((HERE / manifest).read_text())['files'].items():
            assert digest((base / name).read_bytes()) == expected, name
    return {'status': 'pass', 'cases': 192, 'unique_calls': 1200,
            'logical_calls': 1536, 'primary_n': 64,
            'analysis_sha256': digest((out / 'analysis.json').read_bytes()),
            'scores_sha256': digest(score_bytes), 'bootstrap_independently_recomputed': True}


if __name__ == '__main__':
    target = HERE / 'run-01/independent-validation.json'
    if target.exists():
        raise SystemExit('Refusing to overwrite first validation')
    receipt = verify()
    target.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))

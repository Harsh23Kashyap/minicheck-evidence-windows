"""Summarize the fixed primary comparison and retain all secondary outcomes."""
import json
from collections import Counter
from pathlib import Path
import numpy as np
from fixtures import digest, inputs
from run import check_seals, sha

HERE = Path(__file__).resolve().parent
STATES = ['supported-only', 'refuted-only', 'both', 'neither']
BITS = {'supported-only': [True, False], 'refuted-only': [False, True],
        'both': [True, True], 'neither': [False, False]}


def summarize(rows, method):
    confusion = {gold: {pred: 0 for pred in STATES} for gold in STATES}
    for r in rows:
        confusion[r['gold']][r['methods'][method]['state']] += 1
    return {'n': len(rows), 'correct': sum(confusion[s][s] for s in STATES),
            'accuracy': sum(confusion[s][s] for s in STATES) / len(rows),
            'confusion': confusion,
            'positive_bit_accuracy': sum(r['methods'][method]['bits'][0] == BITS[r['gold']][0] for r in rows) / len(rows),
            'negative_bit_accuracy': sum(r['methods'][method]['bits'][1] == BITS[r['gold']][1] for r in rows) / len(rows),
            'per_state_recall': {s: confusion[s][s] / sum(confusion[s].values()) for s in STATES}}


def compare(rows):
    fixed, regressed, ties = [], [], []
    for r in rows:
        f = r['methods']['fragment']['state'] == r['gold']
        j = r['methods']['joined']['state'] == r['gold']
        (fixed if j and not f else regressed if f and not j else ties).append(r['id'])
    families = sorted({r['family'] for r in rows})
    diffs = np.array([np.mean([int(r['methods']['joined']['state'] == r['gold']) - int(r['methods']['fragment']['state'] == r['gold']) for r in rows if r['family'] == family]) for family in families])
    rng = np.random.default_rng(20261130)
    boot = diffs[rng.integers(0, len(families), size=(10000, len(families)))].mean(axis=1)
    return {'n': len(rows), 'families': len(families), 'delta': float(diffs.mean()),
            'interval95': np.quantile(boot, [0.025, 0.975]).tolist(),
            'fixed': fixed, 'regressed': regressed, 'ties': ties,
            'bootstrap_resamples': 10000, 'seed': 20261130}


def main():
    check_seals()
    out = HERE / 'run-01'
    target = out / 'analysis.json'
    if target.exists():
        raise SystemExit('Refusing to overwrite first analysis')
    terminal = json.loads((out / 'terminal.json').read_text())
    assert terminal['status'] == 'complete'
    assert sha(out / 'scores.jsonl') == terminal['scores_sha256']
    scores = {r['key']: r for r in map(json.loads, (out / 'scores.jsonl').read_text().splitlines())}
    rows = json.loads((HERE / 'cases.json').read_text())
    for r in rows:
        methods = {}
        for method, contexts in inputs(r).items():
            channels = {}
            for polarity in ['positive', 'negative']:
                keys = [digest(doc + '\x00' + r[polarity + '_claim']) for doc in contexts]
                values = [scores[key]['support'] for key in keys]
                channels[polarity] = {'keys': keys, 'scores': values, 'max': max(values)}
            bits = [channels[p]['max'] > 0.5 for p in ['positive', 'negative']]
            label = next(s for s, b in BITS.items() if b == bits)
            keys = [key for p in channels.values() for key in p['keys']]
            methods[method] = {'channels': channels, 'bits': bits, 'state': label,
                               'logical_calls': len(keys), 'input_tokens': sum(scores[k]['tokens'] for k in keys),
                               'scoring_seconds': sum(scores[k]['seconds'] for k in keys)}
        r['methods'] = methods
    primary = [r for r in rows if r['split'] == 'test' and r['mode'] == 'bridge']
    result = {'status': 'complete', 'primary': compare(primary), 'groups': {}, 'rows': rows,
              'unique_calls': len(scores), 'logical_calls': sum(r['methods'][m]['logical_calls'] for r in rows for m in ['fragment', 'joined']),
              'scores_sha256': terminal['scores_sha256'], 'registration_sha256': sha(HERE / 'registration.json')}
    for split in ['dev', 'test']:
        for mode in ['all', 'direct', 'bridge']:
            selected = [r for r in rows if r['split'] == split and (mode == 'all' or r['mode'] == mode)]
            result['groups'][split + '-' + mode] = {m: summarize(selected, m) for m in ['fragment', 'joined']}
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ['primary', 'unique_calls', 'logical_calls']}, indent=2))


if __name__ == '__main__':
    main()

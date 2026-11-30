"""Verify release bytes against the first independently validated scientific run."""
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIRST_VALIDATION = 'f30aec24deff039d145fff1bfc694899d222d17a224c211814166173bb870ca9'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_release():
    receipt_path = HERE / 'run-01/independent-validation.json'
    assert sha(receipt_path) == FIRST_VALIDATION
    receipt = json.loads(receipt_path.read_text())
    assert receipt['status'] == 'pass' and receipt['bootstrap_independently_recomputed']
    for name, key in [('analysis.json','analysis_sha256'), ('scores.jsonl','scores_sha256')]:
        assert sha(HERE / 'run-01' / name) == receipt[key], name
    for manifest, root in [('registration.json',HERE), ('baseline-seal.json',ROOT)]:
        for name, expected in json.loads((HERE / manifest).read_text())['files'].items():
            assert sha(root / name) == expected, name
    raw = [json.loads(line) for line in (HERE / 'run-01/scores.jsonl').read_text().splitlines()]
    assert len(raw) == len({r['key'] for r in raw}) == 1200
    for row in raw:
        assert math.isfinite(row['support']) and 0 <= row['support'] <= 1
        assert row['tokens'] <= 2048 and row['seconds'] > 0
    return receipt


if __name__ == '__main__':
    print(json.dumps(verify_release(), indent=2))

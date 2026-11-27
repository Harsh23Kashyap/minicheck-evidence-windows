"""Independently verify published probabilities and evaluation arithmetic."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "results/study.json").read_text())
rows = data["rows"]
assert len(rows) == 160 and len({r["id"] for r in rows}) == 160
assert {r["doc_hash"] for r in rows if r["split"] == "dev"}.isdisjoint(
    {r["doc_hash"] for r in rows if r["split"] == "test"}
)
for method, table in data["methods"].items():
    threshold = table["dev"]["threshold"]
    for split in ["dev", "test"]:
        selected = [r for r in rows if r["split"] == split]
        tp = tn = fp = fn = 0
        for r in selected:
            score = r["scores"][method]
            assert 0 <= score <= 1
            assert abs(max(c["p"] for c in r["windows"][method]) - score) < 1e-8
            gold = r["label"]
            pred = int(score > threshold)
            tp += gold == 1 and pred == 1
            tn += gold == 0 and pred == 0
            fp += gold == 0 and pred == 1
            fn += gold == 1 and pred == 0
        expected = (tp / (tp + fn) + tn / (tn + fp)) / 2
        for key, value in [("tp", tp), ("tn", tn), ("fp", fp), ("fn", fn)]:
            assert table[split][key] == value
        assert abs(expected - table[split]["balanced_accuracy"]) < 1e-12
print(
    "Verified 160 examples, disjoint documents, all chunk-max scores and confusion counts"
)

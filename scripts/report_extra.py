"""Add paired uncertainty and source strata without selecting a new method."""

import json
from pathlib import Path

import numpy as np
from study import metrics

ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "results/study.json"
data = json.loads(path.read_text())
test = [r for r in data["rows"] if r["split"] == "test"]
for method, table in data["methods"].items():
    threshold = table["dev"]["threshold"]
    table["by_source"] = {}
    for source in ["cnndm", "xsum"]:
        rows = [r for r in test if r["source"] == source]
        table["by_source"][source] = metrics(
            [r["label"] for r in rows], [r["scores"][method] for r in rows], threshold
        )
    table["chunk_calls"] = sum(len(r["windows"][method]) for r in test)
    table["model_seconds_sum"] = sum(
        c["seconds"] for r in test for c in r["windows"][method]
    )
rng = np.random.default_rng(20261128)
data["comparisons"] = {}
for comparison_name, reference, method in [
    ("windows", "baseline", "windows"),
    ("neighbors", "baseline", "neighbors"),
    ("neighbor_addition", "windows", "neighbors"),
]:
    bt = data["methods"][reference]["dev"]["threshold"]
    mt = data["methods"][method]["dev"]["threshold"]
    fixed = []
    regressed = []
    both_right = both_wrong = 0
    for r in test:
        b = (r["scores"][reference] > bt) == bool(r["label"])
        m = (r["scores"][method] > mt) == bool(r["label"])
        if not b and m:
            fixed.append(r["id"])
        elif b and not m:
            regressed.append(r["id"])
        elif b:
            both_right += 1
        else:
            both_wrong += 1
    values = []
    for _ in range(1000):
        sample = [test[i] for i in rng.integers(0, len(test), len(test))]
        labels = [r["label"] for r in sample]
        b = metrics(labels, [r["scores"][reference] for r in sample], bt)[
            "balanced_accuracy"
        ]
        m = metrics(labels, [r["scores"][method] for r in sample], mt)[
            "balanced_accuracy"
        ]
        if b is not None and m is not None:
            values.append(m - b)
    data["comparisons"][comparison_name] = {
        "reference_method": reference,
        "extension_method": method,
        "fixed": fixed,
        "regressed": regressed,
        "both_correct": both_right,
        "both_incorrect": both_wrong,
        "paired_ba_delta_interval95": np.quantile(values, [0.025, 0.975]).tolist(),
        "bootstrap_resamples": len(values),
    }
data["interpretation_limits"] = [
    "balanced diagnostic sample, not prevalence",
    "development thresholds, not new probability calibration",
    "original AggreFact SOTA only",
    "frozen pretrained checkpoint, no training reproduction",
    "small paired bootstrap conditional on selected documents and thresholds",
]
path.write_text(json.dumps(data, indent=2) + "\n")
print(json.dumps(data["comparisons"], indent=2))

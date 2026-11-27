"""Recompute saved evaluation results without importing the scoring pipeline."""

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METHODS = ["baseline", "windows", "neighbors"]


def measure(rows, method, threshold):
    tp = tn = fp = fn = 0
    for row in rows:
        prediction = row["scores"][method] > threshold
        if row["label"]:
            tp += prediction
            fn += not prediction
        else:
            fp += prediction
            tn += not prediction
    return {
        "n": len(rows),
        "threshold": threshold,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "supported_recall": tp / (tp + fn),
        "unsupported_recall": tn / (tn + fp),
        "balanced_accuracy": (tp / (tp + fn) + tn / (tn + fp)) / 2,
        "supported_precision": tp / (tp + fp) if tp + fp else None,
        "brier": sum((row["scores"][method] - row["label"]) ** 2 for row in rows)
        / len(rows),
    }


def check_table(actual, expected):
    for key, value in expected.items():
        if value is None:
            assert actual[key] is None, key
        else:
            assert math.isclose(actual[key], value, rel_tol=1e-12, abs_tol=1e-12), key


def verify(data):
    manifest = json.loads((ROOT / "results/sample-manifest.json").read_text())
    rows = data["rows"]
    assert len(rows) == 160 and len({r["id"] for r in rows}) == 160
    assert len({r["doc_hash"] for r in rows}) == 160
    expected_ids = {r["id"]: r for r in manifest}
    assert {r["id"] for r in rows} == set(expected_ids)
    dev = [row for row in rows if row["split"] == "dev"]
    test = [row for row in rows if row["split"] == "test"]
    assert len(dev) == 64 and len(test) == 96
    assert {r["doc_hash"] for r in dev}.isdisjoint({r["doc_hash"] for r in test})
    assert {(r["source"], r["original_id"]) for r in dev}.isdisjoint(
        {(r["source"], r["original_id"]) for r in test}
    )
    for row in rows:
        for key, value in expected_ids[row["id"]].items():
            assert row[key] == value, (row["id"], key)
        for method in METHODS:
            score = row["scores"][method]
            assert math.isfinite(score) and 0 <= score <= 1
            chunks = row["windows"][method]
            assert chunks and abs(max(c["p"] for c in chunks) - score) < 1e-12
            for chunk in chunks:
                assert math.isfinite(chunk["p"]) and 0 <= chunk["p"] <= 1
                assert chunk["tokens"] > 0
                assert chunk["truncated"] == (chunk["tokens"] > 2048)
                assert chunk["seconds"] > 0
                assert len(chunk["sha256"]) == 64
        small = row["windows"]["windows"]
        neighbors = row["windows"]["neighbors"]
        assert len(neighbors) == 2 * len(small) - 1
        assert neighbors[: len(small)] == small
        assert row["scores"]["neighbors"] >= row["scores"]["windows"]
    for method in METHODS:
        table = data["methods"][method]
        unique = sorted({row["scores"][method] for row in dev})
        candidates = [0.0, 0.5, 1.0] + [
            (unique[i] + unique[i + 1]) / 2 for i in range(len(unique) - 1)
        ]
        ordered = sorted(
            candidates,
            key=lambda t: (
                -measure(dev, method, t)["balanced_accuracy"],
                abs(t - 0.5),
                -t,
            ),
        )
        threshold = table["dev"]["threshold"]
        assert threshold == ordered[0], (method, "development threshold selection")
        check_table(table["dev"], measure(dev, method, threshold))
        check_table(table["test"], measure(test, method, threshold))
        check_table(table["test_fixed_half"], measure(test, method, 0.5))
        for source in ["cnndm", "xsum"]:
            check_table(
                table["by_source"][source],
                measure([r for r in test if r["source"] == source], method, threshold),
            )
        assert table["chunk_calls"] == sum(len(r["windows"][method]) for r in test)
    for comparison_name, reference, method in [
        ("windows", "baseline", "windows"),
        ("neighbors", "baseline", "neighbors"),
        ("neighbor_addition", "windows", "neighbors"),
    ]:
        baseline_threshold = data["methods"][reference]["dev"]["threshold"]
        threshold = data["methods"][method]["dev"]["threshold"]
        fixed, regressed = set(), set()
        both_right = both_wrong = 0
        for row in test:
            baseline_right = (row["scores"][reference] > baseline_threshold) == bool(
                row["label"]
            )
            method_right = (row["scores"][method] > threshold) == bool(row["label"])
            if method_right and not baseline_right:
                fixed.add(row["id"])
            elif baseline_right and not method_right:
                regressed.add(row["id"])
            elif method_right:
                both_right += 1
            else:
                both_wrong += 1
        comparison = data["comparisons"][comparison_name]
        assert comparison["reference_method"] == reference
        assert comparison["extension_method"] == method
        assert set(comparison["fixed"]) == fixed
        assert set(comparison["regressed"]) == regressed
        assert comparison["both_correct"] == both_right
        assert comparison["both_incorrect"] == both_wrong
        lo, hi = comparison["paired_ba_delta_interval95"]
        assert -1 <= lo <= hi <= 1 and comparison["bootstrap_resamples"] == 1000
    for name, expected in data["provenance"]["source_hashes"].items():
        path = ROOT / name
        if path.exists():
            assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, name
    excerpts = {
        row["id"]: row for row in json.loads((ROOT / "website/cases.json").read_text())
    }
    assert set(excerpts) == set(expected_ids)
    for row in rows:
        case = excerpts[row["id"]]
        assert len(case["claim_excerpt"]) <= 181
        for method in METHODS:
            excerpt = case["evidence_excerpts"][method]
            chunks = row["windows"][method]
            index = max(range(len(chunks)), key=lambda i: chunks[i]["p"])
            assert excerpt["window_index"] == index
            assert excerpt["window_sha256"] == chunks[index]["sha256"]
            assert len(excerpt["text"]) <= 181
    private_path = ROOT / "results/private-predictions.jsonl"
    if private_path.exists():
        private = [json.loads(line) for line in private_path.read_text().splitlines()]
        assert len(private) == 160
        public = {row["id"]: row for row in rows}
        for row in private:
            for method in METHODS:
                policy = row["methods"][method]
                for index, (text, chunk) in enumerate(
                    zip(policy["texts"], policy["chunks"])
                ):
                    assert hashlib.sha256(text.encode()).hexdigest() == chunk["sha256"]
                    assert chunk == public[row["id"]]["windows"][method][index]
                excerpt = excerpts[row["id"]]["evidence_excerpts"][method]
                text = policy["texts"][excerpt["window_index"]]
                assert excerpt["text"] == text[:180] + ("…" if len(text) > 180 else "")


if __name__ == "__main__":
    verify(json.loads((ROOT / "results/study.json").read_text()))
    print(
        "Verified all 160 identities, window maxima, dev thresholds, test/source "
        "confusions, Brier scores, fixes/regressions and available source hashes"
    )

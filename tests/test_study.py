import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("study", ROOT / "scripts/study.py")
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def test_windows_keep_all_sentences_and_repair_neighbors():
    sentences = ["a " * 100, "b " * 100, "c " * 100, "d " * 100]
    plans = study.plan_windows(sentences)
    assert plans["baseline"] == [" ".join(sentences)]
    assert plans["windows"] == sentences
    assert len(plans["neighbors"]) == 7
    assert plans["neighbors"][4] == " ".join(sentences[:2])
    assert study.windows(["single " * 700], 500) == ["single " * 700]


def test_document_groups_are_disjoint_and_labels_balanced():
    rows = json.loads((ROOT / "results/sample-manifest.json").read_text())
    dev = {r["doc_hash"] for r in rows if r["split"] == "dev"}
    test = {r["doc_hash"] for r in rows if r["split"] == "test"}
    assert dev.isdisjoint(test)
    assert len(dev) == 64 and len(test) == 96
    assert len({r["id"] for r in rows}) == 160
    for split, n in [("dev", 16), ("test", 24)]:
        for source in ["cnndm", "xsum"]:
            for label in [0, 1]:
                assert (
                    sum(
                        r["split"] == split
                        and r["source"] == source
                        and r["label"] == label
                        for r in rows
                    )
                    == n
                )


def test_threshold_and_empty_metrics():
    assert study.select_threshold([0, 1], [0.1, 0.9]) == 0.5
    assert study.metrics([0, 1], [0.5, 0.5], 0.5)["fp"] == 0
    assert study.metrics([0, 1], [0.5, 0.5], 0.5)["fn"] == 1
    assert study.metrics([0, 0], [0.1, 0.2], 0.5)["supported_precision"] is None
    assert study.metrics([], [], 0.5)["brier"] is None
    assert study.metrics([0, 1], [0.1, 0.9], 0.5)["balanced_accuracy"] == 1

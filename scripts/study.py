"""Run and check a bounded MiniCheck evidence-window comparison."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import subprocess
import time
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = "lytang/MiniCheck-Flan-T5-Large"
REVISION = "96eafd01cee2d16cf81aaa2fb226b14f422a37b3"


def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def provenance(device, torch, transformers):
    checkpoint = json.loads((ROOT / "data/checkpoint/verified.json").read_text())
    paths = [
        "PROTOCOL.md",
        "scripts/study.py",
        "scripts/report_extra.py",
        "data/aggre_fact_sota.csv",
        "results/sample-manifest.json",
        "sources/minicheck--inference.py",
    ]
    return {
        "model": MODEL,
        "model_revision": REVISION,
        "checkpoint": checkpoint,
        "data_repository": "Liyan06/AggreFact",
        "data_revision": "f0654b245232cd724d5caa5db4950abfb12d795e",
        "source_hashes": {p: file_digest(ROOT / p) for p in paths},
        "git_commit_at_start": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "device": device,
        "precision": "float32",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "word_limits": {"baseline": 500, "windows": 180, "neighbors": 360},
        "oversize_sentence_policy": "retain a complete sentence; may exceed limit",
        "max_input_tokens": 2048,
        "threshold_rule": "score > threshold",
    }


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def windows(sentences, limit):
    chunks, current, count = [], [], 0
    for sentence in sentences:
        n = len(sentence.split())
        if current and count + n > limit:
            chunks.append(" ".join(current))
            current, count = [], 0
        current.append(sentence)
        count += n
    if current:
        chunks.append(" ".join(current))
    return chunks or [""]


def plan_windows(sentences):
    small = windows(sentences, 180)
    pairs = [" ".join(small[i : i + 2]) for i in range(len(small) - 1)]
    return {
        "baseline": windows(sentences, 500),
        "windows": small,
        "neighbors": small + pairs,
    }


def metrics(labels, scores, threshold):
    predictions = [int(p > threshold) for p in scores]
    tp = sum(y == 1 and p == 1 for y, p in zip(labels, predictions))
    tn = sum(y == 0 and p == 0 for y, p in zip(labels, predictions))
    fp = sum(y == 0 and p == 1 for y, p in zip(labels, predictions))
    fn = sum(y == 1 and p == 0 for y, p in zip(labels, predictions))
    recall1 = tp / (tp + fn) if tp + fn else None
    recall0 = tn / (tn + fp) if tn + fp else None
    return {
        "n": len(labels),
        "threshold": threshold,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "balanced_accuracy": (recall0 + recall1) / 2
        if recall0 is not None and recall1 is not None
        else None,
        "supported_recall": recall1,
        "unsupported_recall": recall0,
        "supported_precision": tp / (tp + fp) if tp + fp else None,
        "brier": sum((p - y) ** 2 for p, y in zip(scores, labels)) / len(labels)
        if labels
        else None,
    }


def select_threshold(labels, scores):
    unique = sorted(set(scores))
    candidates = {0.0, 0.5, 1.0, *((a + b) / 2 for a, b in pairwise(unique))}
    return max(
        candidates,
        key=lambda t: (
            metrics(labels, scores, t)["balanced_accuracy"] or 0,
            -abs(t - 0.5),
            t,
        ),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["inspect", "sample", "run", "report"])
    parser.add_argument("--device", default="mps")
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    if args.action in ["inspect", "sample"]:
        raw = list(csv.DictReader((ROOT / "data/aggre_fact_sota.csv").open()))
        print("columns", list(raw[0]))
        print("rows", len(raw))
        for key in raw[0]:
            if key.lower() in [
                "dataset",
                "origin",
                "split",
                "cut",
                "model_name",
                "label",
                "source",
            ]:
                print(key, sorted({r[key] for r in raw})[:25])
        if args.action == "inspect":
            return
        groups = {}
        for row in raw:
            key = digest(" ".join(row["doc"].split()))
            claim_key = digest(
                row["origin"]
                + "|"
                + row["cut"]
                + "|"
                + row["doc"]
                + "|"
                + row["summary"]
            )
            if key not in groups or claim_key < groups[key][0]:
                groups[key] = (claim_key, row)
        validation_docs = {
            digest(" ".join(r["doc"].split())) for r in raw if r["cut"] == "val"
        }
        buckets = defaultdict(list)
        for key, row in groups.values():
            doc_hash = digest(" ".join(row["doc"].split()))
            if row["cut"] == "test" and doc_hash in validation_docs:
                continue
            buckets[(row["origin"], row["cut"], int(row["label"]))].append((key, row))
        selected = []
        for (origin, cut, label), values in sorted(buckets.items()):
            limit = 16 if cut == "val" else 24
            for key, row in sorted(values)[:limit]:
                selected.append(
                    {
                        "id": origin + "-" + cut + "-" + key[:12],
                        "source": origin,
                        "source_dataset": row["dataset"],
                        "original_id": row["id"],
                        "split": "dev" if cut == "val" else "test",
                        "label": label,
                        "document": row["doc"],
                        "claim": row["summary"],
                        "doc_hash": digest(" ".join(row["doc"].split())),
                        "claim_hash": digest(row["summary"]),
                    }
                )
        selected.sort(key=lambda r: (r["split"], r["id"]))
        (ROOT / "data/sample.json").write_text(json.dumps(selected, indent=2) + "\n")
        public = [
            {k: v for k, v in r.items() if k not in ["document", "claim"]}
            for r in selected
        ]
        (ROOT / "results/sample-manifest.json").write_text(
            json.dumps(public, indent=2) + "\n"
        )
        print(
            "Selected",
            len(selected),
            {
                str(k): min(len(v), 16 if k[1] == "val" else 24)
                for k, v in buckets.items()
            },
        )
        return
    if args.action == "run":
        run(args.device, args.pilot)
    else:
        report()


def run(device, pilot):
    import nltk
    import torch
    import transformers
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    nltk.data.path.insert(0, str(ROOT / "data/nltk"))
    rows = json.loads((ROOT / "data/sample.json").read_text())
    if pilot:
        rows = rows[:2]
    run_provenance = provenance(device, torch, transformers)
    run_path = ROOT / (
        "results/private-pilot-run.json" if pilot else "results/private-run.json"
    )
    if run_path.exists():
        previous = json.loads(run_path.read_text())
        # A resume must use the same scorer, sample, protocol, checkpoint and device.
        for key in [
            "model_revision",
            "checkpoint",
            "source_hashes",
            "device",
            "precision",
            "torch",
            "transformers",
        ]:
            if previous[key] != run_provenance[key]:
                raise ValueError(f"Resume provenance changed: {key}")
    else:
        run_path.write_text(json.dumps(run_provenance, indent=2) + "\n")
    model = (
        AutoModelForSeq2SeqLM.from_pretrained(
            str(ROOT / "data/checkpoint")
            if (ROOT / "data/checkpoint/verified.json").exists()
            else MODEL,
            revision=REVISION,
            local_files_only=True,
        )
        .eval()
        .to(device)
    )
    tokenizer = AutoTokenizer.from_pretrained(
        str(ROOT / "data/checkpoint")
        if (ROOT / "data/checkpoint/verified.json").exists()
        else MODEL,
        revision=REVISION,
        local_files_only=True,
    )
    torch.set_num_threads(4)
    output = ROOT / (
        "results/private-pilot.jsonl" if pilot else "results/private-predictions.jsonl"
    )
    done = {}
    if output.exists():
        done = {r["id"]: r for r in map(json.loads, output.read_text().splitlines())}
    for index, row in enumerate(rows):
        if row["id"] in done:
            continue
        sentences = []
        for block in row["document"].split("\n"):
            sentences.extend(nltk.sent_tokenize(block))
            sentences.append("\n")
        sentences = sentences[:-1] or [""]
        plans = {
            name: [c.replace(" \n ", "\n").strip() for c in chunks]
            for name, chunks in plan_windows(sentences).items()
        }
        unique = list(dict.fromkeys(c for chunks in plans.values() for c in chunks))
        cache = {}
        started = time.perf_counter()
        for chunk in unique:
            text = "predict: " + chunk + tokenizer.eos_token + row["claim"]
            before = tokenizer(text, truncation=False)["input_ids"]
            inputs = tokenizer(
                text, truncation=True, max_length=2048, return_tensors="pt"
            ).to(device)
            t = time.perf_counter()
            with torch.inference_mode():
                result = model(
                    **inputs,
                    decoder_input_ids=torch.zeros(
                        (1, 1), dtype=torch.long, device=device
                    ),
                )
                probability = torch.softmax(
                    result.logits[0, 0, [3, 209]].float(), dim=-1
                )[1].item()
            if not math.isfinite(probability) or not 0 <= probability <= 1:
                raise ValueError("Nonfinite or out-of-range model probability")
            if device == "mps":
                torch.mps.synchronize()
            cache[chunk] = {
                "p": probability,
                "seconds": time.perf_counter() - t,
                "tokens": len(before),
                "truncated": len(before) > 2048,
                "sha256": digest(chunk),
            }
        result = {
            k: {
                "score": max(cache[c]["p"] for c in chunks),
                "chunks": [cache[c] for c in chunks],
                "texts": chunks,
            }
            for k, chunks in plans.items()
        }
        record = {k: v for k, v in row.items() if k not in ["document", "claim"]}
        record.update(
            {
                "methods": result,
                "seconds": time.perf_counter() - started,
                "device": device,
                "torch": torch.__version__,
                "transformers": transformers.__version__,
                "python": platform.python_version(),
            }
        )
        with output.open("a") as f:
            f.write(json.dumps(record) + "\n")
        print(
            f"{index + 1}/{len(rows)} {row['id']} {record['seconds']:.2f}s", flush=True
        )
    if not pilot:
        report()


def report():
    rows = list(
        map(
            json.loads,
            (ROOT / "results/private-predictions.jsonl").read_text().splitlines(),
        )
    )
    manifest = json.loads((ROOT / "results/sample-manifest.json").read_text())
    if len(rows) != len(manifest) or {r["id"] for r in rows} != {
        r["id"] for r in manifest
    }:
        raise ValueError("Complete one prediction for every frozen sampled case first")
    output = {
        "scope": "Original AggreFact SOTA diagnostic sample; not full LLM-AggreFact",
        "provenance": json.loads((ROOT / "results/private-run.json").read_text()),
        "methods": {},
        "rows": [],
    }
    for method in ["baseline", "windows", "neighbors"]:
        dev = [r for r in rows if r["split"] == "dev"]
        test = [r for r in rows if r["split"] == "test"]
        threshold = select_threshold(
            [r["label"] for r in dev], [r["methods"][method]["score"] for r in dev]
        )
        output["methods"][method] = {
            "dev": metrics(
                [r["label"] for r in dev],
                [r["methods"][method]["score"] for r in dev],
                threshold,
            ),
            "test": metrics(
                [r["label"] for r in test],
                [r["methods"][method]["score"] for r in test],
                threshold,
            ),
            "test_fixed_half": metrics(
                [r["label"] for r in test],
                [r["methods"][method]["score"] for r in test],
                0.5,
            ),
        }
    for row in rows:
        public = {k: v for k, v in row.items() if k != "methods"}
        public["scores"] = {m: x["score"] for m, x in row["methods"].items()}
        public["windows"] = {
            m: [{k: v for k, v in c.items() if k != "texts"} for c in x["chunks"]]
            for m, x in row["methods"].items()
        }
        output["rows"].append(public)
    (ROOT / "results/study.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output["methods"], indent=2))


if __name__ == "__main__":
    main()

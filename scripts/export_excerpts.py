"""Publish short attributed excerpts of each policy's highest-scoring window."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sample = {r["id"]: r for r in json.loads((ROOT / "data/sample.json").read_text())}
predictions = [
    json.loads(line)
    for line in (ROOT / "results/private-predictions.jsonl").read_text().splitlines()
]
if len(predictions) != len(sample):
    raise ValueError("Finish all sampled cases before exporting excerpts")
public = []
for row in predictions:
    raw = sample[row["id"]]
    case = {
        "id": row["id"],
        "claim_excerpt": raw["claim"][:180] + ("…" if len(raw["claim"]) > 180 else ""),
        "evidence_excerpts": {},
    }
    for method, result in row["methods"].items():
        index = max(
            range(len(result["chunks"])), key=lambda i: result["chunks"][i]["p"]
        )
        text = result["texts"][index]
        case["evidence_excerpts"][method] = {
            "window_index": index,
            "window_sha256": result["chunks"][index]["sha256"],
            "text": text[:180] + ("…" if len(text) > 180 else ""),
        }
    public.append(case)
(ROOT / "website/cases.json").write_text(json.dumps(public, indent=2) + "\n")
print("Exported", len(public), "claim excerpts and short winning-window excerpts")

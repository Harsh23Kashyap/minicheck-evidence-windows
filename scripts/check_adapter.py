"""Compare local baseline chunks and input IDs with pinned upstream methods."""

import ast
import hashlib
import json
from pathlib import Path
from types import MethodType, SimpleNamespace

import nltk
from study import plan_windows
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
nltk.data.path.insert(0, str(ROOT / "data/nltk"))
tree = ast.parse((ROOT / "sources/minicheck--inference.py").read_text())
inferencer = next(
    node
    for node in tree.body
    if isinstance(node, ast.ClassDef) and node.name == "Inferencer"
)
functions = [
    node
    for node in tree.body
    if isinstance(node, ast.FunctionDef) and node.name == "sent_tokenize_with_newlines"
] + [
    node
    for node in inferencer.body
    if isinstance(node, ast.FunctionDef)
    and node.name in ["inference_per_example", "batch_tokenize", "chunks"]
]
namespace = {"sent_tokenize": nltk.sent_tokenize}
exec(  # noqa: S102 -- selected functions from the pinned local source
    compile(ast.Module(body=functions, type_ignores=[]), "upstream-methods", "exec"),
    namespace,
)
tokenizer = AutoTokenizer.from_pretrained(
    ROOT / "data/checkpoint", local_files_only=True
)
reference = SimpleNamespace(
    model_name="flan-t5-large",
    chunk_size=500,
    batch_size=1,
    max_model_len=2048,
    tokenizer=tokenizer,
    inference=lambda docs, claims: (docs, claims),
)
for name in ["inference_per_example", "batch_tokenize", "chunks"]:
    setattr(reference, name, MethodType(namespace[name], reference))
rows = json.loads((ROOT / "data/sample.json").read_text())
counts = {"baseline": 0, "windows": 0, "neighbors": 0, "unique_calls": 0}
truncated = {name: 0 for name in ["baseline", "windows", "neighbors"]}
max_tokens = {name: 0 for name in truncated}
for row in rows:
    expected, claims = reference.inference_per_example(row["document"], row["claim"])
    sentences = namespace["sent_tokenize_with_newlines"](row["document"]) or [""]
    plans = {
        name: [chunk.replace(" \n ", "\n").strip() for chunk in chunks]
        for name, chunks in plan_windows(sentences).items()
    }
    assert expected == plans["baseline"], row["id"]
    official_inputs, _, _ = reference.batch_tokenize(expected, claims)
    for chunk, inputs in zip(expected, official_inputs):
        local = tokenizer(
            "predict: " + chunk + tokenizer.eos_token + row["claim"],
            truncation=True,
            max_length=2048,
            return_tensors="pt",
        )
        assert local["input_ids"].tolist() == inputs["input_ids"].tolist(), row["id"]
        assert local["attention_mask"].tolist() == inputs["attention_mask"].tolist(), (
            row["id"]
        )
    for name, chunks in plans.items():
        counts[name] += len(chunks)
        for chunk in chunks:
            n = len(
                tokenizer("predict: " + chunk + tokenizer.eos_token + row["claim"])[
                    "input_ids"
                ]
            )
            max_tokens[name] = max(max_tokens[name], n)
            truncated[name] += n > 2048
    counts["unique_calls"] += len({c for chunks in plans.values() for c in chunks})
result = {
    "cases_checked": len(rows),
    "baseline_chunks_exact_match": True,
    "baseline_input_ids_and_attention_masks_exact_match": True,
    "upstream_inference_sha256": hashlib.sha256(
        (ROOT / "sources/minicheck--inference.py").read_bytes()
    ).hexdigest(),
    "chunk_counts": counts,
    "truncated_chunk_counts": truncated,
    "max_untruncated_input_tokens": max_tokens,
    "scope": "input-policy parity only; not model-output parity or numerical-precision parity",
}
(ROOT / "analysis/adapter-parity.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))

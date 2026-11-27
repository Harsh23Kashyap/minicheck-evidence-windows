"""Fetch pinned public source data and tokenizer files, excluding model weights."""

import base64
import hashlib
import json
import urllib.request
from pathlib import Path

import nltk
from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parents[1]
DATA_SHA = "41084544be2303909cedd0fbea40f7322d5ac058d699179a6d80d43d76e5aba4"
path = ROOT / "data/aggre_fact_sota.csv"
path.parent.mkdir(exist_ok=True)
if not path.exists():
    url = "https://api.github.com/repos/Liyan06/AggreFact/git/blobs/7fe9f1457b99c74362aeaf478d654442fcb2f2e1"
    request = urllib.request.Request(url, headers={"User-Agent": "EvidenceWindows/0.1"})
    with urllib.request.urlopen(request, timeout=120) as response:
        blob = json.load(response)
    path.write_bytes(base64.b64decode(blob["content"]))
if hashlib.sha256(path.read_bytes()).hexdigest() != DATA_SHA:
    raise ValueError("Original AggreFact file digest mismatch")
snapshot_download(
    "lytang/MiniCheck-Flan-T5-Large",
    revision="96eafd01cee2d16cf81aaa2fb226b14f422a37b3",
    local_dir=ROOT / "data/checkpoint",
    allow_patterns=[
        "config.json",
        "generation_config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "added_tokens.json",
        "special_tokens_map.json",
        "spiece.model",
    ],
)
nltk.download("punkt_tab", download_dir=ROOT / "data/nltk", raise_on_error=True)
print("Verified original AggreFact SHA-256; pinned tokenizer and NLTK resources ready")

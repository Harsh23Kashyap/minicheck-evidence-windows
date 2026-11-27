"""Resume a public pinned checkpoint with bounded parallel HTTP range requests."""

import concurrent.futures
import hashlib
import json
import os
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "https://huggingface.co/lytang/MiniCheck-Flan-T5-Large/resolve/96eafd01cee2d16cf81aaa2fb226b14f422a37b3/pytorch_model.bin"
SIZE = 3132786242
SHA = "41291881e13c6235ed47149cec903bee9493e45d9d7325587a9fa2e266c526c0"
CHUNK = 4 * 1024 * 1024
out = ROOT / "data/checkpoint/pytorch_model.bin"
out.parent.mkdir(parents=True, exist_ok=True)
record = ROOT / "data/checkpoint/ranges.json"
completed = set(json.loads(record.read_text())) if record.exists() else set()
fd = os.open(out, os.O_RDWR | os.O_CREAT, 0o600)
os.ftruncate(fd, SIZE)


def fetch(i):
    start = i * CHUNK
    end = min(SIZE - 1, start + CHUNK - 1)
    for attempt in range(4):
        try:
            req = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{end}"})
            with urllib.request.urlopen(req, timeout=60) as r:
                if (
                    r.status != 206
                    or r.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}"
                ):
                    raise ValueError("Range response mismatch")
                data = r.read()
            if len(data) != end - start + 1:
                raise ValueError("Incomplete range")
            os.pwrite(fd, data, start)
            return i
        except Exception:
            if attempt == 3:
                raise
            time.sleep(attempt + 1)


started = time.monotonic()
total = (SIZE + CHUNK - 1) // CHUNK
with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
    futures = [pool.submit(fetch, i) for i in range(total) if i not in completed]
    for f in concurrent.futures.as_completed(futures):
        completed.add(f.result())
        temporary = record.with_suffix(".tmp")
        temporary.write_text(json.dumps(sorted(completed)))
        temporary.replace(record)
        if len(completed) % 16 == 0:
            print(
                f"{len(completed)}/{total} ranges; {time.monotonic() - started:.1f}s",
                flush=True,
            )
os.close(fd)
h = hashlib.sha256()
with out.open("rb") as f:
    while b := f.read(8 * 1024 * 1024):
        h.update(b)
if h.hexdigest() != SHA:
    raise ValueError("Checkpoint digest mismatch")
(out.parent / "verified.json").write_text(
    json.dumps(
        {
            "model": "lytang/MiniCheck-Flan-T5-Large",
            "revision": "96eafd01cee2d16cf81aaa2fb226b14f422a37b3",
            "bytes": SIZE,
            "sha256": SHA,
            "source": URL,
        },
        indent=2,
    )
    + "\n"
)
print("Verified checkpoint SHA-256", h.hexdigest(), flush=True)

# Signed-evidence diagnostic

The first registered run is complete. Read FINDINGS.md for the tie, failed conflict recovery and fixture wording limitation. The original scientific study is preserved separately.

Use this folder at `experiments/evidence-conflict-v2` within the linked research repository. The downloadable ZIP contains this experiment's source and receipts; original sealed files and model weights are available separately through the repository and pinned source instructions. The ZIP is not a standalone model distribution.

Verify the released records without loading a model:

```sh
python experiments/evidence-conflict-v2/verify_release.py
```

Recompute all decisions and the family bootstrap without changing the first receipt:

```sh
uv run python -c "import sys; sys.path.insert(0, 'experiments/evidence-conflict-v2'); from verify import verify; print(verify())"
```

The latter requires NumPy from the project environment. It reads saved scores and does not call the model. The standard-library release verifier instead binds the exact first independently recomputed analysis and validation hashes; it does not rerun the bootstrap on each website build.

`run.py` is the frozen MPS/float32 execution entry point. It requires the pinned local checkpoint and exact registered environment. Read PROTOCOL.md before attempting an execution. Original completed run files must remain untouched; a changed cohort or method requires a prospective amendment and separate run directory. No new inference is necessary to build the website.

Authored fixtures, raw numerical scores, provenance, the first analysis, independent validation and terminal receipt are included. Model weights, private original articles/predictions, local access diagnostics, browser QA harnesses and outreach material are excluded.

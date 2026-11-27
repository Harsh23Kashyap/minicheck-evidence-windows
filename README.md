# Evidence Windows

A bounded MiniCheck inference study: does reconnecting neighboring evidence windows change support decisions? Uses the original authors' public AggreFact SOTA source, not the gated full LLM-AggreFact benchmark. Current inference status and measured outcomes are in FINDINGS.md when the run completes. Until then no model-quality result is claimed.

The frozen protocol compares default 500-word maximum-support chunks, 180-word windows and neighboring-window pairs. Sixty-four development documents select thresholds; 96 disjoint diagnostic test documents evaluate them. This label-balanced sample cannot estimate real-world error prevalence. The checkpoint weights stay frozen.

## Run

Python 3.11 and uv are required. Read [the protocol](PROTOCOL.md) before regenerating outputs. Public files come from the original authors; no gated dataset mirror is used.

    uv sync --frozen
    uv run python scripts/acquire.py
    uv run python scripts/download_model.py
    uv run python scripts/study.py sample
    uv run python scripts/check_adapter.py
    uv run python scripts/study.py run --device mps
    uv run python scripts/report_extra.py
    uv run python scripts/export_excerpts.py
    uv run python scripts/check_results.py
    uv run pytest -q
    uv run python website/build.py

The initial checkpoint download is 3.13 GB; model and data files are ignored by Git. The range downloader resumes downloads and validates the official checkpoint SHA-256. Use `--device cpu` on machines without Apple MPS; append `--pilot` for a two-development-document timing run. Resume requires the same checkpoint, script, sample, protocol, library versions and device.

The public website rebuild needs only committed short excerpts and saved outputs. Run `python3 website/build.py` to build it without downloading a model or installing ML dependencies. Its decision-change queue is an annotation aid for reviewing context-policy changes. It replays recorded scores rather than scoring arbitrary text.

## Boundaries

This is a saved-result inspection tool, not a live fact-checking API. Benchmark support is relative to the provided source and its labels. There is no paper-training reproduction, full-benchmark score, clinical guarantee, NYU affiliation or endorsement. Code and study implementation were produced with Codex assistance. The MIT license covers this new implementation; original datasets, model weights, paper and upstream reference code retain their own rights/licenses. Short attributed excerpts are used for research illustration; complete source articles are not redistributed.

No correspondence or resume is included in this public research package.

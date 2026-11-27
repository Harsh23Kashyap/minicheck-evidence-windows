# Evidence Windows

A bounded MiniCheck inference study: does reconnecting neighboring evidence windows change support decisions? Uses the original authors' public AggreFact SOTA source, not the gated full LLM-AggreFact benchmark. Current inference status and measured outcomes are in FINDINGS.md when the run completes. Until then no model-quality result is claimed.

The frozen protocol compares default500-word maximum-support chunks,180-word windows and neighboring-window pairs. Sixty-four development documents select thresholds;96 disjoint diagnostic test documents evaluate them. This label-balanced sample cannot estimate real-world error prevalence. Frozen weights, no model training, no paid API calls.

## Run

Python3.11 and uv are required. Read PROTOCOL.md before regenerating outputs. Obtain the pinned original data and public checkpoint from SOURCES.md; do not bypass gated data or use unofficial mirrors.

    uv sync --frozen
    uv run python scripts/study.py sample
    uv run python scripts/study.py run --device mps
    uv run python scripts/check_results.py
    uv run pytest -q
    uv run python website/build.py

The initial checkpoint download is3.13GB; model/data files are ignored. The included range downloader resumes downloads and validates the official checkpoint SHA-256. A CPU pilot can be run with --device cpu --pilot. The public website rebuild needs only the committed short excerpts and saved outputs; it does not download or run a model.

## Boundaries

This is a saved-result inspection tool, not a live fact-checking API. Benchmark support is relative to the provided source and its labels. There is no paper-training reproduction, full-benchmark score, clinical guarantee, NYU affiliation or endorsement. Code and study implementation were produced with Codex assistance. The MIT license covers this new implementation; original datasets, model weights, paper and upstream reference code retain their own rights/licenses. Short attributed excerpts are used for research illustration; complete source articles are not redistributed.

No correspondence or resume is included in this public research package.

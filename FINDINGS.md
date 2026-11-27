# Evidence Windows: measured findings

28 November 2026. A frozen MiniCheck checkpoint scored all 160 sampled articles/claims locally. The proposed neighboring-window extension did **not** outperform the original chunk policy on the 96 held-out diagnostic cases. Adding pairs partly recovered the loss from smaller windows, with wide uncertainty. No model, prompt, window policy or threshold-selection rule was changed after inspecting results.

## Measured comparison

Thresholds maximize balanced accuracy on 64 development documents, then remain fixed on the 96 test documents. Each partition balances CNN/Daily Mail and XSum and supported/unsupported labels. Original article IDs and normalized document hashes are disjoint across partitions. These are case-controlled diagnostic results, not estimates of natural error prevalence.

| Policy | Development threshold | Test BA | Supported recall | Unsupported recall | Brier | Test window calls |
|---|---:|---:|---:|---:|---:|---:|
| Original 500-word chunks | 0.845873 | 70.83% | 75.00% | 66.67% | 0.2636 | 142 |
| Small 180-word windows | 0.134426 | 66.67% | 70.83% | 62.50% | 0.2881 | 314 |
| Small windows plus neighboring pairs | 0.767032 | 68.75% | 70.83% | 66.67% | 0.2793 | 532 |

BA averages the two recalls. Brier is mean squared score error on this deliberately balanced sample; lower is better. The thresholds are decision boundaries, not probability calibration. A constant-class policy has 50% BA here.

The original policy correctly classified 68/96 cases (36 supported, 32 unsupported). Small windows classified 64/96 correctly; neighboring pairs classified 66/96. Changing the window boundary also changed the score distribution substantially, as the different development thresholds show.

| Prespecified paired contrast | Fixes | Regressions | Test BA difference | Paired 95% bootstrap interval |
|---|---:|---:|---:|---:|
| Small windows versus original | 11 | 15 | −4.17 pp | −13.89 to +5.81 pp |
| Neighbor pairs versus original | 1 | 3 | −2.08 pp | −6.25 to +2.08 pp |
| Adding pairs versus small windows | 12 | 10 | +2.08 pp | −7.39 to +11.52 pp |

All three intervals include zero. They use 1,000 paired document bootstrap draws with frozen thresholds and reflect only this small selected sample. The C-versus-B contrast isolates adding pairs; comparisons with the original also change the chunk size. No human evidence-span labels were available, so a corrected decision does not prove that cross-boundary reasoning caused the correction.

The single neighbor-versus-original fix is `cnndm-test-57e29c64eab6`. Regressions are `cnndm-test-017d164bb70b`, `xsum-test-04516801a7ea` and `xsum-test-159ddcb8549f`. The application exposes all four, plus the rest of the saved cases, instead of showing only the fix.

## Controls and source differences

At the original fixed 0.5 threshold, test BA was 67.71% for original chunks, 65.63% for small windows and 64.58% for neighbor pairs. Thus the neighbor extension also failed to beat the original without threshold adaptation. The full confusion counts and exact scores are in [results/study.json](results/study.json).

| Source, 48 test cases each | Original BA | Small-window BA | Neighbor-pair BA |
|---|---:|---:|---:|
| CNN / Daily Mail | 72.92% | 64.58% | 72.92% |
| XSum | 68.75% | 68.75% | 64.58% |

These small source slices do not establish source-specific effects. No claim of general improvement follows from the neighbor policy's higher development score (73.44% versus 71.88% original); its held-out score was lower.

## Execution and independent checks

The exact public 3,132,786,242-byte checkpoint passed SHA-256 `41291881e13c6235ed47149cec903bee9493e45d9d7325587a9fa2e266c526c0`. The original authors' public AggreFact SOTA file is pinned and hashed. “SOTA” is the historical release's subset name, not a claim about current summarization models. Unified LLM-AggreFact remained unavailable under the local account/token (403); the narrower fallback was frozen before scoring.

The run used Apple MPS, float32 weights, Python 3.11.14, Torch 2.15.0 and Transformers 5.24.1. There were 1,006 unique window calls across the 160 cases, shared across policies when their exact window text matched. Summed per-case walltime was 117.30 seconds; median case walltime was 0.630 seconds. These figures exclude model loading and the checkpoint download and are not independent per-policy runtime benchmarks. No input was truncated at the upstream explicit 2,048-token limit; the longest input had 972 tokens.

The baseline chunk strings, token IDs and attention masks match the pinned upstream methods exactly for all 160 cases. A second implementation independently recomputed all selected thresholds, confusion counts, Brier scores, source strata and fixes/regressions, checked document/article-ID separation, and checked public excerpts against private scored window hashes/text. Three focused tests passed for sentence/window boundaries, sample grouping, and threshold/undefined-metric behavior.

The current loader emitted a generic tied-weight warning. The pinned configuration already sets `tie_word_embeddings=false`, and the loader retained differing shared/head tensors. No weights or configuration were edited to suppress it. Numerical output parity with the checkpoint's older Transformers 4.34 environment was not tested; this is an explicitly versioned local checkpoint audit, not an exact reproduction of the authors' reported score or training pipeline. The tokenizer's inherited 512-length warning is separate from the explicit released scorer's 2,048-token limit. See [analysis/loader-note.md](analysis/loader-note.md).

## What the application adds

The static annotation workbench compares actual saved policies, short winning-window excerpts, benchmark labels and per-window support scores. Its decision-change queue identifies cases to review before changing a pipeline's context policy. It makes no live fact-checking call, does not decide arbitrary claims, and does not treat a winning window as a verified explanation.

A useful next study would add independently annotated boundary-spanning evidence cases and more source-held-out documents. That could separate actual evidence recovery from score-distribution changes. It is proposed future work, not an executed result here.

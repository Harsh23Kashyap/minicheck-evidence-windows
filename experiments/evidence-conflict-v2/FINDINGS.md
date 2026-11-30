# Joining evidence did not recover split proofs

30 November 2026. Complete first registered run, with independent numerical validation. Original 160-document study and all 25 sealed original scientific files remain unchanged.

## Primary result

On 64 held-out bridge cases from 16 lexical families, fragment and joined scoring each classified 16/64 packets correctly (25%). Joined minus fragment accuracy: 0.00 percentage points, 95% family-bootstrap interval −4.6875 to +4.6875 pp, 10,000 resamples, seed 20261130. Joining fixed 2 decisions and regressed 2; 60 tied on correctness. This provides no evidence of an advantage on the registered primary cohort.

Each method scored 768 logical inputs across all 192 cases; exact caching required 1,200 unique calls rather than 1,536. Fragment inputs total 21,464 tokens; joined 33,328 tokens, 55.3% more. Summed reused call times 36.75 s and 40.53 s are descriptive accounting, not independent wall-clock benchmarks. The actual execution session took 65.72 s including 3.33 s loading; maximum 66 input tokens, no truncation. Full checkpoint hash matched the pinned weight file before model loading. One run, no model pilot or outcome-based tuning.

## Diagnostic boundaries

Both methods recovered 0/16 primary bridge conflicts and 0/32 conflicts across the full 128 held-out cases. On all held-out cases, fragment accuracy 32/128 (25%); joined 25/128 (19.53125%). Direct cases 16/64 versus 9/64. Development results remain separately reported in analysis.json; thresholds were fixed at strict score > 0.5 and were never selected from either split.

Post-run diagnostic: the positive channel stayed below the fixed threshold in every case for both methods. This explains why neither method emitted support-only or both. An explicit-negative channel was often high even without the required negative derivation. These observations show that this operational two-channel proxy is unsuitable for these authored packets at this checkpoint/runtime/threshold. They do not establish that MiniCheck generally cannot verify claims. The original binary model deliberately combines contradiction and neutral into unsupported; this is a different four-state task.

The authored natural-language fixtures are unusually short and share a restricted grammar across lexical splits. The frozen generator uses `a` before every occupation, including vowel-initial occupations where English would use `an`. That is a fixture limitation and possible input confound, retained verbatim rather than corrected or excluded after outcomes. Grammar sensitivity, other thresholds, larger real contradiction corpora and model-output parity with the authors' older Transformers runtime are untested. The model load emitted its existing tied-weights/config warning; no weights or configuration were edited to suppress it.

The symbolic application derives only the published literal fact/rule semantics. It keeps support and explicit negative support separate, without logical explosion. Its exactness on this grammar does not imply unrestricted natural-language entailment. Saved neural outputs are replayed; no neural inference runs in the browser. Personal annotations do not change the research labels. Human review-time benefit remains unmeasured.

## Contribution and next work

This is an independently checked diagnostic and application integration, not a new aggregation algorithm, contradiction detector or reproduction of the paper's full benchmark. The useful result is a concrete boundary: equal call counts and joined context were insufficient to make the registered two-polarity proxy recover simple signed proofs.

Next experiment, unrun: prospectively fix grammatical articles and add independently labelled natural contradiction/neutral cases, retain a direct contradiction-capable control, validate model-output parity and hold out fresh lexical material before comparing calibrated channels. Do not present such work as completed or reuse this inspected cohort as an unseen test.

The application offers a bounded contribution under guidance: implement source-bound packet review/export, test entailment-versus-conflict distinctions and evaluate a prospectively specified contradiction-aware baseline. No professor affiliation, endorsement, opening or outreach response is implied. No outreach was sent.

## First receipts

Registration commit 82f1cff. Analysis SHA256 1a17b51ea0d6d935ffae15fe2580c7a957f3955cfe617b39fb0734a3da45e9d1. Raw scores SHA256 d70e2604a952c6ac47116ccda9e3a8d92cd659766bf6be0cfdebe6aff85b5f7f. See run-01/provenance.json, terminal.json, analysis.json and independent-validation.json. First analysis and first validation are write-once; later website verification must recompute in a temporary location or call the pure verifier without rewriting those files.

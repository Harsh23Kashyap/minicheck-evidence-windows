# Evidence windows: local MiniCheck study

Frozen 28 November 2026 before checkpoint scoring. This is a bounded local inference study and an exploratory evidence-window extension. It does not reproduce the full MiniCheck training pipeline, all LLM-AggreFact numbers, or the paper's cost claim.

## Data and scope amendment

The intended official LLM-AggreFact dataset revision is 981dfd0bd8e58e7238a9ab92b2e6ea44bce918e4. Its download returned 403 under the current account; the owner requested access and the subsequent attempt remained unauthorized. Do not bypass that gate or use unofficial mirrors. Use the original authors' separately public AggreFact SOTA file instead, pinned to Liyan06/AggreFact f0654b245232cd724d5caa5db4950abfb12d795e. This is an original benchmark component, not the full gated unified benchmark. Preserve this pre-scoring scope amendment.

Use original validation/test partitions. Normalize only whitespace for document hashing. Remove any test document digest seen in validation. Select one claim per document, deterministically by SHA-256 of source split/document/claim. Within CNN and XSum and each binary label, select at most 16 validation and 24 test rows by digest, at most 160 original examples. This intentionally balanced diagnostic sample cannot estimate natural error prevalence. Keep source-dataset identities and article groups separate in reporting. No claim text, model scores or correctness outcomes are used to tune sampling.

## Checkpoint and baseline

MiniCheck-Flan-T5-Large revision 96eafd01cee2d16cf81aaa2fb226b14f422a37b3, frozen weights, no training or API calls. Follow the upstream prompt `predict: DOCUMENT</s>CLAIM`, one decoder token, and softmax over no-support token ID3 and support token ID209. Preserve max model length2048; record truncation and runtime. The base scorer uses NLTK English sentence boundaries, approximately500 whitespace-word chunks and maximum support score, matching the public code's default policy. Report its fixed0.5 threshold independently from development-selected thresholds. Model loading/inference device and precision are recorded.

## Window extension and equal-information controls

Compare (A) upstream-style500-word max chunks; (B)180-word sentence-aligned disjoint windows, max probability; (C) evidence-neighbor repair, scoring each180-word window and each adjacent pair (at most360 words) and taking the maximum. The extension hypothesis is that adjacent pairs recover support split across a window boundary; it may also increase false accepts. Window policies are frozen and retained even if they fail. No gold evidence span or answer label is used to choose a window. All methods see the same original article, with no new retrieval.

For each method, select one global threshold on validation to maximize balanced accuracy; ties choose the value nearest0.5, then the larger value. Threshold candidates are0,0.5,1 and midpoints between unique validation scores. Predict supported when probability>threshold, exactly as the upstream binary comparison. Apply frozen thresholds on test. Include confusion counts, balanced accuracy, unsupported recall, supported recall, precision (undefined if no positives), Brier and runtime per method. Give per-source results and paired document bootstrap95% intervals for balanced-accuracy differences (1000resamples, seed20261128), noting small-sample and conditional uncertainty.

## Integrity and application

Save immutable sampled IDs/digests/labels, per-window text spans and hashes, probabilities, timings, selected thresholds, fixes/regressions and full environment/source hashes locally. Raw dataset/documents and model files are ignored and excluded from public bundles. Public per-example exports contain IDs, hashes, labels and measured scores; only a small attributed set of short excerpts may illustrate the browser application. The website is saved-result replay, not live arbitrary fact checking or a proof that an explanation is correct. Independent checks recompute aggregates, threshold selection and document-disjointness from rows. Unit tests cover boundary windows, group leakage, empty/undefined metrics and threshold ties.

Success means a valid measured comparison, independent checks, useful inspectable application and honest negative outcomes. No guaranteed improvement, clinical judgment, general reliability, production deployment or model-training claim follows.

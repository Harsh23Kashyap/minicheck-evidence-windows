# Signed evidence packets, v2

Prospective protocol, 30 November 2026. Status: unrun. Registration commit and source seal precede all model calls. Codex authors and executes this study under the owner's direction.

## Task and cohort

There are 24 authored lexical families, each with a person, an antecedent occupation, a target occupation and a distractor occupation. Each family yields direct and bridge modes and four balanced target states: supported-only, refuted-only, both, neither. Total192 cases; no natural-language benchmark prevalence claim. Family order is SHA256 of `greg-conflict-v2|` plus family ID; first8 families are development64 cases, remaining16 held out128. Grammar is shared across splits, so this is a lexical-family holdout, not unseen grammar or contamination-free evaluation.

Each case contains blocks A and B and two explicit claim polarities. Direct cases place positive/negative target facts in separate blocks when indicated by the state. Bridge cases put an antecedent fact in A and zero, one or two signed rules in B; neither block alone entails the target. Distractor facts and a distractor rule retain a nonempty context in every state. Sentences use only the published restricted grammar. An independent parser must recover exactly the authored facts/rules and derive the target state without reading its declared label. Conflict does not entail unrelated propositions. All four subsets of the two blocks are also validated for the interactive application's exact closure.

## Fixed methods and costs

Checkpoint lytang/MiniCheck-Flan-T5-Large, revision96eafd01cee2d16cf81aaa2fb226b14f422a37b3, local weight SHA25641291881e13c6235ed47149cec903bee9493e45d9d7325587a9fa2e266c526c0. Reuse the original adapter's `predict: DOCUMENT</s>CLAIM`, decoder start0, support logit209 versus nonsupport3. Local MPS float32, evaluation/inference mode, Python3.11.14, torch2.15.0, transformers5.24.1. No weight changes, finetuning or claim decomposition. Record actual runtime versions and model configuration; preserve load warnings. Historical numerical parity with the author's older Transformers version is unverified.

- Fragment: score A and B separately for each polarity; take each polarity's maximum. Four logical calls.
- Joined control: score A+B and B+A for each polarity; take each polarity's maximum. Four logical calls. This equally informed control can combine evidence and exposes order variation.

Both apply strict score>0.5 independently for positive and explicit-negative claims, then map the two bits to four states. Neither threshold is fitted. The negative channel is an operational proxy, not a proven contradiction detector. Original binary support semantics are preserved separately, and a positive bit on a conflict case is not counted as a binary-support error.

All192 cases use both methods:1536 logical calls before deduplication. Exact document/claim strings are SHA256 keyed; execute each unique input once, reuse scores only for exact matches, and report actual unique calls, per-method logical call count, input tokens and scoring seconds. Joined contexts have more tokens; no equal-compute or wall-clock superiority claim. Input limit2048, no truncation permitted. Cases and unique calls are ordered by hash, fixed before execution. Timing is descriptive under shared local load.

## Endpoints and uncertainty

Primary: joined minus fragment four-state accuracy on64 held-out bridge cases (16 lexical families×4 states). Report fixed, regressed and tied decisions. A positive estimate with a95% interval excluding zero supports an advantage only on this authored cohort. A tie, loss or interval crossing zero remains the primary result.

Secondary descriptive: full held-out128 accuracy; direct64 accuracy; per-state recall and confusion matrices; positive/negative bit accuracy; conflict recall; score/order differences. Development64 is reported separately and never used to change the protocol. Constant four-state prediction has25% accuracy by construction; it is a sanity check, not the strongest control.

Use10000 paired bootstrap resamples of the16 held-out lexical families with replacement, seed20261130. Include all4 bridge states per sampled family for the primary endpoint. Compute percentile2.5/97.5 bounds. Families share grammar, and the interval is conditional on these authored families and one fixed checkpoint; it does not establish real-world generalization. No multiple-testing significance claims for secondary endpoints.

## Execution, failure and release

Freeze generator, cases, independent oracle, runner and analyzer before loading the model. Preflight checks text parsing, labels, balance, splits, seals, full checkpoint hash and token length. No model probe or pilot scores. One complete run; resumptions may only append missing exact calls with identical sealed code, inputs, model and runtime. Partial results are not inspected to tune or replace cases. Stop and retain every record on source/hash mismatch, malformed/nonfinite output, input truncation, load or runtime error. Any change requires a prospective amendment and distinct run directory, with the first attempt retained.

The first analysis and independent validation are write-once. Publish authored inputs, raw numerical outputs, provenance, code, all outcome classes and limits. Exclude local access diagnostics, private original articles/predictions, owner email material, credentials and machine paths from the public bundle. No outreach sent. Further natural-language, human-review utility and other-checkpoint evaluations remain visibly unrun.

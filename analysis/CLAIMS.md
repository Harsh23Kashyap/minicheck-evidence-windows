# Claim ledger

The status of each statement is separate from publication and outreach status.

| Statement | Evidence | State |
|---|---|---|
| The central 30-page paper was read through its appendices. | READING_COVERAGE.md records extracted-text ranges and exclusions. | Complete for recorded reading scope; separate all-figure visual inspection not claimed. |
| The sample has 64 development and 96 test documents with disjoint article hashes. | results/sample-manifest.json and test_document_groups_are_disjoint_and_labels_balanced. | Checked. |
| The local 500-word baseline matches released input construction. | adapter-parity.json checks all 160 cases against methods extracted from the pinned upstream source. | Exact chunk, token-ID and attention-mask parity checked; numerical-output parity not claimed. |
| A frozen MiniCheck checkpoint scored the sampled claims. | results/study.json will contain per-window probabilities and source hashes after inference. | Complete: 160 real cases; checkpoint SHA verified; all independent checks passed. |
| Adding neighboring windows improves held-out decisions. | Neighbor-addition contrast, paired fixes/regressions and interval will be reported. | Measured negative versus original chunks: −2.08 pp, one fix/three regressions; interval includes zero. |
| A maximum-scoring window explains why the model is correct. | No human evidence-span annotations are available. | Unsupported; do not claim. |
| This reproduces the full paper's training, benchmark score or cost ratio. | Frozen inference on a selected original AggreFact component only. | Outside scope; do not claim. |
| The website is a useful saved-result annotation application. | Search, source/split filters, policy selection and decision-change queue; browser QA pending. | Hosted application checked in Chrome and root IAB; zero axe violations in three states; dated PSI and manual limits recorded. |
| A public repository or hosted site is available. | Remote and HTTP proof will be recorded after publication. | Published to the public minicheck-evidence-windows repository and GitHub Pages; CI proof recorded separately. |
| A professor has reviewed, endorsed or replied to the study. | No correspondence evidence is part of this package. | Not claimed. |

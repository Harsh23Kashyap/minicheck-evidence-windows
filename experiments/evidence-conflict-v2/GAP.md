# Support is one question; conflict is another

30 November 2026. New study unrun at registration.

The original 96-document test found 68.75% balanced accuracy for neighbor pairs versus 70.83% for original chunks, with one fix and three regressions. Its uncertainty interval crosses zero. Those findings and all original scientific files are preserved by baseline-seal.json.

MiniCheck deliberately treats contradiction and neutral as the same unsupported label. Its document maximum asks whether any document supports a claim. It does not answer whether another document supports its explicit negation. A supported claim and a conflicting packet are compatible outcomes under that definition. Calling the maximum incorrect merely because conflict exists would change the task without acknowledging it.

The paper already trains on multi-sentence evidence and discusses joint evidence. Learned alternatives to maximum aggregation also predate this project. This extension claims an integration and a bounded diagnostic, rather than a new fact-checking algorithm: how does a fixed binary scorer behave when a review task requires both positive and negative support, particularly when a rule and its premise are split across evidence blocks?

Separately authored signed facts and rules provide a checkable four-state oracle: supported only, refuted only, both, or neither. Independent forward chaining preserves both signs without deriving arbitrary conclusions from a conflict. A score for an explicit negative claim is a proxy for negative support; a low positive score alone never establishes refutation. These authored cases are not a replacement for the real AggreFact test or a human-labelled contradiction benchmark.

Compare independent block maxima against an equally informed joined-block control at four scoring calls per method and case. Joined evidence has a larger token budget; matched calls do not imply equal compute. Freeze thresholds, cohort, primary endpoint, uncertainty and stop rules before scoring. The useful application is a packet review desk: assemble known evidence, inspect exact signed derivations, compare saved model outputs, record a personal review and export a source-bound packet. Human review-time benefit remains unrun.

Sources read: Tang, Laban and Durrett, EMNLP 2024, all paper text through EOF including appendix tables/captions; official MiniCheck README and relevant non-LLM scoring code at b58b9fa69acbd1015ec970fa65dd752413a053d2. Visual inspection of every paper figure is not claimed. The pinned Flan-T5 model card declares MIT, verified through anonymous official Hugging Face metadata; weights are not redistributed. Unified LLM-AggreFact remains outside this study because its access is gated.

- Paper: https://aclanthology.org/2024.emnlp-main.499/
- Code: https://github.com/Liyan06/MiniCheck/tree/b58b9fa69acbd1015ec970fa65dd752413a053d2
- Model: https://huggingface.co/lytang/MiniCheck-Flan-T5-Large/tree/96eafd01cee2d16cf81aaa2fb226b14f422a37b3

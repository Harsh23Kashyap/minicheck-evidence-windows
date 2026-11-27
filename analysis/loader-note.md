# Loader observations

The pinned model configuration has `tie_word_embeddings: false` and records `transformers_version: 4.34.0`. This run used Transformers 5.24.1 without editing the downloaded configuration or checkpoint.

At load time the library emitted:

> The tied weights mapping and config for this model specifies to tie shared.weight to lm_head.weight, but both are present in the checkpoints with different values, so we will NOT tie them. You should update the config with `tie_word_embeddings=False` to silence this warning.

The actual pinned configuration is already false. The warning's generic wording is not evidence that this run changed that value. Differing tensors were retained. No alternate loading choice was selected after seeing outcomes, and no numerical parity claim with Transformers 4.34.0 is made.

The tokenizer also warns about its inherited 512-token maximum when counting untruncated input lengths. The released MiniCheck wrapper explicitly uses 2,048 tokens for this checkpoint, which this adapter follows. Preflight and actual per-window records show no input truncation; the largest tokenized input was 972. Input-policy parity with the pinned upstream methods passed on all 160 cases.

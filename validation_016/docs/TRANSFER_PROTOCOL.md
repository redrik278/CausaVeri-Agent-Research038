# Stage 016 — Transfer and environment validity

The Stage 015 learned gate model does **not** transfer its weights to BabyAI. This stage executes an independent-seed rerun of the already installed Patch 014 RGB-based BabyAI domain adapter, with `BabyAI-Unlock-v0` and `BabyAI-UnlockPickup-v0`, normal and identity-preserving delayed-door regimes. Both local and diffuse adapter variants train on independent domain-specific visual-interaction examples.

The evaluation checks action deviations, task success/steps and the identity of verifier-tracked Door objects. It does not conflate verifier artifacts with controller failures. Qwen3-VL image-only autonomy is not used, and the fixed-renderer supervised RGB template decoder must not be called a generalizable VLM.

This continuity study is **not direct cross-domain causal-model transfer**. Its result is not evidence that the Stage 015 mechanism model improves BabyAI.

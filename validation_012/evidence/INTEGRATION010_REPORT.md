# CausaVeri-Agent — Patch 010 research results

**Exploratory benchmark, not journal-ready and not an identified SCM.**

Environment/regime combinations: 5. Matched seeds per combination: 2. 
Fixed action cap: 600 (native MiniGrid cap also applies).

| Task | Shift | Policy | N | Success | Steps | Runtime (s) | Model calls | Visual front accuracy |
|---|---|---|---:|---:|---:|---:|---:|---:|
| BabyAI-GoToRedBallGrey-v0 | normal | rgb_recovery | 2 | 100.0% | 7.0 | 0.02 | 0.0 | 100.0% |
| BabyAI-GoToRedBallGrey-v0 | normal | six_screened_rgb | 2 | 100.0% | 7.0 | 0.04 | 1.0 | 100.0% |
| BabyAI-GoToRedBallGrey-v0 | normal | six_unmasked_rgb | 2 | 100.0% | 7.0 | 0.03 | 1.0 | 100.0% |
| BabyAI-Unlock-v0 | delayed_door | rgb_recovery | 2 | 0.0% | 257.0 | 1.40 | 0.0 | 100.0% |
| BabyAI-Unlock-v0 | delayed_door | six_screened_rgb | 2 | 0.0% | 257.0 | 4.37 | 11.0 | 100.0% |
| BabyAI-Unlock-v0 | delayed_door | six_unmasked_rgb | 2 | 0.0% | 257.0 | 4.31 | 11.0 | 100.0% |
| BabyAI-Unlock-v0 | normal | rgb_recovery | 2 | 100.0% | 107.5 | 0.48 | 0.0 | 100.0% |
| BabyAI-Unlock-v0 | normal | six_screened_rgb | 2 | 100.0% | 107.5 | 1.42 | 8.0 | 100.0% |
| BabyAI-Unlock-v0 | normal | six_unmasked_rgb | 2 | 100.0% | 107.5 | 1.36 | 8.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | delayed_door | rgb_recovery | 2 | 100.0% | 21.0 | 0.06 | 0.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | delayed_door | six_screened_rgb | 2 | 100.0% | 21.0 | 0.12 | 7.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | delayed_door | six_unmasked_rgb | 2 | 100.0% | 21.0 | 0.13 | 7.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | normal | rgb_recovery | 2 | 100.0% | 19.0 | 0.09 | 0.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | normal | six_screened_rgb | 2 | 100.0% | 19.0 | 0.12 | 7.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | normal | six_unmasked_rgb | 2 | 100.0% | 19.0 | 0.11 | 7.0 | 100.0% |

## Decision and statistical interpretation

- Total completed episodes: 30.
- Offline prediction-scoring rows: 1284, with 258 marked unsupported.
- Per-episode unadapted and public-feedback-adapted Brier scores are in `episodes.csv`. Out-of-support predictions are excluded from those Brier summaries; no calibration certificate is implied.
- Seed-paired exploratory success/steps/latency intervals: `paired_bootstrap.json` (comparator: `rgb_recovery`).
- Qwen3-VL never controls these policies. The RGB decoder is trained with symbolic supervision on distinct seeds.
- Synthetic delayed door rejects the first two toggles. It is not native BabyAI.
- All learned models are predictive screened/unmasked ensembles; neither is an identified SCM.
- All five policies share the same episode seeds and action caps, but differ in observation modality; causal-screened vs unmasked shares the same modality.
- `screened_vs_unmasked_actions.json` compares aligned steps. After trajectories diverge, states may be different.

## Explicit limitations

- Renderer-specific RGB decoder is not evidence of robust cross-renderer visual grounding.
- VLM visual-grounding accuracy must be audited independently; its scores do not enter policy planning.
- No strong published baseline replication, scale-up power analysis, or prior-art novelty audit has been completed.
- Short-horizon outcome probability does not establish a stochastic individual counterfactual.
- Compute and sample constraints on local Windows hardware remain; benchmark sizes are configurable.

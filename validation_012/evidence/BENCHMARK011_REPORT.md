# CausaVeri-Agent — Patch 011 research results

**Exploratory benchmark, not journal-ready and not an identified SCM.**

Environment/regime combinations: 5. Matched seeds per combination: 8. 
Fixed action cap: 600 (native MiniGrid cap also applies).

| Task | Shift | Policy | N | Success | Steps | Runtime (s) | Model calls | Visual front accuracy |
|---|---|---|---:|---:|---:|---:|---:|---:|
| BabyAI-GoToRedBallGrey-v0 | normal | rgb_recovery | 8 | 100.0% | 6.0 | 0.02 | 0.0 | 100.0% |
| BabyAI-GoToRedBallGrey-v0 | normal | six_screened_rgb | 8 | 100.0% | 6.0 | 0.03 | 1.0 | 100.0% |
| BabyAI-GoToRedBallGrey-v0 | normal | six_unmasked_rgb | 8 | 100.0% | 6.0 | 0.03 | 1.0 | 100.0% |
| BabyAI-GoToRedBallGrey-v0 | normal | symbolic_inventory | 8 | 100.0% | 6.0 | 0.01 | 0.0 | n/a |
| BabyAI-GoToRedBallGrey-v0 | normal | symbolic_recovery | 8 | 100.0% | 6.0 | 0.01 | 0.0 | n/a |
| BabyAI-Unlock-v0 | delayed_door | rgb_recovery | 8 | 0.0% | 238.5 | 1.32 | 0.0 | 100.0% |
| BabyAI-Unlock-v0 | delayed_door | six_screened_rgb | 8 | 0.0% | 238.2 | 4.01 | 10.5 | 100.0% |
| BabyAI-Unlock-v0 | delayed_door | six_unmasked_rgb | 8 | 0.0% | 238.2 | 4.16 | 10.5 | 100.0% |
| BabyAI-Unlock-v0 | delayed_door | symbolic_inventory | 8 | 0.0% | 237.0 | 0.95 | 0.0 | n/a |
| BabyAI-Unlock-v0 | delayed_door | symbolic_recovery | 8 | 0.0% | 237.0 | 0.94 | 0.0 | n/a |
| BabyAI-Unlock-v0 | normal | rgb_recovery | 8 | 100.0% | 63.8 | 0.30 | 0.0 | 100.0% |
| BabyAI-Unlock-v0 | normal | six_screened_rgb | 8 | 100.0% | 63.8 | 0.84 | 6.2 | 100.0% |
| BabyAI-Unlock-v0 | normal | six_unmasked_rgb | 8 | 100.0% | 63.8 | 0.82 | 6.2 | 100.0% |
| BabyAI-Unlock-v0 | normal | symbolic_inventory | 8 | 100.0% | 66.0 | 0.20 | 0.0 | n/a |
| BabyAI-Unlock-v0 | normal | symbolic_recovery | 8 | 100.0% | 66.0 | 0.20 | 0.0 | n/a |
| BabyAI-UnlockPickup-v0 | delayed_door | rgb_recovery | 8 | 100.0% | 19.0 | 0.05 | 0.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | delayed_door | six_screened_rgb | 8 | 100.0% | 19.0 | 0.11 | 7.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | delayed_door | six_unmasked_rgb | 8 | 100.0% | 19.0 | 0.11 | 7.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | delayed_door | symbolic_inventory | 8 | 100.0% | 19.0 | 0.02 | 0.0 | n/a |
| BabyAI-UnlockPickup-v0 | delayed_door | symbolic_recovery | 8 | 100.0% | 19.0 | 0.02 | 0.0 | n/a |
| BabyAI-UnlockPickup-v0 | normal | rgb_recovery | 8 | 100.0% | 17.0 | 0.06 | 0.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | normal | six_screened_rgb | 8 | 100.0% | 17.0 | 0.11 | 7.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | normal | six_unmasked_rgb | 8 | 100.0% | 17.0 | 0.11 | 7.0 | 100.0% |
| BabyAI-UnlockPickup-v0 | normal | symbolic_inventory | 8 | 100.0% | 17.0 | 0.02 | 0.0 | n/a |
| BabyAI-UnlockPickup-v0 | normal | symbolic_recovery | 8 | 100.0% | 17.0 | 0.02 | 0.0 | n/a |

## Decision and statistical interpretation

- Total completed episodes: 200.
- Offline prediction-scoring rows: 4244, with 724 marked unsupported.
- Per-episode unadapted and public-feedback-adapted Brier scores are in `episodes.csv`. Out-of-support predictions are excluded from those Brier summaries; no calibration certificate is implied.
- Seed-paired exploratory success/steps/latency intervals: `paired_bootstrap.json` (comparator: `symbolic_recovery`).
- Qwen3-VL never controls these policies. The RGB decoder is trained with symbolic supervision on distinct seeds.
- Synthetic delayed door rejects the first two toggles. It is not native BabyAI.
- All learned models are predictive screened/unmasked ensembles; neither is an identified SCM.
- All five policies share the same episode seeds and action caps, but differ in observation modality; causal-screened vs unmasked shares the same modality.
- `screened_vs_unmasked_actions.json` compares aligned steps. After trajectories diverge, states may be different.
- Screened vs unmasked: 0 aligned-step action differences across 40 pairs; 0 pairs diverged before their common trace ended.

## Explicit limitations

- Renderer-specific RGB decoder is not evidence of robust cross-renderer visual grounding.
- VLM visual-grounding accuracy must be audited independently; its scores do not enter policy planning.
- No strong published baseline replication, scale-up power analysis, or prior-art novelty audit has been completed.
- Short-horizon outcome probability does not establish a stochastic individual counterfactual.
- Compute and sample constraints on local Windows hardware remain; benchmark sizes are configurable.

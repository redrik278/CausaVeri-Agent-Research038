# CausaVeri-Agent — Patch 009B research results

**Exploratory benchmark, not journal-ready and not an identified SCM.**

Environment/regime combinations: 5. Matched seeds per combination: 2. 
Fixed action cap: 600 (native MiniGrid cap also applies).

| Task | Shift | Policy | N | Success | Steps | Runtime (s) | Model calls | Visual front accuracy |
|---|---|---|---:|---:|---:|---:|---:|---:|
| BabyAI-GoToRedBallGrey-v0 | normal | symbolic_inventory | 2 | 100.0% | 5.0 | 0.00 | 0.0 | n/a |
| BabyAI-GoToRedBallGrey-v0 | normal | symbolic_recovery | 2 | 100.0% | 5.0 | 0.02 | 0.0 | n/a |
| BabyAI-Unlock-v0 | delayed_door | symbolic_inventory | 2 | 0.0% | 217.5 | 0.84 | 0.0 | n/a |
| BabyAI-Unlock-v0 | delayed_door | symbolic_recovery | 2 | 0.0% | 217.5 | 0.86 | 0.0 | n/a |
| BabyAI-Unlock-v0 | normal | symbolic_inventory | 2 | 100.0% | 148.0 | 0.52 | 0.0 | n/a |
| BabyAI-Unlock-v0 | normal | symbolic_recovery | 2 | 100.0% | 148.0 | 0.50 | 0.0 | n/a |
| BabyAI-UnlockPickup-v0 | delayed_door | symbolic_inventory | 2 | 100.0% | 21.0 | 0.02 | 0.0 | n/a |
| BabyAI-UnlockPickup-v0 | delayed_door | symbolic_recovery | 2 | 100.0% | 21.0 | 0.02 | 0.0 | n/a |
| BabyAI-UnlockPickup-v0 | normal | symbolic_inventory | 2 | 100.0% | 19.0 | 0.03 | 0.0 | n/a |
| BabyAI-UnlockPickup-v0 | normal | symbolic_recovery | 2 | 100.0% | 19.0 | 0.02 | 0.0 | n/a |

## Decision and statistical interpretation

- Total completed episodes: 20.
- Offline prediction-scoring rows: 0, with 0 marked unsupported.
- Per-episode unadapted and public-feedback-adapted Brier scores are in `episodes.csv`. Out-of-support predictions are excluded from those Brier summaries; no calibration certificate is implied.
- Seed-paired exploratory success/steps/latency intervals: `paired_bootstrap.json` (comparator: `symbolic_recovery`).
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

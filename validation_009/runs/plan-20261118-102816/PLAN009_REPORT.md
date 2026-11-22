# CausaVeri-Agent — Patch 009: Risk-Aware Long-Horizon Planning

**Exploratory engineering study. Not an identified causal model, multimodal claim, or publication-ready result.**

Two *learned predictive dynamics ensembles* are fitted to controlled real MiniGrid actions. 
A hierarchical inventory-aware BabyAI agent either uses the original path planner or a model-weighted
planner with a limited three-action information macro and retrospective action verification.

The modified delayed-door condition rejects the first two door toggles, then resumes native MiniGrid behavior.
The environment modification is applied solely for evaluating recovery. It is not a native BabyAI condition.

| Environment | Regime | Policy | N | Success | Mean steps | Mean deviations | Mean blocked |
|---|---|---|---:|---:|---:|---:|---:|
| BabyAI-GoToRedBallGrey-v0 | normal | inventory_baseline | 4 | 100.0% | 7.0 | 0.00 | 0.00 |
| BabyAI-GoToRedBallGrey-v0 | normal | screened_risk | 4 | 100.0% | 7.0 | 0.00 | 0.00 |
| BabyAI-GoToRedBallGrey-v0 | normal | unmasked_risk | 4 | 100.0% | 7.0 | 0.00 | 0.00 |
| BabyAI-Unlock-v0 | delayed_door | inventory_baseline | 4 | 0.0% | 140.0 | 0.00 | 0.00 |
| BabyAI-Unlock-v0 | delayed_door | screened_risk | 4 | 0.0% | 140.0 | 8.50 | 0.00 |
| BabyAI-Unlock-v0 | delayed_door | unmasked_risk | 4 | 0.0% | 140.0 | 8.50 | 0.00 |
| BabyAI-Unlock-v0 | normal | inventory_baseline | 4 | 75.0% | 57.8 | 0.00 | 0.00 |
| BabyAI-Unlock-v0 | normal | screened_risk | 4 | 75.0% | 57.8 | 0.00 | 0.00 |
| BabyAI-Unlock-v0 | normal | unmasked_risk | 4 | 75.0% | 57.8 | 0.00 | 0.00 |
| BabyAI-UnlockPickup-v0 | delayed_door | inventory_baseline | 4 | 100.0% | 19.8 | 0.00 | 0.00 |
| BabyAI-UnlockPickup-v0 | delayed_door | screened_risk | 4 | 100.0% | 23.8 | 2.00 | 0.00 |
| BabyAI-UnlockPickup-v0 | delayed_door | unmasked_risk | 4 | 100.0% | 23.8 | 2.00 | 0.00 |
| BabyAI-UnlockPickup-v0 | normal | inventory_baseline | 4 | 100.0% | 17.8 | 0.00 | 0.00 |
| BabyAI-UnlockPickup-v0 | normal | screened_risk | 4 | 100.0% | 20.2 | 1.25 | 0.00 |
| BabyAI-UnlockPickup-v0 | normal | unmasked_risk | 4 | 100.0% | 20.2 | 1.25 | 0.00 |

## Matched learned-model decision comparison

Across 995 aligned decisions, screened and unmasked policies disagreed on 0 actions.
Unequal-length traces are separately flagged in `screened_vs_unmasked_decisions.json`.

## Scientific limits

- This is an explicit **symbolic-partial-observation** planner; it is not end-to-end Qwen3-VL perception.
- Predictive parent screening from Patch008 is not proof of causal structure identification.
- Macro scores are risk/uncertainty heuristics; they are not a valid identified stochastic SCM rollout.
- Simulator coordinates/inventory are used only after a policy action for independent diagnostics.
- All metric differences must be inspected against paired uncertainty intervals; no superiority is assumed.
- Control models can be out-of-distribution on some BabyAI colors/objects; OOD inputs are logged.
- No literature originality or high-impact journal readiness is asserted.

## Next milestone

Full VLM belief-state integration, intervention-grounded causal-identification analysis, 
and stronger model-based/published baselines on larger held-out task families.

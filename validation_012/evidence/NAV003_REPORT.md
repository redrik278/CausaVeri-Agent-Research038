# CausaVeri-Agent: External Navigation Diagnostic 003

**Status: preliminary engineering evaluation, not publication-ready.**

The goal is to test whether stateful navigation addresses repeated forward actions and zero external task success.
The stateful policies consume **MiniGrid symbolic partial observations**, not raw vision-language predictions.
The empirical forward model is fitted from separate simulator training seeds with privileged **training labels only**.
No identified causal DAG, full CausaVeri six-agent transfer, or VLM multimodal superiority is claimed.

| Environment | Policy | N | Success | Avg steps | Avg blocked forwards |
|---|---|---:|---:|---:|---:|
| BabyAI-GoToRedBallGrey-v0 | intervention_model | 12 | 100.00% | 6.6 | 0.00 |
| BabyAI-GoToRedBallGrey-v0 | random | 12 | 41.67% | 49.9 | 2.08 |
| BabyAI-GoToRedBallGrey-v0 | stateful_map | 12 | 100.00% | 6.6 | 0.00 |
| BabyAI-GoToRedBallNoDists-v0 | intervention_model | 12 | 100.00% | 6.5 | 0.00 |
| BabyAI-GoToRedBallNoDists-v0 | random | 12 | 33.33% | 53.7 | 1.92 |
| BabyAI-GoToRedBallNoDists-v0 | stateful_map | 12 | 100.00% | 6.5 | 0.00 |
| BabyAI-Unlock-v0 | intervention_model | 12 | 66.67% | 92.8 | 0.00 |
| BabyAI-Unlock-v0 | random | 12 | 0.00% | 140.0 | 5.33 |
| BabyAI-Unlock-v0 | stateful_map | 12 | 66.67% | 95.3 | 0.00 |
| BabyAI-UnlockPickup-v0 | intervention_model | 12 | 0.00% | 72.0 | 0.00 |
| BabyAI-UnlockPickup-v0 | random | 12 | 0.00% | 72.0 | 3.83 |
| BabyAI-UnlockPickup-v0 | stateful_map | 12 | 0.00% | 72.0 | 0.00 |

## Next research requirements

1. Connect the complete causal graph/ensemble and six-agent controller to this external environment.
2. Evaluate image-driven VLM belief extraction against the structured partial-observation baseline.
3. Test matched published model-based and learned policies with uncertainty calibration.
4. Repeat with enough seeds and confidence intervals; perform the novelty review.
5. Do not combine the synthetic validation results with this separate external diagnostic.

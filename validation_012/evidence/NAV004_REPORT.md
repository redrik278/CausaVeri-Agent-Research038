# CausaVeri-Agent — Prerequisite Navigation Diagnostic 004

**Engineering diagnostic only. Not a publication-ready causal or multimodal result.**

All policies use standard public MiniGrid partial **symbolic** observations.
Training outcomes may use simulator pose labels, but evaluated action policies do not.
A native environment truncation can end an episode earlier than the requested --steps cap.

| Environment | Policy | N | Success | Avg steps | Deadlocks | Truncated |
|---|---|---:|---:|---:|---:|---:|
| BabyAI-GoToRedBallGrey-v0 | intervention_model | 12 | 100.0% | 6.6 | 0 | 0 |
| BabyAI-GoToRedBallGrey-v0 | prerequisite_intervention | 12 | 100.0% | 6.6 | 0 | 0 |
| BabyAI-GoToRedBallGrey-v0 | prerequisite_map | 12 | 100.0% | 6.6 | 0 | 0 |
| BabyAI-GoToRedBallGrey-v0 | stateful_map | 12 | 100.0% | 6.6 | 0 | 0 |
| BabyAI-GoToRedBallNoDists-v0 | intervention_model | 12 | 100.0% | 6.5 | 0 | 0 |
| BabyAI-GoToRedBallNoDists-v0 | prerequisite_intervention | 12 | 100.0% | 6.5 | 0 | 0 |
| BabyAI-GoToRedBallNoDists-v0 | prerequisite_map | 12 | 100.0% | 6.5 | 0 | 0 |
| BabyAI-GoToRedBallNoDists-v0 | stateful_map | 12 | 100.0% | 6.5 | 0 | 0 |
| BabyAI-Unlock-v0 | intervention_model | 12 | 66.7% | 92.8 | 0 | 0 |
| BabyAI-Unlock-v0 | prerequisite_intervention | 12 | 83.3% | 75.2 | 0 | 0 |
| BabyAI-Unlock-v0 | prerequisite_map | 12 | 83.3% | 76.6 | 0 | 0 |
| BabyAI-Unlock-v0 | stateful_map | 12 | 66.7% | 95.3 | 0 | 0 |
| BabyAI-UnlockPickup-v0 | intervention_model | 12 | 0.0% | 72.0 | 0 | 12 |
| BabyAI-UnlockPickup-v0 | prerequisite_intervention | 12 | 0.0% | 72.0 | 0 | 12 |
| BabyAI-UnlockPickup-v0 | prerequisite_map | 12 | 0.0% | 72.0 | 0 | 12 |
| BabyAI-UnlockPickup-v0 | stateful_map | 12 | 0.0% | 72.0 | 0 | 12 |

## Experimental controls and limitations

- Paired seeds across four evaluated policies, separate model-training seeds.
- Directly compare the same older planner with and without prerequisite planning.
- Pairwise bootstrap CIs are exploratory, not publication-grade with only 12 seeds.
- This is **not** VLM perception, not an identified causal structural model, and not a six-agent transfer.
- External navigation success does not establish an advantage of causal world modeling.
- Before Q1 submission: full external causal transfer, VLM grounding, strong baselines, extended multi-seed evaluation, and novelty review.

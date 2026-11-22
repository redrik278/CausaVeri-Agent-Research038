# CausaVeri-Agent — Inventory Repair Diagnostic 005

**Engineering diagnostic only; not a Q1 publication result.**

The change is explicit key-drop planning before mission-object pickup.
All methods use public MiniGrid partial symbolic observations, not a VLM.

| Environment | Policy | N | Success | Mean steps | Confirmed drops | Truncated |
|---|---|---:|---:|---:|---:|---:|
| BabyAI-GoToRedBallGrey-v0 | inventory_intervention | 12 | 100.0% | 6.6 | 0 | 0 |
| BabyAI-GoToRedBallGrey-v0 | inventory_map | 12 | 100.0% | 6.6 | 0 | 0 |
| BabyAI-GoToRedBallGrey-v0 | prerequisite_intervention | 12 | 100.0% | 6.6 | 0 | 0 |
| BabyAI-GoToRedBallGrey-v0 | prerequisite_map | 12 | 100.0% | 6.6 | 0 | 0 |
| BabyAI-GoToRedBallNoDists-v0 | inventory_intervention | 12 | 100.0% | 6.5 | 0 | 0 |
| BabyAI-GoToRedBallNoDists-v0 | inventory_map | 12 | 100.0% | 6.5 | 0 | 0 |
| BabyAI-GoToRedBallNoDists-v0 | prerequisite_intervention | 12 | 100.0% | 6.5 | 0 | 0 |
| BabyAI-GoToRedBallNoDists-v0 | prerequisite_map | 12 | 100.0% | 6.5 | 0 | 0 |
| BabyAI-Unlock-v0 | inventory_intervention | 12 | 83.3% | 75.2 | 0 | 0 |
| BabyAI-Unlock-v0 | inventory_map | 12 | 83.3% | 76.6 | 0 | 0 |
| BabyAI-Unlock-v0 | prerequisite_intervention | 12 | 83.3% | 75.2 | 0 | 0 |
| BabyAI-Unlock-v0 | prerequisite_map | 12 | 83.3% | 76.6 | 0 | 0 |
| BabyAI-UnlockPickup-v0 | inventory_intervention | 12 | 100.0% | 19.5 | 12 | 0 |
| BabyAI-UnlockPickup-v0 | inventory_map | 12 | 100.0% | 19.5 | 12 | 0 |
| BabyAI-UnlockPickup-v0 | prerequisite_intervention | 12 | 0.0% | 72.0 | 0 | 12 |
| BabyAI-UnlockPickup-v0 | prerequisite_map | 12 | 0.0% | 72.0 | 0 | 12 |

## Controls and next validation

- All policies are run on the same evaluation seeds with a fixed maximum step request.
- Native environment truncation still applies (e.g., 72 steps for UnlockPickup).
- Evaluated policies do not use simulator pose or inventory oracle inputs.
- The stateful planner and intervention-cost planner are engineering baselines, not verified causal structural models.
- Required next: full external causal model transfer, true VLM perception, proper published comparators, calibration and held-out statistical evaluation.

# CausaVeri-Agent — Patch 006 Integration Diagnostic

**Not a publication-ready or verified causal-identification result.**

All policies use MiniGrid public partial **symbolic** observations for navigation. The hybrid arm also sends rendered public local RGB to Qwen3-VL, whose front-tile prediction is logged and may veto certain interactions.

| Environment | Policy | N | Success | Mean steps | VLM calls |
|---|---|---:|---:|---:|---:|
| BabyAI-GoToRedBallGrey-v0 | inventory_map | 3 | 100.0% | 5.3 | 0 |
| BabyAI-GoToRedBallGrey-v0 | outcome_ensemble | 3 | 100.0% | 5.3 | 0 |
| BabyAI-GoToRedBallGrey-v0 | outcome_ensemble_vlm | 3 | 100.0% | 5.3 | 4 |
| BabyAI-Unlock-v0 | inventory_map | 3 | 100.0% | 64.0 | 0 |
| BabyAI-Unlock-v0 | outcome_ensemble | 3 | 100.0% | 64.0 | 0 |
| BabyAI-Unlock-v0 | outcome_ensemble_vlm | 3 | 100.0% | 64.0 | 23 |
| BabyAI-UnlockPickup-v0 | inventory_map | 3 | 100.0% | 21.0 | 0 |
| BabyAI-UnlockPickup-v0 | outcome_ensemble | 3 | 100.0% | 21.0 | 0 |
| BabyAI-UnlockPickup-v0 | outcome_ensemble_vlm | 3 | 100.0% | 21.0 | 22 |

## Experimental limitations

- This action-outcome ensemble is not an independently identified causal graph or SCM.
- The six functional agent roles are connected, but only the verifier calls a VLM; the navigation planner still relies on public symbolic observation encoding.
- The RGB classification is a model-assisted diagnostic and its accuracy is evaluated against a symbolic reference, not a proof of raw-image autonomous planning.
- Normal simulator mechanics are tested; held-out mechanism shifts, strong published baselines, valid epistemic uncertainty calibration, and literature novelty review remain open.
- Evaluate success on episode-disjoint seeds with a larger sample before inference.

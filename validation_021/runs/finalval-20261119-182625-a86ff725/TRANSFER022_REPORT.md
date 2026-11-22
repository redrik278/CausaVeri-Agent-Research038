# Stage 022 — Direct learned-parameter BabyAI transfer

- Native BabyAI episodes: 525; executed using the ORIGINAL mission verifier if engine=minigrid.
- BabyAI GoToRedBallNoDists-v0 native level is modified to provide two routes while preserving its red-ball target.
- The same `StructuredBelief.logits` and `GenericHistoryBelief.weights` learned from the MiniGrid training split are copied unchanged into BabyAI.
- BabyAI evaluation updates online only when the policy permits; the pretrained weights themselves are never retrained on BabyAI.
- No simulator position is supplied to the action policy; an exact known starting pose and the public map are assumed.
- This is not an unmodified canonical BabyAI benchmark task, and it is not RGB/Qwen3-VL autonomy.

{'success_delta_generic': {'mean': 0.0, 'repeat_ci95_exploratory': [0.0, 0.0]}, 'cost_delta_generic': {'mean': 2.92, 'repeat_ci95_exploratory': [1.18667, 4.65333]}, 'cost_delta_heuristic': {'mean': -15.493333333333334, 'repeat_ci95_exploratory': [-29.56, -2.24]}, 'cost_delta_dyna': {'mean': 1.56, 'repeat_ci95_exploratory': [0.37333, 3.01333]}}

| Mechanism | Policy | N | Success | Steps | Penalized cost |
|---|---|---:|---:|---:|---:|
| shift_clock | structured | 25 | 100.0% | 20.60 | 20.60 |
| shift_clock | generic | 25 | 100.0% | 14.72 | 14.72 |
| shift_clock | structured_frozen | 25 | 100.0% | 20.60 | 20.60 |
| shift_clock | q_learning | 25 | 100.0% | 14.52 | 14.52 |
| shift_clock | dyna_q | 25 | 100.0% | 16.00 | 16.00 |
| shift_clock | retry_heuristic | 25 | 100.0% | 17.92 | 17.92 |
| shift_clock | oracle | 25 | 100.0% | 12.32 | 12.32 |
| ood_cooldown | structured | 25 | 100.0% | 17.96 | 17.96 |
| ood_cooldown | generic | 25 | 100.0% | 15.60 | 15.60 |
| ood_cooldown | structured_frozen | 25 | 100.0% | 17.96 | 17.96 |
| ood_cooldown | q_learning | 25 | 100.0% | 15.40 | 15.40 |
| ood_cooldown | dyna_q | 25 | 100.0% | 17.72 | 17.72 |
| ood_cooldown | retry_heuristic | 25 | 84.0% | 32.40 | 67.60 |
| ood_cooldown | oracle | 25 | 44.0% | 66.52 | 189.72 |
| ood_stochastic | structured | 25 | 100.0% | 12.48 | 12.48 |
| ood_stochastic | generic | 25 | 100.0% | 11.96 | 11.96 |
| ood_stochastic | structured_frozen | 25 | 100.0% | 12.48 | 12.48 |
| ood_stochastic | q_learning | 25 | 100.0% | 13.00 | 13.00 |
| ood_stochastic | dyna_q | 25 | 100.0% | 12.64 | 12.64 |
| ood_stochastic | retry_heuristic | 25 | 100.0% | 12.00 | 12.00 |
| ood_stochastic | oracle | 25 | 100.0% | 11.04 | 11.04 |

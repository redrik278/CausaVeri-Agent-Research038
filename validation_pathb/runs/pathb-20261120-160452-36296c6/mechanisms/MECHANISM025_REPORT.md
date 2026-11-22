# Path B — Mechanism-adaptation evaluation (Stage 025)

- Engine: `minigrid`; native evidence: **True**.
- MiniGrid policy episodes: **1680**; BabyAI modified policy episodes: **60**.
- Both models have eight active scalars, identical original public action/outcome training records.
- Different structural inductive biases/representation; equal parameter count does NOT establish fully equal capacity.
- The alternative frozen model starts from the same pretrained structured weights and stops learning.
- The painter-color negative control was unchanged.
- The world geometry and initial location remain known to the controller; policy uses public gate outcomes, not vision.

## Held-out MiniGrid mechanism results

| Family | Policy | Success | Mean actions |
|---|---|---:|---:|
| ood_cooldown | frozen | 48.3% | 61.92 |
| ood_cooldown | generic | 100.0% | 17.13 |
| ood_cooldown | heuristic | 68.3% | 46.10 |
| ood_cooldown | structured | 60.0% | 51.97 |
| ood_stochastic | frozen | 100.0% | 10.73 |
| ood_stochastic | generic | 100.0% | 10.62 |
| ood_stochastic | heuristic | 100.0% | 11.43 |
| ood_stochastic | structured | 100.0% | 11.25 |
| ood_switch | frozen | 100.0% | 12.63 |
| ood_switch | generic | 100.0% | 12.97 |
| ood_switch | heuristic | 100.0% | 15.58 |
| ood_switch | structured | 100.0% | 13.10 |
| paint_flip | frozen | 100.0% | 10.65 |
| paint_flip | generic | 100.0% | 10.93 |
| paint_flip | heuristic | 100.0% | 12.47 |
| paint_flip | structured | 100.0% | 11.37 |
| paint_original | frozen | 100.0% | 10.65 |
| paint_original | generic | 100.0% | 10.93 |
| paint_original | heuristic | 100.0% | 12.47 |
| paint_original | structured | 100.0% | 11.37 |
| shift_attempt | frozen | 100.0% | 14.12 |
| shift_attempt | generic | 100.0% | 14.32 |
| shift_attempt | heuristic | 100.0% | 16.33 |
| shift_attempt | structured | 100.0% | 15.00 |
| shift_clock | frozen | 100.0% | 16.68 |
| shift_clock | generic | 100.0% | 15.98 |
| shift_clock | heuristic | 100.0% | 16.43 |
| shift_clock | structured | 100.0% | 17.08 |

## Paired comparison, primary families

- cost_delta_generic: mean +25.077, repeat-cluster 95% interval [16.89, 33.26333]
- cost_delta_frozen: mean -6.670, repeat-cluster 95% interval [-9.82333, -3.39667]
- cost_delta_heuristic: mean +4.170, repeat-cluster 95% interval [-12.84, 17.6]
- success_delta_generic: mean -0.080, repeat-cluster 95% interval [-0.10667, -0.05333]
- success_delta_frozen: mean +0.023, repeat-cluster 95% interval [0.01333, 0.03333]

## Direct application of same pretrained weights in modified native BabyAI

| Family | Policy | Success | Mean actions |
|---|---|---:|---:|
| ood_cooldown | frozen | 60.0% | 52.00 |
| ood_cooldown | generic | 100.0% | 18.40 |
| ood_cooldown | heuristic | 40.0% | 74.40 |
| ood_cooldown | structured | 80.0% | 36.00 |
| shift_attempt | frozen | 100.0% | 10.40 |
| shift_attempt | generic | 100.0% | 11.20 |
| shift_attempt | heuristic | 100.0% | 12.60 |
| shift_attempt | structured | 100.0% | 12.00 |
| shift_clock | frozen | 100.0% | 13.80 |
| shift_clock | generic | 100.0% | 13.00 |
| shift_clock | heuristic | 100.0% | 15.40 |
| shift_clock | structured | 100.0% | 14.80 |

- cost_delta_generic: mean +21.400, repeat-cluster 95% interval [0.46667, 60.46667]
- cost_delta_frozen: mean -19.133, repeat-cluster 95% interval [-60.53333, 2.06667]
- cost_delta_heuristic: mean -42.533, repeat-cluster 95% interval [-106.8, 40.46667]
- success_delta_generic: mean -0.067, repeat-cluster 95% interval [-0.2, 0.0]
- success_delta_frozen: mean +0.067, repeat-cluster 95% interval [0.0, 0.2]

## Limits

- No formal SCM identification or cross-domain state-identification claim.
- Native BabyAI mission verifier is used if engine is minigrid; geometric modifications create an artificial detour benchmark.
- Tests include held-out mechanism *families* but share a simulator and published layout geometry.
- Training repeats, not thousands of correlated episode steps, are the uncertainty units.
- Do not infer a positive effect when a confidence interval spans zero or when failure penalties drive a difference.

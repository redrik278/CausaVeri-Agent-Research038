# CausaVeri-Agent — Patch 014 mechanism-adaptation study

**Exploratory, equal-capacity adaptation-locality comparison, not an identified SCM or Q1-ready result.**

## Experimental controls

- Identical training records, 12 active parameters, initial model predictions, feedback events, and learning-rate budgets.
- The independent variable is **feedback update locality**: exact module cell versus diffuse same-action cells.
- Same public observations and exogenous simulator noise; hidden mechanism and oracle outputs are never policy inputs.
- Common-history test forces the same public probe actions and public feedback into both models before scoring both alternative actions.
- Repeat-cluster bootstrap is exploratory; gates and six policy arms are not independent observations.

## Primary result (3 mechanism shifts)

- Module minus diffuse success: **+0.0037**, 95% exploratory interval [-0.018519, 0.026852]
- Module minus diffuse cost: **+0.056**, interval [-0.248148, 0.324074]
- Module online minus module frozen success: **+0.0065**.
- Common feedback-history decisions differing: **803/11520**; after shift: **544/5760**.
- Common-history both-action Brier: module **0.22611**, diffuse **0.22218**.

## Per mechanism family

| Family | Module−diffuse success | Exploratory 95% interval | Module−diffuse cost |
|---|---:|---|---:|
| paint_flip_only | -0.0056 | [-0.047222, 0.030556] | +0.300 |
| short_jam | +0.0111 | [-0.030556, 0.052778] | -0.078 |
| long_jam | -0.0167 | [-0.047222, 0.016667] | +0.394 |
| load_penalty | +0.0167 | [-0.022222, 0.052778] | -0.150 |

## All policy summaries

| Family | Policy | N | Success | Mean cost |
|---|---|---:|---:|---:|
| paint_flip_only | module_local | 360 | 69.2% | 37.10 |
| paint_flip_only | capacity_matched_diffuse | 360 | 69.7% | 36.80 |
| paint_flip_only | module_frozen | 360 | 71.4% | 36.81 |
| paint_flip_only | diffuse_frozen | 360 | 71.4% | 36.81 |
| paint_flip_only | heuristic | 360 | 49.2% | 41.00 |
| paint_flip_only | oracle | 360 | 71.9% | 36.41 |
| short_jam | module_local | 360 | 21.7% | 46.15 |
| short_jam | capacity_matched_diffuse | 360 | 20.6% | 46.23 |
| short_jam | module_frozen | 360 | 20.8% | 47.01 |
| short_jam | diffuse_frozen | 360 | 20.8% | 47.01 |
| short_jam | heuristic | 360 | 23.9% | 44.62 |
| short_jam | oracle | 360 | 54.7% | 40.27 |
| long_jam | module_local | 360 | 47.5% | 41.18 |
| long_jam | capacity_matched_diffuse | 360 | 49.2% | 40.78 |
| long_jam | module_frozen | 360 | 49.7% | 40.62 |
| long_jam | diffuse_frozen | 360 | 49.7% | 40.62 |
| long_jam | heuristic | 360 | 25.8% | 43.99 |
| long_jam | oracle | 360 | 64.2% | 37.97 |
| load_penalty | module_local | 360 | 47.2% | 41.55 |
| load_penalty | capacity_matched_diffuse | 360 | 45.6% | 41.70 |
| load_penalty | module_frozen | 360 | 43.9% | 41.90 |
| load_penalty | diffuse_frozen | 360 | 43.9% | 41.90 |
| load_penalty | heuristic | 360 | 39.7% | 42.18 |
| load_penalty | oracle | 360 | 62.5% | 38.96 |

## Research validity boundaries

- Exact intervention parents and module key structure are prespecified using a synthetic positive-control setting; this is not discovered causal structure.
- The diffuse baseline is parameter/feedback matched but is not the strongest possible noncausal world model. A published baseline remains unreplicated.
- Positive performance can result from an inductive bias or regularization, not causal identification.
- The 013B fairness result remains a negative finding and is not overwritten by this study.
- BabyAI transfer is evaluated separately with fresh domain-specific training, not synthetic weights.
- Full multimodal VLM autonomy and broad held-out mechanism generalization remain unproven.

# Stage 034 — Native mechanism-and-fairness tests

- MiniGrid native episodes: 1750; modified BabyAI episodes: 75.
- Models have 20 matched trainable float states per two-route policy, not identical function classes.
- The third 8-parameter logistic control is a stronger continuity reference.
- A frozen copy of the guarded model isolates online updating under the same planner.
- Paint-only negative-control invariant: **True**.
- Training consists of immutable prior Phase2 public intervention records. Test seeds are new.
- Prior development already exposed these mechanism families; DO NOT claim novel held-out families.

## Primary new held-out-instance comparisons

| Guarded minus comparator | Cost (negative better) | 95% exploratory repeat interval | Success difference |
|---|---:|---|---:|
| generic20 | -0.012 | [-0.104, 0.108] | +0.000 |
| generic8 | -0.004 | [-0.428, 0.34] | +0.000 |
| frozen | -32.768 | [-51.288, -18.08] | +0.108 |
| heuristic | -13.876 | [-23.908, -3.68] | +0.040 |

## Validity warnings

- Both planners have access to known public layout and initial pose; PPO is not matched here.
- Use a new simulator and held-out mechanism definitions for independent generalization evidence.
- Statistical intervals resample five repeat clusters, not every correlated episode independently.
- No claim of identified SCM or fully autonomous multimodal intelligence.

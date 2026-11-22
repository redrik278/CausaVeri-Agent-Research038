# Stage 027 — Multiple independent upstream PPO seeds

- Algorithm implementation: `https://github.com/lcswillems/rl-starter-files`
- Recorded upstream revision: `317da04a9a6fb26506bbd7f6c7c7e10fc0de86e0`.
- Training frames per seed: **80000**.
- Completed seeds: **3 / 3**.
- This is **algorithm-level** PPO replication, NOT a faithful published BabyAI 1.1 score or a completely fair comparison.
- PPO receives a different observation interface (public symbolic partial view) than the map-aware structured planner.
- The learning budgets, exploration histories, architecture and external compute costs are not matched.
- Upstream mean returns are reported, but are not sufficient by themselves to infer exact task success rates.

| Seed | Train | Evaluate | Mean reward | Mean steps |
|---|---|---|---:|---:|
| 1 | True | True | 0.0 | 110.0 |
| 2 | True | True | 0.0 | 110.0 |
| 3 | True | True | 0.0 | 110.0 |

No state-of-the-art or causal-superiority inference is justified by this comparison.

# Research 036 — parameter-count matched native mechanism evaluation

- Native MiniGrid episodes: 750; modified BabyAI episodes: 75.
- Three 42-learned-scalar models receive exactly the same pretrained public feedback: {0: 95, 1: 85, 2: 93, 3: 84, 4: 89}.
- Evaluator/physics sees mechanism family; models and planner do not.
- Each arm receives a public known map/starting pose; this is **not** autonomous map-free vision.
- The custom families were developed by this project, and should not be called independently designed benchmarks.
- Equal scalar count does not imply matching functional capacity, wall-clock compute or learning rates.

| Mixture42 minus comparator | Penalized cost Δ | Exploratory 95% repeat CI | Success Δ |
|---|---:|---|---:|
| generic42 | -0.187 | [-0.36, -0.02667] | +0.0000 |
| neural42 | -6.113 | [-6.74, -5.58] | +0.0000 |
| frozen42 | -101.693 | [-101.97333, -101.47333] | +0.3333 |
| heuristic | +1.433 | [1.11333, 1.8] | +0.0000 |

This experiment cannot claim real-world causal identification or external-domain generalization.

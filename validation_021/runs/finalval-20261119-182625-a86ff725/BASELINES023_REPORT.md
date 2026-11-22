# Stage 023 — Baselines, statistics and reproducibility

- Tabular Q-learning: one-step off-policy Bellman maximum TD updates (learning rate 0.25, gamma 0.95).
- Tabular Dyna-Q: same real TD update plus eight model replay updates per observation.
- These are canonical algorithm-family implementations on engineered high-level states.
- They are **not** replications of the original BabyAI IL/RL checkpoints nor modern world-model papers.
- Structured vs generic have six active scalars; tabular algorithms have variable parameter count.
- Matched mechanism profiles, stochastic potential outcomes, per-repeat seed blocks, identical action limits.
- Penalized cost = native action count + two full-budget penalties for failure.
- Exploratory confidence intervals resample independent training-repeat means (not treating episodes as independent repetitions).
- Any CI with few repeat clusters remains exploratory, not a paper-level proof.
- Prequential Brier scores use IDENTICAL independent held-out public action/outcome trajectories for both models.
- Sources: Sutton 1990 Dyna https://mlanthology.org/icml/1990/sutton1990icml-integrated/ ;
  BabyAI 2019 official project https://github.com/mila-iqia/babyai .

## MiniGrid primary paired effect sizes

{'success_delta_generic': {'mean': 0.0, 'repeat_ci95_exploratory': [0.0, 0.0]}, 'steps_delta_generic': {'mean': 3.66667, 'repeat_ci95_exploratory': [2.31667, 5.10667]}, 'cost_delta_generic': {'mean': 3.66667, 'repeat_ci95_exploratory': [2.31667, 5.10667]}, 'cost_delta_heuristic': {'mean': -11.25, 'repeat_ci95_exploratory': [-19.29, -6.11667]}, 'cost_delta_frozen': {'mean': 0.0, 'repeat_ci95_exploratory': [0.0, 0.0]}, 'cost_delta_q': {'mean': 3.77, 'repeat_ci95_exploratory': [0.79333, 5.78]}, 'cost_delta_dyna': {'mean': 1.68, 'repeat_ci95_exploratory': [-0.46, 3.98333]}, 'primary_n': 300, 'first_gate_differences': 90, 'prequential_brier_structured': 0.272232, 'prequential_brier_generic': 0.180191, 'prequential_common_observations': 1077}

## BabyAI paired effect sizes

{'success_delta_generic': {'mean': 0.0, 'repeat_ci95_exploratory': [0.0, 0.0]}, 'cost_delta_generic': {'mean': 2.92, 'repeat_ci95_exploratory': [1.18667, 4.65333]}, 'cost_delta_heuristic': {'mean': -15.493333333333334, 'repeat_ci95_exploratory': [-29.56, -2.24]}, 'cost_delta_dyna': {'mean': 1.56, 'repeat_ci95_exploratory': [0.37333, 3.01333]}}

## Paint-only paired invariance: True

# Stage 021 — Held-out native MiniGrid evaluation

- Engine: `minigrid`; 2940 policy episodes; 420 paired settings.
- Distinct training episodes per repeat: 32; training records: [85, 91, 101, 96, 88].
- Holdout layout uses new barrier gate positions and start rows, public to all policies.
- Evaluation includes unseen mechanism families cooldown, stochastic, and switching.
- These families are not represented by the three predefined hypotheses in the structured model.
- Absolute pose is maintained via **known-start action odometry** (not true RGB navigation).
- Goal/task success uses native reward/termination only if `engine=minigrid`.

- Mean structured-generic penalized-cost delta: {'mean': 3.66667, 'repeat_ci95_exploratory': [2.31667, 5.10667]}
- Mean structured-simple-heuristic penalized-cost delta: {'mean': -11.25, 'repeat_ci95_exploratory': [-19.29, -6.11667]}
- Mean structured-Dyna-Q penalized-cost delta: {'mean': 1.68, 'repeat_ci95_exploratory': [-0.46, 3.98333]}
- Paired paint-only visual invariance: **True**.

| Mechanism | Policy | N | Success | Steps | Penalized cost |
|---|---|---:|---:|---:|---:|
| shift_attempt | structured | 60 | 100.0% | 18.87 | 18.87 |
| shift_attempt | generic | 60 | 100.0% | 13.80 | 13.80 |
| shift_attempt | structured_frozen | 60 | 100.0% | 18.87 | 18.87 |
| shift_attempt | q_learning | 60 | 100.0% | 13.70 | 13.70 |
| shift_attempt | dyna_q | 60 | 100.0% | 15.43 | 15.43 |
| shift_attempt | retry_heuristic | 60 | 100.0% | 16.35 | 16.35 |
| shift_attempt | oracle | 60 | 100.0% | 11.85 | 11.85 |
| shift_clock | structured | 60 | 100.0% | 18.90 | 18.90 |
| shift_clock | generic | 60 | 100.0% | 14.03 | 14.03 |
| shift_clock | structured_frozen | 60 | 100.0% | 18.90 | 18.90 |
| shift_clock | q_learning | 60 | 100.0% | 13.85 | 13.85 |
| shift_clock | dyna_q | 60 | 100.0% | 16.88 | 16.88 |
| shift_clock | retry_heuristic | 60 | 100.0% | 17.72 | 17.72 |
| shift_clock | oracle | 60 | 100.0% | 11.97 | 11.97 |
| ood_cooldown | structured | 60 | 100.0% | 18.33 | 18.33 |
| ood_cooldown | generic | 60 | 100.0% | 14.73 | 14.73 |
| ood_cooldown | structured_frozen | 60 | 100.0% | 18.33 | 18.33 |
| ood_cooldown | q_learning | 60 | 100.0% | 14.63 | 14.63 |
| ood_cooldown | dyna_q | 60 | 100.0% | 17.65 | 17.65 |
| ood_cooldown | retry_heuristic | 60 | 80.0% | 35.33 | 79.33 |
| ood_cooldown | oracle | 60 | 45.0% | 65.20 | 186.20 |
| ood_stochastic | structured | 60 | 100.0% | 12.93 | 12.93 |
| ood_stochastic | generic | 60 | 100.0% | 11.50 | 11.50 |
| ood_stochastic | structured_frozen | 60 | 100.0% | 12.93 | 12.93 |
| ood_stochastic | q_learning | 60 | 100.0% | 12.30 | 12.30 |
| ood_stochastic | dyna_q | 60 | 100.0% | 12.72 | 12.72 |
| ood_stochastic | retry_heuristic | 60 | 100.0% | 12.18 | 12.18 |
| ood_stochastic | oracle | 60 | 100.0% | 11.00 | 11.00 |
| ood_switch | structured | 60 | 100.0% | 17.18 | 17.18 |
| ood_switch | generic | 60 | 100.0% | 13.82 | 13.82 |
| ood_switch | structured_frozen | 60 | 100.0% | 17.18 | 17.18 |
| ood_switch | q_learning | 60 | 100.0% | 12.88 | 12.88 |
| ood_switch | dyna_q | 60 | 100.0% | 15.13 | 15.13 |
| ood_switch | retry_heuristic | 60 | 100.0% | 16.88 | 16.88 |
| ood_switch | oracle | 60 | 100.0% | 13.33 | 13.33 |

**Scientific constraint:** This benchmark does not establish external visual generalization or causal graph identification.

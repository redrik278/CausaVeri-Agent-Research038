# CausaVeri-Agent — Patch 008: Interventional Dynamics and Causal-Parent Screening

**Exploratory controlled simulation experiment; NOT a submission-ready causal discovery result.**

## Method

- Real MiniGrid transition execution (`MiniGrid-Empty-6x6-v0`) with controlled starting states.
- Training, parent-screening, calibration, IID test, unseen-context test and custom jammed-door mechanism-shift cases use disjoint seeds.
- Screened factorized transition models and unmasked models use matched depth, minimum leaf size, bootstrap members and training cases.
- Predictive parent selection uses a *separate* structure-validation split; it is not a proof of causal graph identifiability.
- Held-out contexts are unseen combinations of manipulated preconditions. Jammed door is a **modified test mechanism**, not native MiniGrid.
- Paired counterfactuals here are deterministic simulator intervention pairs, not identified stochastic individual-level counterfactuals.

## Results

| Set | Repeat | N | Screened macro Brier ↓ | Unmasked macro Brier ↓ | Paired Δ (unmasked−screened) [95% exploratory CI] |
|---|---:|---:|---:|---:|---|
| calibration | 0 | 200 | 0.00172 | 0.00191 | +0.00019 [+0.00004, +0.00037] |
| iid | 0 | 300 | 0.00146 | 0.00158 | +0.00012 [+0.00001, +0.00025] |
| heldout | 0 | 180 | 0.01555 | 0.01468 | -0.00087 [-0.00139, -0.00043] |
| shift | 0 | 180 | 0.03506 | 0.03509 | +0.00003 [-0.00013, +0.00019] |
| calibration | 1 | 200 | 0.00006 | 0.00042 | +0.00036 [+0.00008, +0.00073] |
| iid | 1 | 300 | 0.00009 | 0.00017 | +0.00007 [-0.00000, +0.00019] |
| heldout | 1 | 180 | 0.02778 | 0.02778 | +0.00000 [+0.00000, +0.00000] |
| shift | 1 | 180 | 0.03939 | 0.03968 | +0.00029 [-0.00002, +0.00070] |
| calibration | 2 | 200 | 0.00132 | 0.00139 | +0.00007 [-0.00014, +0.00035] |
| iid | 2 | 300 | 0.00274 | 0.00286 | +0.00012 [-0.00025, +0.00050] |
| heldout | 2 | 180 | 0.03569 | 0.03550 | -0.00019 [-0.00054, +0.00020] |
| shift | 2 | 180 | 0.04875 | 0.04950 | +0.00075 [+0.00013, +0.00139] |

## Deterministic paired interventions

| Repeat | Pairs | Screened delta MAE ↓ | Unmasked delta MAE ↓ |
|---:|---:|---:|---:|
| 0 | 70 | 0.04892 | 0.04733 |
| 1 | 70 | 0.07143 | 0.07143 |
| 2 | 70 | 0.07571 | 0.07500 |

## One-step local action selection (held-out context triples)

| Repeat | Cases | Achievable goals | Screened success | Unmasked success | Action disagreements |
|---:|---:|---:|---:|---:|---:|
| 0 | 90 | 22 | 1.0 | 1.0 | 0 |
| 1 | 90 | 21 | 0.66667 | 0.66667 | 0 |
| 2 | 90 | 23 | 0.47826 | 0.47826 | 0 |

## Important limitations

1. MiniGrid starting states are constructed using privileged simulator control **for causal data collection only**.
2. Selected parents are predictive intervention dependencies. Latent confounders and graph equivalence are not resolved.
3. The jammed door is a designed out-of-distribution perturbation. Untrained models are not expected to automatically infer its existence.
4. This is not full BabyAI long-horizon task success or transfer of the six-agent multimodal architecture.
5. No large-scale baseline reproduction, novel causal-algorithm claim, or journal-submission certificate is made.
6. Bootstrap uncertainty and ten-bin calibration summaries are exploratory and do not establish valid probabilistic coverage.

## Next required milestone

Integrate a learned intervention-conditioned transition mechanism into the BabyAI controller; assess whether it **changes decisions** under controlled environment shifts, while keeping perception ablations and strong baselines separate.

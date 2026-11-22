# Patch 021-023: consolidated scientific validation protocol

## Primary goal
Test whether the *same* six-parameter Patch020 structured-gate hypothesis model, after independent MiniGrid training, improves native environment policy outcomes relative to a six-parameter generic-history learner, a deterministic retry-detour heuristic, a frozen structured ablation, and tabular Q-learning and Dyna-Q family baselines. Include a privileged oracle solely as an upper-bound diagnostic.

## Predeclared partitions and hidden mechanisms
- Training seeds: 31,000,000 + 100,000*repeat + 31*episode, distinct from all evaluation seeds. Training uses only `attempt` and `clock` gate mechanisms and layouts with gate rows (3,4) or (2,5). Both six-scalar arms and both tabular RL controls receive **exactly the same scripted transition records**. No hidden physics is passed into the predictor.
- Evaluation MiniGrid seeds: 41,000,000 + 100,000*repeat + 23*index. Layout gate rows are drawn from (4,2), (5,3), (2,4), or (4,5), disjoint from training. Known start pose and public route geometry are shared, but **not** native grid position updates.
- Held-out families: `shift_attempt` (5-10 failures), `shift_clock` (6-15 steps after first toggle), `ood_cooldown` (wait after toggle), `ood_stochastic` (seeded Bernoulli potential outcomes), `ood_switch` (attempt threshold plus parity). Only the first two families fall inside the broad training hypothesis library; the last three are genuinely new dynamics classes.
- Negative control: paint flip changes *native gate color only*, with identical geometry, profiles, and seed-keyed outcomes. All policies must return the same success/step/toggle behavior.
- Native BabyAI seeds: 51,000,000 + 100,000*repeat + 37*index; target task `BabyAI-GoToRedBallNoDists-v0` modified to include two gate routes while preserving the original mission target and verifier.

## Model transfer and fairness
Pretraining produces a per-repeat structured `logits` array and generic `weights` array using the actual Patch020 belief classes (vendored with their original file bytes). BabyAI uses **copies of these learned MiniGrid parameters** unchanged, then applies online feedback only during its own evaluation. Frozen structured gets a copy but has no feedback updates. The environment-specific layout changes; the model class, weights, and update rule do not. This is direct model-parameter transfer from the *new 021 training* of the Patch020 architecture, not recovery of weights that were never saved in the historical Patch020 run.

## Primary measurement and statistics
- Native success (positive reward on termination), native steps, and penalized cost (`steps + 2*budget` for failed episodes), all paired by repeat, family, and seed.
- Main comparator: structured minus generic penalized cost; controls structured minus retry heuristic, frozen structured, tabular Q-learning, tabular Dyna-Q.
- Identical-history prequential prediction Brier score for both six-scalar models on independently sampled held-out episodes.
- Exploratory 95% bootstrap interval resamples *independent training repeats*, not all policy episodes as IID. With five repeats, interval precision is limited. All mechanisms and policies are always reported; no favorable-regime selection after observing outcomes.

## Key limitations
The known public map, known starting pose and odometry, and public 7x7 symbolic MiniGrid observations are not general multimodal RGB grounding. BabyAI is a **modified native BabyAI task**, not an unmodified benchmark challenge. Two tabular controls implement the algorithm families of Q-learning and Sutton's Dyna-Q, but do not reproduce published BabyAI checkpoints or modern neural policies. Equal model parameter count applies *only* to the structured/generic pair. No causal SCM, intervention identification theorem, or claimed Q1 acceptance follows automatically.

Source literature for context:
- Sutton (1990), Dyna: https://mlanthology.org/icml/1990/sutton1990icml-integrated/
- Original BabyAI reference and baseline infrastructure: https://github.com/mila-iqia/babyai
- Modern MiniGrid suite: https://github.com/Farama-Foundation/Minigrid

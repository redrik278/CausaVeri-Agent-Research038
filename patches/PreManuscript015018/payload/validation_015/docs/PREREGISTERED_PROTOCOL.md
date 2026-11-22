# CausaVeri-Agent — Stage 015 preregistered mechanism study

**Research type:** controlled, decision-sensitive *new MiniGrid* experimental testbed; not native BabyAI or general causal identification.

## Primary estimand

Within each independently trained repeat, compare `local` vs `diffuse` mechanism-feedback updates on exactly the same seed, map, 12 model cells, prior, initial records, feedback rate, action cap, and observable context. Compute paired differences in actual MiniGrid success and steps. Bootstrap **training repeats** (with nested matched blocks) for exploratory intervals; do not treat 8 door actions or all 8 policy executions as independent sample units.

## Conditions

`short_jam`, `detour_jam`, `load_penalty` (primary); `paint_flip_only` negative control. The short or detour door's existing `Door` object is not replaced, and toggle can reject a preregistered deterministic number of attempts. All policies see material, load, nuisance paint, and their actual interaction outcomes. They never receive hidden rejection counts or the test family name. The oracle-only upper bound knows hidden rejection counts.

The map is fixed, and the path executor reads simulator player position/direction. **This is privileged localization to isolate route choice**. It does not establish RGB navigation or multimodal planning. The gate type is inferred from the agent's chosen plan. Stage 016 separately evaluates the previously installed BabyAI RGB adapter on new seeds, rather than transferring learned Stage 015 weights.

## Models and fairness

`local` and `diffuse` each have twelve learned correction cells for `(route,material,load)`, fit on the same disjoint training interventions. Local feedback updates one cell; diffuse distributes equal total update mass across same-gate cells. This is a modular inductive-bias comparison, *not* a recovered structural causal model. Both exclude nuisance paint. This means any benefit is from update locality, not causal discovery or feature-selection effects.

The other six policies are auxiliary controls, **not parameter-matched**: `local_frozen`, simple tabular model-based reference, UCB-style reference, Thompson-style reference, shortest-route heuristic, and privileged oracle. The Dyna-/UCB-/Thompson-inspired implementations are simplified, not reproductions of the full published methods.

## Data separation

Training base seeds: 85150000 + repeat * 8377. Independent evaluation base seeds: 95150000 + repeat * 100000 + regime_index * 10000 + within_regime_seed. All policy variants share their evaluation seed and deterministic mechanism. Standard benchmark run uses independent repeat-level training initializations; no results are used for post-hoc hyperparameter tuning.

## Go/no-go signal

Success advantage and step reduction with exploratory uncertainty excluding zero is a **pilot signal only**. It is not a publication gate. Full submission still needs stronger published BabyAI baselines, direct model-to-BabyAI transfer, broader independent mechanisms, independently validated perception, literature novelty, and external review.

**No paper manuscript is generated in this bundle.**

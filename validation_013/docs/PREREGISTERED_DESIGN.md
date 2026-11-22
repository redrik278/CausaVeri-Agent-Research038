# Patch 013 pilot preregistration (code-locked, prior to evaluating user Windows run)

**Primary question:** Does a screening mask learned from paired action-context
interventions outperform an unmasked predictor on independent episodes in
three specified mechanism-change families, measured by seed-paired rate of
finishing eight gates within a fixed cost budget (40)?

**Mechanisms:** `short_jam`, `long_jam`, `load_penalty` (applied after gate 4).
**Negative control:** `paint_flip_only` (no physical mechanism changes). All
families have a post-switch paint correlation reversal. Color is observational
nuisance. Materials and load are observable route-state variables.

**Intervention training:** paired counterfactual outcomes with held-common
exogenous draw for independently altered material, load, paint; select predictors
using outcome-disagreement fraction >= 0.025. This is a *known mechanism* sandbox,
not hidden-variable causal discovery. Prespecified failure gate: abort if material
and load are not selected or paint is selected, rather than tune after seeing
held-out outcomes.

**Training:** equal training data per arm; screened vs unmasked differ only in
feature set, same beta-Bernoulli inference and online update. This does **not**
prove equal effective capacity/support, and additional matched-model baselines
are needed later. `screened_frozen` is online-learning ablation; random-size
mask is sparsity control; heuristic is planning control; oracle has privileged
mechanism knowledge and must not be treated as fair comparator.

**Primary effect:** screened minus unmasked completion (pooled across three
specified mechanism shifts, all training repeats and all evaluation seeds);
positive favors screened. Paired two-stage bootstrap samples training repeats
then episode seeds within repeats, 95% exploratory interval. A positive **pilot**
signal requires >=+0.05 completion advantage and lower exploratory CI >0 and
some same-public-context action differences. The pilot gate is NOT a Q1 gate.

**All results:** report cost, failures, unsupported query rate, updates,
initial and shared-context action differences; never compare online action
indexes after feedback histories diverge as the same decision state.

**Hardware:** no cloud, no GPU dependency, no new Python packages. All local
runtime/cache installed/output under G:, ZIP first downloaded to F:.

**Next:** even successful synthetic pilot MUST be followed by valid BabyAI
mechanism transfer, published baselines, multiple independent training model
seeds, image/perception ablations, significant/meaningful outcomes, complete
reproducibility, full novelty review and verified journal target.

**Reproduction vs fresh seeds:** This package was dry-run locally with
training seed base 11013000 and evaluation seed base 41000000. The Windows
installer uses distinct defaults (21013000 and 71000000) frozen before that
Windows run. This is still an exploratory pilot, not confirmatory evidence.
The parameters are configurable to support later independent repetitions.

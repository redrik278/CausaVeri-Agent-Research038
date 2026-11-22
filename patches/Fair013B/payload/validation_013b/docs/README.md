# CausaVeri-Agent Patch 013B — Fair Support and Transfer Diagnostics

## Why this follow-up exists

Patch 013 compared a parent-screened tabular Bayesian learner with an unmasked learner. The unmasked arm had ~48.6% unsupported queries across shifted families and fell back to route-only predictions, dropping information on material and load. This made the benchmark an unfair test of a causal advantage.

Patch 013B implements a **shared-parent-count hierarchical backoff** for both arms. The screened arm predicts using route/material/load; the unmasked arm predicts using the SAME pooled counts **plus** a shrinkage-regularized paint-conditional estimate. Their coarse-support flag and online feedback opportunity are identical. Additional paint parameters mean the models are not strictly parameter matched. Their performance is evidence of a feature/smoothing effect, not proof of causal identification.

## Outcomes

- Separate synthetic families `short_jam`, `long_jam`, `load_penalty` (primary) and `paint_flip_only` (negative control).
- Fixed training/evaluation seed namespaces, published parameter choices, pooled primary endpoints, family-specific exploratory confidence intervals, frozen online-feedback ablations, common-context action differences, support parity checks.
- No hidden mechanism is given to nonoracle policies. The oracle is an upper-bound reference, not a comparable practical controller.
- Optional **BabyAI continuity diagnostic** re-executes the previously validated Patch 011B identity-preserving door protocol with independent seeds and the *older 011B screened/unmasked models*. It is NOT transfer of the Patch 013B hierarchical model or of its mechanism-choice effect. Its output is located separately in `validation_011b/runs` and cross-linked by Patch 013B. It must not be pooled with synthetic results.

## Safety and reproducibility

Install under `G:\CausaVeri-Agent\validation_013b` only. Original `validation_013` and earlier stages are immutable. The installer uses package hashes, detects conflicting existing files, and creates a unique run directory. It requires existing Python 3.11 virtual environment and installed Patch 013 and 011B source modules; no download or new model inference server is needed.

## Constraints

Four or a handful of training repeats do not yield strong independent inference; the default uses six. The BabyAI diagnostic cannot demonstrate the claimed transfer. No published strong baseline is reproduced; no Q1 submission gate is passed. If the repaired unmasked model catches up or wins, report the null or negative result.

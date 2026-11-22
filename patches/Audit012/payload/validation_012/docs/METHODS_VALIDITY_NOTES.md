# Methods and validity notes — what the source code actually implements

Examined source archives: `CausaVeri-Agent-Bundle009B-010-011-Fixed.zip` and `CausaVeri-Agent-Validity011B.zip` (supplied with prior work). Stored separately on the user's G: drive; this Patch 012 copies only reports/status evidence.

## Six functional roles, not six LLMs

The `validation_010/src/causaveri_integrate010/pipeline.py` source calls the roles `PerceptionAgent`, `SpatialMemoryAgent`, `DynamicsAgent`, `CounterfactualPlanningAgent`, `VerificationAgent`, `CoordinatorAgent`. The coordinator joins them inside one controller. In RGB mode, `PerceptionAgent` calls `render_public_rgb` and a **separately trained template decoder**, not Qwen3-VL. The planner uses `RecoveryPlanner` and cached short-horizon outcome probabilities; no full learned multi-step SCM simulator was identified.

## Important detail about visual accuracy

The 010 controller's internal `front_exact_template_fraction` is a **template-coverage** diagnostic, *not* an independently referenced accuracy score. The 011 `bundle.py` evaluation separately compares the post-decision front tile of the agent belief (`agent.memory.belief.current_view`) with the reference `obs['image'][3,5,:]`, then reports `visual_front_accuracy`. This is an **offline front-cell** comparison; it is not general scene understanding and not a Qwen3-VL result. Reviewer scrutiny must verify observation transforms and orientation across shifted renderers before generalizing.

## Test-time modality boundary

In RGB policy mode, symbolic reference obs is used **after action choice for scoring**, and hidden simulator internals are used only to compute offline action outcomes. This design reduces direct privileged observation leakage, but must still be re-audited when adding new intervention mechanisms.

## Causal terminology

Patch 008's screened model uses permutation-derived predictive parents and matched unmasked ensembles. A graph named “causal” in software is not a proof of identifiability; do not equate source variable selection with Pearl-style causal identification. Its paired deterministic simulator interventions are action-outcome comparisons, not identified unit-level stochastic potential outcomes.

## Verifier identity invariant

In BabyAI `OpenInstr.verify_action`, the reference to the required `Door` object must continue to point to the actual object being toggled. The old delayed-door intervention replaced doors after reset, invalidating the reference. The corrected patch wraps the existing door's `toggle()` while preserving identity. The two legacy replays are a negative control only. Do not combine any `invalid_legacy_replacement` runs with valid condition performance.

## Known limitations of evidence used here

The supplied evidence set includes **summarized reports** and partial structured status outputs, not all raw per-episode CSVs, training model checkpoints, full environment lockfile, source git commit state, or all Qwen raw outputs. Patch 012 checks the supplied summaries for consistency but cannot certify that raw data, code and implementation are independently reproducible. A journal paper requires a full archive and more extensive replication.

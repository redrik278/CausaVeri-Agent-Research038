# CausaVeri-Agent — Stage 033 working manuscript addendum

**NOT SUBMISSION-READY. Draft for human scientific review.**

This section is an automatically assembled summary of the Stage 028–032 experiment outputs. It does not overwrite Manuscript V2, certify scientific novelty, or replace independent analysis.

## Evaluation scope

- Simulator engine: native MiniGrid.
- MiniGrid episodes: 1680.
- Modified BabyAI episodes: 60.
- Matched common-history probe rows: 1488.
- The adaptive ensemble uses more parameters than the generic comparator. Equal training observations do not make this a capacity-matched experiment.
- The mechanism family is hand-designed, not a recovered causal graph. Public route maps and start poses remain available.

## Held-out mechanisms: primary paired effects

- cost_delta_generic: mean 0.36333; exploratory training-repeat CI [0.05333, 0.84333].
- cost_delta_frozen: mean -32.31; exploratory training-repeat CI [-36.50333, -28.22667].
- cost_delta_heuristic: mean -14.13667; exploratory training-repeat CI [-21.97, -8.59].
- success_delta_generic: mean 0.0; exploratory training-repeat CI [0.0, 0.0].
- success_delta_frozen: mean 0.10667; exploratory training-repeat CI [0.09333, 0.12].

## Prediction calibration

- Common-history Brier scores: {'adaptive': 0.260213, 'generic': 0.244174}.

## RGB/Qwen visual autonomy

- Vision pipeline completed: True.
- Qwen-only policy successes: 0.
- A renderer-trained tile decoder and Qwen-gated hybrid are NOT Qwen-only autonomy or external visual generalization.

## Upstream PPO reference

- Neural protocol completed: True.
- Upstream PPO is not observation/budget matched to the symbolic public-map planner. No SOTA claim.

## Scientific gates

- heldout_adaptive_beats_generic_on_cost: **False**
- heldout_adaptive_does_not_reduce_success: **True**
- online_adaptive_beats_frozen: **True**
- paint_negative_control_passed: **True**
- native_heldout_physics: **True**
- qwen_only_autonomy_supported: **False**
- external_visual_generalization_supported: **False**
- formal_causal_identification_supported: **False**
- neural_multi_seed_executed: **True**
- fully_matched_published_neural_baseline: **False**
- integrated_six_role_software: **True**
- direct_rgb_to_mechanism_planner: **False**
- capacity_matched_adaptive_vs_generic: **False**
- all_objectives_achieved: **False**
- publication_gate: **AUTHOR_REVIEW_NO_GO**

## Author and submission requirements

- Validate every statistic independently, including effect intervals and failure penalties.
- Reconcile the manuscript V2 research question with these fresh results; retain negative findings.
- Obtain real external visual evaluations before any external autonomy claim.
- Require faithful, observation-matched published baselines before neural superiority claims.
- Complete human author list, contributions, conflicts, funding, licensing, ethics and AI-use declarations.
- Deposit immutable sources, model checkpoints, seeds and raw data with archival identifiers.
- Select the journal and approve final manuscript only after all required evidence and reviewer checks.

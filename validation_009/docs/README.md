# Patch 009 — long-horizon risk-aware predictive planning

**Scope:** adds risk-adjusted model costs and a limited 3-action information-gathering macro to a working inventory-aware hierarchical planner. Fits screened and unmasked ensembles on controlled *real* MiniGrid transitions using Patch008's dataset and model classes.

**Evaluation:** paired BabyAI episodes, standard and a custom door that rejects two toggles, then behaves normally. Test-time agents see only public symbolic partial observations and own histories; privileged simulator state is used for constructing the evaluation mechanism and scoring post-action effects, never for selecting actions.

**Limits:** No identified SCM, true stochastic counterfactuals, valid uncertainty coverage, or Qwen3-VL image-only state estimation. This is not a full research claim or submission-ready work. A single local benchmark cannot establish generality. Non-yellow/blue tile colors are marked OOD due to the Patch008 training schema. The information macro is a heuristic and may be worse than doing nothing; report negative outcomes.

**Outputs:** `PLAN009_REPORT.md`, `PLAN009_STATUS.json`, `episodes.csv`, `summary.csv`, `paired_bootstrap.json`, `model_predictions.csv`, `LEARNED_MODEL_GRAPHS.json`, `traces/*.json`.

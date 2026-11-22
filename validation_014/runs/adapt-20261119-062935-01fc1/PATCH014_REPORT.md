# Patch 014 — Combined research findings

**Exploratory research: does not establish causal identification, universal advantage or Q1 readiness.**

## Capacity-matched synthetic experiment

- Policy episodes: 8640
- Success difference (module minus diffuse): +0.0037
- Exploratory 95% interval: [-0.018519, 0.026852]
- Common-history action differences: 803/11520
- Both models use 12 active parameters and identical initial training and feedback budgets.

## BabyAI transfer of the adaptation method

- BabyAI policy episodes: 64
- Distinct matched conditions: 16
- Paired settings with action/step/success differences: 7
- Door verifier identity violations: 0
- Weights were trained from fresh BabyAI RGB interaction data, NOT transferred from synthetic RouteWorld.
- This is an adaptation algorithm integration test, not a general causal-transfer performance proof.

## Reports to evaluate

- `synthetic/DECISION014_REPORT.md` and `synthetic/DECISION014_STATUS.json`
- `babyai/BABYAI014_REPORT.md` and `babyai/BABYAI014_STATUS.json` (if enabled)
- `PATCH014_STATUS.json` (combined gate)

## Remaining Q1 research blockers

- Robust mechanism-specific decision improvement versus more than one strong fair comparator
- Causal identification or a precise, defensible alternative contribution
- Large independent replications, public baseline reproduction, external visual generalization
- Verified journal scope/rank, independent code and data reproducibility audit.

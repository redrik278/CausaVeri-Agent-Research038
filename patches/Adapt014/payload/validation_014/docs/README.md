# Patch 014: Mechanism-adaptation hypothesis test and real BabyAI adapter integration

This patch is **exploratory** and does not prove an identified SCM, causal superiority, robust visual understanding, or Q1 submission readiness.

## Study A: controlled eight-gate route sandbox

The independent variable is update locality (12-parameter module-local versus 12-parameter diffuse-global adaptation). They have identical training records, same active parameter count, same initialization and same public feedback budget. Frozen, heuristic and oracle controls are included. Training interventions identify a *predictive feature screen*, not a unique SCM. The primary endpoint is matched success on three prespecified shifted mechanism families; the paint-only reversal is a negative control. A separate same-action-history experiment scores both agents on the same public decision contexts. Bootstrap confidence intervals cluster on independent training repeats.

## Study B: real BabyAI environment

The update algorithm (but **not the RouteWorld-trained weights**) is installed into the working renderer-specific RGB navigation controller. BabyAI-specific parameters are trained from public RGB outcomes on disjoint training seeds. The two matched 6-parameter modules may insert a bounded no-op before an attempted door toggle when predicted success is low; normal baseline and frozen controls are included. A live smoke test confirms action 6 is a nonterminating no-op under the installed MiniGrid version. The corrected delayed-door intervention wraps existing Door instances, never replaces them. Simulator grid and verifier identities are inspected after each episode for scoring only. No Qwen3-VL calls are needed.

Both studies are run together with unique timestamp directories; if Study B fails or its dependency is incompatible, Study A remains available and overall completion stays **false**.

User's Windows layout: `F:\Downloads` for ZIP; `G:\CausaVeri-Agent` for code, staging, cache, models and results. No files are overwritten from earlier patches.

**Data leakage rule:** the hidden mechanism, simulator true probabilities, counterfactual alternatives, object identities, and symbolic observation arrays must NEVER be fed to RGB decision components. Simulation truth is allowed only for offline scientific scoring or validity audits.

## Outputs

- `validation_014/runs/<timestamp>/PATCH014_REPORT.md`
- `validation_014/runs/<timestamp>/PATCH014_STATUS.json`
- `validation_014/runs/<timestamp>/synthetic/DECISION014_REPORT.md`
- `validation_014/runs/<timestamp>/synthetic/PAIRED014.json`, per-gate matched action comparisons
- `validation_014/runs/<timestamp>/babyai/BABYAI014_REPORT.md`
- `validation_014/runs/<timestamp>/babyai/BABYAI014_STATUS.json`, RGB training evidence and traces

## Interpreting outcomes

A success-rate benefit that is small, uncertain, or fails under one mechanism does not support general causal superiority. A difference from a diffuse comparator can be an inductive bias or regularization effect; stronger published-model baselines and multi-environment replication are required. In BabyAI, extra no-op actions may worsen the result, and this is a legitimate negative finding. The earlier Patch 011B correction remains essential: replacement-based delayed doors were invalid and must not be reused.

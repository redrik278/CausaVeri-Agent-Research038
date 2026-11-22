# Patch 013: controlled mechanism-choice pilot

This add-on runs **a synthetic 8-gate sequential route-choice task**, not a full
MiniGrid/BabyAI environment, and not a Qwen3-VL policy. It is the small,
reproducible mechanistic experiment required to establish whether screened
outcome features ever change action selection on identical public contexts.

The testbed has three unannounced post-gate-4 shift families (short-route jam,
long-route jam, load-dependent failures) and a nuisance-paint-only negative
control. Every arm sees identical generated public contexts, identical training
cases and outcome exogenous draws. An oracle with privileged hidden-mode
knowledge is for *expected-cost upper-bound context only*.

Arms: heuristic; unmasked Bayesian predictor; screened predictor learned via
paired training interventions; random-size-matched feature mask; screened
without online updates; oracle expected-cost planner.

**Warning:** This module does not improve the existing BabyAI controller by
installation, validate a multimodal VLM decision policy, learn an identified
SCM, replicate a strong published baseline, or make the manuscript Q1-ready.

To use the experiment after installation:

    G:\CausaVeri-Agent\.venv\Scripts\python.exe -m causaveri_decision013.experiment --output-dir G:\CausaVeri-Agent\validation_013\runs\custom-name

Use the installer to set PYTHONPATH properly, or set it to
`G:\CausaVeri-Agent\validation_013\src`.

Outputs: `DECISION013_REPORT.md`, `DECISION013_STATUS.json`,
`DECISION013_RESULTS.json`, `episodes.csv`, `summary.csv`,
`ACTION_DIFFERENCES.json`, `COMMON_CONTEXT_DECISIONS.csv`,
`INTERVENTION_PARENT_SCREEN.json`, `PREREGISTRATION.json`,
`SOURCE_SHA256.json`, and separately marked trace files.

**Next if pilot passes:** validate mechanism choice and intervention fidelity in
actual MiniGrid/BabyAI with no task-verifier replacement, image-only perception
as an explicit arm, larger training repeats, calibrated predictive support, and
appropriate published baseline replication.

Installer defaults intentionally use training seed base 21013000 and
evaluation seed base 71000000, distinct from the local code dry run.
Use the -TrainSeedBase and -EvalSeedBase installer arguments for later runs.

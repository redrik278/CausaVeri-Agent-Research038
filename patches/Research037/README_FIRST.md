# CausaVeri-Agent Research 037 — Consolidated Technical Adjudication

This package is an **additive one-run research workflow**; it does not create or modify manuscripts. It reuses the immutable public intervention training data, Research 034–036 evidence and existing PPO checkpoints. It does **not** declare causal superiority on installation success.

Save the ZIP in `F:\Downloads` and install into the existing `G:\CausaVeri-Agent` using the provided PowerShell block from ChatGPT. Use `& $Installer ... -EnableQwen $true` in the *same PowerShell session*, not `powershell.exe -File` with Boolean arguments.

The installer SHA-256 and all payload SHA-256 values are checked before writing additive files. Modified earlier source files are not overwritten. Logs and Python temp/cache stay under G:.

## Scope

- **New custom native mechanism rules**: seed-parameterized cooldown, cross-probe, pulse and two-cause gate rules. Test-time hidden parameters are withheld from the learner; the programs were **developed in-project**, not independent third-party benchmarks.
- **Same-feedback, 42-scalar comparisons**: robust mixture versus generic history, small neural predictor and frozen model. A nonlearning heuristic is included and must be beaten before any strong planning claim.
- **Interventions**: matched native physical clones, initial failed probe followed by immediate or delayed retry; positive and negative controls. This validates engineered physics, not general SCM identification.
- **Qwen visual experiment**: raw RGB-only Qwen, Qwen with image-collision recovery, renderer-supervised image-only planner, and Qwen semantic-gated renderer planner. Paired task seeds and action budgets; measure Qwen action changes explicitly. Any hybrid success remains attributed to hybrid, not Qwen alone.
- **Existing PPO**: integrity/provenance audit only, no retraining; published strong neural fairness is still unproven because old PPO observations and training budgets differ.
- **External image dataset**: optional `-ExternalDataset` path. Without independently collected and annotated imagery, the external generalization gate remains *not evaluated*. The existing ingestion implementation does not automatically certify provenance.

## Outputs

`G:\CausaVeri-Agent\validation_037\runs\research037-*` contains `PROTOCOL037.json`, `MASTER037_STATUS.json`, `MASTER037_REPORT.md`, and per-stage raw CSV/trace/status files. `validation_037\logs` holds a PowerShell transcript.

Use `-ResumeRun "G:\CausaVeri-Agent\validation_037\runs\research037-<runid>"` with the **same exact experimental budgets** to skip already completed stages. Do not use the resume path to change the original test protocol.

## Limits

Scientific success requires **a demonstrated improvement over both the capacity-count-matched generic learner and the simple heuristic, reliable Qwen-only task completion, independently designed mechanism families, verified external camera images, causally identified structure, and a genuinely fair reproduced strong published neural comparator**. These cannot all be guaranteed by a local package; any absent evidence is reported as such. Don't describe this as a validated Q1 contribution until those independently supported scientific tests are met.

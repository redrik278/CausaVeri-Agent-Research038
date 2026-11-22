# CausaVeri-Agent — Final consolidated technical research evaluation (035)

- Run: `research035-20261121-052910-d4710c`
- All **requested computational** tracks completed: **True**.
- Scientific objective verdict: **NO_GO_FOR_ALL_ORIGINAL_CLAIMS**.
- Manuscript generation and editing: **not performed**.
- Previous 034 research and PPO checkpoints are not rerun or modified.

| Track | Execution | Detail |
|---|---|---|
| evidence_reuse | True | See raw files |
| new_mechanisms | True | See raw files |
| causal_interventions | True | See raw files |
| rgb_and_qwen | True | See raw files |
| external_images | True | NOT_EVALUATED |

## Evidence gates

- better_than_generic: **False**
- better_than_frozen: **True**
- new_physics_experiment: **True**
- mechanism_intervention_effect: **True**
- visually_integrated: **True**
- qwen_only_task_success: **False**
- external_visual_sources_verified: **False**
- published_neural_fully_matched: **False**
- structural_causal_identified: **False**
- all_goals: **False**

## Scope and limitations

- New mechanism families are custom action gating atop a native MiniGrid simulator, not new real-world environments.
- A positive wait intervention measures designed potential outcomes and does not recover an unknown full SCM.
- The robust mixture uses 42 trainable scalars. The 20-scalar neural predictor and generic control are separately capacity matched by count only.
- Real Qwen-only outcomes are separate from supervised renderer-decoder navigation, with known map and start pose.
- Previous PPO evidence is not a fair published-baseline comparison; matched predictive MLP is not a published PPO agent.
- Independent external camera images and verified provenance cannot be generated from a simulator. Missing data means no scientific claim.
- The held-out simulator physics was designed in response to earlier results, so its mechanism definitions are new to the suite but not independent of research decisions.
- Repeat-cluster intervals with only five independent training repeats are exploratory.
- Software completion and scientific attainment are different outcomes. Negative findings must not be concealed.

## Required follow-up if a scientific gate fails

The exact unsatisfied gate remains an open research objective. Do not change this preregistered test set or relabel a failure as success. Use a separately preregistered future independent benchmark.


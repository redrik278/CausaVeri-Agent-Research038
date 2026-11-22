# Patch 013 decision-oriented research plan — preregistration template

**THIS IS A PROPOSED STUDY, NOT A RESULT.** Patch 012 concludes no demonstrated causal action advantage and no causal identification. Read all “go/no-go” gates before building the next mechanism.

## Target contribution (conditional)

Under partial visual observations and controlled unannounced changes to action mechanisms, can a **transparent, online, intervention-aware model-based policy** learn which action consequences changed and choose better paths than a capacity- and data-matched **unmasked** world-model policy? If the models do not differ in action choice or outcomes, report an unconfirmed hypothesis.

## Why the existing BabyAI tasks are insufficient

Existing missions have nearly deterministic action prerequisites and the same action preference for screened and unmasked models. A confidence estimator that never changes the action cannot improve control, regardless of small Brier differences. The corrected delayed-door tasks are solved by the simple heuristic retry policy. An effective experiment must feature **multiple causally plausible, differently costly plans**, uncertainty about the active mechanism, and feedback that can distinguish them.

## Proposed task design (with simulator validity constraints)

- Create **two alternative routes** to the mission goal and a choice between doors/shortcuts with distinct, hidden probabilities or bounded failures; force a real tradeoff among exploration cost, failure cost and route length.
- Randomize nuisance variables (tile color, decorative textures and object locations) across training and test so the nuisance label is spuriously predictive during some training regimes, then reverse/balance it on test.
- Define the actual intervention by changing the existing object's mechanics **without replacing verifier-referenced objects**; validate opening semantics with unit/live tests on every environment version.
- Include **unknown mechanism switches** during an episode, available to the agent only through **public observations and observed outcomes**. No test-time access to simulator state variables, hidden mechanism IDs, verifier references or oracle predictions.
- Explicitly separate (i) new combinations of familiar factors, (ii) new action mechanisms, (iii) new renderer appearance and (iv) new task layouts. Never collapse these into a single “OOD” score.

## Experiment arms

1. **C0 — Heuristic recovery:** strongest repaired RGB-based planner without learned transition model.
2. **C1 — Capacity-matched unmasked model:** identical observation, training data, model family, parameter budget and online update allowance.
3. **C2 — Causal/predictive mask model:** same as C1, with only the prespecified intervention-grounded parent mask changed.
4. **C3 — Random-size-matched mask:** evaluates whether sparsity alone, not genuine causal structure, explains gains.
5. **C4 — Oracle mechanics (upper bound only):** receives simulator mechanism indicators, clearly labeled non-comparable; optional and never mixed with operational baselines.
6. **C5 — No online adaptation:** ablation of mechanism update; optionally an active-intervention-arm with explicit intervention costs.
7. **C6 — Strong published method:** choose after full-text study, prioritizing a reproducible comparable subset of CDL / Causal Dreamer / WM3C; **do not claim these were reproduced until they are**.

## Measurements and analysis

**Primary endpoint (to preregister before new data collection):** seed-paired task success difference (C2−C1) under a held-out mechanism, with environment/seed-block bootstrap confidence interval and exact method definition. Report all failures and native-cap truncations.

**Secondary endpoints:** normalized return, action steps, time to recovery after mechanism change, unsuccessful interactions, intervention/query cost, cumulative adaptation regret, risk-sensitive behavior, latency, calibration (Brier/ECE and out-of-support accounting), and **action-level disagreement rate**.

**Mechanism attribution:** for every action difference, log identical pre-action public histories, both models' predictions, selected plans, exact action taken, observed outcome, and whether any change affected return. If trajectories diverge, comparison must be by prospective paired seed and not by pretending steps remain aligned.

**Statistics:** select practical minimum effect (e.g., 5–10 percentage points) as an explicit design choice, run pilot variance/power analysis, and then lock an adequate number of independent seeds. Eight seeds are insufficient for a robust positive Q1-level claim. Treat episode outcomes from the same environment seed as paired, not 5 independent observations. Use multiple environment generator seeds and hold out mechanisms at environment-level, with multiple training runs.

## Gates — pass/fail, not a predetermined claim

- **G0 — Validity:** object-identity and mission-verifier checks pass for every modified environment; no privileged test-time state leakage; interventions demonstrably change true mechanics.
- **G1 — Support:** meaningful fraction of evaluation choices have model predictions within calibrated support, otherwise explicitly abstain and report coverage.
- **G2 — Decision discrimination:** C2 and C1 choose different actions under at least some matched contexts; show model-conditional rationale (not a forced random tie-break).
- **G3 — Outcome benefit:** C2 improves primary endpoint, with prespecified statistical and practical thresholds over C1, C0 and C3; no cherry-picked tasks or samples.
- **G4 — Robustness:** benefit holds across more than one intervention family, and is not erased by texture/renderer shift.
- **G5 — External comparison:** at least one appropriate published baseline implemented faithfully and compared with honest compute/data normalization.
- **G6 — Replicability:** exact code, evaluation seeds, version lock, raw per-episode records, and randomization scheme available for independent audit.

If G2 or G3 fails: **do not claim causal planning superiority**. Consider scientifically honest negative-result/reproducibility framing, but verify venue fit and novelty separately.

## Work packages, in order

1. Read full Causal Dreamer (2025) and WM3C (2025) methods and benchmark setup; decide baseline feasibility.
2. Write a task-mechanism specification and invariant-check harness, independent of policy implementation.
3. Run small pilots to debug real branch choice and feedback effects; preserve pilot labels and exclude from final claims.
4. Freeze training, calibration, and test partitions and preregister primary endpoint/effect threshold.
5. Run independent multi-seed tests; perform ablative model/uncertainty/visual/perception analysis.
6. Re-run after code freeze with locked artifact hashes, release plots/tables and regenerate the manuscript from validated results.

**Resource constraint:** all local installs, temporary data, checkpoints and experimental outputs remain under `G:\CausaVeri-Agent`; downloads remain in `F:\Downloads`. Avoid experiments needing unverified GPU memory beyond RTX 5060 8GB.

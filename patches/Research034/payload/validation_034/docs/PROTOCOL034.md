# Stage 034: Pre-execution protocol and scientific scope

## Primary question

Can a guarded hypothesis ensemble, given the same public action/outcome histories and the **same 20 mutable floating parameters** as a strong nonlinear logistic-history comparator, outperform that comparator on new held-out native MiniGrid task instances? Can online feedback beat a frozen copy without affecting task success?

### Mechanistic structure

Guarded learner, for each gate: 4 generic logistic weights, 4 explicit hypothesis likelihood log weights, 1 learned mixture logit, and 1 learned recent calibration-drift scalar. Total: 20 floats. The generic20 learner, for each gate, has 10 logistic weights operating on public history features, total: 20 floats. The older generic8 reference has eight scalars. Fixed human-coded mechanism hypotheses differ in expressive capacity from generic features despite matched scalar counts. Priors and learning rates are determined before new native test outcomes and must not be tuned on the test set.

### Data integrity

The Stage 028 training `TRAINING028.csv` from the uploaded Phase2 archive is redistributed byte-for-byte with the package. Its recorded training seeds are never reused as Stage 034 evaluation seeds. New native per-repeat seed block starts at 98200000; controlled intervention block starts at 98500000; RGB-integrated block starts at 98700000; Qwen-only new seeds start at 98980000; BabyAI block starts at 99200000. The previously named mechanism families remain the same: this is **new-seed evaluation, NOT entirely novel family generalization**. Paint-only nuisance controls use paired seeds in otherwise identical profiles.

### Preregistered comparisons

1. Guarded minus `generic20` success difference and penalized cost (episode steps plus 2× budget on failure) on five primary native mechanism families. Negative cost favors guarded.
2. Guarded minus its pretrained `frozen` counterpart, sharing action-selection policy and training outcomes except for online updates.
3. Continuity against `generic8` and an uninformed fixed `heuristic`.
4. Repeat-level bootstrap intervals, 900 draws by default; only five clusters. Both effects and family-specific failures reported regardless of sign.
5. Controlled potential outcomes for 0 versus 4 time-delay actions on the same environment seed and mission, scoring native success via identity-preserving door toggle. This tests causal effects of randomized physical interventions in the simulator; it does NOT identify a latent SCM.
6. Same learned world-model training, but only rendered public RGB is allowed to determine whether a door changed state at test time. No silent symbolic fallback. Geometry, initial pose and route path are known to this policy, so it is NOT full RGB image navigation.
7. Qwen-gated action overrides (`toggle` or `wait`) and an independently recorded Qwen-only RGB policy on new seeds; acceptance, changes, and actual task success are counted. The renderer-specific decoder and Qwen actions are never merged into one claimed Qwen-only success number.
8. User-supplied independently collected RGB images, if available, are evaluated separately. No attached external images or source verification means external generalization is **not evaluated**.
9. Original prior PPO three-seed result is verified only as historical evidence. It lacks matched observation-access and interaction budgets; no strong published neural superiority result is claimed.

## Acceptance criteria

At minimum, new native held-out task-instance cost must favor guarded over generic20 and over frozen, without reduced success. These gains must be replicated on independently specified new mechanism families to support generalization. Qwen alone must complete external or held-out RGB tasks; Qwen-gated symbolic maps do not suffice. Strong published neural baselines must be trained on the same observation/compute protocol with independent seed replication. A causal-effect contrast is not an independently identified causal graph. A full six-agent RGB-to-world-model system still needs RGB-based localization and planning.

**The author must accept or reject claims after inspecting raw episode records. This package cannot authorize its own positive scientific result.**

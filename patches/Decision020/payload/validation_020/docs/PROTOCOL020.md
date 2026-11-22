# Patch 020 — Preregistered experimental plan

## Primary question
Does a *specified mechanism-hypothesis controller* reduce real MiniGrid
steps and/or improve success on held-out intervention episodes, compared with
an equally sized six-scalar generic action-history model?

### The four requested changes
1. Make *retry*, *detour* and *wait/probe* actual candidate actions on a
   two-door MiniGrid map. The actions execute in the underlying MiniGrid.
2. Couple predicted door mechanics to route action cost; recompute after each
   public toggle observation. Policy never sees the hidden mechanism labels.
3. Distinguish time-based release from attempt-count release and avoid blind
   waiting in the separate BabyAI attempt-jam continuity check.
4. Compare structured, generic, frozen structured, frozen generic, fixed
   retry-detour heuristic and privileged oracle; record matched decisions,
   action counts and success on exactly the same seeds and action cap.

### Fairness and limitations
- Both learned arms have six active parameters (three per gate), fixed priors,
  and no offline training records. Both update only on public feedback.
  Equal parameter count **does not imply equal model expressiveness**.
- *Structured* uses predefined free, attempts>=3, and elapsed>=4 hypotheses.
  *Generic* uses intercept/attempt/elapsed logistic history features.
  These are built-in hypotheses, **not discovered causal laws**.
- The environment family also contains severities of 5, 6, 7 and 9 that the
  structured learner cannot exactly represent; such falsification is intentional.
- Hidden environment profiles are accessible only to the oracle and offline
  scorer. Fixed map and privileged position are shared by all policies.
- `paint_control` and `paint_negative` use paired identical mechanism physics
  and seed, with only the paint label flipped. Nuisance paint
  is not an input to either main model.
- `mixed_unseen` holds out a combination and difficulty, **not a new mechanism
  class**. Avoid out-of-distribution causal discovery claims.
- Main outcomes: success difference and total native MiniGrid actions per
  episode; preregistered primary conditions are all regimes except paint.
- Bootstrap 95% intervals are *exploratory* (training-repeat clusters); only
  5 repeats by default. Do not claim robust significance automatically.
- BabyAI no-wait condition only repairs the prior bad extra-wait behavior;
  no two-route mechanism weights are transferred and no new navigation model
  is learned on BabyAI.
- Old Patch 009's 0/995 difference is a separate experiment and must remain
  unchanged in the manuscript's evidence ledger.

## Output contract
`validation_020/runs/<id>/DECISION020_REPORT.md`, `DECISION020_STATUS.json`,
`EPISODES020.csv`, `PAIRED020.csv`, `COMMON_HISTORY020.csv`, `ANALYSIS020.json`,
`EVIDENCE_GATE020.md`, and `babyai/BABYAI020_REPORT.md` when enabled.

The installer uses existing local Python/minigrid, keeps all files on G:, and
runs without network access, downloads or GPU dependency. A new timestamped
run is always created; no prior report is overwritten.

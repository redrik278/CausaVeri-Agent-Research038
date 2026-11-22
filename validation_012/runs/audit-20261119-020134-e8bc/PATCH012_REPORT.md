# Patch 012 — Evidence-based research audit

**Result: AUDIT COMPLETE; SCIENTIFIC SUBMISSION GATE NOT PASSED.**

This is a reproducibility and manuscript consistency audit. No new causal performance experiment was run.

## Recomputed Patch 008 mean macro Brier (three repeats; lower is better)

| Split | Screened | Unmasked | Unmasked − screened |
|---|---:|---:|---:|
| calibration | 0.001034 | 0.001241 | +0.000207 |
| iid | 0.001432 | 0.001535 | +0.000103 |
| heldout | 0.026340 | 0.025987 | -0.000353 |
| shift | 0.041065 | 0.041423 | +0.000358 |

In the Patch 008 local action study, 0 action differences occurred across 270 cases.

## Corrected Patch 011B

- Valid policy episodes: **160/160** successful (32 distinct task/regime/seed settings reused by 5 policies).
- Legacy negative-control episodes: **2**, not included in valid performance results.
- Verifier identity violations: **0**.
- Screened versus unmasked action differences: **0 across 32 matched pairs**.

## Material findings

- The earlier door-replacement delayed-door task failures are **invalid as planner-failure evidence**.
- The corrected benchmark demonstrates task completion in its limited evaluated settings.
- There is **no** evidence in these records that screened dynamics improves actions or success over unmasked dynamics.
- The tested RGB policy uses a fixed-renderer supervised decoder, not an LLM vision planner.
- Qwen3-VL calls attempted during Patch 011: **0**; it was unavailable.
- A predictive parent screen does not identify an SCM; a deterministic simulator what-if is not an identified stochastic counterfactual.

## Publication-readiness blockers

- [x] completed validity corrected benchmark
- [ ] causally identified scm
- [ ] screened model changed actions vs unmasked
- [ ] improved causal decision outcomes
- [ ] validated multimodal vlm decision making
- [ ] full text closest prior review
- [ ] strong published baseline reproduced
- [ ] external visual generalization
- [ ] adequate multi mechanism statistical power
- [ ] verified q1 journal target
- [ ] reproducibility archive complete

**Decision:** not ready for Q1 journal submission. Read the adjacent `MANUSCRIPT_DRAFT.md`, `LITERATURE_NOVELTY_AUDIT.md`, and `EXPERIMENT_GAP_PLAN.md`.

## Evidence integrity

- 14 bundled source evidence files SHA-256 verified.
- 28 installed Python source files fingerprinted; missing source directories: 0.
- Source file inventory is read-only and does not independently test scientific correctness.

---

This audit is intentionally conservative. Source: immutable user-uploaded evidence copies and read-only installed source fingerprints.

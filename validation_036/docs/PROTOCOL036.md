# CausaVeri-Agent: Consolidated technical research campaign 036 (NO manuscript)

## Objective

One coordinated, resumable pass over remaining *experimentally testable* gaps
from Research 035, reusing completed checkpoints and source evidence:

1. **Capacity-controlled model comparison:** compare the 42-trainable-scalar
   uncertainty-aware mixture (035) against a new 42-scalar logistic-history
   baseline, a 42-scalar neural hazard predictor, its pretrained frozen
   ablation, and a fixed heuristic. The three 42-scalar predictors are all
   trained on exactly the same original public intervention histories.
2. **Out-of-family native MiniGrid:** fresh seeds and three researcher-designed
   mechanism families `alternating_latch`, `cross_gate_latch`, `epoch_reset`.
   The simulator's gate overlays preserve the original native door object.
   The planners have public known map/initial pose and action outcome history;
   no environment mechanism labels are passed to them. Modified native BabyAI
   is evaluated too. **These are NOT external independently designed tests.**
3. **Visual causal planning:** RGB front-door feedback feeds native mechanism
   adaptation; the renderer-specific decoder is trained on disjoint seeds.
   Map and starting pose are still provided to the planner.
4. **Qwen RGB-only vs rule-based collision recovery:** test Qwen action selection
   using rendered public RGB + mission + prior action feedback. Score a pure
   Qwen-history arm and the same Qwen model with an explicit, logged
   RGB-collision-turn safety guard on paired seeds. Never attribute guard
   success to unassisted Qwen. Native RGB+Qwen gate action changes are logged
   separately.
5. **External image and published-PPO fairness audits:** run the existing
   external dataset evaluation if supplied. Without independent images,
   the result remains NOT_EVALUATED. Inspect existing PPO evidence without
   retraining, acknowledging its different observation/training budget. A new
   42-scalar hazard predictor is not an end-to-end published neural baseline.
6. **Reproducibility:** preserve SHA-256 reference provenance, paired tasks,
   seed ranges, raw CSV/trace evidence, repeat-cluster exploratory uncertainty,
   and individual pass/fail gates. Resume only incomplete stages.

## Important limits

- The package cannot guarantee improvement over the generic predictor, Qwen
  autonomous success, identification of an unknown structural causal graph,
  fair reproduction of published neural agents, or external-camera transfer.
- Training hyperparameters and function classes remain different even when
  42 learnable parameters are matched; equality of scalar counts ≠ strong
  fairness for model architectures.
- The mechanism families are newly introduced after reviewing failures of
  past experiments, so these are internal stress tests, not independent
  scientific replication. For a confirmatory result, use a new external suite
  selected and preregistered independently of the algorithm-development loop.
- The old PPO checkpoint receives less/different privileged map information
  and does not share the training budget. Do not claim strong published
  neural-baseline superiority.
- The randomization intervals based on five independent repeat clusters are
  exploratory; do not count hundreds of episodes as independent training runs.
- No manuscript, bibliography, submission, archive upload, or paper is generated.

## Single-run defaults

Five repeated pretrained histories; ten evaluation seeds per repeat per new
mechanism; 110-action native budget; 3 modified-BabyAI settings per repeat;
900 bootstrap draws; two new RGB settings per family/repeat; two pure Qwen
and two guarded-Qwen settings per environment (each Qwen mode has up to 110
model calls per seed, subject to the environment's native step cap). Real
Qwen is scheduled after native/non-GPU stages on the user's RTX 5060 8 GB.

Raw files are in `validation_036\runs\research036-<timestamp>...`.
Review `MASTER036_STATUS.json`, `MASTER036_REPORT.md`, and per-stage outputs.

The external-image folder contract and limitations are documented in
`validation_034/docs/EXTERNAL_IMAGE_DATASET_README.md` from the prior project.

## Checkpoints and originals

Stages 034, 035 and upstream PPO are reused as existing read-only evidence.
No prior scientific results are rerun or overwritten by the installer.
The trainer reads `validation_034/reference/TRAINING028.csv` only after an
exact SHA-256 check, and does not produce a new training corpus.

## Computational completion vs scientific attainment

A successful installer means its requested stages executed. It DOES NOT mean
all scientific gates passed. Missing external data is NOT fabricated; a
negative model result is reported rather than silently retuned.

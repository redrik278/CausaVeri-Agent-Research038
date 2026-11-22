# CausaVeri-Agent — Patch 011B: Delayed-Door Validity Correction

**Benchmark correction; no causal superiority claim and not submission-ready.**

## Root cause of prior benchmark artifact

Patch 009/011 replaced `Door` objects inside the MiniGrid grid after `env.reset()`. BabyAI `OpenInstr.verify_action` checks that the door in front of the agent **is the same Python object** as the verifier-tracked door, and that it is open. This makes the earlier delayed-door `Unlock` 0% result uninterpretable as evidence of controller failure.

Patch 011B instead wraps the *existing* door object’s instance `toggle()` method for two rejected attempts, preserving the verifier object identity. The controller never receives privileged simulator identity information.

Reference: MiniGrid v2.5.0 `minigrid/envs/babyai/core/verifier.py`, `OpenInstr.verify_action`.

## Valid paired evaluations (eight or configured matched seeds)

| Task | Regime | Policy | N | Success | Mean steps | Mean runtime s | Mean toggles | Missing verifier references |
|---|---|---|---:|---:|---:|---:|---:|---:|
| BabyAI-Unlock-v0 | normal | rgb_recovery | 8 | 100.0% | 63.8 | 0.24 | 4.1 | -8 |
| BabyAI-Unlock-v0 | normal | six_screened_rgb | 8 | 100.0% | 63.8 | 0.72 | 4.1 | -8 |
| BabyAI-Unlock-v0 | normal | six_unmasked_rgb | 8 | 100.0% | 63.8 | 0.73 | 4.1 | -8 |
| BabyAI-Unlock-v0 | normal | symbolic_inventory | 8 | 100.0% | 66.0 | 0.17 | 4.1 | -8 |
| BabyAI-Unlock-v0 | normal | symbolic_recovery | 8 | 100.0% | 66.0 | 0.17 | 4.1 | -8 |
| BabyAI-Unlock-v0 | valid_delayed_door | rgb_recovery | 8 | 100.0% | 72.0 | 0.26 | 12.4 | 0 |
| BabyAI-Unlock-v0 | valid_delayed_door | six_screened_rgb | 8 | 100.0% | 72.0 | 0.82 | 12.4 | 0 |
| BabyAI-Unlock-v0 | valid_delayed_door | six_unmasked_rgb | 8 | 100.0% | 72.0 | 0.79 | 12.4 | 0 |
| BabyAI-Unlock-v0 | valid_delayed_door | symbolic_inventory | 8 | 100.0% | 74.2 | 0.19 | 12.4 | 0 |
| BabyAI-Unlock-v0 | valid_delayed_door | symbolic_recovery | 8 | 100.0% | 74.2 | 0.19 | 12.4 | 0 |
| BabyAI-UnlockPickup-v0 | normal | rgb_recovery | 8 | 100.0% | 17.0 | 0.06 | 1.0 | -8 |
| BabyAI-UnlockPickup-v0 | normal | six_screened_rgb | 8 | 100.0% | 17.0 | 0.09 | 1.0 | -8 |
| BabyAI-UnlockPickup-v0 | normal | six_unmasked_rgb | 8 | 100.0% | 17.0 | 0.09 | 1.0 | -8 |
| BabyAI-UnlockPickup-v0 | normal | symbolic_inventory | 8 | 100.0% | 17.0 | 0.02 | 1.0 | -8 |
| BabyAI-UnlockPickup-v0 | normal | symbolic_recovery | 8 | 100.0% | 17.0 | 0.02 | 1.0 | -8 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | rgb_recovery | 8 | 100.0% | 19.0 | 0.04 | 3.0 | 0 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | six_screened_rgb | 8 | 100.0% | 19.0 | 0.09 | 3.0 | 0 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | six_unmasked_rgb | 8 | 100.0% | 19.0 | 0.10 | 3.0 | 0 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | symbolic_inventory | 8 | 100.0% | 19.0 | 0.02 | 3.0 | 0 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | symbolic_recovery | 8 | 100.0% | 19.0 | 0.02 | 3.0 | 0 |

## Identity and intervention audit

- Valid evaluated episodes: **160**.
- Valid interventions with verifier identity broken: **0**.
- Valid delayed `Unlock` episodes: **40**.
- Valid episodes where a verifier-tracked door was open but the episode did not succeed: **0**.

### Invalid legacy intervention — diagnostic only

- Invalid-replacement replay episodes: 2.
- Of these, 2 had verifier-tracked doors no longer present in the simulator grid.
- This legacy replay is a **negative control**. It must never be combined with valid intervention results or used as a planning benchmark.

## Screened versus unmasked planner

- Aligned action deviations: **0** across 32 matched valid pairs.
- Changes in task success should be compared on aligned seeds, not as causal effect identification.

## Research boundaries

- All RGB-based policies use a renderer-specific supervised sprite decoder, not Qwen3-VL.
- Qwen3-VL audit remains separate and was unavailable in Patch 011.
- The learned screened/unmasked models are predictive ensembles, not an identified SCM.
- Synthetic delayed toggles are not native BabyAI physics.
- This is exploratory matched-seed evaluation; larger trials and external baselines are still needed.
- Real causal-planning benefit remains unproven unless the screened model changes actions and improves outcomes.

## Next: Patch 012 manuscript and novelty audit

Use the corrected valid-intervention data and explicitly mark the earlier replacement-based delayed-door results as **invalid benchmark evidence**. Do not claim submission readiness, causal identification or VLM-generalized perception.

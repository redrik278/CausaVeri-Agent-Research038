# Patch 011B: Identity-Preserving Door Intervention Audit

## Root cause confirmed in source

The earlier Patch 009 and 011 delayed-door modifier **replaced** `Door` objects
inside the MiniGrid grid *after* `env.reset()`. BabyAI's `OpenInstr` verifier
records matching door object references during reset and subsequently requires
`front_cell is door` when evaluating toggle success. A different replacement
object cannot satisfy this identity check, even if the door opens.

See Farama Foundation MiniGrid v2.5.0:
`minigrid/envs/babyai/core/verifier.py`, `OpenInstr.verify_action`.

Patch 011B preserves the exact original Door instance and wraps only its
instance-level `toggle` method for an explicit two-rejection test regime.
The engine, instruction checker, observation and controller code are unchanged.

## Experimental design

- Same five policies from Patch 011, identical seeds, normal vs valid delayed
  intervention for `BabyAI-Unlock-v0` and `BabyAI-UnlockPickup-v0`.
- Explicit small **invalid legacy intervention** replay on Unlock as a negative
  control, reported separately and NOT pooled with valid experiments.
- For each episode, records grid/verifier identity preservation, tracked door
  state, toggle-action counts, observed door-state changes and successes.
- Reports paired task success, steps, runtime and aligned screened-vs-unmasked
  actions. Uncertainty remains model-conditional and excludes unsupported inputs.
- The RGB decoder is fixed-renderer, supervised with symbolic training labels on
  disjoint seeds. Qwen3-VL is not used in the benchmark policies.
- No causal graph identification or publication-readiness claim.

All research artifacts remain under `G:\CausaVeri-Agent\validation_011b`.

# Patch 014 — Actual BabyAI intervention-adaptation integration

**The adaptation algorithm is implemented inside the RGB-driven BabyAI action loop; the synthetic-trained weights are NOT transferred.**

- 39 door-toggle outcome records from independent BabyAI training seeds, all derived from public RGB and action history.
- 96 policy episodes on 24 distinct task/regime/seed settings.
- Verifier identity violations: 0.
- Matched settings with a steps/success/override-count difference: 11.

| Task | Regime | Policy | N | Success | Mean steps | Mean extra waits |
|---|---|---|---:|---:|---:|---:|
| BabyAI-Unlock-v0 | normal | rgb_recovery | 6 | 100.0% | 108.67 | 0.00 |
| BabyAI-Unlock-v0 | normal | module_local_rgb | 6 | 100.0% | 108.67 | 0.00 |
| BabyAI-Unlock-v0 | normal | capacity_matched_diffuse_rgb | 6 | 100.0% | 108.67 | 0.00 |
| BabyAI-Unlock-v0 | normal | module_frozen_rgb | 6 | 100.0% | 108.67 | 0.00 |
| BabyAI-Unlock-v0 | valid_delayed_door | rgb_recovery | 6 | 100.0% | 121.67 | 0.00 |
| BabyAI-Unlock-v0 | valid_delayed_door | module_local_rgb | 6 | 100.0% | 137.50 | 15.83 |
| BabyAI-Unlock-v0 | valid_delayed_door | capacity_matched_diffuse_rgb | 6 | 100.0% | 136.67 | 15.00 |
| BabyAI-Unlock-v0 | valid_delayed_door | module_frozen_rgb | 6 | 100.0% | 121.67 | 0.00 |
| BabyAI-UnlockPickup-v0 | normal | rgb_recovery | 6 | 100.0% | 17.17 | 0.00 |
| BabyAI-UnlockPickup-v0 | normal | module_local_rgb | 6 | 100.0% | 17.17 | 0.00 |
| BabyAI-UnlockPickup-v0 | normal | capacity_matched_diffuse_rgb | 6 | 100.0% | 17.17 | 0.00 |
| BabyAI-UnlockPickup-v0 | normal | module_frozen_rgb | 6 | 100.0% | 17.17 | 0.00 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | rgb_recovery | 6 | 100.0% | 19.17 | 0.00 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | module_local_rgb | 6 | 100.0% | 21.17 | 2.00 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | capacity_matched_diffuse_rgb | 6 | 100.0% | 20.17 | 1.00 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | module_frozen_rgb | 6 | 100.0% | 19.17 | 0.00 |

## Causal and vision validity boundaries

- All decision inputs use RGB-decoded public visual tiles and agent action history; mission text is passed to the existing inventory planner.
- Simulator door object identities are checked after episodes for scoring only; intervention is identity-preserving.
- The optional `done` no-op is explicitly smoke-tested in MiniGrid before transfer.
- The novel algorithm can choose extra waits (real BabyAI actions); waiting need not help against attempt-based jams.
- This is not direct synthetic model parameter transfer, full causal discovery, or Qwen3-VL visual autonomy.
- Task success must be compared with identical action caps, independent seeds, strong published baselines and sufficient statistical power.

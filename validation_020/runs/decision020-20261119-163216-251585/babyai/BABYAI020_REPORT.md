# Patch 020 — BabyAI guarded recovery control

Existing RGB-driven BabyAI controller with independent BabyAI-domain training.
**No synthetic mechanism weights or alternate-route model is transferred.**
The no-wait arm disables harmful extra waits on attempt-based delayed doors,
and is expected to match (not beat) the ordinary RGB controller on those tasks.

- Episodes: 48; matched blocks: 12
- Identity violations: 0
- Guarded minus RGB steps: +0.000
- Guarded minus legacy-wait steps: -3.667

| Task | Regime | Policy | N | Success | Mean steps | Extra waits |
|---|---|---|---:|---:|---:|---:|
| BabyAI-Unlock-v0 | normal | rgb_recovery | 3 | 66.7% | 114.00 | 0.00 |
| BabyAI-Unlock-v0 | normal | legacy_wait_adapter | 3 | 66.7% | 114.00 | 0.00 |
| BabyAI-Unlock-v0 | normal | guarded_no_wait | 3 | 66.7% | 114.00 | 0.00 |
| BabyAI-Unlock-v0 | normal | generic_no_wait | 3 | 66.7% | 114.00 | 0.00 |
| BabyAI-Unlock-v0 | valid_delayed_door | rgb_recovery | 3 | 66.7% | 126.67 | 0.00 |
| BabyAI-Unlock-v0 | valid_delayed_door | legacy_wait_adapter | 3 | 66.7% | 139.33 | 12.67 |
| BabyAI-Unlock-v0 | valid_delayed_door | guarded_no_wait | 3 | 66.7% | 126.67 | 0.00 |
| BabyAI-Unlock-v0 | valid_delayed_door | generic_no_wait | 3 | 66.7% | 126.67 | 0.00 |
| BabyAI-UnlockPickup-v0 | normal | rgb_recovery | 3 | 100.0% | 18.33 | 0.00 |
| BabyAI-UnlockPickup-v0 | normal | legacy_wait_adapter | 3 | 100.0% | 18.33 | 0.00 |
| BabyAI-UnlockPickup-v0 | normal | guarded_no_wait | 3 | 100.0% | 18.33 | 0.00 |
| BabyAI-UnlockPickup-v0 | normal | generic_no_wait | 3 | 100.0% | 18.33 | 0.00 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | rgb_recovery | 3 | 100.0% | 20.33 | 0.00 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | legacy_wait_adapter | 3 | 100.0% | 22.33 | 2.00 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | guarded_no_wait | 3 | 100.0% | 20.33 | 0.00 |
| BabyAI-UnlockPickup-v0 | valid_delayed_door | generic_no_wait | 3 | 100.0% | 20.33 | 0.00 |

**Limitations:** This is method-level integration with renderer-specific RGB
decoding, not general visual grounding, learned-weight transfer, causal
discovery or evidence of a superior BabyAI planner.

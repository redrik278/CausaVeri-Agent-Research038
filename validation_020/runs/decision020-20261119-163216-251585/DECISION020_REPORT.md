# CausaVeri-Agent Patch 020 — Decision improvement evaluation

**This is a controlled route-choice isolate, not RGB-only autonomous causal planning.**
- Engine: `minigrid`; 4200 policy episodes / 700 distinct blocks
- Independent repeat clusters: 5
- Same map and outcome physics across policy arms in each block.
- Structured and generic arms have six active parameters each, but **different inductive biases**.
- No offline learner training: preregistered priors and identical online feedback budget.
- Mechanism profiles within each named regime are deterministic; seed repeats do not sample unseen physics.
- The held-out mixed regime uses a new combination/severity of predefined hypotheses; not a new mechanism type.
- Structured minus generic success: +0.0000; exploratory CI [0.0, 0.0]
- Structured minus generic steps: -1.9000; exploratory CI [-2.082, -1.712]
- Structured minus simple heuristic steps: -0.5000
- Structured minus frozen-structured steps: -0.7000
- Matched offline Brier: structured 0.329245 vs generic 0.227093
- Matched public-history choice differences: 900/2750
- Paint-only paired invariance: True
- Identity violations: 0

| Regime | Policy | N | Success | Steps | Waits | Route switches |
|---|---|---:|---:|---:|---:|---:|
| attempt_detour | generic | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| attempt_detour | generic_frozen | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| attempt_detour | oracle | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| attempt_detour | retry_heuristic | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| attempt_detour | structured | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| attempt_detour | structured_frozen | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| attempt_short | generic | 100 | 100.0% | 16.00 | 0.00 | 1.00 |
| attempt_short | generic_frozen | 100 | 100.0% | 13.00 | 0.00 | 0.00 |
| attempt_short | oracle | 100 | 100.0% | 11.00 | 0.00 | 0.00 |
| attempt_short | retry_heuristic | 100 | 100.0% | 14.00 | 0.00 | 1.00 |
| attempt_short | structured | 100 | 100.0% | 16.00 | 3.00 | 0.00 |
| attempt_short | structured_frozen | 100 | 100.0% | 13.00 | 0.00 | 0.00 |
| clock_short | generic | 100 | 100.0% | 16.00 | 0.00 | 1.00 |
| clock_short | generic_frozen | 100 | 100.0% | 12.00 | 0.00 | 0.00 |
| clock_short | oracle | 100 | 100.0% | 11.00 | 0.00 | 0.00 |
| clock_short | retry_heuristic | 100 | 100.0% | 14.00 | 0.00 | 1.00 |
| clock_short | structured | 100 | 100.0% | 12.00 | 3.00 | 0.00 |
| clock_short | structured_frozen | 100 | 100.0% | 12.00 | 0.00 | 0.00 |
| load_switch | generic | 100 | 100.0% | 11.50 | 0.00 | 0.50 |
| load_switch | generic_frozen | 100 | 100.0% | 8.50 | 0.00 | 0.00 |
| load_switch | oracle | 100 | 100.0% | 8.50 | 0.00 | 0.00 |
| load_switch | retry_heuristic | 100 | 100.0% | 10.50 | 0.00 | 0.50 |
| load_switch | structured | 100 | 100.0% | 10.00 | 1.50 | 0.00 |
| load_switch | structured_frozen | 100 | 100.0% | 8.50 | 0.00 | 0.00 |
| mixed_unseen | generic | 100 | 100.0% | 19.00 | 0.00 | 1.00 |
| mixed_unseen | generic_frozen | 100 | 100.0% | 22.00 | 0.00 | 1.00 |
| mixed_unseen | oracle | 100 | 100.0% | 14.00 | 0.00 | 0.00 |
| mixed_unseen | retry_heuristic | 100 | 100.0% | 17.00 | 0.00 | 1.00 |
| mixed_unseen | structured | 100 | 100.0% | 15.00 | 3.00 | 0.00 |
| mixed_unseen | structured_frozen | 100 | 100.0% | 23.00 | 0.00 | 1.00 |
| paint_control | generic | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| paint_control | generic_frozen | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| paint_control | oracle | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| paint_control | retry_heuristic | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| paint_control | structured | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| paint_control | structured_frozen | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| paint_negative | generic | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| paint_negative | generic_frozen | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| paint_negative | oracle | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| paint_negative | retry_heuristic | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| paint_negative | structured | 100 | 100.0% | 6.00 | 0.00 | 0.00 |
| paint_negative | structured_frozen | 100 | 100.0% | 6.00 | 0.00 | 0.00 |

## Validity boundaries

- Door mechanism is set by an external intervention while MiniGrid itself executes every physics step.
- A correct controller might tie the simple retry/detour heuristic; superiority is NOT assumed.
- The `oracle` sees hidden profiles and must never be treated as a deployable baseline.
- Offline common-history evaluation uses deterministic analytic outcome replay, not real environment trials.
- No causal identification, learned structural equations, general-perception transfer or SOTA comparison.
- Prior evidence from Patches 009–018, including negative findings, remains in force.

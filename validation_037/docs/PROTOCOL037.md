# Research 037 — Locked Pre-execution Scientific Protocol

**Purpose:** one final grouped *technical evaluation*, excluding manuscript creation. The code must not claim successful causal identification, external vision, matched published PPO or general intelligence without independent evidence.

## Prior observations used to motivate this run

Research 036: robust42 − generic42 = −0.187 mean actions, exploratory cluster CI [−0.360, −0.027] on developer-authored mechanisms; robust42 − heuristic = +1.433 actions (heuristic faster). Raw Qwen 0/4 tasks; collision-guard Qwen 0/4; 348 real model calls in each of those controller groups. These are previous findings, not stage-037 results.

## Methods and preregistration

1. Reuse exactly the 034 `reference/TRAINING028.csv` with previously audited SHA-256 from 036. No new training data or previous PPO retraining.
2. Apply four new seed-parameterized *developer-authored* rules (`cooldown_hazard`, `cross_probe`, `pulse_hold`, `two_cause`) to actual native MiniGrid physical toggle actions, preserving BabyAI door-verifier identity and not modifying navigation/other actions.
3. Evaluate predeclared 42-scalar robust, 42-scalar generic, 42-scalar neural, frozen robust, and fixed heuristic on identical task geometry, physics, and seeds. Use penalized actions `steps + 2*budget` if failure; report raw step/success differences too. Use repeat-only resampling for exploratory 95% uncertainty, at least 3 independent training repeats.
4. On cloned native worlds, after an initial failed gate attempt compare retry immediately with retry after 8 native waits. Cooldown is engineered positive control; cross-probe without other-gate action is negative control. This is *not observational SCM identification*. This is also **not a randomized population experiment**: it's a controlled same-seed physical simulation.
5. Score Qwen-only versus Qwen with RGB-collision overrides and an RGB-template controller with or without Qwen visual semantic overrides. Only raw Qwen task completion counts as Qwen-only; other methods are separately named.
6. External visual data are optional and must be independent camera images with independently annotated labels; the code must not infer provenance from source IDs. Submitted data must be reviewed by humans before certification.
7. Existing PPO evidence is *audited, not retrained*. Previous PPO's observations, information access, and training frames were unequal; no published fair baseline claim is valid.
8. Define a scientific **NO-GO** unless the robust mixture beats *both* generic42 and heuristic with exploratory repeat confidence upper bounds below zero, outperforms frozen, Qwen-only task success is observed, and independent external mechanism/image/SCM/neural evidence is genuinely verified. This package cannot itself attest independent external provenance and therefore cannot automatically pass all gates.

**No model oracle, hidden state or mechanism identity is used by policy.** The mechanism planner still uses a known public route map/initial pose; test-time RGB template navigation is a different policy and the supervised RGB decoder received training-seed simulator labels.

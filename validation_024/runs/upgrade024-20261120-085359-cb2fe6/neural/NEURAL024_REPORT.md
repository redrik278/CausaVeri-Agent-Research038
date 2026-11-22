# Stage 024B — Faithful upstream PPO executable protocol

- Official source: `https://github.com/lcswillems/rl-starter-files.git`
- Exact local upstream commit: `317da04a9a6fb26506bbd7f6c7c7e10fc0de86e0`
- Algorithm implementation and neural model: unmodified upstream RL-Starter-Files PPO.
- Also trains on native CausaVeri two-route physics and tests on held-out mechanism families.
- Neural baseline sees only public symbolic partial observations; CausaVeri baseline uses known map and initial pose.
- Neither observation access nor learning budget is fully matched, so SOTA conclusions remain unsupported.
- Must not cite as published BabyAI 1.1 benchmark reproduction without protocol/score matching.
- Do not compare its standard-task score numerically against CausaVeri held-out mechanism scores.

| Task | Seed | Train passed | Eval passed |
|---|---:|---|---|
| MiniGrid-DoorKey-5x5-v0 | 1 | True | True |
| BabyAI-GoToRedBallNoDists-v0 | 1 | True | True |
| CausaVeri-MechTrain024-v0 | 1 | False | False |

Per-run command lines and stdout/stderr are preserved in training/evaluation logs.

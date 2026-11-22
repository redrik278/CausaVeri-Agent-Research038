# CausaVeri-Agent — Patch 007 Visual Grounding and RGB Decision Diagnostic

**Exploratory engineering evaluation only. Not submission-ready.**

## Grounding accuracy (a fresh full-image and front-crop query per selected image)

| Input | N | Parsed | Correct | Exact agreement (all queries) |
|---|---:|---:|---:|---:|
| full | 12 | 12 | 4 | 33.3% |
| crop | 12 | 12 | 7 | 58.3% |

Sampling candidate counts (before VLM inference): {"ball": 1, "box": 2, "door": 8, "empty": 40, "key": 5, "wall": 3}

## Matched external policy pilot

| Environment | Policy | N | Success | Mean steps | VLM calls |
|---|---|---:|---:|---:|---:|
| BabyAI-GoToRedBallGrey-v0 | hybrid_symbolic_plus_rgb_verifier | 1 | 100.0% | 6.0 | 1 |
| BabyAI-GoToRedBallGrey-v0 | inventory_map | 1 | 100.0% | 6.0 | 0 |
| BabyAI-GoToRedBallGrey-v0 | rgb_only_vlm | 1 | 0.0% | 20.0 | 20 |
| BabyAI-Unlock-v0 | hybrid_symbolic_plus_rgb_verifier | 1 | 0.0% | 100.0 | 7 |
| BabyAI-Unlock-v0 | inventory_map | 1 | 0.0% | 100.0 | 0 |
| BabyAI-Unlock-v0 | rgb_only_vlm | 1 | 0.0% | 20.0 | 20 |
| BabyAI-UnlockPickup-v0 | hybrid_symbolic_plus_rgb_verifier | 1 | 100.0% | 26.0 | 7 |
| BabyAI-UnlockPickup-v0 | inventory_map | 1 | 100.0% | 16.0 | 0 |
| BabyAI-UnlockPickup-v0 | rgb_only_vlm | 1 | 0.0% | 20.0 | 20 |

## Interpretation and limitations

- **inventory_map** is a structured-observation navigation control, not an image-based AI.
- **hybrid_symbolic_plus_rgb_verifier** uses a public symbolic planner and cropped-RGB VLM verifier; it is not image-only.
- **rgb_only_vlm** receives only public rendered RGB, mission and its own action history. It includes an explicit pixel-repetition recovery heuristic, which is logged; it is not a pure VLM policy.
- The full/crop comparison uses the same underlying RGB view, and symbolic ground truth only for offline scoring. The front-cell crop assumes the documented standard MiniGrid egocentric orientation and must be checked using saved PNGs.
- The selected grounding cases are deterministic round-robin by reference class, not a natural test distribution. Report class-conditional results and an unbalanced evaluation before publication.
- MiniGrid RGB was rendered from public symbolic partial observations by the environment adapter; this is an RGB input experiment, not a real-camera benchmark.
- No causal graph identification, intervention shift, calibrated epistemic uncertainty, or strong published-model baseline is demonstrated in Patch 007.
- Do not infer a research performance advantage from the small diagnostic sample.

Run configuration: {"audit_max": 12, "audit_seeds": 2, "env_ids": ["BabyAI-GoToRedBallGrey-v0", "BabyAI-Unlock-v0", "BabyAI-UnlockPickup-v0"], "hybrid_vlm_max_calls": 7, "out": "G:\\CausaVeri-Agent\\validation_007\\runs\\grounding-20261118-074606", "seed_start": 97000, "seeds": 1, "server_url": "http://127.0.0.1:18888/v1/chat/completions", "skip_hybrid": false, "skip_image_policy": false, "steps": 100, "train_episodes": 12, "vlm_every": 6, "vlm_max_calls": 20}

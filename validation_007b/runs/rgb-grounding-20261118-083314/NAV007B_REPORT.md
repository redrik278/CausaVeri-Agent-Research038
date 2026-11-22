# CausaVeri-Agent — Patch 007B: Visual Decode and Stateful RGB Planning

**Engineering diagnostic. Not evidence of a novel causal algorithm or journal readiness.**

## RGB tile decoder

Supervised on public MiniGrid symbolic observations from **disjoint training seeds**. Test-time planning consumes only rendered RGB pixels, task text and its own executed actions. The decoder is renderer-specific and **is not an LLM or a trained causal graph**.

- Training frames: 3081
- Unique sprite templates: 47
- Ambiguous sprite hashes: 0
- Held-out frames checked: 460
- Exact (type/color/state) front cell: 460/460
- Matching front object class: 460/460
- Mean per-frame tile-triplet accuracy: 1.0

## Independent Qwen VLM visual-grounding audit

| Input | N | Correct | Exact agreement |
|---|---:|---:|---:|
| full | 16 | 5 | 31.2% |
| crop | 16 | 7 | 43.8% |

## Paired policy pilot

| Environment | Policy | N | Success | Mean steps | VLM calls |
|---|---|---:|---:|---:|---:|
| BabyAI-GoToRedBallGrey-v0 | symbolic_inventory_map | 4 | 100.0% | 4.5 | 0 |
| BabyAI-GoToRedBallGrey-v0 | trained_rgb_tile_planner | 4 | 100.0% | 4.5 | 0 |
| BabyAI-Unlock-v0 | symbolic_inventory_map | 4 | 100.0% | 37.8 | 0 |
| BabyAI-Unlock-v0 | trained_rgb_tile_planner | 4 | 100.0% | 37.8 | 0 |
| BabyAI-UnlockPickup-v0 | symbolic_inventory_map | 4 | 100.0% | 20.5 | 0 |
| BabyAI-UnlockPickup-v0 | trained_rgb_tile_planner | 4 | 100.0% | 20.5 | 0 |

## Scientific restrictions

- The MiniGrid RGB renderer itself constructs pixels from public symbolic observations; the policy sees only pixels. This is not a natural-image vision benchmark.
- The RGB decoder is supervised using **public symbolic training labels**, while the symbolic baseline uses public symbolic labels at test time. Do not conflate them.
- The separate VLM classification audit is not the source of the RGB planner's state; it measures Qwen visual agreement.
- Training and evaluation seeds are disjoint, but the small pilot is not sufficient for model-selection or publication claims.
- RGB tile-template margins are uncalibrated diagnostic scores, not probabilities.
- If test-time RGB contains an unseen sprite or illumination condition, classification may fail; failures are logged.
- No identified structural causal model or interventional advantage is demonstrated.
- The VLM-only action baseline from Patch 007 is not directly comparable because its budget/seed conditions differ.

Configuration: {"audit_max": 16, "audit_seeds": 3, "env_ids": ["BabyAI-GoToRedBallGrey-v0", "BabyAI-Unlock-v0", "BabyAI-UnlockPickup-v0"], "out": "G:\\CausaVeri-Agent\\validation_007b\\runs\\rgb-grounding-20261118-083314", "seed_start": 98000, "seeds": 4, "server_url": "http://127.0.0.1:18888/v1/chat/completions", "steps": 120, "train_episodes": 25, "train_seed_start": 53000}

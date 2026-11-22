# Research 035 — RGB visual mechanism feedback and raw Qwen autonomy

- RGB native custom-task policy episodes: **75**.
- Real Qwen-only episodes: **4**; successes: **0**.
- Real raw Qwen action calls: **348**.
- Gate actions accepted from Qwen: **0**; changed: **0**.
- Qwen server blocker: `None`.
- **Visual input does not provide image-only map localization:** map/start pose are still publicly provided.
- Template decoder used training-seed simulator labels, not general image semantics.
- Qwen-only success is not inferred from the renderer-decoder or hybrid successes.

| Controller | Episodes | Success | Mean actions |
|---|---:|---:|---:|
| rgb_generic20 | 30 | 100.0% | 26.77 |
| rgb_guarded | 30 | 100.0% | 26.83 |
| rgb_qwen_guarded | 15 | 100.0% | 26.27 |

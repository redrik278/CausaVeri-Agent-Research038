# Research 037 — Visual control and honest Qwen attribution

- Same native task seeds, RGB-only decision inputs and action cap across arms.
- Qwen raw and Qwen+collision-memory guard are separate (rule overrides not credited to Qwen).
- Renderer-trained template baseline and Qwen-semantic-gated template are different systems.
- No simulator truth, pose or symbolic observations passed to policy at test time.
- Qwen model output cannot substitute for external image ground truth.

| Policy | Episodes | Successes | Mean actions |
|---|---:|---:|---:|
| qwen_rgb_only | 4 | 2 | 57.00 |
| qwen_rgb_with_guard | 4 | 1 | 71.50 |
| qwen_semantic_rgb_template | 4 | 2 | 56.00 |
| renderer_rgb_template_only | 4 | 2 | 56.00 |

- Qwen semantic action changes: 0.
- Rule-based action overrides: 89.
- Neither hybrid success nor template success establishes Qwen-only autonomy.
- Known MiniGrid renderer and limited tasks are not external-camera visual generalization.

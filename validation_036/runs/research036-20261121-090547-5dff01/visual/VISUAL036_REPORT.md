# Stage 036 visual mechanisms and RGB-only model control

- Native RGB mechanism episodes: 75.
- Qwen-only episodes: 4, successes: 0, action calls: 348.
- Qwen+collision-guard episodes: 4, successes: 0, non-Qwen overrides: 108.
- Qwen gate actions changing the native causal policy: 0.
- RGB mechanism planner still receives known public map and starting pose; renderer-trained decoder is supervised.
- Only unmodified Qwen decisions count as Qwen-only; collision guard successes belong to a hybrid system.
- If raw Qwen-only success is 0, this criterion fails regardless of hybrid performance.
- This is not external-camera visual generalization.

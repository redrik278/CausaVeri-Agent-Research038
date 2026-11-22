# Stage 016 — Recovery of missing BabyAI continuity check

- Original 015--018 run: `prepub-20261119-074644-bf448`
- Separate recovery run: `stage016-repair-20261119-020545-0a7c6d`
- BabyAI policy episodes: **96**
- Distinct task/regime/seed settings: **24**
- Verifier identity violations: **0**
- Matched settings with behavior differences: **11**
- Original evidence files preserved byte-for-byte: **True**

## Validity and scientific limits

- Repairs the missing `validation_013\src` import path for the Stage 014 adapter.
- Executes ONLY Stage 016. No new Stage 015, 017, or 018 scientific benchmark is run.
- This uses fresh BabyAI-domain parameters. Stage 015 two-gate model weights are NOT transferred.
- Does not demonstrate causal-planning superiority, a causal SCM, Qwen3-VL autonomy, or Q1 readiness.
- The original failed Stage 016 status is retained as historical provenance; this is a linked correction.
- See `BABYAI014_REPORT.md`, `BABYAI014_EPISODES.csv`, and `BABYAI014_STATUS.json` beside this file.

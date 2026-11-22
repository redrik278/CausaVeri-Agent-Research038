# Stage 026 — RGB autonomy and Qwen3-VL assessment

- Real Qwen model contacted: **True**.
- Template RGB planner episodes: **18**; success: **11**.
- Qwen RGB-only policy episodes: **8**; success: **0**.
- Guarded Qwen+RGB-template episodes: **8**; success: **4**, Qwen actions accepted: **0**.
- Qwen endpoint error: `None`.

| Variant | Classifier | Cases | Grounding accuracy |
|---|---|---:|---:|
| lighting_shift | qwen_crop | 9 | 55.6% |
| lighting_shift | qwen_full | 9 | 22.2% |
| lighting_shift | template | 9 | 100.0% |
| original | qwen_crop | 9 | 66.7% |
| original | qwen_full | 9 | 33.3% |
| original | template | 9 | 100.0% |
| palette_shift | qwen_crop | 9 | 55.6% |
| palette_shift | qwen_full | 9 | 11.1% |
| palette_shift | template | 9 | 88.9% |

## Scientific boundaries

- The RGB tile model uses supervised labels from disjoint *training* MiniGrid public symbolic observations.
- The Qwen-gated hybrid sometimes accepts VLM actions only on low-confidence template tiles; template successes are NOT Qwen-only successes.
- The tile model is specific to the known MiniGrid renderer and is NOT Qwen; its policy outcomes cannot be credited to Qwen.
- Template and Qwen arms receive only local RGB, mission and their own action histories at policy time.
- Qwen receives no private simulator state, ground-truth labels, or global route map.
- Grounding samples are class-balanced rather than a natural deployment distribution.
- Renderer lighting and palette shifts are synthetic. This is NOT external camera or cross-game generalization.
- Zero success or bad accuracy is a research result; no auto fallback success is substituted.
- No causal world-model benefits are established by this isolated perception experiment.

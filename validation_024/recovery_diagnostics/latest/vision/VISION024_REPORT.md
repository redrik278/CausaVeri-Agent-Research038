# Stage 024C — Real Qwen3-VL RGB-only held-out visual evaluation

- Model: `G:\CausaVeri-Agent\models\Qwen3-VL-4B-Q4\Qwen3VL-4B-Instruct-Q4_K_M.gguf` (local endpoint `http://127.0.0.1:18888/v1/chat/completions`)
- Grounding: 12 held-out cases × 3 fixed renderer variants × 2 visual crops
- Qwen action episodes: 4, successes: 0
- All model inputs: public RGB, mission text, and own action history only.
- Symbolic scene labels are used for offline annotation and scoring only.
- No training or fine-tuning of Qwen is performed in this track; observed low accuracy is retained.
- Renderer perturbations are internal visual stress tests, not external dataset generalization.
- See GROUNDING024.csv and RGB_POLICY024.csv for per-case failures.

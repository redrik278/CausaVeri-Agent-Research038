# CausaVeri-Agent — Stage 024 combined methodology / neural PPO / Qwen assessment

| Track | Completed | Interpretation |
|---|---|---|
| audit | True | Historical raw-data and confidence-interval reconciliation |
| neural | False | Unmodified upstream neural PPO on standard MiniGrid/BabyAI tasks, NOT matched modified benchmark |
  - PyTorch unavailable in CausaVeri environment
| vision | False | Real local Qwen3-VL public RGB grounding and image-only action policy |
  - Qwen/llama.cpp endpoint unavailable: ConnectionError: HTTPConnectionPool(host='127.0.0.1', port=18888): Max retries exceeded with url: /v1/models (Caused by NewConnectionError("HTTPConnection(host='127.0.0.1', port=18888): Failed to establish a new connection: [WinError 10061] No connection could be made because the target machine actively refused it"))

**Science gate: NO GENERAL CAUSAL SUPERIORITY** until genuinely positive and reproducible held-out evidence exists.
This package does not reproduce the BabyAI 1.1 paper protocol; original upstream PPO training is a *separate* neural algorithm evaluation.
A passed software test, successful model download, or completed VLM query is not proof of visual generalization.
Published-standard PPO results cannot be directly ranked against modified CausaVeri door-mechanism episodes.

Please upload UPGRADE024_STATUS.json, audit/AUDIT024_REPORT.md, neural/NEURAL024_REPORT.md, vision/VISION024_REPORT.md.
If a stage was blocked, upload its corresponding STATUS.json and console log.

CausaVeri-Agent Stage 024 — Statistical reconciliation + upstream PPO + Qwen3-VL RGB audit

1. Save CausaVeri-Agent-Upgrade024.zip as F:\Downloads\CausaVeri-Agent-Upgrade024.zip
2. Use the single verified PowerShell command provided with the download.
3. All caches, upstream source, model checkpoints, traces, and logs stay under G:\CausaVeri-Agent.
4. Start your EXISTING local Qwen3-VL llama.cpp server at http://127.0.0.1:18888 before running the RGB stage. The script never fakes Qwen inference.
5. Upstream PPO requires git and an internet connection the first time. Dependency installation is isolated under validation_024\vendor_site (not the existing venv's site-packages). If unavailable, the NEURAL024_STATUS.json explains why.
6. Overall completeness requires all 3 stages; the statistical audit always runs independently.

Important: The package does not imply a positive result or solve causal-superiority by itself.

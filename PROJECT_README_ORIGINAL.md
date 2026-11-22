# CausaVeri-Agent — one-command local research orchestrator

**The research architecture is implemented as an early-stage research prototype, not a Q1-validated system.** The project uses an original grid-world for integration and synthetic modalities. This does not substitute for evaluation on published benchmarks or prove novel causal identification.

## Exact Windows storage layout

- Download `CausaVeri-Agent-ALL-STAGES.zip` and `Run-CausaVeri-All.ps1` into `F:\Downloads`.
- Run the PowerShell command in the assistant's answer. The installer extracts, caches and produces ALL outputs inside `G:\CausaVeri-Agent`.
- Requires Python 3.11 or 3.12 (or compatible installed Python >=3.11), NVIDIA driver, internet for first-time dependencies, adequate free G: space, and network access to GitHub and Hugging Face. No paid cloud compute.
- The 14-stage orchestrator stops on genuine failures and records `G:\CausaVeri-Agent\logs\stage_NN.json`. It never fabricates success.

## Key output locations

- `G:\CausaVeri-Agent\logs` stage JSON and full PowerShell transcript.
- `G:\CausaVeri-Agent\models` local Qwen3-VL weights and fitted causal ensemble.
- `G:\CausaVeri-Agent\tools` locally downloaded llama.cpp CUDA binaries.
- `G:\CausaVeri-Agent\datasets` simulator transitions.
- `G:\CausaVeri-Agent\experiments` raw trajectories and baseline/ablation CSVs.
- `G:\CausaVeri-Agent\memory` episodic memory.
- `G:\CausaVeri-Agent\paper` results charts, manuscript DRAFT and submission readiness report.
- `G:\CausaVeri-Agent\.venv`, `cache`, `tmp` package environment and caches.

## Modes

Full (default) must start a real local CUDA llama.cpp model and pass a LIVE image inference smoke test. If this fails, the pipeline stops. For offline *software smoke testing only*, `-ReferenceOnly` will run and label outputs as non-VLM; reference-only results are NOT valid multimodal research outcomes.

## Research limitations

- The baseline stage contains a direct image-to-rule reference policy, not a published VLM SOTA baseline.
- Causal graph feature importance is screening, not an identifiable structural causal model proof.
- Counterfactual residual substitution uses simplifying additive-noise assumptions.
- Experiments use very small pilot seeds and a non-independent diagnostic training split.
- Audio is generated from an original simulator, not an external sound benchmark.
- The 14-stage completion should **not** be equated with acceptance by a Q1 journal.

## Rerun individual stages

```powershell
Set-Location 'G:\CausaVeri-Agent'
& .\.venv\Scripts\python.exe -m causaveri_research.pipeline --root 'G:\CausaVeri-Agent' --stage 7
```

The automatic runner can be rerun; backups are stored inside the project. Avoid editing scripts you do not understand before execution. Inspect downloaded PowerShell files before using them.

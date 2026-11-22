# CausaVeri-Agent — Diagnostic Patch 006

## Scope

1. Preserve Patch 005's structured-observation success baseline.
2. Run matched, disjoint-seed BabyAI evaluations for three methods: inventory-map, outcome-ensemble, and hybrid outcome-ensemble + local Qwen3-VL front-tile verifier.
3. Connect six functional roles: planner, counterfactual comparison, uncertainty, verifier, episodic-memory counter, and coordinator. These are software modules, not six separate LLMs.
4. Render **public partial observations** as local RGB for VLM requests. Record VLM output, errors, correctness vs. symbolic reference, and any action vetoes.
5. Train a small empirical action-outcome ensemble using separately seeded MiniGrid trajectories. **This is not an identified causal structural model**, and the one-step comparisons are not structural counterfactual inference.
6. Produce fully labeled CSV, trace, report and JSON readiness status.

## Limitations (required for research integrity)

- All policies still use public MiniGrid symbolic partial observations for spatial mapping and planning. The VLM provides **an additional verifier**, not complete image-only belief state estimation.
- Numerical models use public tile-semantic priors. They should not be represented as causally identified graphs or as proving causal intervention transfer.
- VLM disagreement is not necessarily a correctness signal; any veto can reduce success. Compare outcomes empirically.
- No claim of a superior agent or Q1 readiness. Results are pilot engineering evidence only.
- Main publication blockers remain independent causal identification or a clear validated intervention-grounded method, held-out environment mechanisms, stronger published baseline implementations, robust sample sizes, and current novelty review.
- The pinned local Qwen3-VL-4B model, `llama-server.exe`, and MiniGrid are reused from earlier patches. All outputs under `G:\CausaVeri-Agent\validation_006`.

## Default planned run

Three evaluation tasks, 3 seeds each, 3 policies per seed. Live hybrid VLM limited to 10 calls per episode, sampled at action intervals and before interactions. Training uses 30 episodes/environment across a 3-member ensemble with disjoint training seeds. Start with fewer seeds for initial compatibility diagnosis; increasing the seed count alone does not address the scientific gaps above.

# CausaVeri-Agent — Navigation Patch 004

**Additive engineering diagnostic** for the Patch 003 MiniGrid navigation evaluation.

## Purpose

Diagnose and address the BabyAI-UnlockPickup `no_reachable_frontier` loop by testing explicit door-key-object subgoals and terminating unrecoverable navigation deadlocks. Compare against the original Patch 003 planner on identical environment seeds.

## Policies

- `stateful_map` — original Patch 003 map planner
- `intervention_model` — original Patch 003 map planner with empirical action-conditioned forward costs
- `prerequisite_map` — new hierarchical door/key/goal planner
- `prerequisite_intervention` — new hierarchical planner with same empirical forward costs

All four consume **public MiniGrid symbolic partial observations**. The policy does **not** run a VLM, a learned causal DAG, or the full six-agent CausaVeri controller. Simulator global pose is logged **only for offline evaluation**. The empirical forward model is trained on distinct seeds and labels may use privileged training state. Results are not publication-ready.

## Stages

1. Dependency and integrity check (no reinstall)
2. Patch 004 and Patch 003 regression tests
3. Train the prior intervention-conditioned empirical action outcome model using training seeds
4. Run four policies on the same test seeds across four BabyAI environments
5. Save raw traces, CSVs, paired exploratory bootstrap CIs and a transparent report

## Running

Save `CausaVeri-Agent-Nav004.zip` and `Run-CausaVeri-Nav004.ps1` to `F:\Downloads`, then in PowerShell:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "F:\Downloads\Run-CausaVeri-Nav004.ps1" -ZipPath "F:\Downloads\CausaVeri-Agent-Nav004.zip" -ProjectDir "G:\CausaVeri-Agent" -Seeds 12 -TrainEpisodes 25 -MaxSteps 140
```

Native BabyAI episode limits may truncate before `MaxSteps`.

All outputs are created inside `G:\CausaVeri-Agent\validation_004`.

## Next research work (NOT included)

- Transfer causal dynamics ensemble and all six agents into external BabyAI
- Use VLM-derived beliefs rather than symbolic observations
- Establish calibrated uncertainty and cross-domain causal generalization
- Reproduce strong published comparators and conduct adequately powered evaluation

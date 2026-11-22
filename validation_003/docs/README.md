# CausaVeri-Agent Validation Patch 003: External Navigation Diagnosis

## Scope

This is an **additive**, separate experiment. It tests whether a stateful local spatial map and an intervention-conditioned empirical transition model improve external MiniGrid/BabyAI behavior versus a random baseline. The prior direct-VLM baseline remains in Validation 002; do **not** merge these differing observation conditions into a single fairness claim.

This patch does **not** assert a full transfer of the original six-agent system, identified causal DAG, calibrated causal counterfactual planning, trained multimodal belief estimator, or strong published baseline. Manuscript submission remains blocked.

## Inputs and storage

- Patch ZIP and PowerShell installer: `F:\Downloads`
- All project code and result outputs: `G:\CausaVeri-Agent\validation_003`
- Previous runs untouched: `G:\CausaVeri-Agent\validation_002` and `G:\CausaVeri-Agent\snapshots`

## Scientific and observation integrity

- The navigation policy consumes **MiniGrid's public partial symbolic image**, text mission, and direction, NOT hidden global map/state.
- A limited training label (whether a forward action moved the agent) comes from **privileged simulator state** in separate offline training episodes. This is clearly marked as supervision; it is not used to decide actions in test episodes.
- The intervention-conditioned model uses Beta posterior counts with semantic priors for traversability. It is **not** an independently identified causal structural model.
- The full CausaVeri learned graph and six-agent controller have **not** been transferred to the external environment by this patch.
- Logs include privileged oracle position only for **evaluation metrics**, never in action selection.
- It is legitimate to compare `stateful_map` and `intervention_model` in this patch, since both use the same structured partial observation. Comparisons with Validation 002 raw-VLM policies are diagnostic, not matched perception comparisons.
- Longer step limits and more seeds may help diagnose timeouts, but do not by themselves validate the architecture.

## Run

The installer runs the tests and benchmark automatically:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "F:\Downloads\Run-CausaVeri-Nav003.ps1" -ZipPath "F:\Downloads\CausaVeri-Agent-Nav003.zip" -ProjectDir "G:\CausaVeri-Agent" -Seeds 12 -TrainEpisodes 25 -MaxSteps 140
```

Outputs include `episodes.csv`, `summary.csv`, per-episode `traces/*.json`, `intervention_model.json`, `NAV003_STATUS.json`, and `NAV003_REPORT.md` under `validation_003/runs/<timestamp>`.

## Known limitations

1. Only deterministic symbolic odometry from public local visual observations is used. It can drift when action success cannot be inferred reliably from the view.
2. The planner uses a small direction-aware map, frontier search, and explicit interactions. It is a model-based navigation *baseline*, not the final learned multimodal agent.
3. There is no claim of improvement; the actual experiment determines success and failure.
4. The run does not call the VLM. The VLM was already tested in prior patches; a matched multimodal-state-estimation experiment is still necessary.
5. All benchmark numbers must be interpreted with seeds, exact code/version, and protocol stated.

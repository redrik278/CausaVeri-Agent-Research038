# Patch 008 — Controlled MiniGrid Structural Mechanism Screening

This is an additive standalone scientific component installed below
`G:\CausaVeri-Agent\validation_008`; it does not overwrite Patch 001–007B.

## Scope

- Uses **actual MiniGrid environment.step()** on `MiniGrid-Empty-6x6-v0`.
- Sets pre-action objects, carrying state, doors and agent orientation through
  the simulator API **as explicit research interventions**.
- Measures actual movement, pickup, drop, and door-toggle effects.
- Trains two **matched** ensembles of decision trees: factorized dynamics with
  held-out permutation parent screening, and unmasked full-feature dynamics.
- Evaluates independent intervention seeds, withheld context combinations,
  an explicit `JammedDoor` environment modification, and paired deterministic
  alternate-action rollouts.
- Saves per-event prediction CSVs, selected-parent graph screens, paired
  exploratory bootstrap intervals, one-step action selection and report.

## Not yet established

- The selected predictive parents do NOT constitute a generally identified
  causal DAG. There is no latent confounder recovery or proof of identifiability.
- The paired deterministic alternative-action simulations are not generic
  stochastic structural-counterfactual identification.
- The **modified** jammed-door environment is an artificial controlled shift;
  it is not part of the native MiniGrid benchmark.
- This does not show that a causal method improves BabyAI long-horizon success
  or that a vision-language model improves symbolic planning.
- The model is trained on **privileged simulator intervention labels** for
  scientific analysis. The patch is not a test-time privileged agent policy.
- The patch does not claim any Q1 journal acceptance or submission readiness.

## Files

- `src/causaveri_causal008/simulator.py`: real MiniGrid intervention collector
- `src/causaveri_causal008/models.py`: screened and unmasked ensembles
- `src/causaveri_causal008/experiment.py`: disjoint evaluation + reporting
- `tests/test_causal008.py`: code tests plus actual MiniGrid smoke test
- `runs/.../`: actual experiment outputs, never hard-coded results

## Repeat the experiment from the project root

```powershell
$env:PYTHONPATH = 'G:\CausaVeri-Agent\validation_008\src'
& 'G:\CausaVeri-Agent\.venv\Scripts\python.exe' -m causaveri_causal008.experiment `
  --out 'G:\CausaVeri-Agent\validation_008\runs\manual-run' `
  --repeats 3 --train 550 --structure 200 --calibration 200 `
  --test 300 --heldout 180 --shift 180 --counterfactual 70 `
  --action-cases 90 --ensemble 5
```

Scientific protocol: the structure split is used to choose predictive parents;
calibration is reported separately; all evaluation records and negative results
are preserved. The held-out context triples are predeclared in simulator.py.

MiniGrid official docs: https://minigrid.farama.org/

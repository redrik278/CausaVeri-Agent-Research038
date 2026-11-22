# CausaVeri-Agent — Neural024 evaluation-only action fix

## Verified source failure

The saved Windows trace `evaluate_heldout_mechanism.log` reports:

```
TypeError: only 0-dimensional arrays can be converted to Python scalars
  File ".../causaveri_upgrade024/baseline_env.py", line 57, in step
    self.native.step(int(action))
```

The upstream PPO evaluator passes a singleton-array action in this runtime. The
CausaVeri environment expects a Python integer. The existing **80,000-frame PPO
training completed successfully** for model `CV024_RenderCompat_Mech_seed1_-25412`.

## What this ZIP does

- Installs a *new, additive* Gymnasium registration subclass that converts a
  singleton integer action into a Python `int` before delegating to the unchanged
  MiniGrid environment. Empty, multi-action, floating, boolean and out-of-range
  actions are rejected instead of silently coerced.
- Uses the original held-out environment `CausaVeri-MechHeldout024-v0`.
- Loads the **existing** model checkpoint. It never trains or overwrites weights.
- Verifies upstream commit, prior environment source hashes, saved training status,
  and checkpoint SHA-256.
- Invokes **only `scripts.evaluate`** from pinned upstream RL-Starter-Files.
- Produces fresh `NEURAL024_EVALFIX_STATUS.json`, `NEURAL024_EVALFIX_REPORT.md`, and
  `evaluate_heldout_only.log` inside `G:\CausaVeri-Agent\validation_024\evalfix_runs`.

The pinned upstream uses `RL_STORAGE` or `./storage`, **not** `PROJECT_STORAGE`.
The recovery probes the original storage location and refuses to invent a model.

## Running on Windows

Extract this ZIP to `G:\CausaVeri-Agent\patches\Neural024EvalFix` and call
`Run-CausaVeri-Neural024-EvalFix.ps1` directly from PowerShell. The installer
checks a SHA-256 manifest, runs 14 offline tests, and then evaluates the exact
40-episode, seed-924001 protocol. It does not repeat DoorKey, BabyAI, Qwen,
statistical audit or PPO training.

## Scientific limitations

Completion establishes only that PPO held-out **evaluation ran**. One 80k-frame
training seed, different observation access, and unmatched compute budgets do not
prove CausaVeri superiority. The upstream mean return is **not** automatically a
verified success rate. Previous negative results are retained.

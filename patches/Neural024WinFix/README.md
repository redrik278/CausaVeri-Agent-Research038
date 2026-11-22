# CausaVeri-Agent — Neural024 Windows compatibility recovery (024N)

Purpose: repair the identified **Windows-only `torch-ac` import failure** from Upgrade024 and rerun **only** the upstream PPO neural-baseline track. This does not re-run the completed statistical audit or the completed 132-call Qwen RGB evaluation.

## Verified diagnosis

- PyTorch **2.11.0+cu128** imports, CUDA 12.8 works, RTX 5060 detected.
- The upstream `torch-ac` 1.4.0 import fails because `torch_ac/utils/penv.py` calls `multiprocessing.set_start_method("fork")` on Windows, where `fork` is unavailable.
- Qwen completed: 72 grounding calls; 60 policy-action calls; 0/4 RGB-only episodes succeeded. Preserve these results, do not repeat them for dependency repair.

## Exact compatibility change

The patch edits **only** the isolated project file:
`G:\CausaVeri-Agent\validation_024\vendor_site\torch_ac\utils\penv.py`

It changes exactly:

`multiprocessing.set_start_method("fork")`

to

`multiprocessing.set_start_method("spawn", force=True)`

A byte-for-byte backup `penv.py.pre_cv024_win.bak`, original/modified SHA-256, and provenance JSON are created. Any unknown file contents or inconsistent backup **stops** the repair. The upstream `rl-starter-files` PPO algorithm and checkpoints are untouched. One process (`--procs 1`) is already specified by the original harness, avoiding Windows multiprocessing worker serialization.

## Running

1. Extract ZIP to `G:\CausaVeri-Agent\patches\Neural024WinFix`.
2. Run the PowerShell installer `Run-CausaVeri-Neural024-WindowsFix.ps1` directly using `&`, not through `powershell.exe -File -AllowNetwork $true`.
3. Keep the original `F:\Downloads\CausaVeri-Agent-Upgrade024.zip` accessible.
4. Newly produced reports are under `G:\CausaVeri-Agent\validation_024\neural_windows_recovery\runs\<run-id>`.

The PPO experiment may still expose **additional upstream Windows compatibility or training/evaluation issues**. Such failures are recorded, never represented as a completed baseline. Training 80,000 frames per task is not a Q1 strength claim, and the neural agent has different observation access from CausaVeri.

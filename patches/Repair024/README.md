# CausaVeri-Agent 024 Repair — targeted neural + vision resume

The uploaded diagnostic archive of `upgrade024-20261119-223521-51d838` identifies **two setup blockers**:

1. The upstream RL Starter Files repository cloned successfully at commit `317da04a9a6fb26506bbd7f6c7c7e10fc0de86e0`, but `torch` was not importable by the project Python.
2. The local llama.cpp Qwen3-VL model server was not running on TCP port `18888` (`WinError 10061`).

This script makes **no changes to original experiment results**. It installs a recent PyTorch CUDA 12.8 wheel and its Python dependencies into **`G:\CausaVeri-Agent\validation_024\vendor_site`** (not the project's existing venv), checks import/GPU status, then invokes the *existing official Patch 024 installer* with `-Mode neural`. It uses the Qwen3-VL-4B-Q4 model and llama-server already installed on G: to start the model endpoint and invokes `-Mode vision` separately. It does not re-run the completed statistical audit.

The torch wheel can be multi-gigabyte. The download uses the official PyTorch wheel index `https://download.pytorch.org/whl/cu128` and caches temporary files on G:. Verify you have adequate G: space and network connectivity. GPU compatibility is verified and recorded; CUDA execution is not guaranteed. A CPU-only training fallback, if available, will not be described as RTX 5060 CUDA validation.

The legacy upstream PPO code or llama.cpp may raise additional version/runtime problems after the two setup blockers are solved. The recovery reports these faithfully. Neither expected quality gains nor full modern BabyAI paper reproduction are guaranteed.

## Use

1. Download this recovery ZIP to `F:\Downloads\CausaVeri-Agent-Repair024.zip`.
2. Extract it to `G:\CausaVeri-Agent\patches\Repair024`.
3. Verify the SHA-256 of the installer against `manifest.json`.
4. Invoke `& 'G:\CausaVeri-Agent\patches\Repair024\Run-CausaVeri-Repair024.ps1' -ProjectDir 'G:\CausaVeri-Agent' -NeuralFrames 80000` from Windows PowerShell, not `powershell.exe -File` when passing a Boolean.

Outputs: `G:\CausaVeri-Agent\validation_024\recovery_runs\<run>\RECOVERY024_REPORT.md`, `RECOVERY024_STATUS.json`. Each stage's original status/reports are in a new `validation_024\runs\upgrade024-*` folder; nothing is overwritten. Logs (including torch installer and llama.cpp server) go under that recovery directory. The script intentionally skips Stage 024A statistics because it already completed.

# CausaVeri-Agent — Path B 025–027 Combined Research Campaign

This is a **single Windows installation** for mechanism-learning/planning, RGB/Qwen grounding and autonomy, historical statistical reconciliation, and upstream neural PPO multiseed evaluation.

**Run `Run-CausaVeri-PathB025-027.ps1` directly with `&` in PowerShell; do not use `powershell.exe -File` with Boolean parameters** (PowerShell string conversion can break `[bool]`).

The installer is additive and verifies all source SHA-256 hashes. It keeps caches, models, vendor packages, temporary files and output under `G:\CausaVeri-Agent`. Download ZIP to `F:\Downloads`.

Example (from current PowerShell session):

```powershell
$Zip = "F:\Downloads\CausaVeri-Agent-PathB025-027.zip"
$Root = "G:\CausaVeri-Agent"
$Launcher = "$Root\patches\PathB025027"
New-Item -ItemType Directory -Force -Path $Launcher | Out-Null
Expand-Archive -LiteralPath $Zip -DestinationPath $Launcher -Force
$Installer = "$Launcher\Run-CausaVeri-PathB025-027.ps1"
$Manifest = Get-Content "$Launcher\manifest.json" -Raw | ConvertFrom-Json
if ((Get-FileHash $Installer -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Manifest.installer_sha256) { throw "Installer verification failed" }
Set-ExecutionPolicy -Scope Process Bypass -Force
& $Installer -ZipPath $Zip -ProjectDir $Root -Mode all -Engine minigrid -AutoStartQwen $true -Repeats 5 -Seeds 12 -TrainEpisodes 35 -Budget 110 -BabyAISeeds 3 -NeuralFrames 80000 -NeuralSeeds 3 -NeuralEpisodes 40
```

The default neural frames/seed and evaluation counts are experimental-budget choices, not claims of full published-paper reproduction. Strong baseline performance and generalization are not guaranteed.

Full methodological notes are in `payload/validation_pathb/docs/PROTOCOL_PATHB.md`.

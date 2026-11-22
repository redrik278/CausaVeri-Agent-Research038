# CausaVeri-Agent Research 034 — Import-path recovery

This is a **surgical recovery**, not a new research protocol or another copy of the main Research 034 installer. It fixes a missing `PYTHONPATH` configuration in Research034 and resumes only the **native**, **controlled interventions**, and **RGB/Qwen** tracks, which were blocked before experiments began.

The original failed run is `research034-20261120-203642-f53375`, and its diagnostic records prove the original offline replay and neural-baseline audit completed. These two stages are **linked, not re-executed**. Original research source files and historical results are never modified, and no manuscript is generated.

## How to run

1. Save the recovery archive to `F:\Downloads\CausaVeri-Agent-Research034-ImportRecovery.zip`.
2. Extract it into `G:\CausaVeri-Agent\patches\Research034Recovery`.
3. Verify `Run-CausaVeri-Research034-ImportRecovery.ps1` SHA-256 against `manifest.json`.
4. Invoke the installer **directly with `&`** in the same PowerShell session. Do not use `powershell.exe -File` for `[bool]` parameters.

```powershell
$ErrorActionPreference = 'Stop'
$Root = 'G:\CausaVeri-Agent'
$Zip = 'F:\Downloads\CausaVeri-Agent-Research034-ImportRecovery.zip'
$Launch = "$Root\patches\Research034Recovery"
if (-not (Test-Path -LiteralPath $Zip)) { throw "Missing archive $Zip" }
New-Item -ItemType Directory -Path $Launch -Force | Out-Null
Expand-Archive -LiteralPath $Zip -DestinationPath $Launch -Force
$Script = "$Launch\Run-CausaVeri-Research034-ImportRecovery.ps1"
$Manifest = Get-Content "$Launch\manifest.json" -Raw | ConvertFrom-Json
if ((Get-FileHash $Script -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Manifest.installer_sha256) {throw 'Installer integrity check failed.'}
Set-ExecutionPolicy -Scope Process Bypass -Force
& $Script -ProjectDir $Root -PreviousRun 'research034-20261120-203642-f53375' -Bootstrap 900 -InterventionSeeds 10 -QwenCalls 3 -VLMTimeout 180 -AutoStartQwen $true
```

## Output

The recovery writes only to:

`G:\CausaVeri-Agent\validation_034\recovery_runs\research034-recovery-<timestamp>-<suffix>`

Key files: `RECOVERY034_STATUS.json`, `RECOVERY034_REPORT.md`, plus `native/`, `interventions/`, and `rgb_integration/` data/report files. Prior evidence is linked by original run ID and hash; no original results are overwritten. The console log goes under `validation_034/recovery_logs/`.

## Scientific boundaries

This recovery does NOT establish causal identification, unseen mechanism-family generalization, fair strong published neural baselines, or external camera generalization. A functioning RGB decoder is not raw Qwen-only autonomy. Negative experimental results remain negative regardless of software success. The original held-out seeds used in the interrupted experiment are reused because those trials never reached execution. On other machines where a tracked native experiment was already completed, the recovery refuses to replay it.

`AutoStartQwen=$true` starts the previously installed local Qwen server through the existing `QwenSession`, which stops only the process it started; user-managed servers are not terminated. Only native/MiniGrid experiments run before the Qwen vision section.

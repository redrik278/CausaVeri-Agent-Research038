# CausaVeri-Agent — Research 035, one consolidated technical campaign

This package **does not write, edit, or generate a manuscript**. It installs additive source only under `validation_035` and reports *actual measured* outcomes. It reuses completed Research034 recovery outputs, the original immutable Phase2 public intervention training data and previously executed PPO baseline evidence without retraining them.

## Main command

Save ZIP at `F:\Downloads\CausaVeri-Agent-Research035-FinalCampaign.zip`, expand into `G:\CausaVeri-Agent\patches\Research035`, verify SHA256 of the installer against `manifest.json`, then run `& $Installer -ZipPath $Zip -ProjectDir $Root -Mode all -EnableQwen $true -AutoStartQwen $true`.

The default training repeats (5), seeds/family (10), action cap (110), external images (optional), and Qwen task cap (110) can be changed through installer arguments. **PowerShell [bool] values should be passed with direct `&` invocation**, not through another `powershell.exe -File` process.

### A single copy-paste block

```powershell
$ErrorActionPreference = 'Stop'
$Root = 'G:\CausaVeri-Agent'
$Zip = 'F:\Downloads\CausaVeri-Agent-Research035-FinalCampaign.zip'
$Launcher = "$Root\patches\Research035"
if (-not (Test-Path -LiteralPath $Zip)) { throw "ZIP not found: $Zip" }
New-Item -ItemType Directory -Force -Path $Launcher | Out-Null
Expand-Archive -LiteralPath $Zip -DestinationPath $Launcher -Force
$Installer = "$Launcher\Run-CausaVeri-Research035.ps1"
$Manifest = Get-Content "$Launcher\manifest.json" -Raw | ConvertFrom-Json
$Hash = (Get-FileHash $Installer -Algorithm SHA256).Hash.ToLowerInvariant()
if ($Hash -ne $Manifest.installer_sha256) { throw 'Installer SHA-256 failed' }
Set-ExecutionPolicy -Scope Process Bypass -Force
& $Installer -ZipPath $Zip -ProjectDir $Root -Mode all -EnableQwen $true -AutoStartQwen $true -Repeats 5 -Seeds 10 -Budget 110 -Bootstrap 900 -InterventionSeeds 10 -BabyAISeeds 3 -RGBSeeds 2 -VisionTrain 9 -QwenSeeds 2 -QwenSteps 110 -QwenCalls 3
```

### Recovery if an experiment is interrupted

Find the newest `G:\CausaVeri-Agent\validation_035\runs\research035-*` folder. Then rerun the same launcher, adding `-ResumeRun 'G:\CausaVeri-Agent\validation_035\runs\research035-...` to **skip all completed stage results**. This preserves prior outputs. Do not change the experimental settings when resuming.

### Results

`G:\CausaVeri-Agent\validation_035\runs\research035-...\`

- `PROTOCOL035.json`, `MASTER035_STATUS.json`, `MASTER035_REPORT.md`
- `reuse/REUSE035_STATUS.json`
- `mechanisms/NEW_MECHANISMS035_STATUS.json`, episode-level and paired CSVs, samples and report
- `interventions/INTERVENTIONS035_STATUS.json`, paired second-probe intervention CSV
- `vision/VISION035_STATUS.json`, RGB and raw-Qwen action CSVs, image traces and report
- `external/EXTERNAL035_STATUS.json` (when no independent images, explicitly NOT_EVALUATED)

Upload the **entire newest timestamped results folder as a ZIP** (not only its summary). This permits source-level verification of claims and of stage failures.

## Scientific boundaries

A single executable campaign does not guarantee all original research goals. Newly designed custom simulator mechanisms are not an unknown real-world SCM; equal scalar counts do not ensure equal model capacity; renderer-supervised RGB and fixed public navigation maps are not full visual autonomy; and the previously executed PPO baseline is not a fully observation-/budget-matched published neural baseline. Independent external camera images cannot be manufactured from MiniGrid screenshots. Missing external images are reported as absent, not scored. No prior evidence or manuscript is overwritten.

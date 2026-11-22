param(
    [string]$ProjectDir = 'G:\CausaVeri-Agent'
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
function Fail([string]$Message) { throw "[024E/STOP] $Message" }

$Root = [System.IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if (-not $Root.StartsWith('G:\', [StringComparison]::OrdinalIgnoreCase)) { Fail 'Project directory must reside on G:.' }
if (-not (Test-Path -LiteralPath $Root -PathType Container)) { Fail "Project directory missing: $Root" }
$Launcher = Split-Path -Parent $MyInvocation.MyCommand.Path
$ManifestPath = Join-Path $Launcher 'manifest.json'
if (-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)) { Fail 'Manifest missing.' }
$Manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
if ([string]$Manifest.patch -ne '024E-EVALONLY') { Fail 'Unexpected patch manifest.' }
$SelfHash = (Get-FileHash -LiteralPath $MyInvocation.MyCommand.Path -Algorithm SHA256).Hash.ToLowerInvariant()
if ($SelfHash -ne [string]$Manifest.installer_sha256) { Fail 'Installer checksum mismatch.' }
foreach ($Item in $Manifest.files) {
    $Rel = [string]$Item.path
    if ([IO.Path]::IsPathRooted($Rel) -or $Rel.Contains('..') -or $Rel.Contains(':')) {
        Fail "Unsafe packaged path: $Rel"
    }
    $Target = Join-Path $Launcher $Rel.Replace('/', '\')
    if (-not (Test-Path -LiteralPath $Target -PathType Leaf)) { Fail "Missing packaged file: $Rel" }
    $Actual = (Get-FileHash -LiteralPath $Target -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($Actual -ne [string]$Item.sha256) { Fail "Packaged checksum mismatch: $Rel" }
}
Write-Host '[024E/VERIFY] Installer and payload hashes verified.'

$Python = Join-Path $Root '.venv\Scripts\python.exe'
$PreviousStatus = Join-Path $Root 'validation_024\renderfix_runs\renderfix-20261120-110540-25412\NEURAL024_RENDERFIX_STATUS.json'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { Fail "Original virtual environment missing: $Python" }
if (-not (Test-Path -LiteralPath $PreviousStatus -PathType Leaf)) { Fail 'Saved PPO training status missing; refusing retraining.' }

$OldPythonPath = $env:PYTHONPATH
$OldTemp = $env:TEMP
$OldTmp = $env:TMP
$OldTorch = $env:TORCH_HOME
$Tmp = Join-Path $Root '.tmp'
$Cache = Join-Path $Root '.cache\torch'
[void](New-Item -ItemType Directory -Force -Path $Tmp, $Cache)
$env:TEMP = $Tmp
$env:TMP = $Tmp
$env:TORCH_HOME = $Cache
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = (Join-Path $Launcher 'src') + ';' +
                  (Join-Path $Root 'patches\Neural024RenderFix\src') + ';' +
                  (Join-Path $Root 'validation_024\src') + ';' +
                  (Join-Path $Root 'validation_021\src') + ';' +
                  (Join-Path $Root 'validation_024\vendor_site') +
                  $(if ($OldPythonPath) { ';' + $OldPythonPath } else { '' })

try {
    Write-Host '[024E/TEST] Running evaluation-only regression tests...'
    $ErrorActionPreference = 'Continue'
    try { & $Python -m unittest discover -s (Join-Path $Launcher 'tests') -v; $TestExit = $LASTEXITCODE }
    finally { $ErrorActionPreference = 'Stop' }
    if ($TestExit -ne 0) { Fail "Regression tests failed: exit $TestExit" }

    Write-Host '[024E/EVAL] Loading saved PPO checkpoint and evaluating held-out task. Training is disabled.'
    $Runner = Join-Path $Launcher 'src\causaveri_neural024_evalfix\runner.py'
    $ErrorActionPreference = 'Continue'
    try { & $Python -u $Runner --project-root $Root; $EvalExit = $LASTEXITCODE }
    finally { $ErrorActionPreference = 'Stop' }
    if ($EvalExit -ne 0) { Fail "Held-out evaluation did not complete. See validation_024\evalfix_runs." }
    Write-Host '[024E/COMPLETE] Original 80k-frame PPO checkpoint evaluated without retraining.'
}
finally {
    $env:PYTHONPATH = $OldPythonPath
    $env:TEMP = $OldTemp
    $env:TMP = $OldTmp
    $env:TORCH_HOME = $OldTorch
}

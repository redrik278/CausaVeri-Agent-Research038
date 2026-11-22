param(
    [Parameter(Mandatory=$true)][string]$ZipPath,
    [string]$ProjectDir = 'G:\CausaVeri-Agent',
    [int]$Repeats = 3,
    [int]$Train = 550,
    [int]$Structure = 200,
    [int]$Calibration = 200,
    [int]$TestCases = 300,
    [int]$Heldout = 180,
    [int]$Shift = 180,
    [int]$Counterfactual = 70,
    [int]$ActionCases = 90,
    [int]$Ensemble = 5
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Stop-Patch([string]$Message) { throw "[008/STOP] $Message" }
function Confirm-Exit([string]$Label) {
    if ($LASTEXITCODE -ne 0) { Stop-Patch "$Label failed with exit code $LASTEXITCODE" }
}

if (-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) { Stop-Patch "ZIP not found: $ZipPath" }
$Root = [IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if (-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)) {
    Stop-Patch 'Project must be under G:\ as requested.'
}
if (-not (Test-Path -LiteralPath $Root -PathType Container)) {
    Stop-Patch "Existing project not found: $Root (install earlier patches first)"
}
$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    Stop-Patch "Project Python not found: $Python"
}
if (@(@($Repeats,$Train,$Structure,$Calibration,$TestCases,$Heldout,$Shift,$Counterfactual,$ActionCases,$Ensemble) |
    Where-Object { $_ -lt 1 }).Count -gt 0) { Stop-Patch 'All numeric counts must be positive.' }
if ($Counterfactual -gt $Heldout -or $ActionCases -gt $Heldout) { Stop-Patch 'Counterfactual/ActionCases must not exceed Heldout.' }

$Patch = Join-Path $Root 'validation_008'
$Launcher = Join-Path $Root 'patches\Causal008'
$TempRoot = Join-Path $Root '.tmp'
$Cache = Join-Path $Root '.cache'
foreach ($dir in @($Launcher,$TempRoot,$Cache,(Join-Path $Cache 'pip'),
                  (Join-Path $Cache 'huggingface'),(Join-Path $Cache 'torch')) ) {
    [void](New-Item -ItemType Directory -Path $dir -Force)
}
$env:TEMP=$TempRoot
$env:TMP=$TempRoot
$env:PIP_CACHE_DIR=Join-Path $Cache 'pip'
$env:HF_HOME=Join-Path $Cache 'huggingface'
$env:TORCH_HOME=Join-Path $Cache 'torch'
$env:PYTHONDONTWRITEBYTECODE='1'

# Verify extracted payload against the SHA256 manifest BEFORE installing it.
$Staging = Join-Path $TempRoot ('causal008-stage-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Force -Path $Staging)
try {
    Write-Host '[008/INSTALL] Extracting ZIP under G: into temporary staging ...'
    Expand-Archive -LiteralPath $ZipPath -DestinationPath $Staging -Force
    $ManifestFile = Join-Path $Staging 'manifest.json'
    if (-not (Test-Path -LiteralPath $ManifestFile)) { Stop-Patch 'Missing SHA256 manifest' }
    $Manifest = Get-Content -LiteralPath $ManifestFile -Raw | ConvertFrom-Json
    if ($Manifest.patch -ne '008') { Stop-Patch 'Wrong patch number in ZIP manifest' }
    foreach ($Item in $Manifest.files) {
        $Rel = [string]$Item.path
        if (-not $Rel.StartsWith('payload/validation_008/',[StringComparison]::Ordinal)) {
            Stop-Patch "Unexpected manifest path: $Rel"
        }
        if ($Rel.Contains('..') -or [IO.Path]::IsPathRooted($Rel)) { Stop-Patch "Unsafe manifest path: $Rel" }
        $Src = Join-Path $Staging ($Rel.Replace('/','\'))
        if (-not (Test-Path -LiteralPath $Src -PathType Leaf)) { Stop-Patch "Missing ZIP file $Rel" }
        $Actual = (Get-FileHash -LiteralPath $Src -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($Actual -ne [string]$Item.sha256) { Stop-Patch "Hash mismatch: $Rel" }
    }
    Write-Host "[008/INSTALL] $($Manifest.files.Count) source files verified."

    $Backup = Join-Path $Root ('snapshots\patch008-backup-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
    foreach ($Item in $Manifest.files) {
        $Rel=[string]$Item.path
        $TargetRel=$Rel.Substring('payload/'.Length).Replace('/','\')
        $Dst=Join-Path $Root $TargetRel
        $Src=Join-Path $Staging ($Rel.Replace('/','\'))
        $Parent=Split-Path -Parent $Dst
        [void](New-Item -ItemType Directory -Force -Path $Parent)
        if (Test-Path -LiteralPath $Dst) {
            $Prev=Join-Path $Backup $TargetRel
            [void](New-Item -ItemType Directory -Force -Path (Split-Path $Prev -Parent))
            Copy-Item -LiteralPath $Dst -Destination $Prev -Force
        }
        Copy-Item -LiteralPath $Src -Destination $Dst -Force
    }
    Write-Host '[008/INSTALL] Additive research code installed to G:\CausaVeri-Agent\validation_008'
} finally {
    if (Test-Path -LiteralPath $Staging) { Remove-Item -LiteralPath $Staging -Recurse -Force }
}

$SrcPath = Join-Path $Patch 'src'
$OldPythonPath = $env:PYTHONPATH
$env:PYTHONPATH = if ($OldPythonPath) { "$SrcPath;$OldPythonPath" } else { $SrcPath }
$RunId = 'causal-'+(Get-Date -Format 'yyyyMMdd-HHmmss')
$Out = Join-Path $Patch ('runs\'+$RunId)
$Logs = Join-Path $Patch 'logs'
[void](New-Item -ItemType Directory -Force -Path $Out)
[void](New-Item -ItemType Directory -Force -Path $Logs)
try {
    Write-Host '[008/CHECK] Existing project dependencies ...'
    & $Python (Join-Path $Patch 'scripts\check_environment.py')
    Confirm-Exit 'Dependency check'
    Write-Host '[008/TEST] Running new module tests (including live MiniGrid physics checks) ...'
    $ErrorActionPreference = 'Continue'
    try {
        & $Python -m unittest discover -s (Join-Path $Patch 'tests') -v 2>&1 |
            Tee-Object -FilePath (Join-Path $Logs ($RunId+'-tests.log'))
        $TestsExit = $LASTEXITCODE
    } finally { $ErrorActionPreference = 'Stop' }
    if ($TestsExit -ne 0) { Stop-Patch "Unit and MiniGrid smoke tests failed (exit $TestsExit)" }
    Write-Host '[008/RESEARCH] Real MiniGrid intervention collection and paired evaluations ...'
    $ErrorActionPreference = 'Continue'
    try {
        & $Python -m causaveri_causal008.experiment `
            --out $Out --repeats $Repeats --train $Train --structure $Structure `
            --calibration $Calibration --test $TestCases --heldout $Heldout `
            --shift $Shift --counterfactual $Counterfactual `
            --action-cases $ActionCases --ensemble $Ensemble 2>&1 |
            Tee-Object -FilePath (Join-Path $Logs ($RunId+'-research.log'))
        $ResearchExit = $LASTEXITCODE
    } finally { $ErrorActionPreference = 'Stop' }
    if ($ResearchExit -ne 0) { Stop-Patch "Intervention experiment failed (exit $ResearchExit)" }
    Write-Host "[008/COMPLETE] Report: $Out\CAUSAL008_REPORT.md"
    Write-Host "[008/COMPLETE] Status: $Out\CAUSAL008_STATUS.json"
    Write-Host '[008/NOTICE] Submission readiness remains FALSE unless supported by later studies.'
} finally {
    $env:PYTHONPATH=$OldPythonPath
}

param(
    [Parameter(Mandatory=$true)][string]$ZipPath,
    [string]$ProjectDir='G:\CausaVeri-Agent',
    [int]$Seeds=8,
    [int]$LegacySeeds=2,
    [int]$MaxSteps=600,
    [int]$Train=400,
    [int]$Structure=160,
    [int]$Ensemble=3,
    [int]$RgbTrainEpisodes=14,
    [int]$MaxModelEvals=200
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
function Fail([string]$msg) { throw "[011B/STOP] $msg" }
function CheckExit([string]$msg) { if($LASTEXITCODE -ne 0) { Fail "$msg failed with exit code $LASTEXITCODE" } }
if (-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) { Fail "Missing ZIP: $ZipPath" }
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if (-not $Root.StartsWith('G:\',[System.StringComparison]::OrdinalIgnoreCase)) { Fail 'Project path must stay on G:.' }
if (-not (Test-Path -LiteralPath $Root -PathType Container)) { Fail "Project not found: $Root" }
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { Fail "Python environment missing: $Python" }
if($Seeds -lt 1 -or $LegacySeeds -lt 0 -or $LegacySeeds -gt $Seeds -or
   $MaxSteps -lt 1 -or $Train -lt 1 -or $Structure -lt 1 -or $Ensemble -lt 1 -or
   $RgbTrainEpisodes -lt 1 -or $MaxModelEvals -lt 1) { Fail 'Invalid configuration counts.' }
$Requires=@('validation_003\src','validation_004\src','validation_005\src','validation_006\src',
 'validation_007b\src','validation_008\src','validation_009\src','validation_009b\src',
 'validation_010\src','validation_011\src')
foreach($rel in $Requires) {
    if(-not (Test-Path -LiteralPath (Join-Path $Root $rel) -PathType Container)) {
        Fail "Previous dependency missing: $rel"
    }
}
$TempDir=Join-Path $Root '.tmp'
$CacheDir=Join-Path $Root '.cache'
foreach($p in @($TempDir,$CacheDir,(Join-Path $CacheDir 'pip'),
    (Join-Path $CacheDir 'huggingface'),(Join-Path $CacheDir 'torch'),
    (Join-Path $CacheDir 'matplotlib'))) {
    [void](New-Item -ItemType Directory -Force -Path $p)
}
$env:TEMP=$TempDir
$env:TMP=$TempDir
$env:TMPDIR=$TempDir
$env:PIP_CACHE_DIR=Join-Path $CacheDir 'pip'
$env:HF_HOME=Join-Path $CacheDir 'huggingface'
$env:TORCH_HOME=Join-Path $CacheDir 'torch'
$env:MPLCONFIGDIR=Join-Path $CacheDir 'matplotlib'
$env:XDG_CACHE_HOME=$CacheDir
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYGAME_HIDE_SUPPORT_PROMPT='1'

# Before extraction, reject ZIP entries that could escape staging.
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($ZipPath)
try {
    foreach($Entry in $Archive.Entries) {
        $EntryPath=$Entry.FullName.Replace('\','/')
        if($EntryPath.StartsWith('/') -or $EntryPath.StartsWith('../') -or
           $EntryPath.Contains('/../') -or $EntryPath.Contains('..\') -or
           $EntryPath.Contains(':') -or $EntryPath.Contains('//')) {
            Fail "Unsafe ZIP path: $EntryPath"
        }
    }
} finally {$Archive.Dispose()}
$Stage=Join-Path $TempDir ('causaveri011b-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Force -Path $Stage)
try {
    Write-Host '[011B/INSTALL] Extracting and verifying additive patch...'
    Expand-Archive -LiteralPath $ZipPath -DestinationPath $Stage -Force
    $ManifestFile=Join-Path $Stage 'manifest.json'
    if(-not (Test-Path -LiteralPath $ManifestFile)) {Fail 'Manifest absent from ZIP.'}
    $Manifest=Get-Content -LiteralPath $ManifestFile -Raw | ConvertFrom-Json
    if([string]$Manifest.patch -ne '011B') {Fail 'Wrong patch identity.'}
    $InstallerPath=Join-Path $Stage 'Run-CausaVeri-011B.ps1'
    $InstallerHash=(Get-FileHash -LiteralPath $InstallerPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if($InstallerHash -ne [string]$Manifest.installer_sha256) {Fail 'Installer SHA-256 mismatch.'}
    if(@($Manifest.files).Count -lt 4) {Fail 'Unexpected file count.'}
    foreach($item in $Manifest.files) {
        $rel=[string]$item.path
        if(-not $rel.StartsWith('payload/validation_011b/',[System.StringComparison]::Ordinal) -or
           $rel.Contains('..') -or $rel.Contains(':') -or
           [IO.Path]::IsPathRooted($rel)) {Fail "Unsafe file in manifest: $rel"}
        $source=Join-Path $Stage ($rel.Replace('/','\'))
        if(-not (Test-Path -LiteralPath $source -PathType Leaf)) {Fail "Source missing: $rel"}
        $hash=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
        if($hash -ne [string]$item.sha256) {Fail "Checksum mismatch: $rel"}
        $dest=Join-Path $Root ($rel.Substring(8).Replace('/','\'))
        if(Test-Path -LiteralPath $dest) {
            $old=(Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()
            if($old -ne $hash) {Fail "File already exists with different content; refusing overwrite: $dest"}
        }
    }
    foreach($item in $Manifest.files) {
        $rel=[string]$item.path
        $dest=Join-Path $Root ($rel.Substring(8).Replace('/','\'))
        if(-not (Test-Path -LiteralPath $dest)) {
            [void](New-Item -ItemType Directory -Force -Path (Split-Path $dest -Parent))
            Copy-Item -LiteralPath (Join-Path $Stage ($rel.Replace('/','\'))) -Destination $dest
        }
    }
    Write-Host "[011B/INSTALL] $(@($Manifest.files).Count) files verified. All earlier patches unchanged."
} finally {
    if(Test-Path -LiteralPath $Stage) {Remove-Item -LiteralPath $Stage -Recurse -Force}
}

$srcs=@('validation_011b\src','validation_011\src','validation_010\src',
 'validation_009b\src','validation_009\src','validation_008\src','validation_007b\src',
 'validation_007\src','validation_006\src','validation_005\src',
 'validation_004\src','validation_003\src') | ForEach-Object {Join-Path $Root $_}
$PrevPythonPath=$env:PYTHONPATH
$env:PYTHONPATH=($srcs -join ';')+$(if($PrevPythonPath){';'+$PrevPythonPath}else{''})
$RunName='identity-'+(Get-Date -Format 'yyyyMMdd-HHmmss')
$Logs=Join-Path $Root 'validation_011b\logs'
[void](New-Item -ItemType Directory -Force -Path $Logs)
try {
    Write-Host '[011B/CHECK] Existing Python dependencies...'
    & $Python -c 'import numpy,sklearn,gymnasium,minigrid,requests,PIL'
    CheckExit 'Dependency import'
    Write-Host '[011B/DEPS] Dependencies available.'
    $TestDir=Join-Path $Root 'validation_011b\tests'
    $TestLog=Join-Path $Logs ($RunName+'-tests.log')
    Write-Host '[011B/TEST] Identity, verifier and report tests...'
    $ErrorActionPreference='Continue'
    try {
        & $Python -m unittest discover -s $TestDir -v 2>&1 | Tee-Object -FilePath $TestLog
        $UnitExit=$LASTEXITCODE
    } finally {$ErrorActionPreference='Stop'}
    if($UnitExit -ne 0) {Fail "Unit tests failed ($UnitExit); see $TestLog"}
    $ResearchLog=Join-Path $Logs ($RunName+'-research.log')
    Write-Host '[011B/RUN] Real BabyAI matched-seed validity correction experiment...'
    $ErrorActionPreference='Continue'
    try {
        & $Python -u -m causaveri_audit011b.runner `
            --root $Root --run-name $RunName --seeds $Seeds `
            --legacy-seeds $LegacySeeds --max-steps $MaxSteps `
            --train $Train --structure $Structure --ensemble $Ensemble `
            --rgb-train-episodes $RgbTrainEpisodes `
            --max-model-evals $MaxModelEvals 2>&1 | Tee-Object -FilePath $ResearchLog
        $ResearchExit=$LASTEXITCODE
    } finally {$ErrorActionPreference='Stop'}
    if($ResearchExit -ne 0) {Fail "Research process failed ($ResearchExit); log: $ResearchLog"}
    $Output=Join-Path $Root ('validation_011b\runs\'+$RunName)
    $StatusFile=Join-Path $Output 'BENCHMARK011B_STATUS.json'
    if(-not (Test-Path -LiteralPath $StatusFile -PathType Leaf)) {Fail 'Final status missing.'}
    $Status=Get-Content -LiteralPath $StatusFile -Raw | ConvertFrom-Json
    if(-not $Status.completed) {Fail 'Status reports incomplete execution.'}
    if(-not $Status.new_identity_preserving_benchmark_valid) {
        Fail 'Identity audit failed; do not use the results as a valid delayed-door benchmark.'
    }
    Write-Host "[011B/COMPLETE] Report: $Output\BENCHMARK011B_REPORT.md"
    Write-Host "[011B/COMPLETE] Status: $StatusFile"
    Write-Host '[011B/NOTICE] This corrects benchmark validity, not proof of causal-planning superiority.'
} finally {
    $env:PYTHONPATH=$PrevPythonPath
}

param(
    [Parameter(Mandatory=$true)][string]$ZipPath,
    [string]$ProjectDir='G:\CausaVeri-Agent',
    [int]$Repeats=4,
    [int]$Seeds=60,
    [int]$Train=1500,
    [int]$ScreenTrials=900,
    [int]$Budget=40,
    [int]$Bootstrap=800,
    [int]$TracesPerFamily=2,
    [int]$TrainSeedBase=21013000,
    [int]$EvalSeedBase=71000000
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
function Fail([string]$Message) { throw "[013/STOP] $Message" }

if(-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) { Fail "ZIP not found: $ZipPath" }
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)) { Fail 'Project must be on G:.' }
if(-not (Test-Path -LiteralPath $Root -PathType Container)) { Fail "Project not found: $Root" }
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)) { Fail "Installed Python not found: $Python" }
if($Repeats -lt 2 -or $Repeats -gt 50 -or $Seeds -lt 5 -or $Seeds -gt 2000 -or $Train -lt 100 -or $Train -gt 500000 -or $ScreenTrials -lt 100 -or $ScreenTrials -gt 100000 -or $TrainSeedBase -lt 1 -or $EvalSeedBase -lt 1 -or $Budget -lt 1 -or $Bootstrap -lt 50 -or $Bootstrap -gt 10000 -or $TracesPerFamily -lt 0 -or $TracesPerFamily -gt $Seeds) {
    Fail 'Invalid experiment parameters.'
}

$TempDir=Join-Path $Root '.tmp'
$CacheDir=Join-Path $Root '.cache'
foreach($p in @($TempDir,$CacheDir,(Join-Path $CacheDir 'python'),(Join-Path $CacheDir 'pip'))) {
    [void](New-Item -ItemType Directory -Force -Path $p)
}
$env:TEMP=$TempDir;$env:TMP=$TempDir;$env:TMPDIR=$TempDir
$env:XDG_CACHE_HOME=$CacheDir;$env:PIP_CACHE_DIR=Join-Path $CacheDir 'pip'
$env:PYTHONDONTWRITEBYTECODE='1';$env:PYTHONUTF8='1'
$env:HF_HOME=Join-Path $CacheDir 'huggingface'
$env:TORCH_HOME=Join-Path $CacheDir 'torch'

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($ZipPath)
try {
    foreach($Entry in $Archive.Entries) {
        $Name=$Entry.FullName.Replace('\','/')
        $Parts=$Name.Split('/')
        if($Name.StartsWith('/') -or $Name.Contains(':') -or $Name.Contains('//') -or
           $Parts -contains '..' -or $Parts -contains '.' -or $Name.StartsWith('~')) {
            Fail "Unsafe archive entry: $Name"
        }
    }
} finally { $Archive.Dispose() }

$Stage=Join-Path $TempDir ('causaveri013-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Force -Path $Stage)
try {
    Write-Host '[013/INSTALL] Extracting and verifying additive decision-study package...'
    Expand-Archive -LiteralPath $ZipPath -DestinationPath $Stage -Force
    $ManifestPath=Join-Path $Stage 'manifest.json'
    if(-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)) { Fail 'Manifest missing' }
    $Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
    if([string]$Manifest.patch -ne '013') { Fail 'Wrong patch identity' }
    $BundledInstaller=Join-Path $Stage 'Run-CausaVeri-Decision013.ps1'
    if(-not (Test-Path -LiteralPath $BundledInstaller -PathType Leaf)) { Fail 'Installer missing' }
    $InstallerHash=(Get-FileHash -LiteralPath $BundledInstaller -Algorithm SHA256).Hash.ToLowerInvariant()
    if($InstallerHash -ne [string]$Manifest.installer_sha256) { Fail 'Installer SHA-256 mismatch' }
    if(@($Manifest.files).Count -lt 8) { Fail 'Unexpectedly small file inventory' }
    foreach($item in $Manifest.files) {
        $Rel=[string]$item.path
        if(-not $Rel.StartsWith('payload/validation_013/',[StringComparison]::Ordinal) -or
            $Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)) {
            Fail "Unsafe manifest payload path: $Rel"
        }
        $Src=Join-Path $Stage ($Rel.Replace('/','\'))
        if(-not (Test-Path -LiteralPath $Src -PathType Leaf)) { Fail "Payload missing: $Rel" }
        $Sha=(Get-FileHash -LiteralPath $Src -Algorithm SHA256).Hash.ToLowerInvariant()
        if($Sha -ne [string]$item.sha256) { Fail "Payload checksum mismatch: $Rel" }
        $Dest=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
        if(Test-Path -LiteralPath $Dest) {
            $InstalledHash=(Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant()
            if($InstalledHash -ne $Sha) { Fail "Refusing overwrite of modified installed code: $Dest" }
        }
    }
    foreach($item in $Manifest.files) {
        $Rel=[string]$item.path
        $Dest=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
        if(-not (Test-Path -LiteralPath $Dest)) {
            [void](New-Item -ItemType Directory -Force -Path (Split-Path -Path $Dest -Parent))
            Copy-Item -LiteralPath (Join-Path $Stage ($Rel.Replace('/','\'))) -Destination $Dest
        }
    }
    Write-Host "[013/INSTALL] Verified $(@($Manifest.files).Count) new files; prior research unchanged."
} finally {
    if(Test-Path -LiteralPath $Stage) { Remove-Item -LiteralPath $Stage -Recurse -Force }
}

$ExistingPythonPath=$env:PYTHONPATH
$env:PYTHONPATH=(Join-Path $Root 'validation_013\src') + $(if($ExistingPythonPath){';'+$ExistingPythonPath}else{''})
try {
    Write-Host '[013/TEST] Running deterministic mechanism, leakage and end-to-end tests...'
    $Tests=Join-Path $Root 'validation_013\tests\run_tests.py'
    & $Python $Tests
    $TestExit=$LASTEXITCODE
    if($TestExit -ne 0) { Fail "Tests failed, exit $TestExit" }

    $RunName='decision-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+([guid]::NewGuid().ToString('N').Substring(0,5))
    $RunDir=Join-Path $Root ('validation_013\runs\'+$RunName)
    Write-Host "[013/RUN] Preregistered mechanism-route pilot; $Repeats training repeats, $Seeds seeds/family/repeat..."
    & $Python -m causaveri_decision013.experiment `
        --output-dir $RunDir `
        --repeats $Repeats `
        --seeds $Seeds `
        --train $Train `
        --screen-trials $ScreenTrials `
        --budget $Budget `
        --train-seed-base $TrainSeedBase `
        --eval-seed-base $EvalSeedBase `
        --bootstrap $Bootstrap `
        --traces-per-family $TracesPerFamily
    $ExperimentExit=$LASTEXITCODE
    if($ExperimentExit -ne 0) { Fail "Experiment failed, exit $ExperimentExit" }
    $StatusPath=Join-Path $RunDir 'DECISION013_STATUS.json'
    if(-not (Test-Path -LiteralPath $StatusPath -PathType Leaf)) { Fail 'Status file missing' }
    $Status=Get-Content -LiteralPath $StatusPath -Raw | ConvertFrom-Json
    if(-not $Status.completed) { Fail 'Experiment status not complete' }
    if($Status.ready_for_q1_submission) { Fail 'Invalid submission readiness claim in report' }
    Write-Host "[013/COMPLETE] Report: $(Join-Path $RunDir 'DECISION013_REPORT.md')"
    Write-Host "[013/COMPLETE] Status: $StatusPath"
    Write-Host "[013/COMPLETE] Paired decisions: $(Join-Path $RunDir 'ACTION_DIFFERENCES.json')"
    Write-Host '[013/NOTICE] Separate synthetic pilot, not full BabyAI/VLM transfer or Q1 submission evidence.'
} finally {
    $env:PYTHONPATH=$ExistingPythonPath
}

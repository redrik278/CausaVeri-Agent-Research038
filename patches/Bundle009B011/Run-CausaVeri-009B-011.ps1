param(
    [Parameter(Mandatory=$true)][string]$ZipPath,
    [string]$ProjectDir='G:\CausaVeri-Agent',
    [int]$PilotSeeds=2,
    [int]$BenchmarkSeeds=8,
    [int]$MaxSteps=600,
    [int]$Train=400,
    [int]$Structure=160,
    [int]$Ensemble=3,
    [int]$RgbTrainEpisodes=14,
    [int]$MaxModelEvals=200,
    [int]$VLMCalls=3
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
function Fail([string]$Message) { throw "[BUNDLE/STOP] $Message" }
function CheckExit([string]$Message) { if($LASTEXITCODE -ne 0) { Fail "$Message failed (exit $LASTEXITCODE)" } }

if(-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) { Fail "ZIP missing: $ZipPath" }
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)) { Fail 'ProjectDir must be on G:.' }
if(-not (Test-Path -LiteralPath $Root -PathType Container)) { Fail "Existing project missing: $Root" }
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)) { Fail "Existing Python missing: $Python" }
if(@($PilotSeeds,$BenchmarkSeeds,$MaxSteps,$Train,$Structure,$Ensemble,$RgbTrainEpisodes,$MaxModelEvals) | Where-Object {$_ -lt 1}) { Fail 'All counts except VLMCalls must be positive.' }
if($VLMCalls -lt 0 -or $VLMCalls -gt 30) { Fail 'VLMCalls must be 0..30.' }
$Dependencies=@('validation_003\src','validation_004\src','validation_005\src',
    'validation_006\src','validation_007\src','validation_007b\src',
    'validation_008\src','validation_009\src')
foreach($relative in $Dependencies) {
    if(-not (Test-Path -LiteralPath (Join-Path $Root $relative) -PathType Container)) {
        Fail "Existing dependency is missing: $relative. Earlier patches must remain installed."
    }
}
$TempRoot=Join-Path $Root '.tmp'
$CacheRoot=Join-Path $Root '.cache'
foreach($p in @($TempRoot,$CacheRoot,(Join-Path $CacheRoot 'pip'),
   (Join-Path $CacheRoot 'huggingface'),(Join-Path $CacheRoot 'torch'),
   (Join-Path $CacheRoot 'matplotlib'))) {
   [void](New-Item -ItemType Directory -Force -Path $p)
}
$env:TEMP=$TempRoot
$env:TMP=$TempRoot
$env:TMPDIR=$TempRoot
$env:PIP_CACHE_DIR=Join-Path $CacheRoot 'pip'
$env:HF_HOME=Join-Path $CacheRoot 'huggingface'
$env:TORCH_HOME=Join-Path $CacheRoot 'torch'
$env:MPLCONFIGDIR=Join-Path $CacheRoot 'matplotlib'
$env:XDG_CACHE_HOME=$CacheRoot
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYGAME_HIDE_SUPPORT_PROMPT='1'

# Verify every ZIP entry name before extraction; ZIP is untrusted until checked.
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive=[IO.Compression.ZipFile]::OpenRead($ZipPath)
try {
    foreach($entry in $archive.Entries) {
        $path=$entry.FullName.Replace('\','/')
        if($path.StartsWith('/') -or $path.Contains('../') -or $path.Contains(':') -or
            $path.StartsWith('../') -or $path.Contains('//')) { Fail "Unsafe ZIP path: $path" }
    }
} finally { $archive.Dispose() }
$Stage=Join-Path $TempRoot ('bundle009b011-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Force -Path $Stage)
try {
    Write-Host '[BUNDLE/INSTALL] Expanding and verifying 009B + 010 + 011 (additive only)...'
    Expand-Archive -LiteralPath $ZipPath -DestinationPath $Stage -Force
    $MPath=Join-Path $Stage 'manifest.json'
    if(-not (Test-Path -LiteralPath $MPath)) { Fail 'ZIP manifest missing.' }
    $Manifest=Get-Content -LiteralPath $MPath -Raw|ConvertFrom-Json
    if([string]$Manifest.bundle -ne '009B+010+011') { Fail 'Wrong bundle manifest.' }
    $Installer=Join-Path $Stage 'Run-CausaVeri-009B-011.ps1'
    $InstallerHash=(Get-FileHash -LiteralPath $Installer -Algorithm SHA256).Hash.ToLowerInvariant()
    if($InstallerHash -ne [string]$Manifest.installer_sha256) { Fail 'Installer checksum mismatch.' }
    if(@($Manifest.files).Count -lt 9) { Fail 'Manifest file list is unexpectedly short.' }
    foreach($item in $Manifest.files) {
        $rel=[string]$item.path
        $safe=($rel.StartsWith('payload/validation_009b/',[StringComparison]::Ordinal) -or
               $rel.StartsWith('payload/validation_010/',[StringComparison]::Ordinal) -or
               $rel.StartsWith('payload/validation_011/',[StringComparison]::Ordinal))
        if(-not $safe -or $rel.Contains('..') -or [IO.Path]::IsPathRooted($rel)) { Fail "Unsafe payload path: $rel" }
        $file=Join-Path $Stage ($rel.Replace('/','\'))
        if(-not (Test-Path -LiteralPath $file -PathType Leaf)) { Fail "Missing payload file: $rel" }
        $actual=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
        if($actual -ne [string]$item.sha256) { Fail "File checksum mismatch: $rel" }
        $destination=Join-Path $Root ($rel.Substring(8).Replace('/','\'))
        if(Test-Path -LiteralPath $destination) {
            $existing=(Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant()
            if($existing -ne $actual) { Fail "Existing research code differs; won't overwrite: $destination" }
        }
    }
    foreach($item in $Manifest.files) {
        $rel=[string]$item.path
        $source=Join-Path $Stage ($rel.Replace('/','\'))
        $destination=Join-Path $Root ($rel.Substring(8).Replace('/','\'))
        if(-not (Test-Path -LiteralPath $destination)) {
            [void](New-Item -ItemType Directory -Force -Path (Split-Path $destination -Parent))
            Copy-Item -LiteralPath $source -Destination $destination
        }
    }
    Write-Host "[BUNDLE/INSTALL] $(@($Manifest.files).Count) source/doc/test files verified on G:."
} finally {
    if(Test-Path -LiteralPath $Stage) { Remove-Item -LiteralPath $Stage -Recurse -Force }
}

$Search=@('validation_011\src','validation_010\src','validation_009b\src',
    'validation_009\src','validation_008\src','validation_007b\src',
    'validation_007\src','validation_006\src','validation_005\src',
    'validation_004\src','validation_003\src') | ForEach-Object { Join-Path $Root $_ }
$PreviousPath=$env:PYTHONPATH
$env:PYTHONPATH=($Search -join ';')+$(if($PreviousPath){';'+$PreviousPath}else{''})
$RunName='bundle-'+(Get-Date -Format 'yyyyMMdd-HHmmss')
$Logs=Join-Path $Root 'validation_011\logs'
[void](New-Item -ItemType Directory -Force -Path $Logs)
try {
    Write-Host '[BUNDLE/CHECK] Verifying previously installed Python libraries ...'
    & $Python -c 'import numpy,sklearn,gymnasium,minigrid,requests,PIL'
    CheckExit 'Python dependency import'
    Write-Host '[BUNDLE/DEPS] Packages available; RGB and real MiniGrid smoke test follows.'
    foreach($Code in @('009b','010','011')) {
        $Tests=Join-Path $Root ('validation_'+$Code+'\tests')
        $TestLog=Join-Path $Logs ($RunName+'-'+$Code+'-tests.log')
        Write-Host "[BUNDLE/TEST] Stage $Code tests ..."
        $ErrorActionPreference='Continue'
        try {
            & $Python -m unittest discover -s $Tests -v 2>&1 | Tee-Object -FilePath $TestLog
            $TestExit=$LASTEXITCODE
        } finally { $ErrorActionPreference='Stop' }
        if($TestExit -ne 0) { Fail "Stage $Code tests failed ($TestExit); log: $TestLog" }
    }
    $ResearchLog=Join-Path $Logs ($RunName+'-research.log')
    Write-Host '[BUNDLE/RUN] Sequential real MiniGrid stages 009B, 010, 011 ...'
    $ErrorActionPreference='Continue'
    try {
        & $Python -u -m causaveri_bench011.bundle `
            --root $Root --run-name $RunName `
            --pilot-seeds $PilotSeeds --benchmark-seeds $BenchmarkSeeds `
            --max-steps $MaxSteps --train $Train --structure $Structure `
            --ensemble $Ensemble --rgb-train-episodes $RgbTrainEpisodes `
            --max-model-evals $MaxModelEvals --vlm-calls $VLMCalls 2>&1 |
            Tee-Object -FilePath $ResearchLog
        $ResearchExit=$LASTEXITCODE
    } finally { $ErrorActionPreference='Stop' }
    if($ResearchExit -ne 0) { Fail "Research run failed ($ResearchExit); log: $ResearchLog" }
    $Results011=Join-Path $Root ('validation_011\runs\'+$RunName)
    $Status=Join-Path $Results011 'BUNDLE_STATUS.json'
    if(-not (Test-Path -LiteralPath $Status)) { Fail 'Final bundle status missing.' }
    $State=Get-Content -LiteralPath $Status -Raw|ConvertFrom-Json
    if(-not $State.completed) { Fail 'Research status does not report completion.' }
    Write-Host "[BUNDLE/COMPLETE] Patch 009B report: $Root\validation_009b\runs\$RunName\REPAIR009B_REPORT.md"
    Write-Host "[BUNDLE/COMPLETE] Patch 010 report:  $Root\validation_010\runs\$RunName\INTEGRATION010_REPORT.md"
    Write-Host "[BUNDLE/COMPLETE] Patch 011 report:  $Results011\BENCHMARK011_REPORT.md"
    Write-Host "[BUNDLE/COMPLETE] Final status:      $Status"
    Write-Host '[BUNDLE/NOTE] No journal publication claim or identified SCM is implied.'
} finally { $env:PYTHONPATH=$PreviousPath }

param(
 [Parameter(Mandatory=$true)][string]$ZipPath,
 [Parameter(Mandatory=$true)][string]$ProjectDir,
 [int]$Repeats=6,
 [int]$Seeds=60,
 [int]$Train=1500,
 [int]$ScreenTrials=900,
 [int]$Budget=40,
 [int]$Bootstrap=700,
 [double]$Rate=0.38,
 [int]$BabyAISeeds=4,
 [int]$BabyAITrainSeeds=5,
 [int]$BabyAIMaxSteps=600,
 [int]$RGBTrainEpisodes=14,
 [double]$RiskThreshold=0.55
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Fail([string]$Message){throw "[014/STOP] $Message"}
function CheckExit([string]$Activity){
    if($LASTEXITCODE -ne 0){Fail "$Activity failed (exit $LASTEXITCODE)"}
}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){Fail 'Project must live under G:\.'}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Fail "Project not found: $Root"}
if(-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)){Fail "ZIP not found: $ZipPath"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Fail "Existing Python not found: $Python"}
if($Repeats -lt 2 -or $Repeats -gt 100 -or $Seeds -lt 5 -or $Seeds -gt 5000 -or
  $Train -lt 100 -or $Train -gt 250000 -or $ScreenTrials -lt 100 -or $ScreenTrials -gt 50000 -or
  $Budget -lt 1 -or $Budget -gt 500 -or $Bootstrap -lt 100 -or $Bootstrap -gt 20000 -or
  $Rate -le 0 -or $Rate -gt 1 -or $BabyAISeeds -lt 0 -or $BabyAISeeds -gt 80 -or
  $BabyAITrainSeeds -lt 1 -or $BabyAITrainSeeds -gt 100 -or
  $BabyAIMaxSteps -lt 30 -or $BabyAIMaxSteps -gt 2000 -or
  $RGBTrainEpisodes -lt 2 -or $RGBTrainEpisodes -gt 100 -or
  $RiskThreshold -le 0 -or $RiskThreshold -ge 1){Fail 'Invalid research parameters'}
$Needed=@('validation_013\src','validation_013b\src','validation_011b\src',
  'validation_011\src','validation_010\src','validation_009b\src',
  'validation_009\src','validation_008\src','validation_007b\src',
  'validation_007\src','validation_006\src','validation_005\src',
  'validation_004\src','validation_003\src')
foreach($Rel in $Needed){
    if(-not (Test-Path -LiteralPath (Join-Path $Root $Rel) -PathType Container)){
        Fail "Previous installed source missing: $Rel"
    }
}
$TempDir=Join-Path $Root '.tmp'
$CacheDir=Join-Path $Root '.cache'
foreach($Dir in @($TempDir,$CacheDir,(Join-Path $CacheDir 'pip'),
            (Join-Path $CacheDir 'huggingface'),(Join-Path $CacheDir 'torch'))){
    [void](New-Item -ItemType Directory -Path $Dir -Force)
}
$env:TEMP=$TempDir;$env:TMP=$TempDir;$env:TMPDIR=$TempDir
$env:HF_HOME=Join-Path $CacheDir 'huggingface'
$env:TORCH_HOME=Join-Path $CacheDir 'torch'
$env:PIP_CACHE_DIR=Join-Path $CacheDir 'pip'
$env:XDG_CACHE_HOME=$CacheDir
$env:PYTHONDONTWRITEBYTECODE='1';$env:PYTHONUTF8='1';$env:PYGAME_HIDE_SUPPORT_PROMPT='1'

# Reject unsafe paths before ZipFile.ExtractToDirectory/Expand-Archive.
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($ZipPath)
try{
    foreach($Entry in $Archive.Entries){
        $Name=$Entry.FullName.Replace('\','/')
        $Segments=$Name.Split('/')
        if($Name.StartsWith('/') -or $Name.Contains(':') -or $Name.Contains('//') -or
           $Segments -contains '..' -or $Segments -contains '.' -or $Name.StartsWith('~')){
            Fail "Unsafe archive entry: $Name"
        }
    }
}finally{$Archive.Dispose()}

$Stage=Join-Path $TempDir ('causaveri014-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $Stage -Force)
try{
    Write-Host '[014/INSTALL] Verifying ZIP manifest and research source checksums...'
    Expand-Archive -LiteralPath $ZipPath -DestinationPath $Stage -Force
    $ManifestPath=Join-Path $Stage 'manifest.json'
    if(-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)){Fail 'manifest.json missing'}
    $Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
    if([string]$Manifest.patch -ne '014'){Fail 'Wrong patch manifest'}
    $Bundled=Join-Path $Stage 'Run-CausaVeri-Adapt014.ps1'
    $Sha=(Get-FileHash -LiteralPath $Bundled -Algorithm SHA256).Hash.ToLowerInvariant()
    if($Sha -ne [string]$Manifest.installer_sha256){Fail 'Installer SHA-256 mismatch'}
    if(@($Manifest.files).Count -lt 5){Fail 'Manifest missing research files'}
    foreach($Item in $Manifest.files){
        $Rel=[string]$Item.path
        if(-not $Rel.StartsWith('payload/validation_014/',[StringComparison]::Ordinal) -or
           $Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)){
           Fail "Unsafe manifest destination: $Rel"
        }
        $Src=Join-Path $Stage ($Rel.Replace('/','\'))
        if(-not (Test-Path -LiteralPath $Src -PathType Leaf)){Fail "Archive file missing: $Rel"}
        $Check=(Get-FileHash -LiteralPath $Src -Algorithm SHA256).Hash.ToLowerInvariant()
        if($Check -ne [string]$Item.sha256){Fail "Research file SHA-256 mismatch: $Rel"}
        $Dest=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
        if(Test-Path -LiteralPath $Dest){
            $Existing=(Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant()
            if($Existing -ne $Check){Fail "Refusing to overwrite preexisting modified file: $Dest"}
        }
    }
    foreach($Item in $Manifest.files){
        $Rel=[string]$Item.path
        $Dest=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
        if(-not (Test-Path -LiteralPath $Dest)){
            [void](New-Item -ItemType Directory -Path (Split-Path $Dest -Parent) -Force)
            Copy-Item -LiteralPath (Join-Path $Stage ($Rel.Replace('/','\'))) -Destination $Dest
        }
    }
    Write-Host "[014/INSTALL] Verified and installed $(@($Manifest.files).Count) source/test/doc files. Earlier patches unchanged."
}finally{
    if(Test-Path -LiteralPath $Stage){Remove-Item -LiteralPath $Stage -Force -Recurse}
}

$OldPythonPath=$env:PYTHONPATH
$AllSources=@('validation_014\src')+$Needed
$SourceDirs=$AllSources | ForEach-Object {Join-Path $Root $_}
$env:PYTHONPATH=($SourceDirs -join ';')+$(if($OldPythonPath){';'+$OldPythonPath}else{''})
$RunName='adapt-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+([guid]::NewGuid().ToString('N').Substring(0,5))
$Out=Join-Path $Root ('validation_014\runs\'+$RunName)
$LogDir=Join-Path $Root 'validation_014\logs'
[void](New-Item -ItemType Directory -Path $LogDir -Force)
$Transcript=Join-Path $LogDir ($RunName+'.txt')
$Transcripting=$false
try{
    Start-Transcript -Path $Transcript -Force | Out-Null
    $Transcripting=$true
    Write-Host '[014/DEPS] Checking installed local libraries...'
    & $Python -c 'import gymnasium,minigrid,numpy,sklearn,PIL'
    CheckExit 'Existing Python dependency check'
    Write-Host '[014/TEST] Running 14 new mechanism adapter unit tests...'
    $ErrorActionPreference='Continue'
    try{
        & $Python -m unittest discover -s (Join-Path $Root 'validation_014\tests') -v
        $TestExit=$LASTEXITCODE
    }finally{$ErrorActionPreference='Stop'}
    if($TestExit -ne 0){Fail "New tests failed (exit $TestExit)"}
    Write-Host '[014/TEST] Running Patch 013B and 011B regression tests...'
    foreach($Tests in @('validation_013b\tests','validation_011b\tests')){
        $ErrorActionPreference='Continue'
        try{
            & $Python -m unittest discover -s (Join-Path $Root $Tests) -q
            $RegressionExit=$LASTEXITCODE
        }finally{$ErrorActionPreference='Stop'}
        if($RegressionExit -ne 0){Fail "Regression tests failed in $Tests (exit $RegressionExit)"}
    }
    Write-Host "[014/RUN] Starting synthetic matched experiment and actual BabyAI integration: $RunName"
    $ErrorActionPreference='Continue'
    try{
        & $Python -u -m causaveri_adapt014.pipeline `
          --root $Root --run-name $RunName `
          --repeats $Repeats --seeds $Seeds --train $Train `
          --screen-trials $ScreenTrials --budget $Budget --bootstrap $Bootstrap `
          --rate $Rate --babyai-seeds $BabyAISeeds --babyai-train-seeds $BabyAITrainSeeds `
          --babyai-max-steps $BabyAIMaxSteps --rgb-train-episodes $RGBTrainEpisodes `
          --risk-threshold $RiskThreshold
        $RunExit=$LASTEXITCODE
    }finally{$ErrorActionPreference='Stop'}
    if($RunExit -ne 0){Fail "Patch014 research pipeline failed (exit $RunExit); partial results remain in $Out"}
    $StatusFile=Join-Path $Out 'PATCH014_STATUS.json'
    if(-not (Test-Path -LiteralPath $StatusFile -PathType Leaf)){Fail 'Status file missing'}
    $Status=Get-Content -LiteralPath $StatusFile -Raw | ConvertFrom-Json
    if(-not $Status.completed -or -not $Status.synthetic_completed){Fail 'Study did not complete'}
    if($BabyAISeeds -gt 0 -and -not $Status.babyai_transfer_completed){Fail 'BabyAI transfer not completed'}
    Write-Host "[014/COMPLETE] Report: $(Join-Path $Out 'PATCH014_REPORT.md')"
    Write-Host "[014/COMPLETE] Status: $StatusFile"
    Write-Host "[014/COMPLETE] Session transcript: $Transcript"
    Write-Host '[014/NOTICE] Results remain exploratory and do not establish Q1 submission readiness.'
}finally{
    if($Transcripting){Stop-Transcript | Out-Null}
    $env:PYTHONPATH=$OldPythonPath
}

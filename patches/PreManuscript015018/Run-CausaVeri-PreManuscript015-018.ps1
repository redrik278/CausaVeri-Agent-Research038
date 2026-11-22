param(
 [Parameter(Mandatory=$true)][string]$ZipPath,
 [Parameter(Mandatory=$true)][string]$ProjectDir,
 [int]$Repeats=5,
 [int]$Seeds=24,
 [int]$TrainPerCell=35,
 [int]$Budget=75,
 [int]$Bootstrap=600,
 [double]$Rate=0.38,
 [int]$BabyAISeeds=6,
 [int]$BabyAITrainSeeds=7,
 [int]$RGBTrainEpisodes=16,
 [int]$BabyAIMaxSteps=600
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Fail([string]$Message){ throw "[PREPUB/STOP] $Message" }
function CheckExit([string]$Activity){
    if($LASTEXITCODE -ne 0){Fail "$Activity failed (exit $LASTEXITCODE)"}
}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){Fail 'ProjectDir must be under G:\'}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Fail "Existing project missing: $Root"}
$ZipFull=[IO.Path]::GetFullPath($ZipPath)
if(-not $ZipFull.StartsWith('F:\Downloads\',[StringComparison]::OrdinalIgnoreCase)){Fail 'Keep ZIP under F:\Downloads'}
if(-not (Test-Path -LiteralPath $ZipFull -PathType Leaf)){Fail "ZIP missing: $ZipFull"}
if($Repeats -lt 2 -or $Repeats -gt 100 -or $Seeds -lt 2 -or $Seeds -gt 2000 -or
 $TrainPerCell -lt 3 -or $TrainPerCell -gt 100000 -or $Budget -lt 30 -or $Budget -gt 500 -or
 $Bootstrap -lt 100 -or $Bootstrap -gt 20000 -or $Rate -le 0 -or $Rate -gt 1 -or
 $BabyAISeeds -lt 0 -or $BabyAISeeds -gt 200 -or $BabyAITrainSeeds -lt 1 -or
 $BabyAITrainSeeds -gt 200 -or $RGBTrainEpisodes -lt 2 -or $RGBTrainEpisodes -gt 200 -or
 $BabyAIMaxSteps -lt 60 -or $BabyAIMaxSteps -gt 2000){Fail 'Invalid research parameters'}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Fail "Existing Python venv missing: $Python"}
$Needed=@('validation_014\src','validation_011b\src','validation_010\src',
 'validation_009b\src','validation_009\src','validation_008\src','validation_007b\src',
 'validation_007\src','validation_006\src','validation_005\src',
 'validation_004\src','validation_003\src')
foreach($N in $Needed){
 if(-not (Test-Path -LiteralPath (Join-Path $Root $N) -PathType Container)){
    Fail "Required previous patch missing: $N"
 }
}
$TempDir=Join-Path $Root '.tmp'
$CacheDir=Join-Path $Root '.cache'
foreach($D in @($TempDir,$CacheDir,(Join-Path $CacheDir 'pip'),
 (Join-Path $CacheDir 'huggingface'),(Join-Path $CacheDir 'torch'),
 (Join-Path $CacheDir 'matplotlib'))){[void](New-Item -ItemType Directory -Force -Path $D)}
$env:TEMP=$TempDir;$env:TMP=$TempDir;$env:TMPDIR=$TempDir
$env:HF_HOME=Join-Path $CacheDir 'huggingface'
$env:TORCH_HOME=Join-Path $CacheDir 'torch'
$env:PIP_CACHE_DIR=Join-Path $CacheDir 'pip'
$env:XDG_CACHE_HOME=$CacheDir
$env:MPLCONFIGDIR=Join-Path $CacheDir 'matplotlib'
$env:PYTHONDONTWRITEBYTECODE='1';$env:PYTHONUTF8='1'
$env:PYGAME_HIDE_SUPPORT_PROMPT='1'

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($ZipFull)
try {
 foreach($Entry in $Archive.Entries){
  $Name=$Entry.FullName.Replace('\','/')
  $Segments=$Name.Split('/')
  if($Name.StartsWith('/') -or $Name.Contains(':') -or $Name.Contains('//') -or
     $Segments -contains '..' -or $Segments -contains '.' -or $Name.StartsWith('~')){
      Fail "Unsafe ZIP entry: $Name"
  }
 }
} finally {$Archive.Dispose()}
$Stage=Join-Path $TempDir ('prepub-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $Stage -Force)
try {
 Write-Host '[PREPUB/INSTALL] Extracting and verifying all source files...'
 Expand-Archive -LiteralPath $ZipFull -DestinationPath $Stage -Force
 $Mf=Get-Content -LiteralPath (Join-Path $Stage 'manifest.json') -Raw | ConvertFrom-Json
 if([string]$Mf.bundle -ne '015-018'){Fail 'Bundle manifest identifier mismatch'}
 $Script=Join-Path $Stage 'Run-CausaVeri-PreManuscript015-018.ps1'
 $ScriptHash=(Get-FileHash -LiteralPath $Script -Algorithm SHA256).Hash.ToLowerInvariant()
 if($ScriptHash -ne [string]$Mf.installer_sha256){Fail 'Installer SHA-256 mismatch'}
 if(@($Mf.files).Count -lt 8){Fail 'Research manifest incomplete'}
 foreach($Item in $Mf.files){
    $Rel=[string]$Item.path
    if(-not $Rel.StartsWith('payload/validation_0',[StringComparison]::Ordinal) -or
       $Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)){
       Fail "Unsafe destination in manifest: $Rel"
    }
    $Parts=$Rel.Split('/')
    if($Parts[1] -notin @('validation_015','validation_016','validation_017','validation_018')){
       Fail "Unexpected research stage: $Rel"
    }
    $Src=Join-Path $Stage ($Rel.Replace('/','\'))
    if(-not (Test-Path -LiteralPath $Src -PathType Leaf)){Fail "Missing archive payload: $Rel"}
    $Hash=(Get-FileHash -LiteralPath $Src -Algorithm SHA256).Hash.ToLowerInvariant()
    if($Hash -ne [string]$Item.sha256){Fail "Checksum mismatch for payload: $Rel"}
    $Dest=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
    if(Test-Path -LiteralPath $Dest){
        $OldHash=(Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant()
        if($OldHash -ne $Hash){Fail "Refusing to replace preexisting file: $Dest"}
    }
 }
 foreach($Item in $Mf.files){
    $Rel=[string]$Item.path
    $Dest=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
    if(-not (Test-Path -LiteralPath $Dest)){
      [void](New-Item -ItemType Directory -Path (Split-Path $Dest -Parent) -Force)
      Copy-Item -LiteralPath (Join-Path $Stage ($Rel.Replace('/','\'))) -Destination $Dest
    }
 }
 Write-Host "[PREPUB/INSTALL] Verified $(@($Mf.files).Count) code/test/protocol files, all additive."
} finally {
 if(Test-Path -LiteralPath $Stage){Remove-Item -LiteralPath $Stage -Recurse -Force}
}
$OldPythonPath=$env:PYTHONPATH
$AllSources=@('validation_015\src') + $Needed
$SourceDirs=@($AllSources | ForEach-Object {Join-Path $Root $_})
$env:PYTHONPATH=($SourceDirs -join ';')+$(if($OldPythonPath){';'+$OldPythonPath}else{''})
$RunName='prepub-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+([guid]::NewGuid().ToString('N').Substring(0,5))
$LogDir=Join-Path $Root 'validation_018\logs'
[void](New-Item -ItemType Directory -Path $LogDir -Force)
$Log=Join-Path $LogDir ($RunName+'.txt')
$HasTranscript=$false
try {
 Start-Transcript -Path $Log -Force | Out-Null
 $HasTranscript=$true
 Write-Host '[PREPUB/DEPS] Checking existing local libraries (no pip installs, no downloads)...'
 & $Python -c 'import gymnasium,minigrid,numpy,sklearn,PIL'
 CheckExit 'Dependency check'
 Write-Host '[PREPUB/TEST] Running new code tests and live MiniGrid smoke test...'
 $ErrorActionPreference='Continue'
 try{
    & $Python -m unittest discover -s (Join-Path $Root 'validation_015\tests') -v
    $TestExit=$LASTEXITCODE
 }finally{$ErrorActionPreference='Stop'}
 if($TestExit -ne 0){Fail "New unit tests failed (exit $TestExit)"}
 Write-Host '[PREPUB/RUN] Starting 015--018 end-to-end MiniGrid and BabyAI research...'
 $ErrorActionPreference='Continue'
 try {
    & $Python -u -m causaveri_prepub.runner `
      --project-root $Root --run-id $RunName --engine minigrid `
      --repeats $Repeats --seeds $Seeds `
      --train-per-cell $TrainPerCell --budget $Budget `
      --bootstrap $Bootstrap --rate $Rate `
      --babyai-seeds $BabyAISeeds --babyai-train-seeds $BabyAITrainSeeds `
      --rgb-train $RGBTrainEpisodes --babyai-maxsteps $BabyAIMaxSteps
    $ResearchExit=$LASTEXITCODE
 }finally{$ErrorActionPreference='Stop'}
 if($ResearchExit -ne 0){Fail "Research pipeline failed (exit $ResearchExit)"}
 $StatusPath=Join-Path $Root ('validation_018\runs\'+$RunName+'\PRESUBMISSION018_STATUS.json')
 if(-not (Test-Path -LiteralPath $StatusPath)){Fail 'Final evidence status missing'}
 $Final=Get-Content -LiteralPath $StatusPath -Raw | ConvertFrom-Json
 if(-not $Final.completed){Fail 'Pre-manuscript audit incomplete'}
 if($BabyAISeeds -gt 0 -and -not $Final.conditions.babyai_continuity_completed){
    Fail 'BabyAI continuity stage incomplete. Other results preserved; inspect TRANSFER016_REPORT.md.'
 }
 Write-Host "[PREPUB/COMPLETE] Audit report: $(Join-Path $Root ('validation_018\runs\'+$RunName+'\PRESUBMISSION018_REPORT.md'))"
 Write-Host "[PREPUB/COMPLETE] Stage 015 report: $(Join-Path $Root ('validation_015\runs\'+$RunName+'\MECHANISM015_REPORT.md'))"
 Write-Host "[PREPUB/COMPLETE] Stage 016 report: $(Join-Path $Root ('validation_016\runs\'+$RunName+'\TRANSFER016_REPORT.md'))"
 Write-Host "[PREPUB/COMPLETE] Stage 017 report: $(Join-Path $Root ('validation_017\runs\'+$RunName+'\BASELINES017_REPORT.md'))"
 Write-Host "[PREPUB/COMPLETE] Transcript: $Log"
 Write-Host '[PREPUB/NOTICE] No manuscript generated. No Q1 acceptance or causal-superiority claim made.'
} finally {
 if($HasTranscript){Stop-Transcript | Out-Null}
 $env:PYTHONPATH=$OldPythonPath
}

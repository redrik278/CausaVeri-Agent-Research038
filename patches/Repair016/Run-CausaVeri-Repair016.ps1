param(
  [Parameter(Mandatory=$true)][string]$ZipPath,
  [Parameter(Mandatory=$true)][string]$ProjectDir,
  [Parameter(Mandatory=$true)][string]$SourceRunId,
  [int]$BabyAISeeds=6,
  [int]$BabyAITrainSeeds=7,
  [int]$RGBTrainEpisodes=16,
  [int]$BabyAIMaxSteps=600,
  [double]$Rate=0.38
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Fail([string]$Message){throw "[016/REPAIR/STOP] $Message"}
function CheckExit([string]$Message){if($LASTEXITCODE -ne 0){Fail "$Message (exit $LASTEXITCODE)"}}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$ZipFull=[IO.Path]::GetFullPath($ZipPath)
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){Fail 'Project must be on G: drive'}
if(-not $ZipFull.StartsWith('F:\Downloads\',[StringComparison]::OrdinalIgnoreCase)){Fail 'ZIP must be under F:\Downloads'}
if(-not (Test-Path -LiteralPath $ZipFull -PathType Leaf)){Fail "Missing ZIP: $ZipFull"}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Fail "Missing project: $Root"}
if($SourceRunId -notmatch '^[A-Za-z0-9_-]{3,100}$'){Fail 'Invalid source run ID'}
if($BabyAISeeds -lt 1 -or $BabyAISeeds -gt 200 -or $BabyAITrainSeeds -lt 1 -or $BabyAITrainSeeds -gt 200 -or
   $RGBTrainEpisodes -lt 2 -or $RGBTrainEpisodes -gt 200 -or $BabyAIMaxSteps -lt 60 -or $BabyAIMaxSteps -gt 2000 -or
   $Rate -le 0 -or $Rate -gt 1){Fail 'Invalid experimental parameters'}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Fail 'Existing Python environment missing'}
$Sources=@('validation_016\recovery_src','validation_015\src','validation_014\src',
    'validation_013\src','validation_013b\src','validation_011b\src','validation_010\src',
    'validation_009b\src','validation_009\src','validation_008\src','validation_007b\src',
    'validation_007\src','validation_006\src','validation_005\src','validation_004\src','validation_003\src')
foreach($S in @($Sources | Where-Object { $_ -ne 'validation_016\recovery_src' })) {
  if(-not (Test-Path -LiteralPath (Join-Path $Root $S) -PathType Container)){
    Fail "Missing required previously installed source folder: $S"
}}
$Tmp=Join-Path $Root '.tmp'
$Cache=Join-Path $Root '.cache'
foreach($D in @($Tmp,$Cache,(Join-Path $Cache 'pip'),(Join-Path $Cache 'huggingface'))){
  [void](New-Item -ItemType Directory -Force -Path $D)
}
$env:TEMP=$Tmp; $env:TMP=$Tmp; $env:TMPDIR=$Tmp
$env:XDG_CACHE_HOME=$Cache; $env:PIP_CACHE_DIR=Join-Path $Cache 'pip'
$env:HF_HOME=Join-Path $Cache 'huggingface'
$env:PYTHONDONTWRITEBYTECODE='1';$env:PYTHONUTF8='1'
$env:PYGAME_HIDE_SUPPORT_PROMPT='1'
$Stage=Join-Path $Tmp ('recovery016-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Force -Path $Stage)
try {
  Write-Host '[016/REPAIR] Validating ZIP and preserving installed research modules...'
  Add-Type -AssemblyName System.IO.Compression
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $Arc=[IO.Compression.ZipFile]::OpenRead($ZipFull)
  try{
    foreach($E in $Arc.Entries){
      $P=$E.FullName.Replace('\','/')
      $Seg=$P.Split('/')
      if($P.StartsWith('/') -or $P.Contains(':') -or $P.Contains('//') -or $Seg -contains '..' -or $Seg -contains '.'){
        Fail "Unsafe archive entry: $P"
      }
    }
  }finally{$Arc.Dispose()}
  Expand-Archive -LiteralPath $ZipFull -DestinationPath $Stage -Force
  $Mf=Get-Content -LiteralPath (Join-Path $Stage 'manifest.json') -Raw | ConvertFrom-Json
  if([string]$Mf.patch -ne '016-recovery'){Fail 'Incorrect patch manifest'}
  $Installed=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()
  $Recorded=(Get-FileHash -LiteralPath (Join-Path $Stage 'Run-CausaVeri-Repair016.ps1') -Algorithm SHA256).Hash.ToLowerInvariant()
  if($Installed -ne [string]$Mf.installer_sha256 -or $Recorded -ne [string]$Mf.installer_sha256){
    Fail 'Installer checksum mismatch'
  }
  foreach($Item in $Mf.files){
    $Rel=[string]$Item.path
    if(-not $Rel.StartsWith('payload/validation_016/recovery_', [StringComparison]::Ordinal) -or
       $Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)){
       Fail "Unexpected payload destination: $Rel"
    }
    $P=Join-Path $Stage ($Rel.Replace('/','\'))
    if(-not (Test-Path -LiteralPath $P -PathType Leaf)){Fail "Missing file: $Rel"}
    $Hash=(Get-FileHash -LiteralPath $P -Algorithm SHA256).Hash.ToLowerInvariant()
    if($Hash -ne [string]$Item.sha256){Fail "Payload integrity failure: $Rel"}
    $Dest=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
    if(Test-Path -LiteralPath $Dest){
      if((Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Hash){
        Fail "Refusing to modify existing source file: $Dest"
      }
    }
  }
  foreach($Item in $Mf.files){
    $Rel=[string]$Item.path
    $Dest=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
    if(-not (Test-Path -LiteralPath $Dest)){
      [void](New-Item -ItemType Directory -Force -Path (Split-Path $Dest -Parent))
      Copy-Item -LiteralPath (Join-Path $Stage ($Rel.Replace('/','\'))) -Destination $Dest
    }
  }
  Write-Host "[016/REPAIR] Verified $(@($Mf.files).Count) additive source and test files."
} finally {
  if(Test-Path -LiteralPath $Stage){Remove-Item -LiteralPath $Stage -Recurse -Force}
}
$OldPath=$env:PYTHONPATH
$env:PYTHONPATH=(@($Sources | ForEach-Object { Join-Path $Root $_ }) -join ';') + $(if($OldPath){';'+$OldPath}else{''})
$LogDir=Join-Path $Root 'validation_016\recovery_logs'
[void](New-Item -ItemType Directory -Force -Path $LogDir)
$Log=Join-Path $LogDir ('repair-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.txt')
$Transcribed=$false
try {
  Start-Transcript -Path $Log -Force | Out-Null
  $Transcribed=$true
  Write-Host '[016/REPAIR] Testing exact missing imports...'
  & $Python -c 'import causaveri_decision013,causaveri_adapt014,causaveri_prepub'
  CheckExit 'Missing dependency module import'
  Write-Host '[016/REPAIR] Running recovery-specific unit tests...'
  $ErrorActionPreference='Continue'
  try{
    & $Python -m unittest discover -s (Join-Path $Root 'validation_016\recovery_tests') -v
    $TestExit=$LASTEXITCODE
  }finally{$ErrorActionPreference='Stop'}
  if($TestExit -ne 0){Fail "Recovery unit tests failed (exit $TestExit)"}
  Write-Host '[016/REPAIR] Running Stage 016 only; prior 015/017/018 reports will NOT be overwritten.'
  $ErrorActionPreference='Continue'
  try {
    & $Python -u -m causaveri_repair016.recover `
      --project-root $Root --source-run-id $SourceRunId `
      --seeds $BabyAISeeds --train-seeds $BabyAITrainSeeds `
      --rgb-train $RGBTrainEpisodes --maxsteps $BabyAIMaxSteps --rate $Rate
    $RunExit=$LASTEXITCODE
  }finally{$ErrorActionPreference='Stop'}
  if($RunExit -ne 0){Fail "Stage 016 recovery failed (exit $RunExit)"}
  Write-Host "[016/REPAIR/COMPLETE] Log: $Log"
  Write-Host '[016/REPAIR/NOTICE] Original 018 no-go causal-superiority verdict unchanged.'
}finally{
  if($Transcribed){Stop-Transcript | Out-Null}
  $env:PYTHONPATH=$OldPath
}

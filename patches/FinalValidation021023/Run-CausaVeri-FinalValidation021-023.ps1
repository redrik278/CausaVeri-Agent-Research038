param(
 [Parameter(Mandatory=$true)][string]$ZipPath,
 [Parameter(Mandatory=$true)][string]$ProjectDir,
 [int]$Repeats=5,
 [int]$Seeds=12,
 [int]$TrainEpisodes=32,
 [int]$BabyAISeeds=5,
 [int]$Budget=110,
 [int]$Bootstrap=700,
 [double]$Rate=0.55,
 [int]$Traces=1
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
function Fail([string]$msg){throw "[FINAL021-023/STOP] $msg"}
if($Repeats -lt 3 -or $Repeats -gt 50 -or $Seeds -lt 1 -or $Seeds -gt 300 -or
   $TrainEpisodes -lt 2 -or $TrainEpisodes -gt 500 -or $BabyAISeeds -lt 1 -or
   $BabyAISeeds -gt 100 -or $Budget -lt 35 -or $Budget -gt 500 -or
   $Bootstrap -lt 100 -or $Bootstrap -gt 10000 -or $Rate -le 0 -or $Rate -gt 1 -or
   $Traces -lt 0 -or $Traces -gt 30){Fail 'Invalid experiment parameters'}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$Zip=[IO.Path]::GetFullPath($ZipPath)
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){Fail 'Project must be under G:\'}
if(-not $Zip.StartsWith('F:\Downloads\',[StringComparison]::OrdinalIgnoreCase)){Fail 'ZIP must be in F:\Downloads'}
if(-not (Test-Path -LiteralPath $Zip -PathType Leaf)){Fail "Cannot locate ZIP: $Zip"}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Fail "Cannot locate project: $Root"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Fail "Python venv missing: $Python"}
$Tmp=Join-Path $Root '.tmp'
$Cache=Join-Path $Root '.cache'
foreach($x in @($Tmp,$Cache,(Join-Path $Cache 'pip'),(Join-Path $Cache 'torch'),
 (Join-Path $Cache 'huggingface'),(Join-Path $Cache 'matplotlib'))){
 [void](New-Item -ItemType Directory -Force -Path $x)
}
$env:TEMP=$Tmp;$env:TMP=$Tmp;$env:TMPDIR=$Tmp;$env:HF_HOME=Join-Path $Cache 'huggingface'
$env:TORCH_HOME=Join-Path $Cache 'torch';$env:PIP_CACHE_DIR=Join-Path $Cache 'pip'
$env:XDG_CACHE_HOME=$Cache;$env:MPLCONFIGDIR=Join-Path $Cache 'matplotlib'
$env:PYTHONDONTWRITEBYTECODE='1';$env:PYTHONUTF8='1'
$env:PYGAME_HIDE_SUPPORT_PROMPT='1'

# Reject zip-slip/unsafe paths before ExtractToDirectory/Expand-Archive.
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($Zip)
try {
 foreach($entry in $Archive.Entries){
  $n=$entry.FullName.Replace('\','/')
  $parts=$n.Split('/')
  if($n.StartsWith('/') -or $n.Contains(':') -or $n.Contains('//') -or
    $parts -contains '..' -or $parts -contains '.' -or $n.StartsWith('~')){
    Fail "Unsafe ZIP entry: $n"
  }
 }
} finally {$Archive.Dispose()}
$Stage=Join-Path $Tmp ('finalval-stage-'+([guid]::NewGuid().ToString('N')))
[void](New-Item -ItemType Directory -Force -Path $Stage)
try {
 Expand-Archive -LiteralPath $Zip -DestinationPath $Stage -Force
 $ManifestPath=Join-Path $Stage 'manifest.json'
 if(-not (Test-Path -LiteralPath $ManifestPath)){Fail 'manifest.json missing'}
 $Mf=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
 if([string]$Mf.patch -ne '021-023'){Fail 'Wrong research ZIP'}
 $ThisScript=Join-Path $Stage 'Run-CausaVeri-FinalValidation021-023.ps1'
 $LocalHash=(Get-FileHash -LiteralPath $ThisScript -Algorithm SHA256).Hash.ToLowerInvariant()
 if($LocalHash -ne [string]$Mf.installer_sha256){Fail 'Installer checksum verification failed'}
 if(@($Mf.files).Count -lt 7){Fail 'Incomplete file manifest'}
 foreach($item in $Mf.files){
  $rel=[string]$item.path
  if(-not $rel.StartsWith('payload/validation_021/',[StringComparison]::Ordinal) -or
      $rel.Contains('..') -or $rel.Contains(':') -or [IO.Path]::IsPathRooted($rel)){
      Fail "Unsafe payload path: $rel"
  }
  $src=Join-Path $Stage $rel.Replace('/','\')
  if(-not (Test-Path -LiteralPath $src -PathType Leaf)){Fail "Payload missing: $rel"}
  $digest=(Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant()
  if($digest -ne [string]$item.sha256){Fail "Checksum mismatch: $rel"}
  $dest=Join-Path $Root $rel.Substring(8).Replace('/','\')
  if(Test-Path -LiteralPath $dest){
    $old=(Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant()
    if($old -ne $digest){Fail "Refusing to overwrite preexisting file: $dest"}
  }
 }
 foreach($item in $Mf.files){
  $rel=[string]$item.path
  $dest=Join-Path $Root $rel.Substring(8).Replace('/','\')
  if(-not (Test-Path -LiteralPath $dest)){
    [void](New-Item -ItemType Directory -Force -Path (Split-Path $dest -Parent))
    Copy-Item -LiteralPath (Join-Path $Stage $rel.Replace('/','\')) -Destination $dest
  }
 }
 Write-Host "[FINAL/INSTALL] SHA256-verified all $(@($Mf.files).Count) additive files."
} finally {
 if(Test-Path -LiteralPath $Stage){Remove-Item -LiteralPath $Stage -Recurse -Force}
}

$OldPath=$env:PYTHONPATH
$src=Join-Path $Root 'validation_021\src'
$vendor=Join-Path $Root 'validation_021\vendor'
$env:PYTHONPATH=$src+';'+$vendor+$(if($OldPath){';'+$OldPath}else{''})
$RunName='finalval-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+([guid]::NewGuid().ToString('N').Substring(0,8))
$LogDir=Join-Path $Root 'validation_021\logs'
[void](New-Item -ItemType Directory -Force -Path $LogDir)
$LogFile=Join-Path $LogDir ($RunName+'.txt')
$TranscriptStarted=$false
try {
 Start-Transcript -Path $LogFile -Force | Out-Null
 $TranscriptStarted=$true
 Write-Host '[FINAL/DEPS] Checking installed MiniGrid/Gymnasium in existing venv...'
 & $Python -c 'import gymnasium; import minigrid'
 if($LASTEXITCODE -ne 0){Fail 'Native MiniGrid dependencies missing; not installing anything'}
 Write-Host '[FINAL/TEST] Running tests, including native two-route BabyAI verifier test...'
 $ErrorActionPreference='Continue'
 try {
  & $Python -m unittest discover -s (Join-Path $Root 'validation_021\tests') -v
  $Code=$LASTEXITCODE
 } finally {$ErrorActionPreference='Stop'}
 if($Code -ne 0){Fail "Tests failed (exit $Code). See $LogFile"}
 Write-Host '[FINAL/RUN] Beginning combined stages 021, 022, 023 (one run)...'
 $ErrorActionPreference='Continue'
 try {
  & $Python -u -m causaveri_finalval.experiment `
     --project-root $Root --run-id $RunName --engine minigrid `
     --repeats $Repeats --seeds $Seeds --train-episodes $TrainEpisodes `
     --babyai-seeds $BabyAISeeds --budget $Budget `
     --bootstrap $Bootstrap --rate $Rate --traces $Traces
  $ResearchCode=$LASTEXITCODE
 } finally {$ErrorActionPreference='Stop'}
 if($ResearchCode -ne 0){Fail "Scientific execution incomplete. Saved partial evidence in validation_021\runs\$RunName"}
 $Results=Join-Path $Root ('validation_021\runs\'+$RunName)
 $StatusPath=Join-Path $Results 'FINAL023_STATUS.json'
 if(-not (Test-Path -LiteralPath $StatusPath)){Fail 'Final status not produced'}
 $Status=Get-Content -LiteralPath $StatusPath -Raw | ConvertFrom-Json
 if(-not ($Status.completed_021 -and $Status.completed_022 -and $Status.completed_023)){
    Fail 'At least one validation stage incomplete'
 }
 if(-not $Status.native_physics -or -not $Status.paint_invariance){
    Fail 'Native physics or negative-control gate failed'
 }
 Write-Host "[FINAL/COMPLETE] Reports at $Results"
 Write-Host "[FINAL/COMPLETE] Upload FINAL023_STATUS.json plus Stage 021/022/023 reports."
 Write-Host '[FINAL/SCIENCE] Completion is not evidence of Q1 readiness or causal superiority.'
} finally {
 if($TranscriptStarted){Stop-Transcript | Out-Null}
 $env:PYTHONPATH=$OldPath
}

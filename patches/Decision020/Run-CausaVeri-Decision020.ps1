param(
 [Parameter(Mandatory=$true)][string]$ZipPath,
 [Parameter(Mandatory=$true)][string]$ProjectDir,
 [int]$Repeats=5,
 [int]$Seeds=20,
 [int]$Budget=80,
 [int]$Bootstrap=600,
 [double]$Rate=0.55,
 [int]$Traces=1,
 [int]$BabyAISeeds=3,
 [int]$BabyAITrainSeeds=6,
 [int]$RGBTrainEpisodes=16,
 [int]$BabyAIMaxSteps=600
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
function Stop020([string]$Message){throw "[020/STOP] $Message"}
function VerifyExit([string]$Label){if($LASTEXITCODE -ne 0){Stop020 "$Label failed (exit $LASTEXITCODE)"}}
if($Repeats -lt 2 -or $Repeats -gt 60 -or $Seeds -lt 1 -or $Seeds -gt 500 -or
   $Budget -lt 25 -or $Budget -gt 700 -or $Bootstrap -lt 100 -or $Bootstrap -gt 10000 -or
   $Rate -le 0 -or $Rate -gt 1 -or $Traces -lt 0 -or $Traces -gt 100 -or
   $BabyAISeeds -lt 0 -or $BabyAISeeds -gt 100 -or $BabyAITrainSeeds -lt 1 -or
   $BabyAITrainSeeds -gt 100 -or $RGBTrainEpisodes -lt 2 -or $RGBTrainEpisodes -gt 200 -or
   $BabyAIMaxSteps -lt 100 -or $BabyAIMaxSteps -gt 2500){Stop020 'Research parameters outside validated bounds'}
$Root=[System.IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$Zip=[System.IO.Path]::GetFullPath($ZipPath)
if(-not $Root.StartsWith('G:\',[System.StringComparison]::OrdinalIgnoreCase)){Stop020 'Project directory must be on G: drive'}
if(-not $Zip.StartsWith('F:\Downloads\',[System.StringComparison]::OrdinalIgnoreCase)){Stop020 'Keep the source ZIP in F:\Downloads'}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Stop020 "Project missing: $Root"}
if(-not (Test-Path -LiteralPath $Zip -PathType Leaf)){Stop020 "ZIP missing: $Zip"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Stop020 "Existing virtualenv missing: $Python"}
$Required=@('validation_015\src')
$BabyAIPaths=@('validation_014\src','validation_013\src','validation_011b\src',
 'validation_010\src','validation_009b\src','validation_009\src',
 'validation_008\src','validation_007b\src','validation_007\src',
 'validation_006\src','validation_005\src','validation_004\src','validation_003\src')
if($BabyAISeeds -gt 0){$Required+= $BabyAIPaths}
foreach($Rel in $Required){
 if(-not (Test-Path -LiteralPath (Join-Path $Root $Rel) -PathType Container)){
   Stop020 "Required prior patch missing: $Rel"
 }
}
$Tmp=Join-Path $Root '.tmp';$Cache=Join-Path $Root '.cache'
foreach($d in @($Tmp,$Cache,(Join-Path $Cache 'pip'),(Join-Path $Cache 'huggingface'),
 (Join-Path $Cache 'torch'),(Join-Path $Cache 'matplotlib'))){
 [void](New-Item -ItemType Directory -Force -Path $d)
}
$env:TEMP=$Tmp;$env:TMP=$Tmp;$env:TMPDIR=$Tmp
$env:HF_HOME=Join-Path $Cache 'huggingface'
$env:TORCH_HOME=Join-Path $Cache 'torch'
$env:XDG_CACHE_HOME=$Cache
$env:PIP_CACHE_DIR=Join-Path $Cache 'pip'
$env:MPLCONFIGDIR=Join-Path $Cache 'matplotlib'
$env:PYTHONDONTWRITEBYTECODE='1';$env:PYTHONUTF8='1'
$env:PYGAME_HIDE_SUPPORT_PROMPT='1'

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[System.IO.Compression.ZipFile]::OpenRead($Zip)
try {
 foreach($Entry in $Archive.Entries){
  $Name=$Entry.FullName.Replace('\','/')
  $parts=$Name.Split('/')
  if($Name.StartsWith('/') -or $Name.Contains(':') -or $Name.Contains('//') -or
     $parts -contains '..' -or $parts -contains '.' -or $Name.StartsWith('~')){
      Stop020 "Unsafe archive entry: $Name"
  }
 }
} finally {$Archive.Dispose()}
$Staging=Join-Path $Tmp ('install020-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Force -Path $Staging)
try {
 Write-Host '[020/INSTALL] Verifying ZIP manifest and source SHA-256 hashes...'
 Expand-Archive -LiteralPath $Zip -DestinationPath $Staging -Force
 $MfPath=Join-Path $Staging 'manifest.json'
 if(-not (Test-Path -LiteralPath $MfPath)){Stop020 'manifest.json missing'}
 $Mf=Get-Content -LiteralPath $MfPath -Raw | ConvertFrom-Json
 if([string]$Mf.patch -ne '020'){Stop020 'Patch identifier mismatch'}
 $Self=Join-Path $Staging 'Run-CausaVeri-Decision020.ps1'
 $SelfHash=(Get-FileHash -LiteralPath $Self -Algorithm SHA256).Hash.ToLowerInvariant()
 if($SelfHash -ne [string]$Mf.installer_sha256){Stop020 'Installer self-checksum mismatch'}
 if(@($Mf.files).Count -lt 7){Stop020 'Incomplete payload manifest'}
 foreach($item in $Mf.files){
    $Rel=[string]$item.path
    if(-not $Rel.StartsWith('payload/validation_020/',[StringComparison]::Ordinal) -or
       $Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)){
       Stop020 "Unsafe manifest path: $Rel"
    }
    $Src=Join-Path $Staging $Rel.Replace('/','\')
    if(-not (Test-Path -LiteralPath $Src -PathType Leaf)){Stop020 "Payload file missing: $Rel"}
    $Expected=[string]$item.sha256
    $Digest=(Get-FileHash -LiteralPath $Src -Algorithm SHA256).Hash.ToLowerInvariant()
    if($Expected -ne $Digest){Stop020 "Payload checksum mismatch: $Rel"}
    $Dest=Join-Path $Root $Rel.Substring(8).Replace('/','\')
    if(Test-Path -LiteralPath $Dest){
       $Old=(Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant()
       if($Old -ne $Digest){Stop020 "Refusing overwrite of existing file: $Dest"}
    }
 }
 foreach($item in $Mf.files){
    $Rel=[string]$item.path
    $Dest=Join-Path $Root $Rel.Substring(8).Replace('/','\')
    if(-not (Test-Path -LiteralPath $Dest)){
       [void](New-Item -ItemType Directory -Force -Path (Split-Path $Dest -Parent))
       Copy-Item -LiteralPath (Join-Path $Staging $Rel.Replace('/','\')) -Destination $Dest
    }
 }
 Write-Host "[020/INSTALL] All $(@($Mf.files).Count) source files verified; installation additive."
} finally {
 if(Test-Path -LiteralPath $Staging){Remove-Item -LiteralPath $Staging -Force -Recurse}
}
$OldPythonPath=$env:PYTHONPATH
$allSrc=@('validation_020\src') + $Required
$SrcPaths=@($allSrc | ForEach-Object {Join-Path $Root $_})
$env:PYTHONPATH=($SrcPaths -join ';')+$(if($OldPythonPath){';'+$OldPythonPath}else{''})
$RunName='decision020-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+([guid]::NewGuid().ToString('N').Substring(0,6))
$LogDir=Join-Path $Root 'validation_020\logs'
[void](New-Item -ItemType Directory -Force -Path $LogDir)
$Transcript=Join-Path $LogDir ($RunName+'.txt')
$StartedTranscript=$false
try {
 Start-Transcript -Path $Transcript -Force | Out-Null
 $StartedTranscript=$true
 Write-Host '[020/DEPS] Checking MiniGrid and existing local Python dependencies...'
 & $Python -c 'import gymnasium,minigrid'
 VerifyExit 'MiniGrid import'
 Write-Host '[020/TEST] Running Patch020 tests, including real MiniGrid door physics...'
 $ErrorActionPreference='Continue'
 try{
  & $Python -m unittest discover -s (Join-Path $Root 'validation_020\tests') -v
  $TestExit=$LASTEXITCODE
 } finally {$ErrorActionPreference='Stop'}
 if($TestExit -ne 0){Stop020 "Patch020 tests failed (exit $TestExit)"}
 Write-Host '[020/RUN] Starting actual MiniGrid benchmark and optional BabyAI guarded-recovery control...'
 $ErrorActionPreference='Continue'
 try {
  & $Python -u -m causaveri_decision020.experiment `
    --project-root $Root --run-id $RunName --engine minigrid `
    --repeats $Repeats --seeds $Seeds --budget $Budget `
    --bootstrap $Bootstrap --rate $Rate --traces $Traces `
    --babyai-seeds $BabyAISeeds --babyai-train-seeds $BabyAITrainSeeds `
    --rgb-train-episodes $RGBTrainEpisodes --babyai-max-steps $BabyAIMaxSteps
  $ResearchExit=$LASTEXITCODE
 } finally {$ErrorActionPreference='Stop'}
 if($ResearchExit -ne 0){Stop020 "Research run incomplete (exit $ResearchExit). Results are preserved under validation_020\runs\$RunName"}
 $OutDir=Join-Path $Root ('validation_020\runs\'+$RunName)
 $StatusPath=Join-Path $OutDir 'DECISION020_STATUS.json'
 if(-not (Test-Path -LiteralPath $StatusPath)){Stop020 'Status report was not produced'}
 $Status=Get-Content -LiteralPath $StatusPath -Raw | ConvertFrom-Json
 if(-not $Status.completed_synthetic){Stop020 'MiniGrid benchmark incomplete'}
 if($BabyAISeeds -gt 0 -and -not $Status.completed_babyai){Stop020 'BabyAI control incomplete'}
 Write-Host "[020/COMPLETE] Report: $(Join-Path $OutDir 'DECISION020_REPORT.md')"
 Write-Host "[020/COMPLETE] Status: $StatusPath"
 if($BabyAISeeds -gt 0){Write-Host "[020/COMPLETE] BabyAI report: $(Join-Path $OutDir 'babyai\BABYAI020_REPORT.md')"}
 Write-Host "[020/COMPLETE] Log: $Transcript"
 Write-Host '[020/SCIENCE] Results not assumed positive. No automatic Q1-submission or causal-SCM claim.'
} finally {
 if($StartedTranscript){Stop-Transcript | Out-Null}
 $env:PYTHONPATH=$OldPythonPath
}

param(
    [Parameter(Mandatory=$true)][string]$ZipPath,
    [string]$ProjectDir='G:\CausaVeri-Agent',
    [int]$Seeds=4,
    [int]$Train=350,
    [int]$Structure=140,
    [int]$Ensemble=5,
    [int]$MaxSteps=140,
    [double]$RiskThreshold=0.60
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
function Halt([string]$m){ throw "[009/STOP] $m" }
function RequireSuccess([string]$label){ if($LASTEXITCODE -ne 0){Halt "$label exited $LASTEXITCODE"} }

if (-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)){Halt "ZIP missing: $ZipPath"}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){Halt 'All project files must be on G: drive.'}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Halt "Existing project not found: $Root"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Halt "Existing Python environment missing: $Python"}
if(@($Seeds,$Train,$Structure,$Ensemble,$MaxSteps)|Where-Object{$_ -lt 1}){Halt 'Counts must be positive.'}
if($RiskThreshold -lt 0 -or $RiskThreshold -gt 1){Halt 'RiskThreshold must be between 0 and 1.'}
foreach($rel in @('validation_003\src','validation_004\src','validation_005\src','validation_008\src')){
  if(-not (Test-Path -LiteralPath (Join-Path $Root $rel))){Halt "Missing earlier patch dependency $rel"}
}
$TempRoot=Join-Path $Root '.tmp'
$CacheRoot=Join-Path $Root '.cache'
foreach($p in @($TempRoot,(Join-Path $CacheRoot 'pip'),(Join-Path $CacheRoot 'huggingface'),(Join-Path $CacheRoot 'torch'))){[void](New-Item -ItemType Directory -Path $p -Force)}
$env:TEMP=$TempRoot;$env:TMP=$TempRoot
$env:PIP_CACHE_DIR=Join-Path $CacheRoot 'pip'
$env:HF_HOME=Join-Path $CacheRoot 'huggingface'
$env:TORCH_HOME=Join-Path $CacheRoot 'torch'
$env:PYTHONDONTWRITEBYTECODE='1'
$Staging=Join-Path $TempRoot ('plan009-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $Staging -Force)
try{
    Write-Host '[009/INSTALL] Extracting and verifying additive research patch ...'
    Expand-Archive -LiteralPath $ZipPath -DestinationPath $Staging -Force
    $MPath=Join-Path $Staging 'manifest.json'
    if(-not (Test-Path -LiteralPath $MPath)){Halt 'ZIP manifest missing'}
    $M=Get-Content -LiteralPath $MPath -Raw|ConvertFrom-Json
    if([string]$M.patch -ne '009'){Halt 'Incorrect patch version'}
    if(@($M.files).Count -lt 4){Halt 'Manifest incomplete'}
    foreach($item in $M.files){
        $rel=[string]$item.path
        if(-not $rel.StartsWith('payload/validation_009/',[StringComparison]::Ordinal) -or $rel.Contains('..') -or [IO.Path]::IsPathRooted($rel)){Halt "Unsafe ZIP path: $rel"}
        $src=Join-Path $Staging ($rel.Replace('/','\'))
        if(-not (Test-Path -LiteralPath $src -PathType Leaf)){Halt "Missing ZIP entry: $rel"}
        $sha=(Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant()
        if($sha -ne ([string]$item.sha256).ToLowerInvariant()){Halt "SHA256 mismatch: $rel"}
    }
    $Backup=Join-Path $Root ('snapshots\patch009-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
    foreach($item in $M.files){
        $rel=[string]$item.path
        $targetRel=$rel.Substring('payload/'.Length).Replace('/','\')
        $target=Join-Path $Root $targetRel
        $src=Join-Path $Staging ($rel.Replace('/','\'))
        [void](New-Item -ItemType Directory -Path (Split-Path $target -Parent) -Force)
        if(Test-Path -LiteralPath $target){
            $old=Join-Path $Backup $targetRel
            [void](New-Item -ItemType Directory -Path (Split-Path $old -Parent) -Force)
            Copy-Item -LiteralPath $target -Destination $old -Force
        }
        Copy-Item -LiteralPath $src -Destination $target -Force
    }
    Write-Host "[009/INSTALL] $(@($M.files).Count) files verified and installed on G:."
}finally{
    if(Test-Path -LiteralPath $Staging){Remove-Item -LiteralPath $Staging -Recurse -Force}
}

$Paths=@('validation_009\src','validation_008\src','validation_005\src','validation_004\src','validation_003\src')|ForEach-Object{Join-Path $Root $_}
$OldPythonPath=$env:PYTHONPATH
$env:PYTHONPATH=($Paths -join ';')+$(if($OldPythonPath){';'+$OldPythonPath}else{''})
$Patch=Join-Path $Root 'validation_009'
$Run='plan-'+(Get-Date -Format 'yyyyMMdd-HHmmss')
$Output=Join-Path $Patch ('runs\'+$Run)
$Logs=Join-Path $Patch 'logs'
[void](New-Item -ItemType Directory -Path $Output -Force)
[void](New-Item -ItemType Directory -Path $Logs -Force)
try{
    Write-Host '[009/CHECK] Existing MiniGrid installation and live physics ...'
    & $Python (Join-Path $Patch 'scripts\check_env.py')
    RequireSuccess 'Environment/physics check'
    Write-Host '[009/TEST] Local unit tests ...'
    $ErrorActionPreference='Continue'
    try {
      & $Python -m unittest discover -s (Join-Path $Patch 'tests') -v 2>&1 | Tee-Object -FilePath (Join-Path $Logs ($Run+'-tests.log'))
      $TestsExit=$LASTEXITCODE
    }finally{$ErrorActionPreference='Stop'}
    if($TestsExit -ne 0){Halt "Tests failed with exit $TestsExit"}
    Write-Host '[009/EVAL] Real BabyAI matched normal and custom delayed-door episodes ...'
    $ErrorActionPreference='Continue'
    try{
      & $Python -m causaveri_plan009.runner --out $Output --seeds $Seeds --train $Train --structure $Structure --ensemble $Ensemble --max-steps $MaxSteps --threshold $RiskThreshold 2>&1 | Tee-Object -FilePath (Join-Path $Logs ($Run+'-research.log'))
      $ResearchExit=$LASTEXITCODE
    }finally{$ErrorActionPreference='Stop'}
    if($ResearchExit -ne 0){Halt "Research run failed with exit $ResearchExit. Check logs: $Logs"}
    Write-Host "[009/COMPLETE] Report: $Output\PLAN009_REPORT.md"
    Write-Host "[009/COMPLETE] Status: $Output\PLAN009_STATUS.json"
    Write-Host '[009/NOTE] This is exploratory research; NOT submission-ready.'
}finally{$env:PYTHONPATH=$OldPythonPath}

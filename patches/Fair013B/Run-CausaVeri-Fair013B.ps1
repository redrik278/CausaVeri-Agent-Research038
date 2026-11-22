param(
    [Parameter(Mandatory=$true)][string]$ZipPath,
    [string]$ProjectDir='G:\CausaVeri-Agent',
    [int]$Repeats=6,
    [int]$Seeds=60,
    [int]$Train=1500,
    [int]$ScreenTrials=900,
    [int]$Budget=40,
    [int]$Bootstrap=800,
    [double]$Shrinkage=28.0,
    [int]$TracesPerFamily=1,
    [int]$BabyAISeeds=2,
    [int]$BabyAIMaxSteps=600
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
function Fail([string]$Message){ throw "[013B/STOP] $Message" }
function CheckExit([string]$Phase){ if($LASTEXITCODE -ne 0){ Fail "$Phase exited $LASTEXITCODE" } }
if(-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)){Fail "ZIP not found: $ZipPath"}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){Fail 'Project must be inside G:\.'}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Fail "Project not found: $Root"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Fail "Python not found: $Python"}
if($Repeats -lt 2 -or $Repeats -gt 100 -or $Seeds -lt 5 -or $Seeds -gt 5000 -or
   $Train -lt 100 -or $Train -gt 500000 -or $ScreenTrials -lt 100 -or
   $ScreenTrials -gt 100000 -or $Budget -lt 1 -or $Budget -gt 200 -or
   $Bootstrap -lt 100 -or $Bootstrap -gt 10000 -or $Shrinkage -le 0 -or
   $TracesPerFamily -lt 0 -or $TracesPerFamily -gt $Seeds -or
   $BabyAISeeds -lt 0 -or $BabyAISeeds -gt 30 -or
   $BabyAIMaxSteps -lt 30 -or $BabyAIMaxSteps -gt 10000){Fail 'Invalid experiment parameters.'}
foreach($needed in @('validation_013\src','validation_011b\src','validation_011\src','validation_010\src',
  'validation_009b\src','validation_009\src','validation_008\src','validation_007b\src',
  'validation_007\src','validation_006\src','validation_005\src','validation_004\src','validation_003\src')){
    if(-not (Test-Path -LiteralPath (Join-Path $Root $needed) -PathType Container)){
       Fail "Previously installed source missing: $needed"
    }
}
$TempDir=Join-Path $Root '.tmp'
$CacheDir=Join-Path $Root '.cache'
foreach($p in @($TempDir,$CacheDir,(Join-Path $CacheDir 'pip'),(Join-Path $CacheDir 'huggingface'),
    (Join-Path $CacheDir 'torch'),(Join-Path $CacheDir 'matplotlib'))){
    [void](New-Item -ItemType Directory -Force -Path $p)
}
$env:TEMP=$TempDir;$env:TMP=$TempDir;$env:TMPDIR=$TempDir
$env:HF_HOME=Join-Path $CacheDir 'huggingface'
$env:TORCH_HOME=Join-Path $CacheDir 'torch'
$env:PIP_CACHE_DIR=Join-Path $CacheDir 'pip'
$env:MPLCONFIGDIR=Join-Path $CacheDir 'matplotlib'
$env:XDG_CACHE_HOME=$CacheDir
$env:PYTHONDONTWRITEBYTECODE='1';$env:PYTHONUTF8='1';$env:PYGAME_HIDE_SUPPORT_PROMPT='1'

# Refuse archive entries with traversal/absolute paths before extraction.
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($ZipPath)
try{
    foreach($Entry in $Archive.Entries){
      $Name=$Entry.FullName.Replace('\','/')
      $Segments=$Name.Split('/')
      if($Name.StartsWith('/') -or $Name.Contains(':') -or $Name.Contains('//') -or
         $Segments -contains '..' -or $Segments -contains '.' -or $Name.StartsWith('~')){
         Fail "Unsafe archive member: $Name"
      }
    }
}finally{$Archive.Dispose()}
$Stage=Join-Path $TempDir ('causaveri013b-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Force -Path $Stage)
try{
    Write-Host '[013B/INSTALL] Extracting and verifying additive fair-support patch...'
    Expand-Archive -LiteralPath $ZipPath -DestinationPath $Stage -Force
    $ManifestPath=Join-Path $Stage 'manifest.json'
    if(-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)){Fail 'Manifest missing'}
    $Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
    if([string]$Manifest.patch -ne '013B'){Fail 'Wrong patch manifest'}
    $BundledInstaller=Join-Path $Stage 'Run-CausaVeri-Fair013B.ps1'
    $InstalledHash=(Get-FileHash -LiteralPath $BundledInstaller -Algorithm SHA256).Hash.ToLowerInvariant()
    if($InstalledHash -ne [string]$Manifest.installer_sha256){Fail 'Bundled installer SHA-256 mismatch'}
    if(@($Manifest.files).Count -lt 4){Fail 'Too few source files'}
    foreach($Item in $Manifest.files){
        $Rel=[string]$Item.path
        if(-not $Rel.StartsWith('payload/validation_013b/',[StringComparison]::Ordinal) -or
           $Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)){
            Fail "Unsafe manifest path: $Rel"
        }
        $Src=Join-Path $Stage ($Rel.Replace('/','\'))
        if(-not (Test-Path -LiteralPath $Src -PathType Leaf)){Fail "Missing file: $Rel"}
        $Sha=(Get-FileHash -LiteralPath $Src -Algorithm SHA256).Hash.ToLowerInvariant()
        if($Sha -ne [string]$Item.sha256){Fail "Payload checksum mismatch: $Rel"}
        $Dest=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
        if(Test-Path -LiteralPath $Dest){
            $Existing=(Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant()
            if($Existing -ne $Sha){Fail "Refusing to overwrite modified file: $Dest"}
        }
    }
    foreach($Item in $Manifest.files){
        $Rel=[string]$Item.path
        $Src=Join-Path $Stage ($Rel.Replace('/','\'))
        $Dest=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
        if(-not (Test-Path -LiteralPath $Dest)){
            [void](New-Item -ItemType Directory -Force -Path (Split-Path $Dest -Parent))
            Copy-Item -LiteralPath $Src -Destination $Dest
        }
    }
    Write-Host "[013B/INSTALL] $(@($Manifest.files).Count) source/test/doc files verified; previous patches untouched."
}finally{
    if(Test-Path -LiteralPath $Stage){Remove-Item -LiteralPath $Stage -Recurse -Force}
}
$OldPythonPath=$env:PYTHONPATH
$SourceDirs=@('validation_013b\src','validation_013\src','validation_011b\src','validation_011\src',
 'validation_010\src','validation_009b\src','validation_009\src','validation_008\src',
 'validation_007b\src','validation_007\src','validation_006\src','validation_005\src',
 'validation_004\src','validation_003\src') | ForEach-Object {Join-Path $Root $_}
$env:PYTHONPATH=($SourceDirs -join ';')+$(if($OldPythonPath){';'+$OldPythonPath}else{''})
$RunName='fair-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+([guid]::NewGuid().ToString('N').Substring(0,5))
$Out=Join-Path $Root ('validation_013b\runs\'+$RunName)
$LogDir=Join-Path $Root 'validation_013b\logs'
[void](New-Item -ItemType Directory -Force -Path $LogDir)
try{
    Write-Host '[013B/CHECK] Existing Python, Gymnasium and MiniGrid dependencies...'
    & $Python -c 'import numpy,sklearn,gymnasium,minigrid,requests,PIL'
    CheckExit 'Dependency check'
    Write-Host '[013B/TEST] Fair-support and synthetic end-to-end tests...'
    $ErrorActionPreference='Continue'
    try{
        & $Python -m unittest discover -s (Join-Path $Root 'validation_013b\tests') -v
        $UnitExit=$LASTEXITCODE
    }finally{$ErrorActionPreference='Stop'}
    if($UnitExit -ne 0){Fail "New unit tests failed ($UnitExit)"}
    Write-Host "[013B/SYNTHETIC] $Repeats independent training repeats; $Seeds seeds/family/repeat..."
    & $Python -u -m causaveri_fair013b.experiment `
       --output-dir $Out --repeats $Repeats --seeds $Seeds --train $Train `
       --screen-trials $ScreenTrials --budget $Budget --bootstrap $Bootstrap `
       --shrinkage $Shrinkage --traces-per-family $TracesPerFamily
    CheckExit 'Fair-support synthetic experiment'
    $StatusPath=Join-Path $Out 'DECISION013B_STATUS.json'
    if(-not (Test-Path -LiteralPath $StatusPath)){Fail 'Synthetic status missing'}
    $Status=Get-Content -LiteralPath $StatusPath -Raw | ConvertFrom-Json
    if(-not $Status.completed -or $Status.common_context.support_mismatch_n -ne 0){
       Fail 'Synthetic evaluation incomplete or support equality violated'
    }
    Write-Host '[013B/SYNTHETIC] Support parity passed.'
    if($BabyAISeeds -gt 0){
        Write-Host '[013B/BABYAI] Running independent 011B continuity diagnostic, NOT 013B model transfer...'
        $TransferName='transfer013b-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+([guid]::NewGuid().ToString('N').Substring(0,5))
        $ErrorActionPreference='Continue'
        try{
            & $Python -u -m causaveri_audit011b.runner --root $Root --run-name $TransferName `
               --seeds $BabyAISeeds --legacy-seeds 0 --seed-start 5300000 `
               --max-steps $BabyAIMaxSteps --train 400 --structure 160 `
               --ensemble 3 --rgb-train-episodes 14 --max-model-evals 200
            $TransferExit=$LASTEXITCODE
        }finally{$ErrorActionPreference='Stop'}
        if($TransferExit -ne 0){Fail "BabyAI 011B diagnostic failed ($TransferExit). Synthetic result remains under $Out"}
        $PriorStatusPath=Join-Path $Root ('validation_011b\runs\'+$TransferName+'\BENCHMARK011B_STATUS.json')
        if(-not (Test-Path -LiteralPath $PriorStatusPath)){Fail 'BabyAI diagnostic status missing'}
        $PriorStatus=Get-Content -LiteralPath $PriorStatusPath -Raw | ConvertFrom-Json
        if(-not $PriorStatus.completed -or -not $PriorStatus.new_identity_preserving_benchmark_valid){
           Fail 'BabyAI continuation test failed verifier identity checks'
        }
        $TransferStatus=@{
            completed=$true;status='continuity_only';patch='013B';
            diagnostic_type='independent_seeds_existing_011B_models';
            actual_013b_model_transferred_to_babyai=$false;
            verifier_identity_preserved=$true;
            episodes=[int]$PriorStatus.valid_episodes;
            screened_vs_unmasked_action_differences=[int]$PriorStatus.screened_unmasked_action_differences;
            prior_run_report=(Join-Path (Split-Path $PriorStatusPath -Parent) 'BENCHMARK011B_REPORT.md');
            warning='Do not pool this 011B continuity diagnostic with 013B mechanism-choice results.'
        }
    }else{
        $TransferStatus=@{completed=$false;status='skipped_by_user';patch='013B';
           actual_013b_model_transferred_to_babyai=$false;
           warning='BabyAI continuity not run; 013B model transfer not implemented.'}
    }
    $TransferStatus | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $Out 'TRANSFER013B_STATUS.json') -Encoding UTF8
    Write-Host "[013B/COMPLETE] Synthetic report: $(Join-Path $Out 'DECISION013B_REPORT.md')"
    Write-Host "[013B/COMPLETE] Synthetic status: $StatusPath"
    Write-Host "[013B/COMPLETE] BabyAI diagnostic status: $(Join-Path $Out 'TRANSFER013B_STATUS.json')"
    Write-Host '[013B/NOTICE] This cannot establish causal identification, full BabyAI transfer, or journal submission readiness.'
}finally{$env:PYTHONPATH=$OldPythonPath}

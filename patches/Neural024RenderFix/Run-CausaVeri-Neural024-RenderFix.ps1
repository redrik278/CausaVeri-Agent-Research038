param(
    [string]$ProjectDir='G:\CausaVeri-Agent',
    [int]$NeuralFrames=80000,
    [int]$NeuralEvalEpisodes=40,
    [int]$NeuralSeed=1
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Fail([string]$Reason){throw "[024R/STOP] $Reason"}
$Root=[System.IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if(-not $Root.StartsWith('G:\',[System.StringComparison]::OrdinalIgnoreCase)){Fail 'All project storage must stay on G:'}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Fail "Project missing: $Root"}
if($NeuralFrames -lt 1000 -or $NeuralFrames -gt 10000000 -or $NeuralEvalEpisodes -lt 1 -or $NeuralEvalEpisodes -gt 1000 -or $NeuralSeed -lt 1 -or $NeuralSeed -gt 10000){Fail 'Invalid experiment settings'}
$Launcher=Split-Path -Parent $MyInvocation.MyCommand.Path
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Fail "Python missing: $Python"}
$ManifestPath=Join-Path $Launcher 'manifest.json'
if(-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)){Fail 'Manifest missing'}
$Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
if([string]$Manifest.patch -ne '024R-RENDER'){Fail 'Wrong recovery manifest'}
$SelfHash=(Get-FileHash -LiteralPath $MyInvocation.MyCommand.Path -Algorithm SHA256).Hash.ToLowerInvariant()
if($SelfHash -ne [string]$Manifest.installer_sha256){Fail 'Installer checksum mismatch'}
foreach($item in $Manifest.files){
    $rel=[string]$item.path
    if([IO.Path]::IsPathRooted($rel) -or $rel.Contains('..') -or $rel.Contains(':')){Fail "Unsafe packaged path: $rel"}
    $f=Join-Path $Launcher $rel.Replace('/','\')
    if(-not (Test-Path -LiteralPath $f -PathType Leaf)){Fail "Missing packaged file: $rel"}
    $h=(Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash.ToLowerInvariant()
    if($h -ne [string]$item.sha256){Fail "Checksum mismatch: $rel"}
}
Write-Host '[024R/VERIFY] Installer and all payload hashes verified.'
$Base=Join-Path $Root 'validation_024\src\causaveri_upgrade024\baseline_env.py'
$ExpectedBase='c85e57678a1eae7f19f0aae165e68cd8655fd14614b8346330a6609db1cc9c06'
if(-not (Test-Path -LiteralPath $Base -PathType Leaf)){Fail 'Original Gymnasium environment source missing'}
$ActualBase=(Get-FileHash -LiteralPath $Base -Algorithm SHA256).Hash.ToLowerInvariant()
if($ActualBase -ne $ExpectedBase){Fail 'Original environment source changed: refusing mismatched physics'}
$Upstream=Join-Path $Root 'validation_024\upstream\rl-starter-files\scripts\train.py'
if(-not (Test-Path -LiteralPath $Upstream -PathType Leaf)){Fail 'Upstream PPO training source missing'}
$Storage=Join-Path $Root 'validation_024\vendor_site'
if(-not (Test-Path -LiteralPath $Storage -PathType Container)){Fail 'Isolated PyTorch/vendor dependencies missing'}
$Tmp=Join-Path $Root '.tmp'
$Cache=Join-Path $Root '.cache'
foreach($folder in @($Tmp,$Cache,(Join-Path $Cache 'pip'),(Join-Path $Cache 'torch'))){[void](New-Item -ItemType Directory -Force -Path $folder)}
$env:TEMP=$Tmp;$env:TMP=$Tmp;$env:TORCH_HOME=Join-Path $Cache 'torch';$env:PIP_CACHE_DIR=Join-Path $Cache 'pip';$env:PYTHONUTF8='1';$env:PYTHONDONTWRITEBYTECODE='1'
$OldPY=$env:PYTHONPATH
$env:PYTHONPATH=(Join-Path $Launcher 'src')+';'+(Join-Path $Root 'validation_024\src')+';'+(Join-Path $Root 'validation_021\src')+';'+$Storage+$(if($OldPY){';'+$OldPY}else{''})
try {
    Write-Host '[024R/TEST] Running render-mode and failure-reporting tests...'
    $ErrorActionPreference='Continue'
    try {& $Python -m unittest discover -s (Join-Path $Launcher 'tests') -v; $Code=$LASTEXITCODE}
    finally{$ErrorActionPreference='Stop'}
    if($Code -ne 0){Fail "Unit tests failed with exit $Code"}
    Write-Host '[024R/NEURAL] Running only native two-route PPO; no DoorKey, BabyAI, Qwen or audit reruns.'
    $Runner=Join-Path $Launcher 'src\causaveri_neural024_renderfix\runner.py'
    $ErrorActionPreference='Continue'
    try {& $Python -u $Runner --project-root $Root --frames $NeuralFrames --episodes $NeuralEvalEpisodes --seed $NeuralSeed; $Code=$LASTEXITCODE}
    finally{$ErrorActionPreference='Stop'}
    if($Code -ne 0){Fail "Native two-route PPO still blocked; inspect newest validation_024\renderfix_runs status and logs"}
    Write-Host '[024R/COMPLETE] Trained and evaluated upstream PPO on the custom held-out task. See scientific limitations.'
}
finally {$env:PYTHONPATH=$OldPY}

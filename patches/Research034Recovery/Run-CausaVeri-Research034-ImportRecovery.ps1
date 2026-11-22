param(
 [Parameter(Mandatory=$true)][string]$ProjectDir,
 [string]$PreviousRun='research034-20261120-203642-f53375',
 [int]$Bootstrap=900,
 [int]$InterventionSeeds=10,
 [int]$QwenCalls=3,
 [int]$VLMTimeout=180,
 [bool]$AutoStartQwen=$true
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Stop034([string]$Message) {throw "[034-IMPORT-RECOVERY/STOP] $Message"}
function EnsureDir([string]$Path) {[void](New-Item -ItemType Directory -Force -Path $Path)}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){Stop034 'Existing project must remain on G:.'}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Stop034 "Project directory does not exist: $Root"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Stop034 'Existing Python venv is missing.'}
$Installer=$PSCommandPath
$PackageDir=$PSScriptRoot
$ManifestPath=Join-Path $PackageDir 'manifest.json'
if(-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)){Stop034 'Package manifest missing.'}
$Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
if([string]$Manifest.patch -ne 'Research034-ImportRecovery'){Stop034 'Unexpected patch manifest identifier.'}
$InstallerSHA=(Get-FileHash -LiteralPath $Installer -Algorithm SHA256).Hash.ToLowerInvariant()
if($InstallerSHA -ne [string]$Manifest.installer_sha256){Stop034 'Installer file failed SHA-256 verification.'}
if(@($Manifest.files).Count -lt 3){Stop034 'Package is incomplete.'}
foreach($Item in $Manifest.files){
    $Rel=[string]$Item.path
    if(($Rel -notlike 'src/*') -and ($Rel -notlike 'tests/*')){Stop034 "Unexpected payload path: $Rel"}
    if($Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)) {Stop034 "Unsafe payload path: $Rel"}
    $ItemPath=Join-Path $PackageDir $Rel.Replace('/','\')
    if(-not (Test-Path -LiteralPath $ItemPath -PathType Leaf)){Stop034 "Package file missing: $Rel"}
    if((Get-FileHash -LiteralPath $ItemPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne [string]$Item.sha256) {
        Stop034 "Package file failed SHA-256 verification: $Rel"
    }
}
Write-Host "[034-IMPORT-RECOVERY] Verified $(@($Manifest.files).Count) recovery files."
$PriorFolder=Join-Path $Root ('validation_034\runs\'+$PreviousRun)
if(-not (Test-Path -LiteralPath (Join-Path $PriorFolder 'MASTER034_STATUS.json') -PathType Leaf)){
    Stop034 "Original failed run is missing: $PriorFolder"
}
$LogRoot=Join-Path $Root 'validation_034\recovery_logs'
$Temp=Join-Path $Root '.tmp'
$Cache=Join-Path $Root '.cache'
foreach($P in @($LogRoot,$Temp,$Cache,(Join-Path $Cache 'pip'),
               (Join-Path $Cache 'torch'),(Join-Path $Cache 'huggingface'))){EnsureDir $P}
$OldPYTHONPATH=$env:PYTHONPATH
$OldTEMP=$env:TEMP
$OldTMP=$env:TMP
$env:TMP=$Temp; $env:TEMP=$Temp
$env:HF_HOME=Join-Path $Cache 'huggingface'
$env:TORCH_HOME=Join-Path $Cache 'torch'
$env:PIP_CACHE_DIR=Join-Path $Cache 'pip'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
$env:PYGAME_HIDE_SUPPORT_PROMPT='1'
# The original Research034 installer forgot validation_003/src and validation_020/src.
# Discover all existing project source folders so transitive imports are supported.
$Sources=New-Object 'System.Collections.Generic.List[string]'
$Sources.Add((Join-Path $PackageDir 'src'))
$ProjectSources=Get-ChildItem -LiteralPath $Root -Directory -Filter 'validation_*' |
    Sort-Object Name
foreach($Folder in $ProjectSources){
    $Source=Join-Path $Folder.FullName 'src'
    if(Test-Path -LiteralPath $Source -PathType Container){$Sources.Add($Source)}
}
foreach($Rel in @('patches\Neural024EvalFix\src','patches\Neural024RenderFix\src',
                  'validation_024\vendor_site')){
    $Source=Join-Path $Root $Rel
    if(Test-Path -LiteralPath $Source -PathType Container){$Sources.Add($Source)}
}
if(-not $Sources.Contains((Join-Path $Root 'validation_020\src'))){Stop034 'Missing required validation_020/src'}
# nav003 may reside under an earlier validation source in some local installations;
# actual causaveri_nav import is checked in preflight rather than guessed here.
$env:PYTHONPATH=($Sources -join ';')
if($OldPYTHONPATH){$env:PYTHONPATH+=';'+$OldPYTHONPATH}
$Log=Join-Path $LogRoot ('recover-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.log')
$TranscriptStarted=$false
try {
    Start-Transcript -Path $Log -Force | Out-Null
    $TranscriptStarted=$true
    Write-Host '[034-IMPORT-RECOVERY/TEST] Testing surgical recovery and immutability...'
    $ErrorActionPreference='Continue'
    try {& $Python -m unittest discover -s (Join-Path $PackageDir 'tests') -v; $TestsExit=$LASTEXITCODE}
    finally {$ErrorActionPreference='Stop'}
    if($TestsExit -ne 0){Stop034 "Recovery tests failed (exit $TestsExit). No native experiment started."}
    Write-Host '[034-IMPORT-RECOVERY/RUN] Resuming native, interventions, RGB/Qwen only.'
    Write-Host '[034-IMPORT-RECOVERY/SKIP] Original offline replay + PPO audit retained without reexecution.'
    $RunArgs=@('-u','-m','recovery034.resume','--project',$Root,'--previous-run',$PriorFolder,
        '--bootstrap',[string]$Bootstrap,'--intervention-seeds',[string]$InterventionSeeds,
        '--qwen-calls',[string]$QwenCalls,'--vlm-timeout',[string]$VLMTimeout)
    if(-not $AutoStartQwen){$RunArgs+='--no-auto-start-qwen'}
    $ErrorActionPreference='Continue'
    try {& $Python @RunArgs; $ExitCode=$LASTEXITCODE}
    finally {$ErrorActionPreference='Stop'}
    Write-Host "[034-IMPORT-RECOVERY/LOG] $Log"
    Write-Host "[034-IMPORT-RECOVERY/RESULTS] $(Join-Path $Root 'validation_034\recovery_runs')"
    if($ExitCode -ne 0){Stop034 'A recovered track is still blocked. Upload RECOVERY034_STATUS.json and any *_error.txt files.'}
    Write-Host '[034-IMPORT-RECOVERY/DONE] Software tracks executed; scientific claims remain evidence-gated.'
} finally {
    $env:PYTHONPATH=$OldPYTHONPATH
    $env:TEMP=$OldTEMP
    $env:TMP=$OldTMP
    if($TranscriptStarted){try{Stop-Transcript | Out-Null}catch{}}
}

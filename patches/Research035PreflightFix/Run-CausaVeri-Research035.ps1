param(
 [Parameter(Mandatory=$true)][string]$ZipPath,
 [Parameter(Mandatory=$true)][string]$ProjectDir,
 [ValidateSet('all','mechanisms','vision','external')][string]$Mode='all',
 [bool]$EnableQwen=$true,
 [bool]$AutoStartQwen=$true,
 [int]$Repeats=5,
 [int]$Seeds=10,
 [int]$Budget=110,
 [int]$Bootstrap=900,
 [int]$InterventionSeeds=10,
 [int]$BabyAISeeds=3,
 [int]$RGBSeeds=2,
 [int]$VisionTrain=9,
 [int]$QwenSeeds=2,
 [int]$QwenSteps=110,
 [int]$QwenCalls=3,
 [int]$VLMTimeout=180,
 [string]$ExternalDataset='',
 [string]$ResumeRun=''
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Abort([string]$Why) {throw "[RESEARCH035/ERROR] $Why"}
function Mk([string]$Where) {[void](New-Item -ItemType Directory -Force -Path $Where)}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$Zip=[IO.Path]::GetFullPath($ZipPath)
if (-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)) {Abort 'Use original project on G: drive'}
if (-not $Zip.StartsWith('F:\Downloads\',[StringComparison]::OrdinalIgnoreCase)) {Abort 'Save package ZIP to F:\Downloads'}
if (-not (Test-Path -LiteralPath $Root -PathType Container)) {Abort "Project directory missing: $Root"}
if (-not (Test-Path -LiteralPath $Zip -PathType Leaf)) {Abort "Package ZIP missing: $Zip"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {Abort 'Original .venv Python is missing'}
$ManifestFile=Join-Path $PSScriptRoot 'manifest.json'
if (-not (Test-Path -LiteralPath $ManifestFile -PathType Leaf)) {Abort 'Installer manifest missing'}
$Manifest=Get-Content -LiteralPath $ManifestFile -Raw | ConvertFrom-Json
if ([string]$Manifest.patch -ne 'Research035') {Abort 'Unexpected package identity'}
if ((Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne [string]$Manifest.installer_sha256){Abort 'Installer SHA256 mismatch'}
$Temp=Join-Path $Root '.tmp'
$Cache=Join-Path $Root '.cache'
$LogDir=Join-Path $Root 'validation_035\logs'
foreach($Folder in @($Temp,$Cache,$LogDir,(Join-Path $Cache 'pip'),(Join-Path $Cache 'torch'),(Join-Path $Cache 'huggingface'))){Mk $Folder}
$env:TEMP=$Temp;$env:TMP=$Temp
$env:PYTHONUTF8='1';$env:PYTHONDONTWRITEBYTECODE='1';$env:PYGAME_HIDE_SUPPORT_PROMPT='1'
$env:TORCH_HOME=Join-Path $Cache 'torch'
$env:PIP_CACHE_DIR=Join-Path $Cache 'pip'
$env:HF_HOME=Join-Path $Cache 'huggingface'
$env:XDG_CACHE_HOME=$Cache
# Validate all archive paths before extraction, then verify every manifest hash.
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($Zip)
try {
 foreach($Entry in $Archive.Entries) {
  $Name=$Entry.FullName.Replace('\','/')
  $Segments=$Name.Split('/')
  if ($Name.StartsWith('/') -or $Name.Contains(':') -or $Name.Contains('//') -or
      $Segments -contains '..' -or $Segments -contains '.') {Abort "Unsafe ZIP member: $Name"}
 }
} finally {$Archive.Dispose()}
$Staging=Join-Path $Temp ('research035-'+[guid]::NewGuid().ToString('N'))
Mk $Staging
try {
 Expand-Archive -LiteralPath $Zip -DestinationPath $Staging -Force
 $Other=Get-Content -LiteralPath (Join-Path $Staging 'manifest.json') -Raw | ConvertFrom-Json
 if ([string]$Other.patch -ne 'Research035') {Abort 'Staged package identity mismatch'}
 if ((Get-FileHash -LiteralPath (Join-Path $Staging 'Run-CausaVeri-Research035.ps1') -Algorithm SHA256).Hash.ToLowerInvariant() -ne [string]$Manifest.installer_sha256) {
   Abort 'ZIP installer content failed hash verification'
 }
 if (@($Other.files).Count -ne @($Manifest.files).Count) {Abort 'Payload manifest count changed'}
 if (@($Other.files).Count -lt 10) {Abort 'Missing required payload files'}
 foreach($Item in $Other.files) {
  $Relative=[string]$Item.path
  if (-not $Relative.StartsWith('payload/validation_035/',[StringComparison]::Ordinal) -or
      $Relative.Contains('..') -or $Relative.Contains(':') -or [IO.Path]::IsPathRooted($Relative)) {
      Abort "Unsafe manifest path: $Relative"
  }
  $Source=Join-Path $Staging $Relative.Replace('/','\')
  if (-not (Test-Path -LiteralPath $Source -PathType Leaf)){Abort "Payload missing: $Relative"}
  $Digest=(Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($Digest -ne [string]$Item.sha256){Abort "Payload hash mismatch: $Relative"}
  $Destination=Join-Path $Root $Relative.Substring(8).Replace('/','\')
  if (Test-Path -LiteralPath $Destination){
    $Existing=(Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash.ToLowerInvariant()
    if($Existing -ne $Digest){Abort "Refusing to overwrite changed source: $Destination"}
  }
 }
 foreach($Item in $Other.files){
  $Relative=[string]$Item.path
  $Destination=Join-Path $Root $Relative.Substring(8).Replace('/','\')
  if(-not (Test-Path -LiteralPath $Destination)){
    Mk (Split-Path $Destination -Parent)
    Copy-Item -LiteralPath (Join-Path $Staging $Relative.Replace('/','\')) -Destination $Destination
  }
 }
 Write-Host "[RESEARCH035/INSTALL] Verified $(@($Other.files).Count) additive payload files. Prior code untouched."
} finally {if(Test-Path -LiteralPath $Staging){Remove-Item -LiteralPath $Staging -Recurse -Force}}
$Dirs=Get-ChildItem -LiteralPath $Root -Directory -Filter 'validation_*' |
    ForEach-Object {Join-Path $_.FullName 'src'} |
    Where-Object {Test-Path -LiteralPath $_ -PathType Container}
$PatchDirs=Get-ChildItem -LiteralPath (Join-Path $Root 'patches') -Directory -ErrorAction SilentlyContinue |
    ForEach-Object {Join-Path $_.FullName 'src'} |
    Where-Object {Test-Path -LiteralPath $_ -PathType Container}
$Vendor=Join-Path $Root 'validation_024\vendor_site'
if(-not (Test-Path -LiteralPath $Vendor -PathType Container)){Abort 'Preinstalled vendor PyTorch packages missing'}
$OldPythonPath=$env:PYTHONPATH
$AllPaths=@((Join-Path $Root 'validation_035\src'))+@($Dirs)+@($PatchDirs)+@($Vendor)
$env:PYTHONPATH=($AllPaths | Select-Object -Unique) -join ';'
if($OldPythonPath){$env:PYTHONPATH+=';'+$OldPythonPath}
$Log=Join-Path $LogDir ('research035-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.log')
$Transcript=$false
try {
 Start-Transcript -Path $Log -Force | Out-Null
 $Transcript=$true
 # Actual runtime module preflight before long native experiments.
 $Check='import causaveri035, causaveri034.native, causaveri_finalval.world, causaveri_pathb.server, causaveri_nav007b.runner, causaveri_nav007.vision, causaveri_upgrade024.vision'
 $ErrorActionPreference='Continue'
 try {& $Python -c $Check; $CheckExit=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 if($CheckExit -ne 0){Abort 'Runtime dependency preflight failed. No experiments started.'}
 Write-Host '[035/PREFLIGHT] Existing MiniGrid, RGB, Qwen and model modules import successfully.'
 Write-Host '[RESEARCH035/TEST] Running new behavioral regression suite...'
 $ErrorActionPreference='Continue'
 try {& $Python -m unittest discover -s (Join-Path $Root 'validation_035\tests') -v; $TestExit=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 if($TestExit -ne 0){Abort 'Regression tests failed; experiments not started.'}
 $Params=@('-u','-m','causaveri035.main','--project',$Root,'--mode',$Mode,
     '--repeats',[string]$Repeats,'--seeds',[string]$Seeds,
     '--budget',[string]$Budget,'--bootstrap',[string]$Bootstrap,
     '--intervention-seeds',[string]$InterventionSeeds,
     '--babyai-seeds',[string]$BabyAISeeds,
     '--rgb-seeds',[string]$RGBSeeds,'--vision-train',[string]$VisionTrain,
     '--qwen-seeds',[string]$QwenSeeds,'--qwen-steps',[string]$QwenSteps,
     '--qwen-calls',[string]$QwenCalls,'--vlm-timeout',[string]$VLMTimeout)
 if($EnableQwen){$Params+='--qwen'}
 if($AutoStartQwen){$Params+='--auto-start-qwen'}
 if($ExternalDataset){$Params+=@('--external-dataset',$ExternalDataset)}
 if($ResumeRun){$Params+=@('--resume-run',$ResumeRun)}
 Write-Host "[RESEARCH035/START] Mode=$Mode; Qwen=$EnableQwen; existing 034/PPO reused."
 $ErrorActionPreference='Continue'
 try {& $Python @Params; $Result=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 Write-Host "[RESEARCH035/OUTPUT] $Root\validation_035\runs"
 Write-Host "[RESEARCH035/LOG] $Log"
 if($Result -ne 0){Abort 'One or more computational tracks blocked. Inspect MASTER035_STATUS.json; use -ResumeRun to skip successful stages.'}
 Write-Host '[RESEARCH035/DONE] Computational campaign completed. Scientific gates are reported separately.'
} finally {
 $env:PYTHONPATH=$OldPythonPath
 if($Transcript){try {Stop-Transcript | Out-Null}catch{}}
}

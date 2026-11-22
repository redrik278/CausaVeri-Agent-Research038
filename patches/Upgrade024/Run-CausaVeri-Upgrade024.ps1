param(
 [Parameter(Mandatory=$true)][string]$ZipPath,
 [Parameter(Mandatory=$true)][string]$ProjectDir,
 [ValidateSet('all','audit','neural','vision')][string]$Mode='all',
 [bool]$AllowNetwork=$true,
 [int]$NeuralFrames=80000,
 [int]$NeuralEvalEpisodes=40,
 [int]$NeuralSeeds=1,
 [string]$VLMUrl='http://127.0.0.1:18888/v1/chat/completions',
 [int]$GroundingExamples=12,
 [int]$GroundingSeeds=2,
 [int]$VLMActionSteps=15,
 [int]$VLMActionEpisodes=2,
 [int]$VLMTimeout=180
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Fail024([string]$Message){throw "[024/STOP] $Message"}
$Root=[System.IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$Zip=[System.IO.Path]::GetFullPath($ZipPath)
if(-not $Root.StartsWith('G:\',[System.StringComparison]::OrdinalIgnoreCase)){Fail024 'Keep all installed files under G: drive'}
if(-not $Zip.StartsWith('F:\Downloads\',[System.StringComparison]::OrdinalIgnoreCase)){Fail024 'Save source ZIP in F:\Downloads'}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Fail024 "Project not found: $Root"}
if(-not (Test-Path -LiteralPath $Zip -PathType Leaf)){Fail024 "ZIP not found: $Zip"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Fail024 "Existing Python venv not found: $Python"}
$Tmp=Join-Path $Root '.tmp'
$Cache=Join-Path $Root '.cache'
foreach($p in @($Tmp,$Cache,(Join-Path $Cache 'pip'),(Join-Path $Cache 'huggingface'),(Join-Path $Cache 'torch'),(Join-Path $Cache 'matplotlib'))){
 [void](New-Item -ItemType Directory -Force -Path $p)
}
$env:TMP=$Tmp;$env:TEMP=$Tmp;$env:TMPDIR=$Tmp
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
  $Parts=$Name.Split('/')
  if($Name.StartsWith('/') -or $Name.Contains(':') -or $Name.Contains('//') -or
     $Parts -contains '..' -or $Parts -contains '.' -or $Name.StartsWith('~')){
      Fail024 "Unsafe ZIP entry: $Name"
  }
 }
} finally {$Archive.Dispose()}
$Staging=Join-Path $Tmp ('install024-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Force -Path $Staging)
try {
 Write-Host '[024/INSTALL] Extracting and validating all payload files...'
 Expand-Archive -LiteralPath $Zip -DestinationPath $Staging -Force
 $MfPath=Join-Path $Staging 'manifest.json'
 if(-not (Test-Path -LiteralPath $MfPath -PathType Leaf)){Fail024 'manifest.json not found'}
 $Manifest=Get-Content -LiteralPath $MfPath -Raw | ConvertFrom-Json
 if([string]$Manifest.patch -ne '024'){Fail024 'Unexpected patch version'}
 $Installer=Join-Path $Staging 'Run-CausaVeri-Upgrade024.ps1'
 $InstallerSHA=(Get-FileHash -LiteralPath $Installer -Algorithm SHA256).Hash.ToLowerInvariant()
 if($InstallerSHA -ne [string]$Manifest.installer_sha256){Fail024 'Installer self-hash verification failed'}
 if(@($Manifest.files).Count -lt 11){Fail024 'Incomplete package manifest'}
 foreach($Item in $Manifest.files){
   $Rel=[string]$Item.path
   if(-not $Rel.StartsWith('payload/validation_024/',[StringComparison]::Ordinal) -or
      $Rel.Contains(':') -or $Rel.Contains('..') -or [IO.Path]::IsPathRooted($Rel)){
       Fail024 "Bad manifest path: $Rel"
   }
   $Source=Join-Path $Staging $Rel.Replace('/','\')
   if(-not (Test-Path -LiteralPath $Source -PathType Leaf)){Fail024 "Missing source: $Rel"}
   $Hash=(Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash.ToLowerInvariant()
   if($Hash -ne [string]$Item.sha256){Fail024 "SHA mismatch: $Rel"}
   $Target=Join-Path $Root $Rel.Substring(8).Replace('/','\')
   if(Test-Path -LiteralPath $Target){
      $Old=(Get-FileHash -LiteralPath $Target -Algorithm SHA256).Hash.ToLowerInvariant()
      if($Old -ne $Hash){Fail024 "Refusing to overwrite different existing file: $Target"}
   }
 }
 foreach($Item in $Manifest.files){
   $Rel=[string]$Item.path
   $Target=Join-Path $Root $Rel.Substring(8).Replace('/','\')
   if(-not (Test-Path -LiteralPath $Target)){
       [void](New-Item -ItemType Directory -Force -Path (Split-Path $Target -Parent))
       Copy-Item -LiteralPath (Join-Path $Staging $Rel.Replace('/','\')) -Destination $Target
   }
 }
 Write-Host "[024/INSTALL] Verified $(@($Manifest.files).Count) additive files with SHA-256."
} finally {
 if(Test-Path -LiteralPath $Staging){Remove-Item -LiteralPath $Staging -Recurse -Force}
}
$OldPY=$env:PYTHONPATH
$ImportRels=@('validation_024\src','validation_021\src','validation_007\src','validation_006\src',
 'validation_005\src','validation_004\src','validation_003\src')
if($Mode -ne 'audit'){
 foreach($Rel in $ImportRels[1..($ImportRels.Count-1)]){
  if(-not (Test-Path -LiteralPath (Join-Path $Root $Rel) -PathType Container)){
     Fail024 "Prior RGB module not installed: $Rel"
  }
 }
}
$env:PYTHONPATH=(@($ImportRels | ForEach-Object {Join-Path $Root $_}) -join ';')+$(if($OldPY){';'+$OldPY}else{''})
$Run='upgrade024-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+([guid]::NewGuid().ToString('N').Substring(0,6))
$Logs=Join-Path $Root 'validation_024\logs'
[void](New-Item -ItemType Directory -Force -Path $Logs)
$Transcript=Join-Path $Logs ($Run+'.txt')
$Started=$false
try {
 Start-Transcript -Path $Transcript -Force | Out-Null
 $Started=$true
 Write-Host '[024/TEST] Running isolated offline tests, including exact bootstrap reconciliation...'
 $ErrorActionPreference='Continue'
 try { & $Python -m unittest discover -s (Join-Path $Root 'validation_024\tests') -v; $TestExit=$LASTEXITCODE }
 finally {$ErrorActionPreference='Stop'}
 if($TestExit -ne 0){Fail024 "Unit tests failed: $TestExit"}
 Write-Host '[024/RUN] Running statistics, upstream PPO and real local Qwen evaluation...'
 $Args024=@('-u','-m','causaveri_upgrade024.run','--project-root',$Root,'--run-id',$Run,
   '--mode',$Mode,'--neural-frames',[string]$NeuralFrames,
   '--neural-eval-episodes',[string]$NeuralEvalEpisodes,
   '--neural-seeds',[string]$NeuralSeeds,
   '--vlm-url',$VLMUrl,'--grounding-examples',[string]$GroundingExamples,
   '--grounding-seeds',[string]$GroundingSeeds,
   '--vlm-action-steps',[string]$VLMActionSteps,
   '--vlm-episodes',[string]$VLMActionEpisodes,
   '--vlm-timeout',[string]$VLMTimeout)
 if($AllowNetwork){$Args024+='--allow-network'}
 $ErrorActionPreference='Continue'
 try { & $Python @Args024; $RunExit=$LASTEXITCODE }
 finally {$ErrorActionPreference='Stop'}
 $Output=Join-Path $Root ('validation_024\runs\'+$Run)
 Write-Host "[024/FILES] Combined report: $(Join-Path $Output 'UPGRADE024_REPORT.md')"
 Write-Host "[024/FILES] Combined status: $(Join-Path $Output 'UPGRADE024_STATUS.json')"
 Write-Host "[024/FILES] Logs: $Transcript"
 if($RunExit -ne 0){
  Fail024 'One or more research tracks blocked or incomplete. Earlier results preserved. Inspect UPGRADE024_STATUS.json; no fake successes.'
 }
 Write-Host '[024/COMPLETE] All requested tracks executed. Scientific superiority still requires independent evaluation.'
} finally {
 if($Started){Stop-Transcript | Out-Null}
 $env:PYTHONPATH=$OldPY
}

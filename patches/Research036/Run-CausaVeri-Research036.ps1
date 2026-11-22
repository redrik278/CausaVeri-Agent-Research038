param(
 [Parameter(Mandatory=$true)][string]$ZipPath,
 [Parameter(Mandatory=$true)][string]$ProjectDir,
 [ValidateSet('all','native','vision','external')][string]$Mode='all',
 [bool]$EnableQwen=$true,
 [bool]$AutoStartQwen=$true,
 [int]$Repeats=5,
 [int]$Seeds=10,
 [int]$Budget=110,
 [int]$Bootstrap=900,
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
function Stop036([string]$Why){throw "[RESEARCH036/ERROR] $Why"}
function EnsureDir([string]$P){[void](New-Item -ItemType Directory -Force -Path $P)}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$Zip=[IO.Path]::GetFullPath($ZipPath)
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){Stop036 'Project must stay under G:\'}
if(-not $Zip.StartsWith('F:\Downloads\',[StringComparison]::OrdinalIgnoreCase)){Stop036 'Save ZIP under F:\Downloads'}
if(-not (Test-Path -LiteralPath $Zip -PathType Leaf)){Stop036 "Package ZIP missing: $Zip"}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Stop036 "Project missing: $Root"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Stop036 'Existing Python3.11 virtualenv missing'}
$ManifestFile=Join-Path $PSScriptRoot 'manifest.json'
if(-not (Test-Path -LiteralPath $ManifestFile -PathType Leaf)){Stop036 'manifest.json not found beside installer'}
$Manifest=Get-Content -LiteralPath $ManifestFile -Raw | ConvertFrom-Json
if([string]$Manifest.patch -ne 'Research036'){Stop036 'Unexpected installer identity'}
if((Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne [string]$Manifest.installer_sha256){Stop036 'Installer file SHA-256 mismatch'}
$Temp=Join-Path $Root '.tmp'
$Cache=Join-Path $Root '.cache'
$LogDir=Join-Path $Root 'validation_036\logs'
foreach($Folder in @($Temp,$Cache,$LogDir,(Join-Path $Cache 'torch'),(Join-Path $Cache 'pip'),(Join-Path $Cache 'huggingface'))){EnsureDir $Folder}
$env:TEMP=$Temp;$env:TMP=$Temp
$env:PYTHONUTF8='1';$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYGAME_HIDE_SUPPORT_PROMPT='1'
$env:PIP_CACHE_DIR=Join-Path $Cache 'pip'
$env:TORCH_HOME=Join-Path $Cache 'torch'
$env:HF_HOME=Join-Path $Cache 'huggingface'
$env:XDG_CACHE_HOME=$Cache
# Check archive for traversal/absolute paths before unpacking anything.
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($Zip)
try {
 foreach($Entry in $Archive.Entries){
  $Name=$Entry.FullName.Replace('\','/')
  $Segments=$Name.Split('/')
  if($Name.StartsWith('/') -or $Name.Contains(':') -or $Name.Contains('//') -or
      $Segments -contains '..' -or $Segments -contains '.') {Stop036 "Unsafe archive entry: $Name"}
 }
} finally {$Archive.Dispose()}
$StageDir=Join-Path $Temp ('research036-'+[guid]::NewGuid().ToString('N'))
EnsureDir $StageDir
try {
 Expand-Archive -LiteralPath $Zip -DestinationPath $StageDir -Force
 $StagedManifest=Get-Content -LiteralPath (Join-Path $StageDir 'manifest.json') -Raw | ConvertFrom-Json
 if([string]$StagedManifest.patch -ne 'Research036'){Stop036 'Staged manifest identity mismatch'}
 $ZippedInstaller=Join-Path $StageDir 'Run-CausaVeri-Research036.ps1'
 if((Get-FileHash -LiteralPath $ZippedInstaller -Algorithm SHA256).Hash.ToLowerInvariant() -ne [string]$Manifest.installer_sha256){Stop036 'ZIP installer hash mismatch'}
 if(@($StagedManifest.files).Count -ne @($Manifest.files).Count){Stop036 'Package file count changed'}
 if(@($StagedManifest.files).Count -lt 9){Stop036 'Incomplete package payload'}
 foreach($Record in $StagedManifest.files){
  $Relative=[string]$Record.path
  if(-not $Relative.StartsWith('payload/validation_036/',[StringComparison]::Ordinal) -or
     $Relative.Contains('..') -or $Relative.Contains(':') -or [IO.Path]::IsPathRooted($Relative)){
     Stop036 "Unsafe manifest path: $Relative"
  }
  $Source=Join-Path $StageDir $Relative.Replace('/','\')
  if(-not (Test-Path -LiteralPath $Source -PathType Leaf)){Stop036 "Payload missing: $Relative"}
  $Digest=(Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash.ToLowerInvariant()
  if($Digest -ne [string]$Record.sha256){Stop036 "Payload checksum mismatch: $Relative"}
  $Destination=Join-Path $Root $Relative.Substring(8).Replace('/','\')
  if(Test-Path -LiteralPath $Destination){
   if((Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Digest){Stop036 "Modified existing file, refusing to overwrite: $Destination"}
  }
 }
 foreach($Record in $StagedManifest.files){
  $Relative=[string]$Record.path
  $Destination=Join-Path $Root $Relative.Substring(8).Replace('/','\')
  if(-not (Test-Path -LiteralPath $Destination)){
   EnsureDir (Split-Path $Destination -Parent)
   Copy-Item -LiteralPath (Join-Path $StageDir $Relative.Replace('/','\')) -Destination $Destination
  }
 }
 Write-Host "[RESEARCH036/INSTALL] Verified $(@($StagedManifest.files).Count) additive files. Prior sources unchanged."
} finally {if(Test-Path -LiteralPath $StageDir){Remove-Item -LiteralPath $StageDir -Force -Recurse}}
$SourceDirs=Get-ChildItem -LiteralPath $Root -Directory -Filter 'validation_*' |
  ForEach-Object {Join-Path $_.FullName 'src'} |
  Where-Object {Test-Path -LiteralPath $_ -PathType Container}
$PatchDirs=Get-ChildItem -LiteralPath (Join-Path $Root 'patches') -Directory -ErrorAction SilentlyContinue |
  ForEach-Object {Join-Path $_.FullName 'src'} |
  Where-Object {Test-Path -LiteralPath $_ -PathType Container}
$Vendor=Join-Path $Root 'validation_024\vendor_site'
if(-not (Test-Path -LiteralPath $Vendor -PathType Container)){Stop036 'Audited vendor Python packages not installed'}
$PriorPythonPath=$env:PYTHONPATH
$Paths=@((Join-Path $Root 'validation_036\src'))+@($SourceDirs)+@($PatchDirs)+@($Vendor)
$env:PYTHONPATH=($Paths | Select-Object -Unique) -join ';'
if($PriorPythonPath){$env:PYTHONPATH+=';'+$PriorPythonPath}
$Log=Join-Path $LogDir ('research036-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.log')
$TranscriptStarted=$false
try {
 Start-Transcript -Path $Log -Force | Out-Null
 $TranscriptStarted=$true
 # Windows PowerShell 5.1 removes embedded Python literal quotes in -c args.
 # An import-only preflight contains no embedded quotes.
 $Check='import causaveri036, causaveri035, causaveri034.native, causaveri_finalval.world, causaveri_nav007b.runner, causaveri_pathb.server'
 $ErrorActionPreference='Continue'
 try {& $Python -c $Check; $PreflightExit=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 if($PreflightExit -ne 0){Stop036 'Python import preflight failed; no experiments started'}
 Write-Host '[RESEARCH036/PREFLIGHT] Existing research and RGB modules import successfully.'
 Write-Host '[RESEARCH036/TEST] Running new behavioral and reporting regression tests...'
 $ErrorActionPreference='Continue'
 try {& $Python -m unittest discover -s (Join-Path $Root 'validation_036\tests') -v; $TestsExit=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 if($TestsExit -ne 0){Stop036 "Regression tests failed ($TestsExit); experiments not started"}
 $Args=@('-u','-m','causaveri036.main','--project',$Root,'--mode',$Mode,
      '--repeats',[string]$Repeats,'--seeds',[string]$Seeds,
      '--budget',[string]$Budget,'--bootstrap',[string]$Bootstrap,
      '--babyai-seeds',[string]$BabyAISeeds,'--rgb-seeds',[string]$RGBSeeds,
      '--vision-train',[string]$VisionTrain,'--qwen-seeds',[string]$QwenSeeds,
      '--qwen-steps',[string]$QwenSteps,'--qwen-calls',[string]$QwenCalls,
      '--vlm-timeout',[string]$VLMTimeout)
 if($EnableQwen){$Args+='--qwen'}
 if($AutoStartQwen){$Args+='--auto-start-qwen'}
 if($ExternalDataset){$Args+=@('--external-dataset',$ExternalDataset)}
 if($ResumeRun){$Args+=@('--resume-run',$ResumeRun)}
 Write-Host '[RESEARCH036/START] Consolidated capacity-matched, RGB/Qwen and evidence campaign.'
 $ErrorActionPreference='Continue'
 try {& $Python @Args; $RunExit=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 Write-Host "[RESEARCH036/OUTPUT] $Root\validation_036\runs"
 Write-Host "[RESEARCH036/LOG] $Log"
 if($RunExit -ne 0){Stop036 'One or more computational stages are blocked. See MASTER036_STATUS.json; use -ResumeRun to avoid repeating successful stages.'}
 Write-Host '[RESEARCH036/DONE] Requested computational stages executed. Scientific gates are separate.'
} finally {
 $env:PYTHONPATH=$PriorPythonPath
 if($TranscriptStarted){try {Stop-Transcript | Out-Null}catch{}}
}

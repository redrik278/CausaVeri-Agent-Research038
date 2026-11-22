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
 [int]$InterventionSeeds=8,
 [int]$RGBTrain=9,
 [int]$QwenSeeds=2,
 [int]$QwenSteps=110,
 [int]$VLMTimeout=180,
 [string]$ExternalDataset='',
 [string]$ResumeRun=''
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Stop037([string]$why){throw "[RESEARCH037/ERROR] $why"}
function MkDir([string]$path){[void](New-Item -ItemType Directory -Force -Path $path)}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$Zip=[IO.Path]::GetFullPath($ZipPath)
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){Stop037 'Project must stay on G: drive'}
if(-not $Zip.StartsWith('F:\Downloads\',[StringComparison]::OrdinalIgnoreCase)){Stop037 'ZIP must be saved under F:\Downloads'}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Stop037 "Project not found: $Root"}
if(-not (Test-Path -LiteralPath $Zip -PathType Leaf)){Stop037 "Research ZIP missing: $Zip"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Stop037 'Existing project Python venv not found'}
$ManifestPath=Join-Path $PSScriptRoot 'manifest.json'
if(-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)){Stop037 'manifest.json missing beside installer'}
$Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
if([string]$Manifest.patch -ne 'Research037'){Stop037 'Unexpected research installer identity'}
if((Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne [string]$Manifest.installer_sha256){Stop037 'Installer SHA-256 mismatch'}
$Cache=Join-Path $Root '.cache'
$Tmp=Join-Path $Root '.tmp'
$LogDir=Join-Path $Root 'validation_037\logs'
foreach($d in @($Cache,$Tmp,$LogDir,(Join-Path $Cache 'pip'),(Join-Path $Cache 'torch'),(Join-Path $Cache 'huggingface'))){MkDir $d}
$env:TEMP=$Tmp;$env:TMP=$Tmp;$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1';$env:PYGAME_HIDE_SUPPORT_PROMPT='1'
$env:PIP_CACHE_DIR=Join-Path $Cache 'pip';$env:TORCH_HOME=Join-Path $Cache 'torch'
$env:HF_HOME=Join-Path $Cache 'huggingface';$env:XDG_CACHE_HOME=$Cache
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($Zip)
try {
 foreach($entry in $Archive.Entries){
  $n=$entry.FullName.Replace('\','/');$parts=$n.Split('/')
  if($n.StartsWith('/') -or $n.Contains(':') -or $n.Contains('//') -or $parts -contains '..' -or $parts -contains '.'){
   Stop037 "Unsafe ZIP entry: $n"
  }
 }
} finally {$Archive.Dispose()}
$StageDir=Join-Path $Tmp ('research037-staging-'+[guid]::NewGuid().ToString('N'))
MkDir $StageDir
try {
 Expand-Archive -LiteralPath $Zip -DestinationPath $StageDir -Force
 $Inside=Get-Content -LiteralPath (Join-Path $StageDir 'manifest.json') -Raw | ConvertFrom-Json
 if([string]$Inside.patch -ne 'Research037'){Stop037 'ZIP manifest research ID mismatch'}
 if((Get-FileHash -LiteralPath (Join-Path $StageDir 'manifest.json') -Algorithm SHA256).Hash.ToLowerInvariant() -ne (Get-FileHash -LiteralPath $ManifestPath -Algorithm SHA256).Hash.ToLowerInvariant()){Stop037 'Staged and extracted manifest differ'}
 if((Get-FileHash -LiteralPath (Join-Path $StageDir 'Run-CausaVeri-Research037.ps1') -Algorithm SHA256).Hash.ToLowerInvariant() -ne [string]$Manifest.installer_sha256){Stop037 'Zipped installer SHA-256 mismatch'}
 if(@($Inside.files).Count -ne @($Manifest.files).Count -or @($Inside.files).Count -lt 8){Stop037 'Incomplete or inconsistent payload manifest'}
 foreach($record in $Inside.files){
  $rel=[string]$record.path
  if(-not $rel.StartsWith('payload/validation_037/',[StringComparison]::Ordinal) -or $rel.Contains('..') -or $rel.Contains(':') -or [IO.Path]::IsPathRooted($rel)){
   Stop037 "Unsafe payload path: $rel"
  }
  $source=Join-Path $StageDir $rel.Replace('/','\')
  if(-not (Test-Path -LiteralPath $source -PathType Leaf)){Stop037 "Missing payload file: $rel"}
  $digest=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
  if($digest -ne [string]$record.sha256){Stop037 "Checksum mismatch for $rel"}
  $dest=Join-Path $Root $rel.Substring(8).Replace('/','\')
  if(Test-Path -LiteralPath $dest -PathType Leaf){
   if((Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $digest){Stop037 "Refusing to overwrite existing modified file: $dest"}
  }
 }
 foreach($record in $Inside.files){
  $rel=[string]$record.path
  $dest=Join-Path $Root $rel.Substring(8).Replace('/','\')
  if(-not (Test-Path -LiteralPath $dest -PathType Leaf)){
   MkDir (Split-Path $dest -Parent)
   Copy-Item -LiteralPath (Join-Path $StageDir $rel.Replace('/','\')) -Destination $dest
  }
 }
 Write-Host "[RESEARCH037/INSTALL] Verified $(@($Inside.files).Count) additive files. Previous research unchanged."
} finally {if(Test-Path -LiteralPath $StageDir){Remove-Item -LiteralPath $StageDir -Recurse -Force}}
# Populate imports from the already-installed 003..036 packages. Avoid the
# earlier Research034 import-path omission and Research035 Python -c quoting bug.
$Sources=Get-ChildItem -LiteralPath $Root -Directory -Filter 'validation_*' |
 ForEach-Object {Join-Path $_.FullName 'src'} |
 Where-Object {Test-Path -LiteralPath $_ -PathType Container}
$PatchSourceRoot=Join-Path $Root 'patches'
$PatchSources=@()
if(Test-Path -LiteralPath $PatchSourceRoot){
 $PatchSources=Get-ChildItem -LiteralPath $PatchSourceRoot -Directory |
  ForEach-Object {Join-Path $_.FullName 'src'} |
  Where-Object {Test-Path -LiteralPath $_ -PathType Container}
}
$Vendor=Join-Path $Root 'validation_024\vendor_site'
if(-not (Test-Path -LiteralPath $Vendor -PathType Container)){Stop037 'Audited Python vendor site missing'}
$OldPythonPath=$env:PYTHONPATH
$env:PYTHONPATH=(@((Join-Path $Root 'validation_037\src'))+@($Sources)+@($PatchSources)+@($Vendor) | Select-Object -Unique) -join ';'
if($OldPythonPath){$env:PYTHONPATH+=';'+$OldPythonPath}
$Log=Join-Path $LogDir ('research037-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.log')
$Transcript=$false
try {
 Start-Transcript -Path $Log -Force | Out-Null
 $Transcript=$true
 # Import only: no quoted strings inside Python -c, compatible with Windows PS5.1.
 $Check='import causaveri037, causaveri036, causaveri035, causaveri034.native, causaveri_finalval.world, causaveri_pathb.server, causaveri_nav007b.runner'
 $ErrorActionPreference='Continue'
 try {& $Python -c $Check; $PreflightExit=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 if($PreflightExit -ne 0){Stop037 'Python dependency preflight failed: research run not started'}
 Write-Host '[RESEARCH037/PREFLIGHT] Existing native, model, and visual dependencies import.'
 Write-Host '[RESEARCH037/TEST] Running regression tests before experiments...'
 $ErrorActionPreference='Continue'
 try {& $Python -m unittest discover -s (Join-Path $Root 'validation_037\tests') -v; $TestExit=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 if($TestExit -ne 0){Stop037 "Regression tests failed ($TestExit): experiments not started"}
 $Params=@('-u','-m','causaveri037.main','--project',$Root,'--mode',$Mode,
   '--repeats',[string]$Repeats,'--seeds',[string]$Seeds,'--budget',[string]$Budget,
   '--bootstrap',[string]$Bootstrap,'--babyai-seeds',[string]$BabyAISeeds,
   '--intervention-seeds',[string]$InterventionSeeds,'--rgb-train',[string]$RGBTrain,
   '--qwen-seeds',[string]$QwenSeeds,'--qwen-steps',[string]$QwenSteps,
   '--vlm-timeout',[string]$VLMTimeout)
 if($EnableQwen){$Params+='--enable-qwen'}
 if($AutoStartQwen){$Params+='--auto-start-qwen'}
 if($ExternalDataset){$Params+=@('--external-dataset',$ExternalDataset)}
 if($ResumeRun){$Params+=@('--resume-run',$ResumeRun)}
 Write-Host '[RESEARCH037/START] Single technical campaign; no manuscript; previous checkpoints reused.'
 $ErrorActionPreference='Continue'
 try {& $Python @Params; $ExitCode=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 Write-Host "[RESEARCH037/OUTPUT] $Root\validation_037\runs"
 Write-Host "[RESEARCH037/LOG] $Log"
 if($ExitCode -ne 0){Stop037 'One or more computational tracks blocked. Inspect MASTER037_STATUS.json; use -ResumeRun for completed-stage reuse.'}
 Write-Host '[RESEARCH037/DONE] Requested computations completed. Scientific claims evaluated separately.'
} finally {
 $env:PYTHONPATH=$OldPythonPath
 if($Transcript){try {Stop-Transcript | Out-Null}catch{}}
}

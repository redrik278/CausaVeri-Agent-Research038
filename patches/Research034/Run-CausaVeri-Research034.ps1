param(
 [Parameter(Mandatory=$true)][string]$ZipPath,
 [Parameter(Mandatory=$true)][string]$ProjectDir,
 [ValidateSet('all','offline')][string]$Mode='all',
 [bool]$EnableQwen=$true,
 [bool]$AutoStartQwen=$true,
 [int]$Repeats=5,
 [int]$Seeds=10,
 [int]$Budget=110,
 [int]$BabyAISeeds=3,
 [int]$InterventionSeeds=10,
 [int]$RGBSeeds=2,
 [int]$VisionTrain=9,
 [int]$QwenCalls=3,
 [int]$RawQwenSteps=25,
 [int]$VLMTimeout=180,
 [string]$ExternalDataset=''
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Fail([string]$What){throw "[RESEARCH034/ERROR] $What"}
function MakeDir([string]$P){[void](New-Item -ItemType Directory -Force -Path $P)}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$Zip=[IO.Path]::GetFullPath($ZipPath)
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){Fail 'Use the existing project on G: only'}
if(-not $Zip.StartsWith('F:\Downloads\',[StringComparison]::OrdinalIgnoreCase)){Fail 'Save the archive in F:\Downloads'}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){Fail "Missing project $Root"}
if(-not (Test-Path -LiteralPath $Zip -PathType Leaf)){Fail "Missing archive $Zip"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){Fail 'Existing project .venv Python not installed'}
$Installer=$PSCommandPath
$ManifestFile=Join-Path $PSScriptRoot 'manifest.json'
if(-not (Test-Path -LiteralPath $ManifestFile -PathType Leaf)){Fail 'Installer manifest missing'}
$Manifest=Get-Content -LiteralPath $ManifestFile -Raw | ConvertFrom-Json
if([string]$Manifest.patch -ne 'Research034'){Fail 'Unexpected patch identifier'}
$InstallerHash=(Get-FileHash -LiteralPath $Installer -Algorithm SHA256).Hash.ToLowerInvariant()
if($InstallerHash -ne [string]$Manifest.installer_sha256){Fail 'Installer SHA-256 mismatch'}
$TempRoot=Join-Path $Root '.tmp'
$CacheRoot=Join-Path $Root '.cache'
foreach($Dir in @($TempRoot,$CacheRoot,(Join-Path $CacheRoot 'pip'),
                   (Join-Path $CacheRoot 'torch'),(Join-Path $CacheRoot 'huggingface'),
                   (Join-Path $Root 'validation_034\logs'))){MakeDir $Dir}
$env:TEMP=$TempRoot;$env:TMP=$TempRoot
$env:TORCH_HOME=Join-Path $CacheRoot 'torch'
$env:PIP_CACHE_DIR=Join-Path $CacheRoot 'pip'
$env:HF_HOME=Join-Path $CacheRoot 'huggingface'
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYGAME_HIDE_SUPPORT_PROMPT='1'
$env:XDG_CACHE_HOME=$CacheRoot
# Reject traversal and absolute ZIP paths before extracting any entry.
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Z=[IO.Compression.ZipFile]::OpenRead($Zip)
try {
 foreach($E in $Z.Entries){
  $N=$E.FullName.Replace('\','/')
  $P=$N.Split('/')
  if($N.StartsWith('/') -or $N.Contains(':') -or $P -contains '..' -or
     $P -contains '.' -or $N.Contains('//')){Fail "Unsafe archive entry $N"}
 }
} finally {$Z.Dispose()}
$Stage=Join-Path $TempRoot ('research034-'+[guid]::NewGuid().ToString('N'))
MakeDir $Stage
try {
 Expand-Archive -LiteralPath $Zip -DestinationPath $Stage -Force
 $StagedManifest=Get-Content -LiteralPath (Join-Path $Stage 'manifest.json') -Raw | ConvertFrom-Json
 if([string]$StagedManifest.patch -ne 'Research034'){Fail 'Staged package identifier mismatch'}
 $StagedInstaller=Join-Path $Stage 'Run-CausaVeri-Research034.ps1'
 if((Get-FileHash -LiteralPath $StagedInstaller -Algorithm SHA256).Hash.ToLowerInvariant() -ne [string]$Manifest.installer_sha256){
   Fail 'Staged installer SHA-256 mismatch'
 }
 if(@($Manifest.files).Count -ne @($StagedManifest.files).Count){Fail 'Manifest payload count mismatch'}
 if(@($StagedManifest.files).Count -lt 10){Fail 'Incomplete package payload'}
 foreach($F in $StagedManifest.files){
  $Rel=[string]$F.path
  if(-not $Rel.StartsWith('payload/validation_034/',[StringComparison]::Ordinal) -or
     $Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)){
    Fail "Unsafe payload path $Rel"
  }
  $Src=Join-Path $Stage $Rel.Replace('/','\')
  if(-not (Test-Path -LiteralPath $Src -PathType Leaf)){Fail "Missing payload $Rel"}
  $Hash=(Get-FileHash -LiteralPath $Src -Algorithm SHA256).Hash.ToLowerInvariant()
  if($Hash -ne [string]$F.sha256){Fail "Payload SHA-256 mismatch $Rel"}
  $Dest=Join-Path $Root $Rel.Substring(8).Replace('/','\')
  if(Test-Path -LiteralPath $Dest){
   if((Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Hash){
      Fail "Refusing to overwrite modified existing file $Dest"
   }
  }
 }
 foreach($F in $StagedManifest.files){
  $Rel=[string]$F.path
  $Dest=Join-Path $Root $Rel.Substring(8).Replace('/','\')
  if(-not (Test-Path -LiteralPath $Dest)){
    MakeDir (Split-Path -Parent $Dest)
    Copy-Item -LiteralPath (Join-Path $Stage $Rel.Replace('/','\')) -Destination $Dest
  }
 }
 Write-Host "[RESEARCH034/INSTALL] Verified $(@($StagedManifest.files).Count) additive files; original project sources unchanged."
} finally {
 if(Test-Path -LiteralPath $Stage){Remove-Item -LiteralPath $Stage -Recurse -Force}
}
$Paths=@('validation_034\src')
if($Mode -eq 'all'){
 $Required=@('validation_pathb\src','validation_021\src','validation_024\src',
             'validation_007b\src','validation_007\src','validation_006\src',
             'validation_005\src','validation_024\vendor_site')
 foreach($Rel in $Required){
  if(-not (Test-Path -LiteralPath (Join-Path $Root $Rel) -PathType Container)){
      Fail "Missing existing required source $Rel. Original project remains untouched."
  }
 }
 $Paths+=$Required
}
$OriginalPythonPath=$env:PYTHONPATH
$env:PYTHONPATH=($Paths | ForEach-Object {Join-Path $Root $_}) -join ';'
if($OriginalPythonPath){$env:PYTHONPATH+=';'+$OriginalPythonPath}
$Log=Join-Path $Root ('validation_034\logs\research034-'+(Get-Date -Format yyyyMMdd-HHmmss)+'.log')
$TranscriptStarted=$false
try {
 Start-Transcript -Path $Log -Force | Out-Null
 $TranscriptStarted=$true
 Write-Host '[RESEARCH034/TEST] Running 24+ local regression tests...'
 $ErrorActionPreference='Continue'
 try{& $Python -m unittest discover -s (Join-Path $Root 'validation_034\tests') -v; $TestsExit=$LASTEXITCODE}
 finally{$ErrorActionPreference='Stop'}
 if($TestsExit -ne 0){Fail "Tests failed exit=$TestsExit. No native experiments started."}
 $Argv=@('-u','-m','causaveri034.main','--project',$Root,'--mode',$Mode,
    '--repeats',[string]$Repeats,'--seeds',[string]$Seeds,
    '--budget',[string]$Budget,'--babyai-seeds',[string]$BabyAISeeds,
    '--intervention-seeds',[string]$InterventionSeeds,
    '--rgb-seeds',[string]$RGBSeeds,'--vision-train',[string]$VisionTrain,
    '--qwen-calls',[string]$QwenCalls,'--raw-qwen-steps',[string]$RawQwenSteps,
    '--vlm-timeout',[string]$VLMTimeout)
 if($EnableQwen){$Argv+='--qwen'}
 if($AutoStartQwen){$Argv+='--auto-start-qwen'}
 if($ExternalDataset){$Argv+=@('--external-dataset',$ExternalDataset)}
 Write-Host "[RESEARCH034/START] Mode=$Mode; Qwen=$EnableQwen; independent new test seeds."
 $ErrorActionPreference='Continue'
 try{& $Python @Argv; $ExecutionExit=$LASTEXITCODE}
 finally{$ErrorActionPreference='Stop'}
 Write-Host "[RESEARCH034/OUTPUT] $Root\validation_034\runs"
 Write-Host "[RESEARCH034/LOG] $Log"
 if($ExecutionExit -ne 0){Fail 'One or more requested tracks could not execute. Inspect the newest MASTER034_STATUS.json for exact blockers.'}
 Write-Host '[RESEARCH034/DONE] Executed technical campaign; scientific superiority is separately evaluated.'
} finally {
 $env:PYTHONPATH=$OriginalPythonPath
 if($TranscriptStarted){try{Stop-Transcript | Out-Null}catch{}}
}

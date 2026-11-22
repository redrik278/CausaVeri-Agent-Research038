param(
 [Parameter(Mandatory=$true)][string]$ZipPath,
 [Parameter(Mandatory=$true)][string]$ProjectDir,
 [ValidateSet('all','audit','mechanisms','vision','neural')][string]$Mode='all',
 [ValidateSet('minigrid','abstract')][string]$Engine='minigrid',
 [bool]$AutoStartQwen=$true,
 [bool]$KeepStartedServer=$false,
 [int]$Repeats=5,
 [int]$Seeds=12,
 [int]$TrainEpisodes=35,
 [int]$Budget=110,
 [int]$BabyAISeeds=3,
 [double]$Rate=0.55,
 [int]$Bootstrap=700,
 [int]$VisionTrain=9,
 [int]$VisionSeeds=3,
 [int]$VisionSteps=80,
 [int]$QwenEpisodes=2,
 [int]$QwenSteps=25,
 [int]$Grounding=9,
 [int]$VLMTimeout=180,
 [int]$NeuralFrames=80000,
 [int]$NeuralSeeds=3,
 [int]$NeuralEpisodes=40
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function StopPathB([string]$Why){throw "[PATHB/STOP] $Why"}
function Folder([string]$P){[void](New-Item -ItemType Directory -Force -Path $P)}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$Zip=[IO.Path]::GetFullPath($ZipPath)
if (-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){StopPathB 'Project must stay on G: drive'}
if (-not $Zip.StartsWith('F:\Downloads\',[StringComparison]::OrdinalIgnoreCase)){StopPathB 'ZIP must stay in F:\Downloads'}
if (-not (Test-Path -LiteralPath $Zip -PathType Leaf)){StopPathB "ZIP missing: $Zip"}
if (-not (Test-Path -LiteralPath $Root -PathType Container)){StopPathB "Project missing: $Root"}
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)){StopPathB 'Existing Python environment missing'}
$Launcher=$PSScriptRoot
$ManifestPath=Join-Path $Launcher 'manifest.json'
if (-not (Test-Path -LiteralPath $ManifestPath)){StopPathB 'manifest.json not found beside installer'}
$Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
if ([string]$Manifest.patch -ne 'PathB025-027'){StopPathB 'Unexpected package manifest'}
$Hash=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()
if ($Hash -ne [string]$Manifest.installer_sha256){StopPathB 'Installer file failed SHA-256 verification'}
$Tmp=Join-Path $Root '.tmp'
$Cache=Join-Path $Root '.cache'
foreach($folder in @($Tmp,$Cache,(Join-Path $Cache 'pip'),(Join-Path $Cache 'torch'),
                       (Join-Path $Cache 'huggingface'),(Join-Path $Cache 'matplotlib'),
                       (Join-Path $Root 'validation_pathb\logs'))){Folder $folder}
$env:TEMP=$Tmp;$env:TMP=$Tmp
$env:PYTHONDONTWRITEBYTECODE='1';$env:PYTHONUTF8='1'
$env:PYGAME_HIDE_SUPPORT_PROMPT='1'
$env:PIP_CACHE_DIR=Join-Path $Cache 'pip'
$env:TORCH_HOME=Join-Path $Cache 'torch'
$env:HF_HOME=Join-Path $Cache 'huggingface'
$env:XDG_CACHE_HOME=$Cache
$env:MPLCONFIGDIR=Join-Path $Cache 'matplotlib'
# Validate every ZIP entry before extracting.
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($Zip)
try {
 foreach ($Entry in $Archive.Entries) {
  $Name=$Entry.FullName.Replace('\','/')
  $Parts=$Name.Split('/')
  if ($Name.StartsWith('/') -or $Name.Contains(':') -or $Name.Contains('//') -or
      $Parts -contains '..' -or $Parts -contains '.' -or $Name.StartsWith('~')){
    StopPathB "Unsafe ZIP entry: $Name"
  }
 }
} finally {$Archive.Dispose()}
$Staging=Join-Path $Tmp ('pathb-staging-'+[guid]::NewGuid().ToString('N'))
Folder $Staging
try {
 Expand-Archive -LiteralPath $Zip -DestinationPath $Staging -Force
 $M=Get-Content -LiteralPath (Join-Path $Staging 'manifest.json') -Raw | ConvertFrom-Json
 if ([string]$M.patch -ne 'PathB025-027'){StopPathB 'ZIP manifest patch ID mismatch'}
 if ((Get-FileHash -LiteralPath (Join-Path $Staging 'Run-CausaVeri-PathB025-027.ps1') -Algorithm SHA256).Hash.ToLowerInvariant() -ne [string]$M.installer_sha256){
   StopPathB 'Staged installer integrity mismatch'
 }
 if (@($M.files).Count -lt 8){StopPathB 'Incomplete payload manifest'}
 foreach($Item in $M.files){
  $Rel=[string]$Item.path
  if (-not $Rel.StartsWith('payload/validation_pathb/',[StringComparison]::Ordinal) -or
      $Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)){
      StopPathB "Bad manifest path: $Rel"
  }
  $Source=Join-Path $Staging $Rel.Replace('/','\')
  if (-not (Test-Path -LiteralPath $Source -PathType Leaf)){StopPathB "Missing payload: $Rel"}
  $Checksum=(Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($Checksum -ne [string]$Item.sha256){StopPathB "Source checksum mismatch: $Rel"}
  $Destination=Join-Path $Root $Rel.Substring(8).Replace('/','\')
  if (Test-Path -LiteralPath $Destination){
   $OldChecksum=(Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash.ToLowerInvariant()
   if ($OldChecksum -ne $Checksum){StopPathB "Refusing to overwrite modified prior code: $Destination"}
  }
 }
 foreach($Item in $M.files){
  $Rel=[string]$Item.path
  $Destination=Join-Path $Root $Rel.Substring(8).Replace('/','\')
  if (-not (Test-Path -LiteralPath $Destination)){
    Folder (Split-Path $Destination -Parent)
    Copy-Item -LiteralPath (Join-Path $Staging $Rel.Replace('/','\')) -Destination $Destination
  }
 }
 Write-Host "[PATHB/INSTALL] Verified $(@($M.files).Count) additive payload files and SHA-256 checksums."
} finally {if (Test-Path -LiteralPath $Staging){Remove-Item -LiteralPath $Staging -Recurse -Force}}
$Needs=@('validation_020\src','validation_021\src','validation_024\src',
         'validation_007b\src','validation_007\src','validation_006\src','validation_005\src',
         'validation_004\src','validation_003\src',
         'validation_024\vendor_site','patches\Neural024EvalFix\src','patches\Neural024RenderFix\src')
foreach($Rel in $Needs){
 if(-not (Test-Path -LiteralPath (Join-Path $Root $Rel) -PathType Container)){
    StopPathB "Required earlier patch missing: $Rel"
 }
}
$OldPythonPath=$env:PYTHONPATH
$SearchPaths=@('validation_pathb\src') + $Needs
$env:PYTHONPATH=(@($SearchPaths | ForEach-Object {Join-Path $Root $_}) -join ';') + $(if($OldPythonPath){';'+$OldPythonPath}else{''})
$RunId='pathb-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+([guid]::NewGuid().ToString('N').Substring(0,7))
$Log=Join-Path $Root ('validation_pathb\logs\'+$RunId+'.txt')
$TranscriptStarted=$false
try {
 Start-Transcript -Path $Log -Force | Out-Null
 $TranscriptStarted=$true
 Write-Host '[PATHB/TEST] Running local regression tests before long experiments...'
 $ErrorActionPreference='Continue'
 try {& $Python -m unittest discover -s (Join-Path $Root 'validation_pathb\tests') -v; $Code=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 if($Code -ne 0){StopPathB "Regression tests failed with exit code $Code"}
 if($Engine -eq 'abstract'){
   Write-Warning '[PATHB/TEST] Abstract engine selected; results are emulator-only and not scientific MiniGrid evidence.'
 }
 # The Python runtime starts Qwen only during the LAST (vision) stage,
 # after GPU PPO training. Running both simultaneously risks OOM on 8GB VRAM.
 $Params=@('-u','-m','causaveri_pathb.main','--project-root',$Root,'--python',$Python,
    '--run-id',$RunId,'--mode',$Mode,'--engine',$Engine,'--repeats',[string]$Repeats,
    '--seeds',[string]$Seeds,'--train-episodes',[string]$TrainEpisodes,
    '--budget',[string]$Budget,'--babyai-seeds',[string]$BabyAISeeds,
    '--rate',[string]$Rate,'--bootstrap',[string]$Bootstrap,
    '--vision-train',[string]$VisionTrain,'--vision-seeds',[string]$VisionSeeds,
    '--vision-steps',[string]$VisionSteps,'--qwen-episodes',[string]$QwenEpisodes,
    '--qwen-steps',[string]$QwenSteps,'--grounding',[string]$Grounding,
    '--vlm-timeout',[string]$VLMTimeout,
    '--neural-frames',[string]$NeuralFrames,'--neural-seeds',[string]$NeuralSeeds,
    '--neural-episodes',[string]$NeuralEpisodes)
 if($AutoStartQwen){$Params+='--auto-start-qwen'}
 if($KeepStartedServer){$Params+='--keep-started-server'}
 Write-Host "[PATHB/RUN] Executing $Mode; results preserved per stage..."
 $ErrorActionPreference='Continue'
 try {& $Python @Params; $Exit=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 $Output=Join-Path $Root ('validation_pathb\runs\'+$RunId)
 Write-Host "[PATHB/FILES] $(Join-Path $Output 'PATHB_STATUS.json')"
 Write-Host "[PATHB/FILES] $(Join-Path $Output 'PATHB_REPORT.md')"
 Write-Host "[PATHB/LOG] $Log"
 if($Exit -ne 0){StopPathB 'At least one stage is blocked/incomplete; read PATHB_STATUS.json. Other results are preserved.'}
 Write-Host '[PATHB/DONE] All requested software tracks completed; publication superiority remains a separate scientific test.'
} finally {
 $env:PYTHONPATH=$OldPythonPath
 if($TranscriptStarted){try{Stop-Transcript | Out-Null}catch{}}
}

param(
 [Parameter(Mandatory=$true)][string]$ZipPath,
 [Parameter(Mandatory=$true)][string]$ProjectDir,
 [ValidateSet('all','mechanisms','vision','neural','audit')][string]$Mode='all',
 [ValidateSet('minigrid','abstract')][string]$Engine='minigrid',
 [bool]$AutoStartQwen=$true,
 [bool]$KeepStartedServer=$false,
 [int]$Repeats=5,
 [int]$Seeds=12,
 [int]$TrainEpisodes=35,
 [int]$Budget=110,
 [int]$BabyAISeeds=3,
 [int]$Bootstrap=700,
 [ValidateSet('reuse','train')][string]$NeuralMode='reuse',
 [int]$NeuralSeeds=3,
 [int]$NeuralFrames=80000,
 [int]$NeuralEpisodes=40,
 [int]$VisionTrain=9,
 [int]$VisionSeeds=3,
 [int]$VisionSteps=80,
 [int]$QwenEpisodes=2,
 [int]$QwenSteps=25,
 [int]$Grounding=9,
 [int]$VLMTimeout=180
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function FailPhase([string]$Why){throw "[028-033/STOP] $Why"}
function EnsureDir([string]$Name){[void](New-Item -ItemType Directory -Force -Path $Name)}
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$Zip=[IO.Path]::GetFullPath($ZipPath)
if(-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){FailPhase 'Project must remain on G: drive'}
if(-not $Zip.StartsWith('F:\Downloads\',[StringComparison]::OrdinalIgnoreCase)){FailPhase 'ZIP must be saved under F:\Downloads'}
if(-not (Test-Path -LiteralPath $Zip -PathType Leaf)){FailPhase "ZIP not found: $Zip"}
if(-not (Test-Path -LiteralPath $Root -PathType Container)){FailPhase "Project not found: $Root"}
$Py=Join-Path $Root '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Py -PathType Leaf)){FailPhase 'Project venv missing'}
$ManifestPath=Join-Path $PSScriptRoot 'manifest.json'
$Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
if([string]$Manifest.patch -ne 'Phase2-028-033'){FailPhase 'Wrong manifest patch name'}
$Hash=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()
if($Hash -ne [string]$Manifest.installer_sha256){FailPhase 'Installer SHA256 verification failed'}
$Tmp=Join-Path $Root '.tmp'
$Cache=Join-Path $Root '.cache'
foreach($Folder in @($Tmp,$Cache,(Join-Path $Cache 'pip'),(Join-Path $Cache 'torch'),
   (Join-Path $Cache 'huggingface'),(Join-Path $Cache 'matplotlib'),
   (Join-Path $Root 'validation_028_033\logs'))){EnsureDir $Folder}
$env:TEMP=$Tmp;$env:TMP=$Tmp
$env:PYTHONUTF8='1';$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYGAME_HIDE_SUPPORT_PROMPT='1'
$env:PIP_CACHE_DIR=Join-Path $Cache 'pip'
$env:TORCH_HOME=Join-Path $Cache 'torch'
$env:HF_HOME=Join-Path $Cache 'huggingface'
$env:XDG_CACHE_HOME=$Cache
$env:MPLCONFIGDIR=Join-Path $Cache 'matplotlib'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($Zip)
try {
 foreach($Item in $Archive.Entries){
   $Name=$Item.FullName.Replace('\','/')
   $Parts=$Name.Split('/')
   if($Name.StartsWith('/') -or $Name.Contains(':') -or $Name.Contains('//') -or
       $Parts -contains '..' -or $Parts -contains '.' -or $Name.StartsWith('~')){
       FailPhase "Unsafe archive entry: $Name"
   }
 }
} finally {$Archive.Dispose()}
$Stage=Join-Path $Tmp ('phase2-stage-'+[guid]::NewGuid().ToString('N'))
EnsureDir $Stage
try {
 Expand-Archive -LiteralPath $Zip -DestinationPath $Stage -Force
 $Inner=Get-Content -LiteralPath (Join-Path $Stage 'manifest.json') -Raw | ConvertFrom-Json
 if([string]$Inner.patch -ne 'Phase2-028-033'){FailPhase 'Staged package ID mismatch'}
 $Expected=(Get-FileHash -LiteralPath (Join-Path $Stage 'Run-CausaVeri-028-033.ps1') -Algorithm SHA256).Hash.ToLowerInvariant()
 if($Expected -ne [string]$Inner.installer_sha256){FailPhase 'Staged installer was modified'}
 if(@($Inner.files).Count -lt 8){FailPhase 'Incomplete source manifest'}
 $Seen=@{}
 foreach($File in $Inner.files){
   $Rel=[string]$File.path
   if(-not $Rel.StartsWith('payload/validation_028_033/',[StringComparison]::Ordinal) -or
      $Rel.Contains(':') -or $Rel.Contains('..') -or [IO.Path]::IsPathRooted($Rel) -or $Seen.ContainsKey($Rel)){
       FailPhase "Unsafe or duplicate manifest entry: $Rel"
   }
   $Seen[$Rel]=$true
   $Src=Join-Path $Stage $Rel.Replace('/','\')
   $Dest=Join-Path $Root $Rel.Substring(8).Replace('/','\')
   if(-not (Test-Path -LiteralPath $Src -PathType Leaf)){FailPhase "Missing payload: $Rel"}
   $Actual=(Get-FileHash -LiteralPath $Src -Algorithm SHA256).Hash.ToLowerInvariant()
   if($Actual -ne [string]$File.sha256){FailPhase "Payload SHA mismatch: $Rel"}
   if(Test-Path -LiteralPath $Dest){
     $Prior=(Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant()
     if($Prior -ne $Actual){FailPhase "Existing edited source won't be overwritten: $Dest"}
   }
 }
 $AllPayload=@(Get-ChildItem -LiteralPath (Join-Path $Stage 'payload') -Recurse -File)
 if($AllPayload.Count -ne $Seen.Count){FailPhase 'Undeclared payload files in ZIP'}
 foreach($File in $Inner.files){
   $Rel=[string]$File.path
   $Dest=Join-Path $Root $Rel.Substring(8).Replace('/','\')
   if(-not (Test-Path -LiteralPath $Dest)){
      EnsureDir (Split-Path $Dest -Parent)
      Copy-Item -LiteralPath (Join-Path $Stage $Rel.Replace('/','\')) -Destination $Dest
   }
 }
 Write-Host "[028-033/INSTALL] All $($Seen.Count) files verified and installed additively."
} finally {if(Test-Path -LiteralPath $Stage){Remove-Item -LiteralPath $Stage -Recurse -Force}}
$Required=@('validation_028_033\src','validation_pathb\src','validation_020\src',
    'validation_021\src','validation_024\src','validation_007b\src','validation_007\src',
    'validation_006\src','validation_005\src','validation_004\src','validation_003\src',
    'validation_024\vendor_site','patches\Neural024EvalFix\src','patches\Neural024RenderFix\src')
foreach($Rel in $Required){
 if(-not (Test-Path -LiteralPath (Join-Path $Root $Rel) -PathType Container)){
    FailPhase "Earlier dependency missing: $Rel"
 }
}
$SavedPythonPath=$env:PYTHONPATH
$env:PYTHONPATH=(@($Required | ForEach-Object {Join-Path $Root $_}) -join ';') + $(if($SavedPythonPath){';'+$SavedPythonPath}else{''})
$RunId='phase2-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+([guid]::NewGuid().ToString('N').Substring(0,7))
$Log=Join-Path $Root ('validation_028_033\logs\'+$RunId+'.txt')
$Transcript=$false
try {
 Start-Transcript -Path $Log -Force | Out-Null
 $Transcript=$true
 Write-Host '[028-033/TEST] Running full new regression suite...'
 $ErrorActionPreference='Continue'
 try {& $Py -m unittest discover -s (Join-Path $Root 'validation_028_033\tests') -v; $Tcode=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 if($Tcode -ne 0){FailPhase "Regression tests failed, exit $Tcode"}
 if($Engine -eq 'abstract'){Write-Warning 'ABSTRACT ENGINE ONLY: emulator results cannot support native MiniGrid scientific claims.'}
 $PythonArgs=@('-u','-m','causaveri_phase2.main','--project-root',$Root,'--python',$Py,
    '--run-id',$RunId,'--engine',$Engine,'--mode',$Mode,
    '--repeats',[string]$Repeats,'--seeds',[string]$Seeds,
    '--train-episodes',[string]$TrainEpisodes,'--budget',[string]$Budget,
    '--babyai-seeds',[string]$BabyAISeeds,'--bootstrap',[string]$Bootstrap,
    '--neural-mode',$NeuralMode,'--neural-seeds',[string]$NeuralSeeds,
    '--neural-frames',[string]$NeuralFrames,'--neural-episodes',[string]$NeuralEpisodes,
    '--vision-train',[string]$VisionTrain,'--vision-seeds',[string]$VisionSeeds,
    '--vision-steps',[string]$VisionSteps,'--qwen-episodes',[string]$QwenEpisodes,
    '--qwen-steps',[string]$QwenSteps,'--grounding',[string]$Grounding,
    '--vlm-timeout',[string]$VLMTimeout)
 if($AutoStartQwen){$PythonArgs+='--auto-start-qwen'}
 if($KeepStartedServer){$PythonArgs+='--keep-started-server'}
 Write-Host '[028-033/RUN] Mechanisms -> neural PPO evidence -> Qwen vision -> manuscript addendum...'
 $ErrorActionPreference='Continue'
 try {& $Py @PythonArgs; $Exit=$LASTEXITCODE}
 finally {$ErrorActionPreference='Stop'}
 $Out=Join-Path $Root ('validation_028_033\runs\'+$RunId)
 Write-Host "[028-033/OUTPUT] $Out"
 Write-Host "[028-033/STATUS] $(Join-Path $Out 'MASTER_STATUS028033.json')"
 Write-Host "[028-033/LOG] $Log"
 if($Exit -ne 0){FailPhase 'Some research tracks incomplete; statuses/results preserved. No fabricated scientific success.'}
 Write-Host '[028-033/DONE] Requested software campaign executed; scientific objectives remain evidence-gated.'
} finally {
 $env:PYTHONPATH=$SavedPythonPath
 if($Transcript){try{Stop-Transcript | Out-Null}catch{}}
}

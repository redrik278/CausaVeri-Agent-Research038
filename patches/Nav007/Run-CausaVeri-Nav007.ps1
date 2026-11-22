# CausaVeri-Agent Patch 007: RGB-only visual grounding and matched navigation diagnostic.
# Download ZIP/script to F:\Downloads. All installed outputs, temp, logs and caches on G:.
[CmdletBinding()]
param(
  [string]$ZipPath='F:\Downloads\CausaVeri-Agent-Nav007.zip',
  [string]$ProjectDir='G:\CausaVeri-Agent',
  [int]$Seeds=1,
  [int]$AuditSeeds=2,
  [int]$AuditMax=12,
  [int]$MaxSteps=100,
  [int]$VlmMaxCalls=20,
  [int]$HybridVlmMaxCalls=7,
  [int]$TrainEpisodes=12,
  [int]$VlmEvery=6,
  [switch]$SkipImagePolicy,
  [switch]$SkipHybrid
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$ExitCode=0
$Extract=$null
$LLMProcess=$null
$OwnServer=$false
$TranscriptOn=$false
try {
  $Root=[IO.Path]::GetFullPath($ProjectDir)
  $Archive=[IO.Path]::GetFullPath($ZipPath)
  $V3=Join-Path $Root 'validation_003'
  $V4=Join-Path $Root 'validation_004'
  $V5=Join-Path $Root 'validation_005'
  $V6=Join-Path $Root 'validation_006'
  $V7=Join-Path $Root 'validation_007'
  $Python=Join-Path $Root '.venv\Scripts\python.exe'
  if ($Seeds -lt 1 -or $AuditSeeds -lt 1 -or $AuditMax -lt 1 -or $MaxSteps -lt 1 -or $VlmMaxCalls -lt 1 -or $TrainEpisodes -lt 3 -or $VlmEvery -lt 1 -or $HybridVlmMaxCalls -lt 1) { throw 'All experiment counts must be positive (training >=3).' }
  foreach ($Needed in @($Archive,$Python,
      (Join-Path $V3 'src\causaveri_nav\navigation.py'),
      (Join-Path $V4 'src\causaveri_nav004\hierarchy.py'),
      (Join-Path $V5 'src\causaveri_nav005\inventory.py'),
      (Join-Path $V6 'src\causaveri_nav006\integration.py'))) {
    if (-not (Test-Path -LiteralPath $Needed -PathType Leaf)) { throw "Required file missing: $Needed" }
  }
  $Temp=Join-Path $Root '.tmp'
  $Cache=Join-Path $Root '.cache'
  $Log=Join-Path $V7 'logs'
  foreach ($Folder in @($V7,$Temp,$Cache,$Log,(Join-Path $Cache 'pip'),(Join-Path $Cache 'huggingface'),(Join-Path $Cache 'torch'),(Join-Path $Cache 'matplotlib'))) {
    New-Item -ItemType Directory -Force -Path $Folder | Out-Null
  }
  # Project-specific generated artifacts remain on G:.
  $env:TEMP=$Temp; $env:TMP=$Temp; $env:TMPDIR=$Temp
  $env:PIP_CACHE_DIR=Join-Path $Cache 'pip'
  $env:HF_HOME=Join-Path $Cache 'huggingface'
  $env:TORCH_HOME=Join-Path $Cache 'torch'
  $env:MPLCONFIGDIR=Join-Path $Cache 'matplotlib'
  $env:PYTHONPYCACHEPREFIX=Join-Path $V7 'pycache'
  $env:PYTHONPATH=(Join-Path $V7 'src')+[IO.Path]::PathSeparator+
        (Join-Path $V6 'src')+[IO.Path]::PathSeparator+
        (Join-Path $V5 'src')+[IO.Path]::PathSeparator+
        (Join-Path $V4 'src')+[IO.Path]::PathSeparator+
        (Join-Path $V3 'src')+[IO.Path]::PathSeparator+
        (Join-Path $Root 'src')
  $env:SDL_VIDEODRIVER='dummy'
  $Stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
  Start-Transcript -Path (Join-Path $Log ('installer_'+$Stamp+'.log')) | Out-Null
  $TranscriptOn=$true
  Write-Host '[VERIFY] Extracting and verifying Patch 007 ...' -ForegroundColor Cyan
  $Extract=Join-Path $Temp ('nav007-'+$Stamp+'-'+[guid]::NewGuid().ToString('N').Substring(0,8))
  Expand-Archive -LiteralPath $Archive -DestinationPath $Extract -Force
  $ManifestPath=Join-Path $Extract 'manifest.json'
  if (-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)) { throw 'Patch ZIP manifest not found.' }
  $Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
  if ($Manifest.patch_id -ne 'CausaVeri-Nav007') { throw 'Unexpected patch_id in manifest.' }
  $Entries=@($Manifest.files)
  if ($Entries.Count -ne 5) { throw "Unexpected file count $($Entries.Count), expected five." }
  $Verified=@()
  foreach ($Entry in $Entries) {
    $Rel=[string]$Entry.path
    if (-not $Rel.StartsWith('payload/validation_007/',[StringComparison]::Ordinal) -or $Rel.Contains('..') -or $Rel.Contains(':') -or $Rel.Contains('\') -or $Rel.StartsWith('/')) { throw "Unsafe ZIP file path: $Rel" }
    $Source=Join-Path $Extract ($Rel.Replace('/',[IO.Path]::DirectorySeparatorChar))
    $Relative=$Rel.Substring('payload/'.Length)
    $Destination=Join-Path $Root ($Relative.Replace('/',[IO.Path]::DirectorySeparatorChar))
    if (-not (Test-Path -LiteralPath $Source -PathType Leaf)) { throw "Missing payload: $Rel" }
    $Hash=(Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($Hash -ne ([string]$Entry.sha256).ToLowerInvariant()) { throw "SHA256 mismatch for $Rel" }
    if ((Get-Item -LiteralPath $Source).Length -ne [int64]$Entry.size) { throw "Size mismatch for $Rel" }
    $Verified+=@{Src=$Source;Dst=$Destination;Relative=$Relative}
  }
  $Backup=Join-Path $V7 ('backups\pre_'+$Stamp)
  foreach ($Item in $Verified) {
    if (Test-Path -LiteralPath $Item.Dst -PathType Leaf) {
      $BackupPath=Join-Path $Backup ($Item.Relative.Replace('/',[IO.Path]::DirectorySeparatorChar))
      New-Item -ItemType Directory -Force -Path (Split-Path $BackupPath -Parent) | Out-Null
      Copy-Item -LiteralPath $Item.Dst -Destination $BackupPath -Force
    }
    New-Item -ItemType Directory -Force -Path (Split-Path $Item.Dst -Parent) | Out-Null
    Copy-Item -LiteralPath $Item.Src -Destination $Item.Dst -Force
  }
  Write-Host "[INSTALL] Verified $($Verified.Count) files installed in $V7" -ForegroundColor Green

  Write-Host '[CHECK] Existing MiniGrid and VLM dependencies ...' -ForegroundColor Cyan
  & $Python -c 'import numpy, PIL, requests, gymnasium, minigrid'
  if ($LASTEXITCODE -ne 0) { throw 'Dependencies missing. Patch 007 will not silently reinstall packages.' }
  Write-Host '[TEST] New patch and prior regression tests ...' -ForegroundColor Cyan
  foreach ($TD in @((Join-Path $V7 'tests'),(Join-Path $V6 'tests'),(Join-Path $V5 'tests'))) {
    & $Python -m unittest discover -s $TD -v
    if ($LASTEXITCODE -ne 0) { throw "Unit tests failed in $TD" }
  }
  $ModelDir=Join-Path $Root 'models\Qwen3-VL-4B-Q4'
  $Weights=Get-ChildItem -Path $ModelDir -Filter '*Q4_K_M.gguf' -ErrorAction Stop | Select-Object -First 1
  $Projector=Get-ChildItem -Path $ModelDir -Filter 'mmproj*Q8_0.gguf' -ErrorAction Stop | Select-Object -First 1
  $LLMServer=Get-ChildItem -Path (Join-Path $Root 'tools\llama') -Filter 'llama-server.exe' -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $Weights -or -not $Projector -or -not $LLMServer) { throw 'Qwen3-VL 4B model or llama-server.exe not found on G:.' }
  $Health='http://127.0.0.1:18888/health'
  $Healthy=$false
  try { $r=Invoke-WebRequest -Uri $Health -TimeoutSec 3 -UseBasicParsing; $Healthy=($r.StatusCode -eq 200) } catch {}
  if ($Healthy) {
    $Models=Invoke-RestMethod -Uri 'http://127.0.0.1:18888/v1/models' -TimeoutSec 10
    $ModelName=[string]$Models.data[0].id
    if ($ModelName -notmatch 'Qwen3-VL-4B') { throw "Port 18888 serves the wrong model: $ModelName" }
    Write-Host '[VLM] Reusing existing local model server.' -ForegroundColor Green
  } else {
    Write-Host '[VLM] Starting existing Qwen3-VL model on RTX 5060 ...' -ForegroundColor Cyan
    $StdOut=Join-Path $Log ('llama_stdout_'+$Stamp+'.log')
    $StdErr=Join-Path $Log ('llama_stderr_'+$Stamp+'.log')
    $LLMArgs=@('-m',$Weights.FullName,'--mmproj',$Projector.FullName,'--ctx-size','3072',
               '--n-gpu-layers','99','--parallel','1','--host','127.0.0.1','--port','18888')
    $LLMProcess=Start-Process -FilePath $LLMServer.FullName -WorkingDirectory $LLMServer.DirectoryName -ArgumentList $LLMArgs -PassThru -RedirectStandardOutput $StdOut -RedirectStandardError $StdErr
    $OwnServer=$true
    for ($k=0;$k -lt 150;$k++) {
      if ($LLMProcess.HasExited) { break }
      try { $r=Invoke-WebRequest -Uri $Health -TimeoutSec 2 -UseBasicParsing; if ($r.StatusCode -eq 200) { $Healthy=$true;break } } catch {}
      Start-Sleep -Seconds 2
    }
    if (-not $Healthy) { throw "Local VLM failed to start. Inspect $StdErr" }
    Write-Host '[VLM] Healthy.' -ForegroundColor Green
  }
  $Output=Join-Path $V7 ('runs\grounding-'+$Stamp)
  $RunArgs=@('-m','causaveri_nav007.runner','--out',$Output,
             '--seeds',"$Seeds",'--audit-seeds',"$AuditSeeds",'--audit-max',"$AuditMax",
             '--steps',"$MaxSteps",'--vlm-max-calls',"$VlmMaxCalls",
             '--hybrid-vlm-max-calls',"$HybridVlmMaxCalls",'--train-episodes',"$TrainEpisodes",
             '--vlm-every',"$VlmEvery")
  if ($SkipImagePolicy) { $RunArgs+='--skip-image-policy' }
  if ($SkipHybrid) { $RunArgs+='--skip-hybrid' }
  Write-Host "[RUN] Patch 007 visual audit + matched policies: $Output" -ForegroundColor Cyan
  & $Python @RunArgs
  if ($LASTEXITCODE -ne 0) { throw "Experiment failed. Intermediate files preserved in $Output" }
  Write-Host '[FINISHED] Visual audit and pilot evaluation completed.' -ForegroundColor Green
  Write-Host "[REPORT] $Output\NAV007_REPORT.md"
  Write-Warning 'Exploratory engineering diagnostic. A causal advantage and Q1 submission readiness are NOT established.'
} catch {
  $ExitCode=1
  Write-Host ('[STOPPED] '+$_.Exception.Message) -ForegroundColor Red
  Write-Host "[LOGS] $ProjectDir\validation_007\logs" -ForegroundColor Yellow
} finally {
  if ($OwnServer -and $LLMProcess -and -not $LLMProcess.HasExited) {
    Stop-Process -Id $LLMProcess.Id -ErrorAction SilentlyContinue
    Write-Host '[CLEANUP] Stopped only the VLM server started by this script.'
  }
  if ($Extract -and (Test-Path -LiteralPath $Extract)) {
    Remove-Item -LiteralPath $Extract -Recurse -Force -ErrorAction SilentlyContinue
  }
  if ($TranscriptOn) { try { Stop-Transcript | Out-Null } catch {} }
}
exit $ExitCode

# CausaVeri-Agent Patch 007B: RGB-only supervised tile decoder and matched policy audit.
# All extracted files, caches, model outputs, temp files and experiment logs on G:.
[CmdletBinding()]
param(
  [string]$ZipPath='F:\Downloads\CausaVeri-Agent-Nav007B.zip',
  [string]$ProjectDir='G:\CausaVeri-Agent',
  [int]$Seeds=4,
  [int]$AuditSeeds=3,
  [int]$AuditMax=16,
  [int]$MaxSteps=120,
  [int]$TrainEpisodes=25
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$ExitCode=0
$Extract=$null
$Server=$null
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
  $V7B=Join-Path $Root 'validation_007b'
  $Python=Join-Path $Root '.venv\Scripts\python.exe'
  if ($Seeds -lt 1 -or $AuditSeeds -lt 1 -or $AuditMax -lt 1 -or $MaxSteps -lt 1 -or $TrainEpisodes -lt 1) { throw 'Run sizes must be positive.' }
  foreach ($Needed in @($Archive,$Python,
    (Join-Path $V3 'src\causaveri_nav\navigation.py'),
    (Join-Path $V4 'src\causaveri_nav004\hierarchy.py'),
    (Join-Path $V5 'src\causaveri_nav005\inventory.py'),
    (Join-Path $V6 'src\causaveri_nav006\integration.py'),
    (Join-Path $V7 'src\causaveri_nav007\vision.py'))) {
    if (-not (Test-Path -LiteralPath $Needed -PathType Leaf)) { throw "Required file missing: $Needed" }
  }
  $Temp=Join-Path $Root '.tmp'
  $Cache=Join-Path $Root '.cache'
  $Log=Join-Path $V7B 'logs'
  foreach ($Folder in @($V7B,$Temp,$Cache,$Log,
      (Join-Path $Cache 'pip'),(Join-Path $Cache 'huggingface'),
      (Join-Path $Cache 'torch'),(Join-Path $Cache 'matplotlib'))) {
    New-Item -ItemType Directory -Force -Path $Folder | Out-Null
  }
  $env:TEMP=$Temp; $env:TMP=$Temp; $env:TMPDIR=$Temp
  $env:PIP_CACHE_DIR=Join-Path $Cache 'pip'
  $env:HF_HOME=Join-Path $Cache 'huggingface'
  $env:TORCH_HOME=Join-Path $Cache 'torch'
  $env:MPLCONFIGDIR=Join-Path $Cache 'matplotlib'
  $env:PYTHONPYCACHEPREFIX=Join-Path $V7B 'pycache'
  $env:PYTHONPATH=(Join-Path $V7B 'src')+[IO.Path]::PathSeparator+
      (Join-Path $V7 'src')+[IO.Path]::PathSeparator+
      (Join-Path $V6 'src')+[IO.Path]::PathSeparator+
      (Join-Path $V5 'src')+[IO.Path]::PathSeparator+
      (Join-Path $V4 'src')+[IO.Path]::PathSeparator+
      (Join-Path $V3 'src')+[IO.Path]::PathSeparator+
      (Join-Path $Root 'src')
  $env:SDL_VIDEODRIVER='dummy'
  $Stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
  Start-Transcript -Path (Join-Path $Log ('installer_'+$Stamp+'.log')) | Out-Null
  $TranscriptOn=$true
  Write-Host '[VERIFY] Checking Patch 007B contents and SHA256 manifest ...' -ForegroundColor Cyan
  $Extract=Join-Path $Temp ('nav007b-'+$Stamp+'-'+[guid]::NewGuid().ToString('N').Substring(0,8))
  Expand-Archive -LiteralPath $Archive -DestinationPath $Extract -Force
  $ManifestPath=Join-Path $Extract 'manifest.json'
  if (-not (Test-Path -LiteralPath $ManifestPath)) { throw 'manifest.json is missing from patch ZIP.' }
  $Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
  if ($Manifest.patch_id -ne 'CausaVeri-Nav007B') { throw 'Unexpected ZIP patch identity.' }
  $Entries=@($Manifest.files)
  if ($Entries.Count -ne 5) { throw "Unexpected number of payload files: $($Entries.Count)" }
  $Ready=@()
  foreach ($Entry in $Entries) {
    $Rel=[string]$Entry.path
    if (-not $Rel.StartsWith('payload/validation_007b/',[StringComparison]::Ordinal) -or
        $Rel.Contains('..') -or $Rel.Contains(':') -or $Rel.Contains('\') -or $Rel.StartsWith('/')) {
      throw "Unsafe ZIP entry: $Rel"
    }
    $Src=Join-Path $Extract ($Rel.Replace('/',[IO.Path]::DirectorySeparatorChar))
    $Dst=Join-Path $Root ($Rel.Substring('payload/'.Length).Replace('/',[IO.Path]::DirectorySeparatorChar))
    if (-not (Test-Path -LiteralPath $Src -PathType Leaf)) { throw "Missing ZIP payload: $Rel" }
    $Hash=(Get-FileHash -LiteralPath $Src -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($Hash -ne ([string]$Entry.sha256).ToLowerInvariant()) { throw "Payload hash mismatch: $Rel" }
    if ((Get-Item -LiteralPath $Src).Length -ne [int64]$Entry.size) { throw "Payload size mismatch: $Rel" }
    $Ready+=@{Src=$Src;Dst=$Dst;Relative=$Rel.Substring('payload/'.Length)}
  }
  $Backup=Join-Path $V7B ('backups\pre_'+$Stamp)
  foreach ($Entry in $Ready) {
    if (Test-Path -LiteralPath $Entry.Dst -PathType Leaf) {
      $Copy=Join-Path $Backup ($Entry.Relative.Replace('/',[IO.Path]::DirectorySeparatorChar))
      New-Item -ItemType Directory -Force -Path (Split-Path $Copy -Parent) | Out-Null
      Copy-Item -LiteralPath $Entry.Dst -Destination $Copy -Force
    }
    New-Item -ItemType Directory -Force -Path (Split-Path $Entry.Dst -Parent) | Out-Null
    Copy-Item -LiteralPath $Entry.Src -Destination $Entry.Dst -Force
  }
  Write-Host "[INSTALL] $($Ready.Count) verified files installed under $V7B" -ForegroundColor Green
  Write-Host '[CHECK] Existing dependencies; no installation or redownload required ...' -ForegroundColor Cyan
  & $Python -c 'import numpy, PIL, requests, gymnasium, minigrid'
  if ($LASTEXITCODE -ne 0) { throw 'Existing Python environment lacks required dependencies.' }
  foreach ($TestDir in @((Join-Path $V7B 'tests'),(Join-Path $V7 'tests'),(Join-Path $V6 'tests'))) {
    Write-Host "[TEST] $TestDir" -ForegroundColor Cyan
    & $Python -m unittest discover -s $TestDir -v
    if ($LASTEXITCODE -ne 0) { throw "Regression tests failed: $TestDir" }
  }
  $ModelDir=Join-Path $Root 'models\Qwen3-VL-4B-Q4'
  $Weights=Get-ChildItem -Path $ModelDir -Filter '*Q4_K_M.gguf' -ErrorAction Stop | Select-Object -First 1
  $Projector=Get-ChildItem -Path $ModelDir -Filter 'mmproj*Q8_0.gguf' -ErrorAction Stop | Select-Object -First 1
  $ServerExe=Get-ChildItem -Path (Join-Path $Root 'tools\llama') -Filter 'llama-server.exe' -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $Weights -or -not $Projector -or -not $ServerExe) { throw 'Local Qwen/llama model files not found on G:.' }
  $Health='http://127.0.0.1:18888/health'
  $Healthy=$false
  try { $r=Invoke-WebRequest -Uri $Health -TimeoutSec 3 -UseBasicParsing; $Healthy=($r.StatusCode -eq 200) } catch {}
  if ($Healthy) {
    $Models=Invoke-RestMethod -Uri 'http://127.0.0.1:18888/v1/models' -TimeoutSec 10
    $ModelName=[string]$Models.data[0].id
    if ($ModelName -notmatch 'Qwen3-VL-4B') { throw "Different model already running on 18888: $ModelName" }
    Write-Host '[VLM] Reusing local Qwen server.' -ForegroundColor Green
  } else {
    Write-Host '[VLM] Starting existing Qwen3-VL server ...' -ForegroundColor Cyan
    $StdOut=Join-Path $Log ('llama_stdout_'+$Stamp+'.log')
    $StdErr=Join-Path $Log ('llama_stderr_'+$Stamp+'.log')
    $Arguments=@('-m',$Weights.FullName,'--mmproj',$Projector.FullName,'--ctx-size','3072',
                 '--n-gpu-layers','99','--parallel','1','--host','127.0.0.1','--port','18888')
    $Server=Start-Process -FilePath $ServerExe.FullName -WorkingDirectory $ServerExe.DirectoryName -ArgumentList $Arguments -PassThru -RedirectStandardOutput $StdOut -RedirectStandardError $StdErr
    $OwnServer=$true
    for ($i=0;$i -lt 150;$i++) {
      if ($Server.HasExited) { break }
      try { $r=Invoke-WebRequest -Uri $Health -TimeoutSec 2 -UseBasicParsing; if ($r.StatusCode -eq 200) { $Healthy=$true;break } } catch {}
      Start-Sleep -Seconds 2
    }
    if (-not $Healthy) { throw "Local VLM startup failed; see $StdErr" }
  }
  $Out=Join-Path $V7B ('runs\rgb-grounding-'+$Stamp)
  Write-Host "[RUN] Paired RGB decoder and visual-grounding audit: $Out" -ForegroundColor Cyan
  $PyArgs=@('-m','causaveri_nav007b.runner','--out',$Out,
      '--seeds',"$Seeds",'--audit-seeds',"$AuditSeeds",'--audit-max',"$AuditMax",
      '--steps',"$MaxSteps",'--train-episodes',"$TrainEpisodes")
  & $Python @PyArgs
  if ($LASTEXITCODE -ne 0) { throw "Patch 007B run stopped; partial outputs at $Out" }
  Write-Host '[FINISHED] Patch 007B run completed.' -ForegroundColor Green
  Write-Host "[REPORT] $Out\NAV007B_REPORT.md"
  Write-Host "[STATUS] $Out\NAV007B_STATUS.json"
  Write-Warning 'This is a renderer-specific RGB baseline and Qwen audit, not proof of multimodal causal superiority or Q1 readiness.'
} catch {
  $ExitCode=1
  Write-Host ('[STOPPED] '+$_.Exception.Message) -ForegroundColor Red
  Write-Host "[LOGS] $ProjectDir\validation_007b\logs" -ForegroundColor Yellow
} finally {
  if ($OwnServer -and $Server -and -not $Server.HasExited) {
    Stop-Process -Id $Server.Id -ErrorAction SilentlyContinue
    Write-Host '[CLEANUP] Stopped only the VLM server started by this installer.'
  }
  if ($Extract -and (Test-Path -LiteralPath $Extract)) {
    Remove-Item -LiteralPath $Extract -Recurse -Force -ErrorAction SilentlyContinue
  }
  if ($TranscriptOn) { try { Stop-Transcript | Out-Null } catch {} }
}
exit $ExitCode

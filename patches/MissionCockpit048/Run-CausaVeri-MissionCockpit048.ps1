param(
  [string]$ProjectDir = 'G:\CausaVeri-Agent',
  [int]$Port = 18844,
  [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
# Ensure Windows PowerShell 5.1 / Python 3.11 tests read UTF-8 HTML and JS.
# Required because pathlib.Path.read_text() otherwise defaults to cp1252.
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
function Abort([string]$Reason) { throw "[COCKPIT048/ERROR] $Reason" }
if ($Port -lt 1025 -or $Port -gt 65525) { Abort 'Starting port must be 1025 through 65525.' }
if (-not (Test-Path -LiteralPath $ProjectDir -PathType Container)) { Abort "Project directory missing: $ProjectDir" }
$ManifestFile = Join-Path $PSScriptRoot 'manifest.json'
if (-not (Test-Path -LiteralPath $ManifestFile -PathType Leaf)) { Abort 'Missing manifest.json.' }
$Manifest = Get-Content -LiteralPath $ManifestFile -Raw | ConvertFrom-Json
$LauncherFile = Join-Path $PSScriptRoot 'Run-CausaVeri-MissionCockpit048.ps1'
$StopFile = Join-Path $PSScriptRoot 'Stop-CausaVeri-MissionCockpit048.ps1'
$ShortcutFile = Join-Path $PSScriptRoot 'Start-CausaVeri-Cockpit.cmd'
if ((Get-FileHash -LiteralPath $LauncherFile -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Manifest.installer_sha256) { Abort 'Launcher SHA-256 mismatch.' }
if ((Get-FileHash -LiteralPath $StopFile -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Manifest.stop_sha256) { Abort 'Stop launcher SHA-256 mismatch.' }
if ((Get-FileHash -LiteralPath $ShortcutFile -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Manifest.shortcut_sha256) { Abort 'Start shortcut SHA-256 mismatch.' }
$App = Join-Path $ProjectDir 'applications\MissionCockpit048'
foreach ($Entry in $Manifest.files) {
  $Source = Join-Path $PSScriptRoot $Entry.path.Replace('/','\')
  if (-not (Test-Path -LiteralPath $Source -PathType Leaf)) { Abort "Missing payload: $($Entry.path)" }
  $FileHash = (Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($FileHash -ne $Entry.sha256) { Abort "Payload checksum failed: $($Entry.path)" }
}
$EvidenceSource = Join-Path $PSScriptRoot 'payload\evidence\Research038-Final-Results.zip'
if ((Get-FileHash -LiteralPath $EvidenceSource -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Manifest.frozen_evidence_sha256) { Abort 'Research 038 evidence checksum mismatch.' }
Write-Host "[COCKPIT048/VERIFIED] $($Manifest.files.Count) payload files and immutable Research 038 archive."
foreach ($Entry in $Manifest.files) {
  $Source = Join-Path $PSScriptRoot $Entry.path.Replace('/','\')
  $Relative = $Entry.path.Substring(8).Replace('/','\')
  $Dest = Join-Path $App $Relative
  if (Test-Path -LiteralPath $Dest) {
    $Existing = (Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($Existing -ne $Entry.sha256) { Abort "Existing file differs. Not overwriting it: $Dest" }
    continue
  }
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Dest) | Out-Null
  Copy-Item -LiteralPath $Source -Destination $Dest -ErrorAction Stop
}
Write-Host "[COCKPIT048/INSTALLED] $App (MissionCockpit040 left untouched)"
$Python = Join-Path $ProjectDir '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
  $Found = Get-Command 'python.exe' -ErrorAction SilentlyContinue
  if (-not $Found) { Abort 'Python unavailable.' }
  $Python = $Found.Source
}
$PriorLocation = Get-Location
try {
  Set-Location -LiteralPath $App
  & $Python -m unittest discover -s tests -q
  if ($LASTEXITCODE -ne 0) { Abort 'Application regression tests failed; server not launched.' }
} finally { Set-Location -LiteralPath $PriorLocation }
Write-Host '[COCKPIT048/TESTS] All functional tests passed.'
$Logs = Join-Path $App 'logs'
New-Item -ItemType Directory -Force -Path $Logs | Out-Null
$StopSignal = Join-Path $App 'cockpit.stop.request'
if (Test-Path -LiteralPath $StopSignal) { Remove-Item -LiteralPath $StopSignal -Force }
$Ready = $false
$WorkingPort = $null
$WorkingProc = $null
for ($Candidate = $Port; $Candidate -le ($Port + 9); $Candidate++) {
  $URL = "http://127.0.0.1:$Candidate/"
  try {
    $Health = Invoke-RestMethod -Uri ($URL + 'api/health') -TimeoutSec 2 -ErrorAction Stop
    if ($Health.application -eq 'CausaVeri Mission Cockpit' -and $Health.version -eq '048' -and $Health.ready -and $Health.frozen_run -eq $Manifest.research_freeze) {
      $Ready = $true; $WorkingPort = $Candidate; break
    }
    Write-Host "[COCKPIT048/PORT] $Candidate belongs to a different service; trying next port."
    continue
  } catch {}
  $Out = Join-Path $Logs ("cockpit.$Candidate.stdout.log")
  $Err = Join-Path $Logs ("cockpit.$Candidate.stderr.log")
  $Server = Join-Path $App 'server.py'
  $Evidence = Join-Path $App 'evidence\Research038-Final-Results.zip'
  $Arguments = '-u "' + $Server + '" --port ' + $Candidate + ' --evidence "' + $Evidence + '" --project-dir "' + $ProjectDir + '"'
  try {
    $Process = Start-Process -FilePath $Python -ArgumentList $Arguments -WorkingDirectory $App -PassThru -RedirectStandardOutput $Out -RedirectStandardError $Err -ErrorAction Stop
    for ($Attempt = 1; $Attempt -le 45; $Attempt++) {
      Start-Sleep -Milliseconds 250
      try {
        $Health = Invoke-RestMethod -Uri ($URL + 'api/health') -TimeoutSec 2 -ErrorAction Stop
        if ($Health.application -eq 'CausaVeri Mission Cockpit' -and $Health.version -eq '048' -and $Health.ready -and $Health.frozen_run -eq $Manifest.research_freeze) {
          $Ready = $true; $WorkingPort = $Candidate; $WorkingProc = $Process; break
        }
      } catch {}
      $Process.Refresh()
      if ($Process.HasExited) { break }
    }
    if ($Ready) { break }
    $Process.Refresh()
    if (-not $Process.HasExited) { Stop-Process -Id $Process.Id -Force -ErrorAction SilentlyContinue }
    Write-Host "[COCKPIT048/PORT] Server could not bind to $Candidate; trying next port."
  } catch {
    Write-Host "[COCKPIT048/PORT] Failed to launch on $Candidate; trying next port."
  }
}
if (-not $Ready) {
  $Errors = Get-ChildItem -LiteralPath $Logs -Filter '*.stderr.log' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($Errors) { Write-Host '[COCKPIT048/LAST ERROR]'; Get-Content -LiteralPath $Errors.FullName -Tail 22 }
  Abort "Unable to start on ports $Port through $($Port+9). See $Logs"
}
if ($WorkingProc) { [System.IO.File]::WriteAllText((Join-Path $App 'server.pid'),[string]$WorkingProc.Id) }
$ReadyURL = "http://127.0.0.1:$WorkingPort/"
Write-Host '[COCKPIT048/QWEN] Ensuring local Qwen3-VL is ready; no second terminal is required.' -ForegroundColor Cyan
$QwenReady = $false
$LastQwenState = ''
$LastQwenDetail = ''
for ($Check = 1; $Check -le 90; $Check++) {
  try {
    $QS = Invoke-RestMethod -Uri ($ReadyURL + 'api/qwen/status') -TimeoutSec 3 -ErrorAction Stop
    $LastQwenDetail = [string]$QS.detail
    if ($QS.connected) { $QwenReady = $true; break }
    if ($QS.state -ne $LastQwenState) {
      $LastQwenState = $QS.state
      Write-Host "[COCKPIT048/QWEN] $($QS.state): $($QS.detail)"
    }
    if ($QS.state -eq 'needs_setup' -or $QS.state -eq 'port_conflict') { break }
  } catch { $LastQwenDetail = 'Cockpit health endpoint could not be reached.' }
  Start-Sleep -Seconds 2
}
if (-not $QwenReady) {
  Write-Host '[COCKPIT048/QWEN/ERROR] Qwen did not reach a ready state.' -ForegroundColor Red
  Write-Host "[COCKPIT048/QWEN/DETAIL] $LastQwenDetail"
  Write-Host "[COCKPIT048/QWEN/LOG] $(Join-Path $Logs 'qwen.stderr.log')"
  Write-Host '[COCKPIT048/RECOVERY] The supervisor continues trying in the background. Re-running this launcher checks readiness without reinstalling.'
  Abort 'Reviewer mode requires Qwen3-VL to be ready before opening the browser.'
}
Write-Host "[COCKPIT048/READY] $ReadyURL" -ForegroundColor Green
Write-Host '[COCKPIT048/QWEN/READY] Local Qwen3-VL is running and automatically monitored.' -ForegroundColor Green
Write-Host '[COCKPIT048/SAFETY] Photo uploads are review-only, and the map is simulated. No robot hardware.'
Write-Host '[COCKPIT048/RESEARCH] Research 038 and prior Cockpit versions remain untouched.'
if (-not $NoBrowser) { Start-Process $ReadyURL }

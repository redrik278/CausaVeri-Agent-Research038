param([string]$ProjectDir = 'G:\CausaVeri-Agent')
$ErrorActionPreference = 'Stop'
$App = Join-Path $ProjectDir 'applications\MissionCockpit046'
$PidFile = Join-Path $App 'server.pid'
if (-not (Test-Path -LiteralPath $PidFile)) {
  Write-Host '[COCKPIT046] No launcher-managed server found.'
  return
}
$ProcessId = 0
if (-not [int]::TryParse((Get-Content -LiteralPath $PidFile -Raw).Trim(),[ref]$ProcessId)) {
  throw '[COCKPIT046] Invalid server PID.'
}
$Process = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction SilentlyContinue
if (-not $Process) {
  Remove-Item -LiteralPath $PidFile -Force
  Write-Host '[COCKPIT046] Cockpit has already stopped.'
  return
}
$Cmd = [string]$Process.CommandLine
if ($Cmd -notlike '*MissionCockpit046*server.py*') {
  throw '[COCKPIT046] PID belongs to another program; no action taken.'
}
$Signal = Join-Path $App 'cockpit.stop.request'
[System.IO.File]::WriteAllText($Signal, 'graceful-stop')
Write-Host '[COCKPIT046] Graceful shutdown requested. Owned Qwen server will also stop.'
for ($i=0; $i -lt 25; $i++) {
  Start-Sleep -Milliseconds 600
  if (-not (Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)) {
    Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
    Write-Host '[COCKPIT046] Cockpit and owned Qwen process stopped cleanly.'
    return
  }
}
Write-Host '[COCKPIT046] Still shutting down; see server log. No unrelated processes were killed.' -ForegroundColor Yellow

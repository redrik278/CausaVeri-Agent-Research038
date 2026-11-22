param([string]$ProjectDir = 'G:\CausaVeri-Agent')
$ErrorActionPreference = 'Stop'
$App = Join-Path $ProjectDir 'applications\MissionCockpit041'
$PidFile = Join-Path $App 'server.pid'
if (-not (Test-Path -LiteralPath $PidFile)) { Write-Host '[COCKPIT041] No launcher-managed server PID found.'; return }
$ProcessId = 0
if (-not [int]::TryParse((Get-Content -LiteralPath $PidFile -Raw).Trim(),[ref]$ProcessId)) { throw '[COCKPIT041] Invalid PID.' }
$Process = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction SilentlyContinue
if (-not $Process) { Remove-Item -LiteralPath $PidFile; Write-Host '[COCKPIT041] Server already stopped.'; return }
$CommandLine = [string]$Process.CommandLine
if ($CommandLine -notlike '*MissionCockpit041*server.py*') { throw '[COCKPIT041] PID belongs to an unexpected process; no process stopped.' }
Stop-Process -Id $ProcessId -ErrorAction Stop
Remove-Item -LiteralPath $PidFile
Write-Host '[COCKPIT041] Stopped Mission Cockpit 041; Qwen, Cockpit 040 and Research 038 untouched.'

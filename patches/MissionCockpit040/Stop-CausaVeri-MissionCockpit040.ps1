param([string]$ProjectDir = 'G:\CausaVeri-Agent')
$ErrorActionPreference = 'Stop'
$App = Join-Path $ProjectDir 'applications\MissionCockpit040'
$PidFile = Join-Path $App 'server.pid'
if(-not (Test-Path -LiteralPath $PidFile)) { Write-Host '[COCKPIT040] No saved server PID.'; return }
$ServerPID = 0
if(-not [int]::TryParse((Get-Content -LiteralPath $PidFile -Raw).Trim(),[ref]$ServerPID)){ throw '[COCKPIT040] Invalid PID file.' }
$Process = Get-CimInstance Win32_Process -Filter "ProcessId=$ServerPID" -ErrorAction SilentlyContinue
if(-not $Process){ Write-Host '[COCKPIT040] Server already stopped.'; Remove-Item -LiteralPath $PidFile;return }
$Cmd = [string]$Process.CommandLine
if($Cmd -notlike '*MissionCockpit040*server.py*'){
  throw '[COCKPIT040] PID belongs to an unexpected process. No process stopped.'
}
Stop-Process -Id $ServerPID -ErrorAction Stop
Remove-Item -LiteralPath $PidFile
Write-Host '[COCKPIT040] Mission Cockpit server stopped; Qwen server and Research 038 untouched.'

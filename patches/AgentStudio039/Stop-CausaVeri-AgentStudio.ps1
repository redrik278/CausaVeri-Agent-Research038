param([string]$ProjectDir = 'G:\CausaVeri-Agent')
$ErrorActionPreference='Stop'
$App=Join-Path $ProjectDir 'applications\AgentStudio039'
$PidFile=Join-Path $App 'server.pid'
if(-not(Test-Path -LiteralPath $PidFile)){Write-Host 'No Agent Studio PID file found.';exit 0}
$AppPidNumber=0
if(-not([int]::TryParse((Get-Content -LiteralPath $PidFile -Raw).Trim(),[ref]$AppPidNumber))){throw 'PID file invalid'}
$Proc=Get-CimInstance -ClassName Win32_Process -Filter "ProcessId=$AppPidNumber" -ErrorAction SilentlyContinue
if($Proc -and $Proc.CommandLine -and $Proc.CommandLine.Contains('AgentStudio039') -and $Proc.CommandLine.Contains('server.py')){
  Stop-Process -Id $AppPidNumber -ErrorAction Stop
  Write-Host "Agent Studio process $AppPidNumber stopped."
}else{Write-Host 'No matching Agent Studio process running; no unrelated process stopped.'}
Remove-Item -LiteralPath $PidFile -Force

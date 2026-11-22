param(
  [string]$ProjectDir = 'G:\CausaVeri-Agent',
  [int]$Port = 18787,
  [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
function Fail([string]$why) { throw "[AGENT-STUDIO/ERROR] $why" }
if($Port -lt 1025 -or $Port -gt 65535){ Fail 'Port must be 1025..65535' }
if(-not (Test-Path -LiteralPath $ProjectDir -PathType Container)){ Fail "Project folder not found: $ProjectDir" }
$ManifestPath=Join-Path $PSScriptRoot 'manifest.json'
if(-not(Test-Path -LiteralPath $ManifestPath)){ Fail 'manifest.json missing from extracted package' }
$Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
$ThisScript=Join-Path $PSScriptRoot 'Run-CausaVeri-AgentStudio.ps1'
$Actual=(Get-FileHash -LiteralPath $ThisScript -Algorithm SHA256).Hash.ToLowerInvariant()
if($Actual -ne $Manifest.installer_sha256){ Fail 'Installer SHA-256 mismatch' }
$StopScript=Join-Path $PSScriptRoot 'Stop-CausaVeri-AgentStudio.ps1'
if((Get-FileHash -LiteralPath $StopScript -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Manifest.stop_sha256){ Fail 'Stop-script SHA-256 mismatch' }
$App=Join-Path $ProjectDir 'applications\AgentStudio039'
$PayloadRoot=Join-Path $PSScriptRoot 'payload'
foreach($Item in $Manifest.files){
  $Src=Join-Path $PSScriptRoot ($Item.path.Replace('/', '\'))
  if(-not(Test-Path -LiteralPath $Src -PathType Leaf)){ Fail "Missing payload: $($Item.path)" }
  $Hash=(Get-FileHash -LiteralPath $Src -Algorithm SHA256).Hash.ToLowerInvariant()
  if($Hash -ne $Item.sha256){ Fail "Payload SHA-256 mismatch: $($Item.path)" }
}
Write-Host "[AGENT-STUDIO/VERIFY] $($Manifest.files.Count) payload files validated."
foreach($Item in $Manifest.files){
  $Relative=$Item.path.Substring(8).Replace('/', '\') # removes 'payload/'
  $Src=Join-Path $PSScriptRoot ($Item.path.Replace('/', '\'))
  $Dst=Join-Path $App $Relative
  if(Test-Path -LiteralPath $Dst){
    $Existing=(Get-FileHash -LiteralPath $Dst -Algorithm SHA256).Hash.ToLowerInvariant()
    if($Existing -ne $Item.sha256){ Fail "Existing app file differs; no overwrite permitted: $Dst" }
    continue
  }
  $Dir=Split-Path -Parent $Dst
  New-Item -ItemType Directory -Path $Dir -Force | Out-Null
  Copy-Item -LiteralPath $Src -Destination $Dst -ErrorAction Stop
}
Write-Host "[AGENT-STUDIO/INSTALL] Additive app installed at $App. Research evidence untouched."
$Python=Join-Path $ProjectDir '.venv\Scripts\python.exe'
if(-not(Test-Path -LiteralPath $Python)){ $Python=(Get-Command python -ErrorAction SilentlyContinue).Source }
if(-not $Python){ Fail 'Python 3.11+ not found. Activate your existing project .venv first.' }
$Server=Join-Path $App 'server.py'
$Evidence=Join-Path $App 'evidence\Research038-Final-Results.zip'
& $Python -m unittest discover -s (Join-Path $App 'tests') -q
if($LASTEXITCODE -ne 0){ Fail 'Agent Studio behavioral tests failed; server not started.' }
Write-Host '[AGENT-STUDIO/TEST] All local behavioral tests passed.'
$Address="http://127.0.0.1:$Port/"
$Already=$false
try{
  $Health=Invoke-RestMethod -Uri ($Address+'api/health') -TimeoutSec 2 -ErrorAction Stop
  if($Health.application -eq 'CausaVeri Agent Studio' -and $Health.frozen_run -eq 'research038-20261121-120250-32b79e'){$Already=$true}
  else{ Fail "Port $Port is used by a different service; choose -Port 18788" }
}catch{
  if($_.Exception.Message -like '*different service*'){throw}
}
if(-not $Already){
  $Logs=Join-Path $App 'logs'
  New-Item -ItemType Directory -Force -Path $Logs | Out-Null
  $LogOut=Join-Path $Logs 'agent-studio.stdout.log'
  $LogErr=Join-Path $Logs 'agent-studio.stderr.log'
  $ArgLine='-u "'+$Server+'" --port '+$Port+' --evidence "'+$Evidence+'"'
  $Proc=Start-Process -FilePath $Python -ArgumentList $ArgLine -WorkingDirectory $App -PassThru -RedirectStandardOutput $LogOut -RedirectStandardError $LogErr
  [System.IO.File]::WriteAllText((Join-Path $App 'server.pid'),[string]$Proc.Id)
  $Ready=$false
  foreach($N in 1..30){
    Start-Sleep -Milliseconds 300
    try{
      $Health=Invoke-RestMethod -Uri ($Address+'api/health') -TimeoutSec 2 -ErrorAction Stop
      if($Health.application -eq 'CausaVeri Agent Studio'){ $Ready=$true;break }
    }catch{}
  }
  if(-not $Ready){ Fail "App failed to start. Check $LogErr" }
}
Write-Host "[AGENT-STUDIO/READY] Browser interface: $Address"
Write-Host "[AGENT-STUDIO/INFO] Qwen is optional: local Qwen API expected at http://127.0.0.1:18888"
Write-Host "[AGENT-STUDIO/INFO] No MiniGrid/physics runs. No manuscript written."
if(-not $NoBrowser){Start-Process $Address}

param(
  [string]$ProjectDir = 'G:\CausaVeri-Agent',
  [int]$Port = 18789,
  [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
function Abort([string]$Reason) { throw "[COCKPIT040/ERROR] $Reason" }
if($Port -lt 1025 -or $Port -gt 65535){ Abort 'Port must be 1025 through 65535.' }
if(-not (Test-Path -LiteralPath $ProjectDir -PathType Container)){ Abort "Project directory missing: $ProjectDir" }
$ManifestPath = Join-Path $PSScriptRoot 'manifest.json'
if(-not(Test-Path -LiteralPath $ManifestPath -PathType Leaf)){ Abort 'Missing manifest.json in extracted folder.' }
$Manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
$This = Join-Path $PSScriptRoot 'Run-CausaVeri-MissionCockpit040.ps1'
$StopScript = Join-Path $PSScriptRoot 'Stop-CausaVeri-MissionCockpit040.ps1'
if((Get-FileHash -LiteralPath $This -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Manifest.installer_sha256){ Abort 'Installer SHA-256 mismatch.' }
if((Get-FileHash -LiteralPath $StopScript -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Manifest.stop_sha256){ Abort 'Stop script SHA-256 mismatch.' }
$App = Join-Path $ProjectDir 'applications\MissionCockpit040'
foreach($Item in $Manifest.files){
  $Source = Join-Path $PSScriptRoot ($Item.path.Replace('/','\'))
  if(-not (Test-Path -LiteralPath $Source -PathType Leaf)){ Abort "Missing payload file: $($Item.path)" }
  $Hash = (Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash.ToLowerInvariant()
  if($Hash -ne $Item.sha256){ Abort "Payload checksum failed: $($Item.path)" }
}
if((Get-FileHash -LiteralPath (Join-Path $PSScriptRoot 'payload\evidence\Research038-Final-Results.zip') -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Manifest.frozen_evidence_sha256){ Abort 'Frozen Research 038 archive mismatch.' }
Write-Host "[COCKPIT040/VERIFIED] $($Manifest.files.Count) payload files and Research 038 archive verified."
foreach($Item in $Manifest.files){
  $Relative = $Item.path.Substring(8).Replace('/','\')
  $Source = Join-Path $PSScriptRoot ($Item.path.Replace('/','\'))
  $Destination = Join-Path $App $Relative
  if(Test-Path -LiteralPath $Destination){
    $Existing=(Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash.ToLowerInvariant()
    if($Existing -ne $Item.sha256){ Abort "Existing file differs; no automatic overwrite allowed: $Destination" }
    continue
  }
  New-Item -ItemType Directory -Path (Split-Path -Parent $Destination) -Force | Out-Null
  Copy-Item -LiteralPath $Source -Destination $Destination -ErrorAction Stop
}
Write-Host "[COCKPIT040/INSTALLED] New additive application: $App"
$Python = Join-Path $ProjectDir '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $Python -PathType Leaf)){
  $Cmd = Get-Command 'python.exe' -ErrorAction SilentlyContinue
  if(-not $Cmd){ Abort 'Python not found. Activate the project virtual environment.' }
  $Python = $Cmd.Source
}
$OriginalLocation = Get-Location
try {
  Set-Location -LiteralPath $App
  & $Python -m unittest discover -s tests -q
  if($LASTEXITCODE -ne 0){ Abort 'Local functional tests failed; server was not launched.' }
} finally { Set-Location -LiteralPath $OriginalLocation }
Write-Host '[COCKPIT040/TESTS] Local agent and simulator tests passed.'
$Url = "http://127.0.0.1:$Port/"
$Ready = $false
$InUse = $false
try {
  $Health = Invoke-RestMethod -Uri ($Url+'api/health') -TimeoutSec 2 -ErrorAction Stop
  $InUse = $true
  if($Health.application -eq 'CausaVeri Mission Cockpit' -and $Health.frozen_run -eq 'research038-20261121-120250-32b79e'){
    $Ready = $true
  } else { Abort "Port $Port is occupied by another service; retry with -Port 18790." }
} catch {
  if($InUse){ throw }
}
if(-not $Ready){
  $Logs = Join-Path $App 'logs'
  New-Item -ItemType Directory -Path $Logs -Force | Out-Null
  $Out = Join-Path $Logs 'cockpit.stdout.log'
  $Err = Join-Path $Logs 'cockpit.stderr.log'
  $Server = Join-Path $App 'server.py'
  $Evidence = Join-Path $App 'evidence\Research038-Final-Results.zip'
  $Arguments = '-u "' + $Server + '" --port ' + $Port + ' --evidence "' + $Evidence + '"'
  $Proc = Start-Process -FilePath $Python -ArgumentList $Arguments -WorkingDirectory $App -PassThru -RedirectStandardOutput $Out -RedirectStandardError $Err
  [System.IO.File]::WriteAllText((Join-Path $App 'server.pid'),[string]$Proc.Id)
  foreach($Attempt in 1..40){
    Start-Sleep -Milliseconds 250
    try {
      $Health = Invoke-RestMethod -Uri ($Url+'api/health') -TimeoutSec 2 -ErrorAction Stop
      if($Health.application -eq 'CausaVeri Mission Cockpit' -and $Health.ready){$Ready=$true;break}
    } catch {}
  }
  if(-not $Ready){ Abort "Cockpit did not become ready. Check $Err" }
}
Write-Host "[COCKPIT040/READY] $Url"
Write-Host '[COCKPIT040/SAFETY] SIMULATOR ONLY. No real robot/ROS/SLAM connection is installed.'
Write-Host '[COCKPIT040/QWEN] Optional existing Qwen server: http://127.0.0.1:18888'
Write-Host '[COCKPIT040/RESEARCH] Frozen Research 038 remains untouched; no new experiments.'
if(-not $NoBrowser){ Start-Process $Url }

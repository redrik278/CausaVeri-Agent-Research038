# One-time Windows Desktop shortcut creation for an EXISTING Mission Cockpit 048.
# No administrator privileges, no research experiments, no application modification.
param([string]$ProjectDir = 'G:\CausaVeri-Agent')
$ErrorActionPreference = 'Stop'
$AppLauncher = Join-Path $ProjectDir 'patches\MissionCockpit048\Run-CausaVeri-MissionCockpit048.ps1'
$ExistingManifest = Join-Path $ProjectDir 'patches\MissionCockpit048\manifest.json'
if (-not (Test-Path -LiteralPath $AppLauncher -PathType Leaf)) {
    throw "Mission Cockpit 048 is not installed at $ProjectDir. Install 048 first."
}
if (-not (Test-Path -LiteralPath $ExistingManifest -PathType Leaf)) {
    throw 'Existing Mission Cockpit 048 manifest not found.'
}
$AppInfo = Get-Content -LiteralPath $ExistingManifest -Raw -Encoding UTF8 | ConvertFrom-Json
if ($AppInfo.version -ne '048' -or $AppInfo.research_freeze -ne 'research038-20261121-120250-32b79e') {
    throw 'Unexpected installed version or Research 038 freeze. No shortcut created.'
}

$SourceDir = $PSScriptRoot
$ManifestFile = Join-Path $SourceDir 'reviewer_manifest.json'
if (-not (Test-Path -LiteralPath $ManifestFile -PathType Leaf)) {
    throw 'Reviewer launcher manifest missing. Extract the entire ZIP first.'
}
$Manifest = Get-Content -LiteralPath $ManifestFile -Raw -Encoding UTF8 | ConvertFrom-Json
if ($Manifest.launcher_version -ne '048') { throw 'Reviewer manifest mismatch.' }
foreach ($File in $Manifest.files) {
    $Path = Join-Path $SourceDir $File.name
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { throw "Missing launcher file: $Path" }
    $Actual = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($Actual -ne $File.sha256) { throw "Launcher checksum mismatch: $($File.name)" }
}

$InstallDir = Join-Path $ProjectDir 'tools\ReviewerLauncher048'
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
foreach ($File in $Manifest.files) {
    $Source = Join-Path $SourceDir $File.name
    $Destination = Join-Path $InstallDir $File.name
    Copy-Item -LiteralPath $Source -Destination $Destination -Force
    $Copied = (Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($Copied -ne $File.sha256) { throw "Copied file failed checksum: $Destination" }
}
Copy-Item -LiteralPath $ManifestFile -Destination (Join-Path $InstallDir 'reviewer_manifest.json') -Force

$Desktop = [Environment]::GetFolderPath('DesktopDirectory')
if ([string]::IsNullOrWhiteSpace($Desktop) -or -not (Test-Path -LiteralPath $Desktop)) {
    throw 'Cannot locate the current Windows Desktop folder.'
}
$Shell = New-Object -ComObject WScript.Shell
$Icon = Join-Path $InstallDir 'CausaVeri.ico'

$StartLinkPath = Join-Path $Desktop 'CausaVeri - START Reviewer Demo.lnk'
$StartLink = $Shell.CreateShortcut($StartLinkPath)
$StartLink.TargetPath = Join-Path $InstallDir 'CausaVeri-START.cmd'
$StartLink.WorkingDirectory = $InstallDir
$StartLink.IconLocation = $Icon
$StartLink.Description = 'Start CausaVeri Mission Cockpit 048, supervised local Qwen3-VL, and browser'
$StartLink.WindowStyle = 1
$StartLink.Save()

$StopLinkPath = Join-Path $Desktop 'CausaVeri - STOP Reviewer Demo.lnk'
$StopLink = $Shell.CreateShortcut($StopLinkPath)
$StopLink.TargetPath = Join-Path $InstallDir 'CausaVeri-STOP.cmd'
$StopLink.WorkingDirectory = $InstallDir
$StopLink.IconLocation = $Icon
$StopLink.Description = 'Gracefully stop the installed CausaVeri Mission Cockpit 048'
$StopLink.WindowStyle = 1
$StopLink.Save()

Write-Host '[REVIEWER/INSTALLED] Desktop icons created successfully.' -ForegroundColor Green
Write-Host "[REVIEWER/START ICON] $StartLinkPath"
Write-Host "[REVIEWER/STOP ICON] $StopLinkPath"
Write-Host "[REVIEWER/FILES] $InstallDir"
Write-Host '[REVIEWER/NEXT] Double-click the START icon on your Desktop.' -ForegroundColor Cyan
Write-Host '[REVIEWER/NOTE] Chrome opens only after the existing launcher reports Cockpit and Qwen ready.'

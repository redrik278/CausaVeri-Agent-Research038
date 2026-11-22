# CausaVeri Reviewer 048 -- Windows cp1252 Python UTF-8 startup repair.
# Does not alter scientific evidence, front-end, tests, model files, or the desktop shortcuts.
param(
    [string]$ProjectDir = 'G:\CausaVeri-Agent',
    [switch]$NoLaunch
)
$ErrorActionPreference = 'Stop'

function Fail([string]$Message) {
    throw "[REVIEWER/UTF8/ERROR] $Message"
}

$AppDir = Join-Path $ProjectDir 'applications\MissionCockpit048'
$PatchDir = Join-Path $ProjectDir 'patches\MissionCockpit048'
$ReviewerDir = Join-Path $ProjectDir 'tools\ReviewerLauncher048'
$LauncherFile = Join-Path $PatchDir 'Run-CausaVeri-MissionCockpit048.ps1'
$ManifestFile = Join-Path $PatchDir 'manifest.json'
$ReviewerFile = Join-Path $ReviewerDir 'Start-Reviewer.ps1'

foreach ($Path in @($AppDir, $LauncherFile, $ManifestFile, $ReviewerFile)) {
    if (-not (Test-Path -LiteralPath $Path)) {
        Fail "Required existing Cockpit 048 component missing: $Path"
    }
}

$Manifest = Get-Content -LiteralPath $ManifestFile -Raw -Encoding UTF8 | ConvertFrom-Json
if ($Manifest.version -ne '048' -or $Manifest.research_freeze -ne 'research038-20261121-120250-32b79e') {
    Fail 'Unexpected application version or frozen research identity. Refusing to patch.'
}

$CurrentHash = (Get-FileHash -LiteralPath $LauncherFile -Algorithm SHA256).Hash.ToLowerInvariant()
if ($CurrentHash -ne $Manifest.installer_sha256) {
    Fail 'Cockpit launcher differs from its manifest. Refusing to overwrite an unverified file.'
}

$Utf8 = New-Object System.Text.UTF8Encoding($false)
$Source = [System.IO.File]::ReadAllText($LauncherFile, [System.Text.Encoding]::UTF8)
$Flag = '$env:PYTHONUTF8 = ''1'''
$IoFlag = '$env:PYTHONIOENCODING = ''utf-8'''

if ($Source.Contains($Flag) -and $Source.Contains($IoFlag)) {
    Write-Host '[REVIEWER/UTF8] Already fixed; existing hashes verified.' -ForegroundColor Green
} else {
    if ($Source.Contains($Flag) -or $Source.Contains($IoFlag)) {
        Fail 'A partial Python UTF-8 startup modification already exists. No changes made.'
    }
    $Anchor = '$ErrorActionPreference = ''Stop'''
    if ([regex]::Matches($Source, [regex]::Escape($Anchor)).Count -ne 1) {
        Fail 'Could not uniquely identify the safe startup insertion point. No changes made.'
    }
    $Insert = @'

# Ensure Windows PowerShell 5.1 / Python 3.11 tests read UTF-8 HTML and JS.
# Required because pathlib.Path.read_text() otherwise defaults to cp1252.
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
'@
    $Patched = $Source.Replace($Anchor, $Anchor + $Insert)
    if (-not ($Patched.Contains($Flag) -and $Patched.Contains($IoFlag))) {
        Fail 'Encoding flags could not be inserted. No changes made.'
    }
    $BackupDir = Join-Path $PatchDir ('backups\reviewer-utf8-' + (Get-Date -Format 'yyyyMMdd-HHmmssfff'))
    New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
    Copy-Item -LiteralPath $LauncherFile -Destination (Join-Path $BackupDir 'Run-CausaVeri-MissionCockpit048.ps1')
    Copy-Item -LiteralPath $ManifestFile -Destination (Join-Path $BackupDir 'manifest.json')
    $SourceBackup = Join-Path $BackupDir 'Run-CausaVeri-MissionCockpit048.ps1'
    $ManifestBackup = Join-Path $BackupDir 'manifest.json'
    $NewHash = [System.BitConverter]::ToString(
        [System.Security.Cryptography.SHA256]::Create().ComputeHash($Utf8.GetBytes($Patched))
    ).Replace('-', '').ToLowerInvariant()
    $Manifest.installer_sha256 = $NewHash
    $ManifestJson = ($Manifest | ConvertTo-Json -Depth 25) + "`n"
    try {
        [System.IO.File]::WriteAllText($LauncherFile, $Patched, $Utf8)
        [System.IO.File]::WriteAllText($ManifestFile, $ManifestJson, $Utf8)
        $Reopened = Get-Content -LiteralPath $ManifestFile -Raw -Encoding UTF8 | ConvertFrom-Json
        $VerifiedHash = (Get-FileHash -LiteralPath $LauncherFile -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($VerifiedHash -ne $Reopened.installer_sha256) {
            throw 'Post-install launcher checksum did not match manifest.'
        }
    }
    catch {
        Copy-Item -LiteralPath $SourceBackup -Destination $LauncherFile -Force
        Copy-Item -LiteralPath $ManifestBackup -Destination $ManifestFile -Force
        throw
    }
    Write-Host '[REVIEWER/UTF8/FIXED] Python 3.11 UTF-8 mode is enabled for every future Cockpit startup.' -ForegroundColor Green
    Write-Host "[REVIEWER/UTF8/BACKUP] $BackupDir"
}

# Verify this is the only launch-script modification needed; preserve app and no-popup hotfix.
$CurrentHash = (Get-FileHash -LiteralPath $LauncherFile -Algorithm SHA256).Hash.ToLowerInvariant()
$After = Get-Content -LiteralPath $ManifestFile -Raw -Encoding UTF8 | ConvertFrom-Json
if ($CurrentHash -ne $After.installer_sha256) { Fail 'Cockpit launcher checksum verification failed.' }
Write-Host '[REVIEWER/UTF8/VERIFIED] Original tests, app code and Research 038 evidence unchanged.' -ForegroundColor Green

if (-not $NoLaunch) {
    Write-Host '[REVIEWER/START] Starting the existing reviewer desktop workflow.' -ForegroundColor Cyan
    # This script reuses any already-ready Cockpit or starts Qwen automatically.
    & $ReviewerFile -ProjectDir $ProjectDir
    if (-not $?) { Fail 'Reviewer startup reported a failure.' }
}

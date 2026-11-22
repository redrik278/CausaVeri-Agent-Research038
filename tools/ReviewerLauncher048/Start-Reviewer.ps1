# CausaVeri Reviewer Desktop Launcher (Cockpit 048)
# One click -> reuse verified running cockpit, or invoke the existing verified startup.
param([string]$ProjectDir = 'G:\CausaVeri-Agent')
$ErrorActionPreference = 'Stop'
$Launcher = Join-Path $ProjectDir 'patches\MissionCockpit048\Run-CausaVeri-MissionCockpit048.ps1'
$ManifestFile = Join-Path $ProjectDir 'patches\MissionCockpit048\manifest.json'
$Freeze = 'research038-20261121-120250-32b79e'
if (-not (Test-Path -LiteralPath $Launcher -PathType Leaf)) {
    throw "Cockpit 048 is not installed. Missing startup launcher: $Launcher"
}
if (-not (Test-Path -LiteralPath $ManifestFile -PathType Leaf)) {
    throw "Cockpit 048 manifest missing: $ManifestFile"
}
$Manifest = Get-Content -LiteralPath $ManifestFile -Raw -Encoding UTF8 | ConvertFrom-Json
if ($Manifest.version -ne '048' -or $Manifest.research_freeze -ne $Freeze) {
    throw 'Unexpected Cockpit version or frozen Research 038 identity. Refusing to open the wrong application.'
}

# Fast path: opening a second time should just reopen the verified LIVE dashboard.
# Never trust a port merely because it responds: check Cockpit identity, freeze and Qwen.
for ($Port = 18844; $Port -le 18853; $Port++) {
    $URL = "http://127.0.0.1:$Port/"
    try {
        $Health = Invoke-RestMethod -Uri ($URL + 'api/health') -TimeoutSec 2 -ErrorAction Stop
        if ($Health.application -ne 'CausaVeri Mission Cockpit' -or
            $Health.version -ne '048' -or
            $Health.ready -ne $true -or
            $Health.frozen_run -ne $Freeze) {
            continue
        }
        $Qwen = Invoke-RestMethod -Uri ($URL + 'api/qwen/status') -TimeoutSec 2 -ErrorAction Stop
        if ($Qwen.connected -eq $true) {
            Write-Host '[REVIEWER/READY] Existing Cockpit and Qwen3-VL are online.' -ForegroundColor Green
            Write-Host "[REVIEWER/BROWSER] $URL" -ForegroundColor Cyan
            Start-Process -FilePath $URL
            return
        }
        Write-Host '[REVIEWER/WAIT] Cockpit found; ensuring Qwen is ready.' -ForegroundColor Yellow
        break
    }
    catch {
        # A missing endpoint is expected when nothing is running yet.
        continue
    }
}

Write-Host '[REVIEWER/START] Starting Cockpit 048 and supervised Qwen3-VL.' -ForegroundColor Cyan
Write-Host '[REVIEWER/NOTE] First startup can take longer while the local vision model loads.'
# The original launcher verifies SHA-256, runs functional checks, handles Windows
# port fallbacks, waits for the REAL Qwen endpoint, and opens the browser itself.
& $Launcher -ProjectDir $ProjectDir
if (-not $?) {
    throw 'The existing Cockpit launcher reported a startup failure.'
}

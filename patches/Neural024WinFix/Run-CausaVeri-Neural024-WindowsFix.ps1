param(
    [string]$ProjectDir = 'G:\CausaVeri-Agent',
    [string]$OriginalZip = 'F:\Downloads\CausaVeri-Agent-Upgrade024.zip',
    [bool]$AllowNetwork = $true,
    [int]$NeuralFrames = 80000,
    [int]$NeuralEvalEpisodes = 40,
    [int]$NeuralSeeds = 1
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
function Fail024N([string]$Text) { throw "[024N/STOP] $Text" }
$Root = [IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$OriginalZip = [IO.Path]::GetFullPath($OriginalZip)
if (-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)) { Fail024N 'Project must remain on G: drive' }
if (-not $OriginalZip.StartsWith('F:\Downloads\',[StringComparison]::OrdinalIgnoreCase)) { Fail024N 'Original Upgrade024 ZIP must remain in F:\Downloads' }
if (-not (Test-Path -LiteralPath $OriginalZip -PathType Leaf)) { Fail024N "Missing original ZIP: $OriginalZip" }
if (-not (Test-Path -LiteralPath $Root -PathType Container)) { Fail024N "Project not found: $Root" }
if ($NeuralFrames -lt 1000 -or $NeuralFrames -gt 10000000 -or
    $NeuralEvalEpisodes -lt 1 -or $NeuralEvalEpisodes -gt 2000 -or
    $NeuralSeeds -lt 1 -or $NeuralSeeds -gt 10) { Fail024N 'Requested experiment parameters are outside validated bounds' }
$SelfDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Root '.venv\Scripts\python.exe'
$OrigInstaller = Join-Path $Root 'patches\Upgrade024\Run-CausaVeri-Upgrade024.ps1'
$Vendor = Join-Path $Root 'validation_024\vendor_site'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { Fail024N "Python environment missing: $Python" }
if (-not (Test-Path -LiteralPath $OrigInstaller -PathType Leaf)) { Fail024N "Original Upgrade024 launcher missing: $OrigInstaller" }
if (-not (Test-Path -LiteralPath $Vendor -PathType Container)) { Fail024N "Vendor folder missing: $Vendor" }
$Manifest = Get-Content -LiteralPath (Join-Path $SelfDir 'manifest.json') -Raw | ConvertFrom-Json
if ([string]$Manifest.patch -ne '024N-WIN') { Fail024N 'Wrong ZIP manifest' }
$Hash = (Get-FileHash -LiteralPath $MyInvocation.MyCommand.Path -Algorithm SHA256).Hash.ToLowerInvariant()
if ($Hash -ne [string]$Manifest.installer_sha256) { Fail024N 'Installer SHA-256 mismatch' }
foreach ($Item in $Manifest.files) {
    $Rel = [string]$Item.path
    if ($Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)) { Fail024N "Unsafe packaged path: $Rel" }
    $File = Join-Path $SelfDir $Rel.Replace('/','\')
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { Fail024N "Missing packaged file: $Rel" }
    $CurrentHash = (Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($CurrentHash -ne [string]$Item.sha256) { Fail024N "Checksum mismatch: $Rel" }
}
Write-Host '[024N/VERIFY] Installer and packaged file hashes match.'
$RunId = 'neural024-winfix-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + ([guid]::NewGuid().ToString('N').Substring(0,6))
$Recovery = Join-Path $Root ('validation_024\neural_windows_recovery\runs\' + $RunId)
[void](New-Item -ItemType Directory -Force -Path $Recovery)
$RunRoot = Join-Path $Root 'validation_024\runs'
[void](New-Item -ItemType Directory -Force -Path $RunRoot)
$Before = @{}
Get-ChildItem -LiteralPath $RunRoot -Directory | ForEach-Object { $Before[$_.FullName] = $true }
$SavedPY = $env:PYTHONPATH
$env:PYTHONPATH = $Vendor + $(if ($SavedPY) {';' + $SavedPY} else {''})
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$Status = [ordered]@{
    patch = '024N-WIN'
    run_id = $RunId
    completed = $false
    only_neural_rerun = $true
    original_audit_preserved = $true
    original_vision_preserved = $true
    qwen_rerun = $false
    bootstrap_rerun = $false
    vendor_compatibility_json = (Join-Path $Recovery 'TORCHAC024_WINDOWS_COMPAT.json')
    preflight_json = (Join-Path $Recovery 'PREFLIGHT024N.json')
    upstream_neural_run = $null
    original_status_path = $null
    blocker = $null
    scientific_gate = 'NO_GENERAL_CAUSAL_SUPERIORITY'
}
try {
    Write-Host '[024N/TEST] Running Windows compatibility regression tests...'
    $ErrorActionPreference = 'Continue'
    try { & $Python -m unittest discover -s (Join-Path $SelfDir 'tests') -v; $TestExit = $LASTEXITCODE }
    finally { $ErrorActionPreference = 'Stop' }
    if ($TestExit -ne 0) { Fail024N "Compatibility tests failed, exit $TestExit" }

    Write-Host '[024N/PATCH] Auditing and correcting installed torch-ac fork setting...'
    & $Python (Join-Path $SelfDir 'Patch-TorchAC-Windows.py') --project-root $Root --output-dir $Recovery
    if ($LASTEXITCODE -ne 0) { Fail024N 'Compatibility patch failed; vendor files unchanged or check preserved backup' }

    Write-Host '[024N/PREFLIGHT] Checking torch, torch-ac, CUDA, and tensorboardX imports...'
    # Capture standard JSON output without allowing transcript/output pollution.
    $PreflightOutput = & $Python (Join-Path $SelfDir 'Preflight-TorchAC-Windows.py')
    $PreflightExit = $LASTEXITCODE
    $PreflightOutput | Out-Host
    Set-Content -LiteralPath $Status.preflight_json -Value ($PreflightOutput -join "`n") -Encoding UTF8
    if ($PreflightExit -ne 0) { Fail024N 'Neural preflight import failed; inspect PREFLIGHT024N.json' }

    Write-Host '[024N/NEURAL] Running original Upgrade024 PPO track only. No Qwen or statistics reruns.'
    $OriginalException = $null
    try {
        # Out-Host prevents native/installer output from entering a status object, which caused Repair024 to crash.
        & $OrigInstaller -ZipPath $OriginalZip -ProjectDir $Root -Mode neural -AllowNetwork $AllowNetwork `
            -NeuralFrames $NeuralFrames -NeuralEvalEpisodes $NeuralEvalEpisodes -NeuralSeeds $NeuralSeeds | Out-Host
    } catch {
        $OriginalException = $_.Exception.Message
        Write-Warning "Original neural track ended with: $OriginalException"
    }

    $NewFolders = @(Get-ChildItem -LiteralPath $RunRoot -Directory |
        Where-Object { -not $Before.ContainsKey($_.FullName) } |
        Sort-Object LastWriteTime -Descending)
    if ($NewFolders.Count -eq 0) { Fail024N 'No new neural output folder; inspect original installer console and logs' }
    $Newest = $NewFolders[0]
    $Status.upstream_neural_run = $Newest.Name
    $Status.original_status_path = Join-Path $Newest.FullName 'neural\NEURAL024_STATUS.json'
    if (-not (Test-Path -LiteralPath $Status.original_status_path -PathType Leaf)) {
        Fail024N 'Original neural status was not written; inspect original run logs'
    }
    $Neural = Get-Content -LiteralPath $Status.original_status_path -Raw | ConvertFrom-Json
    if ($Neural.PSObject.Properties.Name -notcontains 'completed') { Fail024N 'Neural status missing completed property' }
    $Status.completed = [bool]$Neural.completed
    if (-not $Status.completed) {
        if ($Neural.PSObject.Properties.Name -contains 'blocked_reason') {
            $Status.blocker = [string]$Neural.blocked_reason
        } else {
            $Status.blocker = $OriginalException
        }
    }
} catch {
    $Status.completed = $false
    if (-not $Status.blocker) { $Status.blocker = $_.Exception.Message }
    Write-Warning "[024N/ERROR] $($Status.blocker)"
} finally {
    $env:PYTHONPATH = $SavedPY
    $StatPath = Join-Path $Recovery 'NEURAL024_WINDOWS_RECOVERY_STATUS.json'
    $ReportPath = Join-Path $Recovery 'NEURAL024_WINDOWS_RECOVERY_REPORT.md'
    $Status | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $StatPath -Encoding UTF8
    $Interpret = @(
        '# Upgrade 024 — Windows neural PPO recovery','',
        "- Compatibility patch record: ``$($Status.vendor_compatibility_json)``",
        "- PyTorch preflight: ``$($Status.preflight_json)``",
        "- Neural experimental run: ``$($Status.upstream_neural_run)``",
        "- Neural completed: **$($Status.completed)**",
        "- Blocker (if any): $($Status.blocker)",
        '- Original statistical audit and Qwen experiment were not re-executed.',
        '- Windows vendor compatibility changes only the process startup method; PPO optimization and model source are unchanged.',
        '- This upstream PPO baseline still has unmatched observation access/training budgets relative to CausaVeri.',
        '- Scientific verdict: NO_GENERAL_CAUSAL_SUPERIORITY until independently substantiated.',
        '',
        "Source results: ``$($Status.original_status_path)``"
    )
    Set-Content -LiteralPath $ReportPath -Value $Interpret -Encoding UTF8
    Write-Host "[024N/STATUS] $StatPath"
    Write-Host "[024N/REPORT] $ReportPath"
}
if (-not $Status.completed) {
    Fail024N "PPO remains incomplete: $($Status.blocker). Upload recovery status and the latest NEURAL024_STATUS.json."
}
Write-Host '[024N/COMPLETE] Native upstream neural PPO executed; see experiment metrics, not an automatic causal-superiority claim.'

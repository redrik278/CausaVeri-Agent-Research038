#requires -Version 5.1
param([string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot), [switch]$SkipModelDownload)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $ProjectRoot).Path
$venv = Join-Path $root '.venv'
$python = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    $py = Get-Command 'py.exe' -ErrorAction SilentlyContinue
    if ($null -ne $py) { & py -3.11 -m venv $venv }
    else { & python -m venv $venv }
    if ($LASTEXITCODE -ne 0) { throw 'Python environment creation failed. Install Python 3.11.' }
}
& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed.' }
& $python -m pip install -r (Join-Path $root 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Project dependency installation failed.' }
& $python -m pip install 'gymnasium>=1,<2' 'minigrid>=2,<4'
if ($LASTEXITCODE -ne 0) { throw 'MiniGrid / Gymnasium dependency installation failed.' }
if (-not $SkipModelDownload) {
    & (Join-Path $PSScriptRoot 'Download-Qwen3VL.ps1') -ProjectRoot $root
    if (-not $?) { throw 'Model installation failed.' }
}
Write-Host 'Basic dependencies prepared. Additional GPU-specific packages may be needed on your machine.' -ForegroundColor Green
Write-Host 'Run scripts/Verify-Research038.ps1, then see README.md for the reviewer app.'

#requires -Version 5.1
param([string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $ProjectRoot).Path
$launcher = Join-Path $root 'tools\ReviewerLauncher048\Start-Reviewer.ps1'
if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) { throw 'Original ReviewerLauncher048 tool is not included.' }
Write-Host "Using cloned project location: $root" -ForegroundColor Cyan
& $launcher -ProjectDir $root
if (-not $?) { throw 'Visual Copilot 048 could not start. Check installed model, runtime and project files.' }

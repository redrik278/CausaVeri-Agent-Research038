#requires -Version 5.1
param([ValidateSet('Audit','All')][string]$Mode='Audit', [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $ProjectRoot).Path
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Run scripts/Setup-CausaVeri.ps1 first.' }
$src = @('validation_038','validation_037','validation_036','validation_035','validation_034','validation_pathb','validation_028_033','validation_024') | ForEach-Object { Join-Path $root "$_\src" }
$env:PYTHONPATH = (($src + (Join-Path $root 'src')) -join [IO.Path]::PathSeparator)
$arguments = @('-m','causaveri038.main','--project',$root,'--mode',$Mode.ToLowerInvariant())
if ($Mode -eq 'All') {
    Write-Host 'This launches NEW Research 038 experiments. They need the original previous-stage records and a working Qwen server.' -ForegroundColor Yellow
    $confirm = Read-Host 'Type RUN to start new experiments'
    if ($confirm -cne 'RUN') { throw 'Not started.' }
    $arguments += @('--qwen','--auto-start-qwen')
}
& $python @arguments
if ($LASTEXITCODE -ne 0) { throw "Research 038 returned exit code $LASTEXITCODE (check the new run status and blocker)." }

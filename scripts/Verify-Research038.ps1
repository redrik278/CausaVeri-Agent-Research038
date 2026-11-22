#requires -Version 5.1
param([string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $ProjectRoot).Path
$dir = Join-Path $root 'validation_038\runs'
if (-not (Test-Path -LiteralPath $dir -PathType Container)) { throw 'Frozen Research 038 runs directory is absent.' }
$manifests = @(Get-ChildItem -LiteralPath $dir -Recurse -File -Filter 'REPRODUCIBILITY038.json')
$selected = $null
foreach ($f in $manifests) {
    $j = Get-Content -LiteralPath $f.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
    if (@($j.file_hashes).Count -eq 39) { $selected = $f; break }
}
if ($null -eq $selected) { throw 'No 39-file Research 038 reproducibility manifest found.' }
$manifest = Get-Content -LiteralPath $selected.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
$run = Split-Path -Parent $selected.FullName
foreach ($item in $manifest.file_hashes) {
    $file = Join-Path $run ([string]$item.path).Replace('/', '\')
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing frozen record: $($item.path)" }
    $hash = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($hash -ne ([string]$item.sha256).ToLowerInvariant()) { throw "SHA256 mismatch: $($item.path)" }
}
Write-Host "Verified all $(@($manifest.file_hashes).Count) frozen Research 038 records from $run" -ForegroundColor Green

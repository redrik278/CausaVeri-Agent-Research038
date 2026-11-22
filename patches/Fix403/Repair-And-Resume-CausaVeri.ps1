# CausaVeri-Agent: recover from GitHub API / release HTTP 403 without reinstalling Python.
# Download this file to F:\Downloads; project and all generated output remain on G:.
# Official llama.cpp pinned release: b12430 (2026-11-16), Windows CUDA 13.5 x64.
[CmdletBinding()]
param(
    [string]$ProjectDir = 'G:\CausaVeri-Agent',
    [string]$DownloadsDir = 'F:\Downloads',
    [int]$PilotSeeds = 4,
    [switch]$NoNetwork
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$release = 'b12430'
$cuda = '13.5'
$binName = "llama-$release-bin-win-cuda-$cuda-x64.zip"
$dllName = "cudart-llama-bin-win-cuda-$cuda-x64.zip"
$releasePage = "https://github.com/ggml-org/llama.cpp/releases/tag/$release"
$releaseBase = "https://github.com/ggml-org/llama.cpp/releases/download/$release/"

if ($PilotSeeds -lt 1 -or $PilotSeeds -gt 200) { throw 'PilotSeeds must be 1..200.' }
$root = [IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if ($root -ne 'G:\CausaVeri-Agent') { throw 'Expected project folder G:\CausaVeri-Agent.' }
if (-not (Test-Path -LiteralPath $root -PathType Container)) { throw "Project directory missing: $root. Run initial ALL-STAGES installer first." }
if (-not (Test-Path -LiteralPath $DownloadsDir -PathType Container)) { throw "Downloads directory missing: $DownloadsDir" }
$mainScript = Join-Path $DownloadsDir 'Run-CausaVeri-All.ps1'
$projectZip = Join-Path $DownloadsDir 'CausaVeri-Agent-ALL-STAGES.zip'
$python = Join-Path $root '.venv\Scripts\python.exe'
foreach ($required in @($mainScript, $projectZip, $python)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "Required existing file missing: $required" }
}

foreach ($dir in @("$root\tmp", "$root\tools\llama", "$root\logs", "$root\scripts", "$root\cache\pip", "$root\cache\huggingface")) {
    New-Item -Path $dir -ItemType Directory -Force | Out-Null
}
$env:TEMP = "$root\tmp"
$env:TMP = "$root\tmp"
$env:PIP_CACHE_DIR = "$root\cache\pip"
$env:HF_HOME = "$root\cache\huggingface"
$env:HUGGINGFACE_HUB_CACHE = "$root\cache\huggingface\hub"
$env:XDG_CACHE_HOME = "$root\cache"
if ($PSCommandPath -ne (Join-Path $root 'scripts\Repair-And-Resume-CausaVeri.ps1')) {
    Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $root 'scripts\Repair-And-Resume-CausaVeri.ps1') -Force
}
$log = Join-Path $root ("logs\repair403_" + (Get-Date -Format 'yyyyMMdd_HHmmss') + '.log')
Start-Transcript -Path $log -Force | Out-Null

function Test-RealZip([string]$Zip) {
    try {
        Add-Type -AssemblyName System.IO.Compression.FileSystem -ErrorAction SilentlyContinue
        $archive = [System.IO.Compression.ZipFile]::OpenRead($Zip)
        try {
            return ($archive.Entries.Count -gt 0)
        } finally { $archive.Dispose() }
    } catch { return $false }
}

function Get-OfficialArchive([string]$Name) {
    $local = Join-Path $DownloadsDir $Name
    if ((Test-Path -LiteralPath $local -PathType Leaf) -and (Test-RealZip $local)) {
        Write-Host "[LOCAL] Using official archive from F:\Downloads: $Name" -ForegroundColor Green
        return $local
    }
    $target = Join-Path "$root\tmp" $Name
    if ((Test-Path -LiteralPath $target -PathType Leaf) -and (Test-RealZip $target)) {
        Write-Host "[CACHE] Reusing previously downloaded official archive on G:: $Name" -ForegroundColor Green
        return $target
    }
    if ($NoNetwork) { throw "Archive missing: $Name. Please download from $releasePage to $DownloadsDir and rerun." }
    $url = $releaseBase + $Name
    Write-Host "[DOWNLOAD] $url" -ForegroundColor Cyan
    if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Force }
    $downloaded = $false
    $curl = Get-Command 'curl.exe' -ErrorAction SilentlyContinue
    if ($curl) {
        & $curl.Source --fail --location --retry 2 --retry-delay 2 --connect-timeout 30 --max-time 900 --user-agent 'Mozilla/5.0 CausaVeri-Agent/1.0' --output $target $url
        if ($LASTEXITCODE -eq 0 -and (Test-RealZip $target)) { $downloaded = $true }
    }
    if (-not $downloaded) {
        Write-Host '[DOWNLOAD] curl.exe failed; trying native PowerShell download ...' -ForegroundColor Yellow
        if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Force }
        try {
            Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $target -TimeoutSec 900 -Headers @{ 'User-Agent' = 'Mozilla/5.0' }
            if (Test-RealZip $target) { $downloaded = $true }
        } catch {
            Write-Warning ("Official download attempt failed: " + $_.Exception.Message)
        }
    }
    if (-not $downloaded) {
        if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Force }
        throw @"
Cannot download $Name automatically (GitHub may block command-line downloads).

Open this official page in your regular browser:
$releasePage
Under Assets download these TWO files into F:\Downloads:
  $binName
  $dllName
Then run the EXACT SAME repair command again. No Python reinstallation is needed.
"@
    }
    return $target
}

$exitCode = 0
try {
    $llamaDir = Join-Path $root 'tools\llama'
    $server = Get-ChildItem -LiteralPath $llamaDir -Filter 'llama-server.exe' -Recurse -File -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $server) {
        Write-Host '[RUNTIME] Bypassing GitHub API; using pinned official Windows CUDA 13.5 release.' -ForegroundColor Cyan
        $exeZip = Get-OfficialArchive $binName
        $runtimeZip = Get-OfficialArchive $dllName
        if (-not (Test-RealZip $exeZip) -or -not (Test-RealZip $runtimeZip)) { throw 'Downloaded files are not valid ZIP archives.' }
        Expand-Archive -LiteralPath $exeZip -DestinationPath $llamaDir -Force
        Expand-Archive -LiteralPath $runtimeZip -DestinationPath $llamaDir -Force
        $server = Get-ChildItem -LiteralPath $llamaDir -Filter 'llama-server.exe' -Recurse -File | Select-Object -First 1
        if (-not $server) { throw 'The official archive was extracted but llama-server.exe was not found.' }
    }
    Write-Host "[RUNTIME] Found: $($server.FullName)" -ForegroundColor Green
    # Ensure DLL directories inside the two official archives can be found at runtime.
    $dllDirs = @(Get-ChildItem -LiteralPath $llamaDir -Filter '*.dll' -File -Recurse -ErrorAction SilentlyContinue | ForEach-Object { $_.DirectoryName } | Select-Object -Unique)
    $paths = @($server.DirectoryName) + $dllDirs + @($env:PATH)
    $env:PATH = ($paths -join ';')

    Write-Host '[RESUME] Python dependencies and tests already succeeded; skipping reinstall.' -ForegroundColor Cyan
    Write-Host '[RESUME] Running the original 14-stage workflow (live VLM required).' -ForegroundColor Cyan
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $mainScript -ZipPath $projectZip -ProjectDir $root -PilotSeeds $PilotSeeds -SkipDependencies
    if ($LASTEXITCODE -ne 0) { throw "All-stages workflow stopped with exit code $LASTEXITCODE; inspect G:\CausaVeri-Agent\logs." }
    Write-Host '[SUCCESS] Workflow finished. Check actual reports, including submission readiness.' -ForegroundColor Green
} catch {
    $exitCode = 1
    Write-Host ('[STOPPED] ' + $_.Exception.Message) -ForegroundColor Red
    Write-Host "Recovery log: $log" -ForegroundColor Yellow
} finally {
    try { Stop-Transcript | Out-Null } catch { }
}
exit $exitCode

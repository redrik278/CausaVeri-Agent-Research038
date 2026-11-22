param(
    [Parameter(Mandatory=$true)][string]$ZipPath,
    [string]$ProjectDir='G:\CausaVeri-Agent'
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'

function Fail([string]$Message) { throw "[012/STOP] $Message" }
if (-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) { Fail "ZIP not found: $ZipPath" }
$Root=[IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
if (-not $Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)) {
    Fail 'Project must be located on G:.'
}
if (-not (Test-Path -LiteralPath $Root -PathType Container)) { Fail "Project folder not found: $Root" }
$Python=Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    Fail "Existing project Python environment not found: $Python"
}
$TempDir=Join-Path $Root '.tmp'
$CacheDir=Join-Path $Root '.cache'
foreach($p in @($TempDir,$CacheDir,(Join-Path $CacheDir 'pip'),(Join-Path $CacheDir 'python'))) {
    [void](New-Item -ItemType Directory -Force -Path $p)
}
$env:TEMP=$TempDir
$env:TMP=$TempDir
$env:TMPDIR=$TempDir
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONPYCACHEPREFIX=Join-Path $CacheDir 'python'
$env:XDG_CACHE_HOME=$CacheDir
$env:PYTHONUTF8='1'

# Reject archive paths escaping G:-based staging.
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive=[IO.Compression.ZipFile]::OpenRead($ZipPath)
try {
    foreach($Entry in $Archive.Entries) {
        $Name=$Entry.FullName.Replace('\','/')
        $Segments=$Name.Split('/')
        if($Name.StartsWith('/') -or $Name.Contains(':') -or $Name.Contains('//') -or
           $Segments -contains '..' -or $Segments -contains '.' -or $Name.StartsWith('~')) {
            Fail "Unsafe ZIP entry: $Name"
        }
    }
} finally { $Archive.Dispose() }

$Stage=Join-Path $TempDir ('causaveri012-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Force -Path $Stage)
try {
    Write-Host '[012/INSTALL] Verifying additive scientific-audit package...'
    Expand-Archive -LiteralPath $ZipPath -DestinationPath $Stage -Force
    $ManifestPath=Join-Path $Stage 'manifest.json'
    if(-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)) { Fail 'Manifest missing' }
    $Manifest=Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
    if([string]$Manifest.patch -ne '012') { Fail 'Incorrect patch identity' }
    $BundledInstaller=Join-Path $Stage 'Run-CausaVeri-012.ps1'
    if(-not (Test-Path -LiteralPath $BundledInstaller -PathType Leaf)) { Fail 'Installer missing from ZIP' }
    $InstallerHash=(Get-FileHash -LiteralPath $BundledInstaller -Algorithm SHA256).Hash.ToLowerInvariant()
    if($InstallerHash -ne [string]$Manifest.installer_sha256) { Fail 'Installer checksum mismatch' }
    if(@($Manifest.files).Count -lt 20) { Fail 'Unexpectedly small patch inventory' }

    # Preflight all files AND conflicts before modifying any project file.
    foreach($item in $Manifest.files) {
        $Rel=[string]$item.path
        if(-not $Rel.StartsWith('payload/validation_012/',[StringComparison]::Ordinal) -or
           $Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)) {
            Fail "Invalid manifest path: $Rel"
        }
        $Source=Join-Path $Stage ($Rel.Replace('/','\'))
        if(-not (Test-Path -LiteralPath $Source -PathType Leaf)) { Fail "Missing payload file: $Rel" }
        $Hash=(Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash.ToLowerInvariant()
        if($Hash -ne [string]$item.sha256) { Fail "Payload SHA-256 mismatch: $Rel" }
        $Destination=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
        if(Test-Path -LiteralPath $Destination) {
            $OldHash=(Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash.ToLowerInvariant()
            if($OldHash -ne $Hash) {
                Fail "Refusing to overwrite different installed file: $Destination"
            }
        }
    }
    foreach($item in $Manifest.files) {
        $Rel=[string]$item.path
        $Destination=Join-Path $Root ($Rel.Substring(8).Replace('/','\'))
        if(-not (Test-Path -LiteralPath $Destination)) {
            [void](New-Item -ItemType Directory -Force -Path (Split-Path $Destination -Parent))
            Copy-Item -LiteralPath (Join-Path $Stage ($Rel.Replace('/','\'))) -Destination $Destination
        }
    }
    Write-Host "[012/INSTALL] Verified $(@($Manifest.files).Count) new audit files; previous validation runs are unchanged."
} finally {
    if(Test-Path -LiteralPath $Stage) { Remove-Item -LiteralPath $Stage -Recurse -Force }
}

$PrevPythonPath=$env:PYTHONPATH
$AuditSrc=Join-Path $Root 'validation_012\src'
$env:PYTHONPATH=$AuditSrc + $(if($PrevPythonPath){';'+$PrevPythonPath}else{''})
try {
    Write-Host '[012/TEST] Offline evidence-consistency unit tests...'
    $TestRunner=Join-Path $Root 'validation_012\tests\run_tests.py'
    & $Python $TestRunner
    $TestExit=$LASTEXITCODE
    if($TestExit -ne 0) { Fail "Unit tests failed ($TestExit)" }

    $RunName='audit-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+([guid]::NewGuid().ToString('N').Substring(0,4))
    Write-Host '[012/AUDIT] Recomputing reported statistics, checking evidence hashes and recording installed source hashes...'
    & $Python -m causaveri_audit012.audit --project-root $Root --run-name $RunName
    $AuditExit=$LASTEXITCODE
    if($AuditExit -ne 0) { Fail "Scientific audit failed ($AuditExit)" }
    $ResultDir=Join-Path $Root ('validation_012\runs\'+$RunName)
    $StatusPath=Join-Path $ResultDir 'PATCH012_STATUS.json'
    if(-not (Test-Path -LiteralPath $StatusPath -PathType Leaf)) { Fail 'Patch 012 status missing' }
    $Status=Get-Content -LiteralPath $StatusPath -Raw | ConvertFrom-Json
    if(-not $Status.audit_completed) { Fail 'Audit status reports incomplete processing' }
    if($Status.ready_for_submission) { Fail 'Unjustified submission-ready claim detected' }
    Write-Host "[012/COMPLETE] Scientific audit: $ResultDir\PATCH012_REPORT.md"
    Write-Host "[012/COMPLETE] Manuscript draft: $ResultDir\MANUSCRIPT_DRAFT.md"
    Write-Host "[012/COMPLETE] Novelty review: $ResultDir\LITERATURE_NOVELTY_AUDIT.md"
    Write-Host "[012/COMPLETE] Next-experiment plan: $ResultDir\EXPERIMENT_GAP_PLAN.md"
    Write-Host "[012/COMPLETE] Status: $StatusPath"
    Write-Host '[012/NOTICE] This audit does not certify causal identification, new scientific novelty, a Q1 journal target or submission readiness.'
} finally {
    $env:PYTHONPATH=$PrevPythonPath
}

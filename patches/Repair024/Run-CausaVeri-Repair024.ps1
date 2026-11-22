param(
    [string]$ProjectDir = 'G:\CausaVeri-Agent',
    [string]$OriginalZip = 'F:\Downloads\CausaVeri-Agent-Upgrade024.zip',
    [bool]$AllowNetwork = $true,
    [bool]$InstallTorch = $true,
    [bool]$AutoStartQwen = $true,
    [switch]$SkipNeural,
    [switch]$SkipVision,
    [switch]$KeepQwenServer,
    [int]$NeuralFrames = 80000,
    [int]$NeuralEvalEpisodes = 40,
    [int]$NeuralSeeds = 1,
    [int]$GroundingExamples = 12,
    [int]$GroundingSeeds = 2,
    [int]$VLMActionSteps = 15,
    [int]$VLMActionEpisodes = 2,
    [int]$VLMTimeout = 180
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Fail024R([string]$Message) { throw "[024R/STOP] $Message" }
function NewFolder([string]$Path) { [void](New-Item -ItemType Directory -Force -Path $Path) }
function LogWarning([string]$Message) { Write-Warning "[024R] $Message" }

$Root = [IO.Path]::GetFullPath($ProjectDir).TrimEnd('\')
$OrigZip = [IO.Path]::GetFullPath($OriginalZip)
if (-not $Root.StartsWith('G:\', [StringComparison]::OrdinalIgnoreCase)) { Fail024R 'ProjectDir must be under G:.' }
if (-not $OrigZip.StartsWith('F:\Downloads\', [StringComparison]::OrdinalIgnoreCase)) { Fail024R 'Original ZIP must remain in F:\Downloads.' }
if (-not (Test-Path -LiteralPath $Root -PathType Container)) { Fail024R "Project not found: $Root" }
if (-not (Test-Path -LiteralPath $OrigZip -PathType Leaf)) { Fail024R "Original Upgrade024 ZIP not found: $OrigZip" }
$Python = Join-Path $Root '.venv\Scripts\python.exe'
$UpstreamInstaller = Join-Path $Root 'patches\Upgrade024\Run-CausaVeri-Upgrade024.ps1'
$SelfDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ManifestPath = Join-Path $SelfDir 'manifest.json'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { Fail024R 'Original CausaVeri Python environment not found.' }
if (-not (Test-Path -LiteralPath $UpstreamInstaller -PathType Leaf)) { Fail024R 'Original Upgrade024 installer not found.' }
if (-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)) { Fail024R 'Recovery manifest not found.' }
$Manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
if ([string]$Manifest.patch -ne '024-recovery') { Fail024R 'Wrong recovery manifest.' }
$SelfHash = (Get-FileHash -LiteralPath $MyInvocation.MyCommand.Path -Algorithm SHA256).Hash.ToLowerInvariant()
if ($SelfHash -ne [string]$Manifest.installer_sha256) { Fail024R 'Recovery installer SHA-256 mismatch.' }
foreach ($Item in $Manifest.files) {
    $Rel = [string]$Item.path
    if ($Rel.Contains('..') -or $Rel.Contains(':') -or [IO.Path]::IsPathRooted($Rel)) { Fail024R "Unsafe payload name: $Rel" }
    $File = Join-Path $SelfDir $Rel
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { Fail024R "Missing recovery file: $Rel" }
    if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant() -ne [string]$Item.sha256) {
        Fail024R "SHA-256 mismatch: $Rel"
    }
}
$RunId = 'repair024-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + ([guid]::NewGuid().ToString('N').Substring(0,6))
$Recovery = Join-Path $Root ("validation_024\recovery_runs\" + $RunId)
$Vendor = Join-Path $Root 'validation_024\vendor_site'
$Temp = Join-Path $Root '.tmp'
$Cache = Join-Path $Root '.cache'
foreach ($Dir in @($Recovery,$Vendor,$Temp,$Cache,(Join-Path $Cache 'pip'),(Join-Path $Cache 'huggingface'),(Join-Path $Cache 'torch'))) {
    NewFolder $Dir
}
$env:TMP = $Temp; $env:TEMP = $Temp; $env:TMPDIR = $Temp
$env:PIP_CACHE_DIR = Join-Path $Cache 'pip'
$env:TORCH_HOME = Join-Path $Cache 'torch'
$env:HF_HOME = Join-Path $Cache 'huggingface'
$env:PYTHONUTF8 = '1'; $env:PYTHONDONTWRITEBYTECODE = '1'
$env:CV024_VENDOR_DIR = $Vendor
$SavedPythonPath = $env:PYTHONPATH
$env:PYTHONPATH = $Vendor + $(if ($SavedPythonPath) { ';' + $SavedPythonPath } else { '' })
$QwenProcess = $null
$StartedQwen = $false
$TrackStatus = [ordered]@{}
$DependState = [ordered]@{completed=$false; torch_installed=$false; torch_importable=$false; cuda_available=$false}

function InvokeLogProcess([string]$Exe, [string[]]$Arguments, [string]$Stem) {
    $Stdout = Join-Path $Recovery ($Stem + '.stdout.log')
    $Stderr = Join-Path $Recovery ($Stem + '.stderr.log')
    $CmdPath = Join-Path $Recovery ($Stem + '.command.txt')
    Set-Content -LiteralPath $CmdPath -Value (($Exe,($Arguments -join ' ')) -join ' ') -Encoding UTF8
    $Process = Start-Process -FilePath $Exe -ArgumentList $Arguments -WorkingDirectory $Root `
        -RedirectStandardOutput $Stdout -RedirectStandardError $Stderr -Wait -PassThru
    return [int]$Process.ExitCode
}
function GetNewOutput([string[]]$Before) {
    $Runs = Join-Path $Root 'validation_024\runs'
    if (-not (Test-Path $Runs)) { return $null }
    return Get-ChildItem -LiteralPath $Runs -Directory -Filter 'upgrade024-*' |
        Where-Object { $Before -notcontains $_.Name } |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
}
function SnapshotRuns {
    $Runs = Join-Path $Root 'validation_024\runs'
    if (-not (Test-Path $Runs)) { return @() }
    return @(Get-ChildItem -LiteralPath $Runs -Directory -Filter 'upgrade024-*' | ForEach-Object {$_.Name})
}
function RunTrack([string]$Name) {
    $Known = @(SnapshotRuns)
    Write-Host "[024R/$Name] Starting original, unchanged Upgrade024 -Mode $Name ..."
    $Thrown = $null
    try {
        & $UpstreamInstaller -ZipPath $OrigZip -ProjectDir $Root -Mode $Name -AllowNetwork $AllowNetwork `
            -NeuralFrames $NeuralFrames -NeuralEvalEpisodes $NeuralEvalEpisodes -NeuralSeeds $NeuralSeeds `
            -VLMUrl 'http://127.0.0.1:18888/v1/chat/completions' `
            -GroundingExamples $GroundingExamples -GroundingSeeds $GroundingSeeds `
            -VLMActionSteps $VLMActionSteps -VLMActionEpisodes $VLMActionEpisodes -VLMTimeout $VLMTimeout
    } catch {
        $Thrown = $_.Exception.Message
        LogWarning "$Name did not report complete: $Thrown"
    }
    $RunFolder = GetNewOutput $Known
    $Entry = [ordered]@{completed=$false; new_run_id=$null; status_path=$null; blocked_reason=$Thrown}
    if ($null -ne $RunFolder) {
        $Entry.new_run_id = $RunFolder.Name
        $StatusName = $(if($Name -eq 'neural'){'NEURAL024_STATUS.json'}else{'VISION024_STATUS.json'})
        $Relative = "$Name\$StatusName"
        $ResultPath = Join-Path $RunFolder.FullName $Relative
        $Entry.status_path = $ResultPath
        if (Test-Path -LiteralPath $ResultPath -PathType Leaf) {
            $Json = Get-Content -LiteralPath $ResultPath -Raw | ConvertFrom-Json
            $Entry.completed = [bool]$Json.completed
            if ($Json.PSObject.Properties.Name -contains 'blocked_reason') {
                $Entry.blocked_reason = [string]$Json.blocked_reason
            }
        }
    }
    return $Entry
}
function ModelReady {
    try {
        $Response = Invoke-RestMethod -Uri 'http://127.0.0.1:18888/v1/models' -TimeoutSec 4 -ErrorAction Stop
        $Id = [string]$Response.data[0].id
        if ($Id -match 'Qwen3-VL') { return $Id }
        if (-not [string]::IsNullOrWhiteSpace($Id)) { Fail024R "Port 18888 is running a different model: $Id" }
    } catch {
        if ($_.Exception.Message -like '*different model*') { throw }
    }
    return $null
}
function LaunchQwen {
    $Id = ModelReady
    if ($Id) { Write-Host "[024R/VLM] Existing Qwen server detected: $Id"; return }
    if (-not $AutoStartQwen) { Fail024R 'Qwen server is down and AutoStartQwen is disabled.' }
    $ModelDir = Join-Path $Root 'models\Qwen3-VL-4B-Q4'
    $LlamaDir = Join-Path $Root 'tools\llama'
    if (-not (Test-Path $ModelDir -PathType Container)) { Fail024R "Qwen model folder missing: $ModelDir" }
    if (-not (Test-Path $LlamaDir -PathType Container)) { Fail024R "llama.cpp installation missing: $LlamaDir" }
    $Weights = Get-ChildItem -LiteralPath $ModelDir -File -Filter '*Q4_K_M.gguf' | Where-Object {$_.Name -notmatch '^mmproj'} | Select-Object -First 1
    $Projector = Get-ChildItem -LiteralPath $ModelDir -File -Filter 'mmproj*Q8_0.gguf' | Select-Object -First 1
    $Exe = Get-ChildItem -LiteralPath $LlamaDir -Recurse -File -Filter 'llama-server.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $Weights -or -not $Projector -or -not $Exe) { Fail024R 'Qwen weights/projector/llama-server.exe missing; see README.' }
    $ServerOut = Join-Path $Recovery 'qwen.stdout.log'
    $ServerErr = Join-Path $Recovery 'qwen.stderr.log'
    $ServerArgs = @('-m',$Weights.FullName,'--mmproj',$Projector.FullName,'--ctx-size','3072',
                    '--n-gpu-layers','99','--parallel','1','--host','127.0.0.1','--port','18888')
    Write-Host '[024R/VLM] Starting previously installed Qwen3-VL-4B llama-server on port 18888...'
    $script:QwenProcess = Start-Process -FilePath $Exe.FullName -WorkingDirectory $Exe.DirectoryName `
        -ArgumentList $ServerArgs -PassThru -RedirectStandardOutput $ServerOut -RedirectStandardError $ServerErr
    $script:StartedQwen = $true
    for ($Attempt = 0; $Attempt -lt 120; $Attempt++) {
        Start-Sleep -Seconds 2
        if ($script:QwenProcess.HasExited) {
            Fail024R "llama-server exited early, code $($script:QwenProcess.ExitCode); inspect $ServerErr"
        }
        $Id = ModelReady
        if ($Id) { Write-Host "[024R/VLM] Ready: $Id"; return }
    }
    Fail024R "Qwen did not become ready; see $ServerErr"
}

try {
    Write-Host '[024R] Recovery does not rerun statistical Track 024A.'
    if (-not $SkipNeural) {
        if ($InstallTorch) {
            Write-Host '[024R/TORCH] Checking existing PyTorch availability...'
            $PreflightScript = Join-Path $SelfDir 'Torch024_Preflight.py'
            $TorchJson = Join-Path $Recovery 'torch_preflight_before.json'
            $PreExit = InvokeLogProcess $Python @($PreflightScript) 'torch_preflight_before'
            if ($PreExit -ne 0) {
                if (-not $AllowNetwork) {
                    $DependState['error'] = 'Torch missing and AllowNetwork is false.'
                } else {
                    Write-Host '[024R/TORCH] Installing the CUDA 12.8 PyTorch wheel into isolated G: vendor folder.'
                    Write-Host '[024R/TORCH] Large download expected; logs stay on G:.'
                    $InstallExit = InvokeLogProcess $Python @('-m','pip','install','--disable-pip-version-check',
                        '--no-input','--prefer-binary','--target',$Vendor,
                        '--index-url','https://download.pytorch.org/whl/cu128','torch') 'install_torch_cu128'
                    $DependState['pip_exit_code'] = $InstallExit
                    if ($InstallExit -ne 0) {
                        $DependState['error'] = 'PyTorch pip install failed; inspect install_torch_cu128.stderr.log'
                    }
                }
            }
            $AfterExit = InvokeLogProcess $Python @($PreflightScript) 'torch_preflight_after'
            $DependState['torch_importable'] = ($AfterExit -eq 0)
            $PreflightLog = Join-Path $Recovery 'torch_preflight_after.stdout.log'
            if (Test-Path -LiteralPath $PreflightLog) {
                try {
                    $Info = Get-Content -LiteralPath $PreflightLog -Raw | ConvertFrom-Json
                    $DependState['torch_version'] = [string]$Info.torch_version
                    $DependState['cuda_available'] = [bool]$Info.cuda_available
                    if ($Info.PSObject.Properties.Name -contains 'device') { $DependState['gpu_name'] = [string]$Info.device }
                    if ($Info.PSObject.Properties.Name -contains 'error') { $DependState['torch_error'] = [string]$Info.error }
                } catch {}
            }
            $DependState['torch_installed'] = $DependState['torch_importable']
            $DependState['completed'] = $DependState['torch_importable']
            if (-not $DependState['torch_importable']) { LogWarning 'PyTorch import still fails. The neural track may remain blocked.' }
            elseif (-not $DependState['cuda_available']) { LogWarning 'PyTorch imported but CUDA GPU is unavailable; neural training may run on CPU.' }
        }
        $TrackStatus['neural'] = RunTrack 'neural'
    }
    if (-not $SkipVision) {
        try {
            LaunchQwen
            $TrackStatus['vision'] = RunTrack 'vision'
        } catch {
            $TrackStatus['vision'] = [ordered]@{completed=$false;new_run_id=$null;
                status_path=$null;blocked_reason=$_.Exception.Message}
            LogWarning "Vision blocked: $($_.Exception.Message)"
        }
    }
} finally {
    if ($StartedQwen -and $null -ne $QwenProcess -and -not $KeepQwenServer) {
        try {
            if (-not $QwenProcess.HasExited) { Stop-Process -Id $QwenProcess.Id -Force -ErrorAction Stop }
            Write-Host '[024R/VLM] Stopped only the server started by this recovery.'
        } catch { LogWarning "Failed to stop spawned server: $($_.Exception.Message)" }
    }
    $env:PYTHONPATH = $SavedPythonPath
    $All = ($TrackStatus.Count -gt 0)
    foreach ($Key in $TrackStatus.Keys) { if (-not [bool]$TrackStatus[$Key].completed) { $All = $false } }
    $Status = [ordered]@{
        recovery_patch='024-recovery'; run_id=$RunId; original_audit_preserved=$true;
        original_audit_run_id='upgrade024-20261119-223521-51d838';
        completed=$All; torch_preflight=$DependState; stages=$TrackStatus;
        scientific_claim_gate='NO_GENERAL_CAUSAL_SUPERIORITY';
        caution='Completed tracks indicate execution only, not positive results or fair published-paper baseline superiority.'
    }
    $StatusPath = Join-Path $Recovery 'RECOVERY024_STATUS.json'
    $Status | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $StatusPath -Encoding UTF8
    $ReportPath = Join-Path $Recovery 'RECOVERY024_REPORT.md'
    $Lines = @('# Stage 024 targeted repair report','',
        "- Recovery run: ``$RunId``",
        '- Historical statistical audit: preserved and NOT rerun.',
        '- Root causes from diagnostics: no PyTorch import; Qwen endpoint connection refused.',
        "- PyTorch available: $($DependState.torch_importable)",
        "- PyTorch CUDA available: $($DependState.cuda_available)",
        '', '| Track | Complete | New run | Blocker |', '|---|---|---|---|')
    foreach ($Key in $TrackStatus.Keys) {
        $Item = $TrackStatus[$Key]
        $Why = [string]$Item.blocked_reason
        $Why = $Why.Replace('|','/').Replace("`r",' ').Replace("`n",' ')
        $Lines += "| $Key | $($Item.completed) | $($Item.new_run_id) | $Why |"
    }
    $Lines += @('', '## Interpretation',
        'A successful retry completes only those specific execution tracks; it does not prove external generalization, neural baseline fairness, or causal superiority.',
        '', "Run-specific files and command logs are under ``$Root\validation_024\runs``.")
    Set-Content -LiteralPath $ReportPath -Value $Lines -Encoding UTF8
    Write-Host "[024R/OUTPUT] $ReportPath"
    Write-Host "[024R/STATUS] $StatusPath"
    if ($All) { Write-Host '[024R/COMPLETE] Both requested tracks finished; review scientific metrics separately.' }
    else { LogWarning 'One or more tracks are still incomplete; upload RECOVERY024_STATUS.json and recovery logs.' }
}

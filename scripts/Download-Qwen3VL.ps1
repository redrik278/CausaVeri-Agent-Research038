#requires -Version 5.1
param([string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $ProjectRoot).Path
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Run scripts/Setup-CausaVeri.ps1 first (Python virtual environment missing).' }
$modelDir = Join-Path $root 'models\Qwen3-VL-4B-Q4'
New-Item -ItemType Directory -Path $modelDir -Force | Out-Null
# The pinned official model revision was observed in the upstream repository.
$env:CAUSAVERI_MODEL_DIR = $modelDir
$download = @'
import os,hashlib
from pathlib import Path
from huggingface_hub import hf_hub_download
repo = 'Qwen/Qwen3-VL-4B-Instruct-GGUF'
revision = '1cd86afb9a95c410a6038ab3b40d8b578c892266'
files = ('Qwen3VL-4B-Instruct-Q4_K_M.gguf', 'mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf')
folder = Path(os.environ['CAUSAVERI_MODEL_DIR'])
for name in files:
    p = Path(hf_hub_download(repo_id=repo,filename=name,revision=revision,local_dir=str(folder)))
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(8*1024*1024), b''):h.update(chunk)
    print(name, p.stat().st_size, h.hexdigest())
    with (folder/'DOWNLOADED_SHA256.txt').open('a',encoding='utf-8') as output:
        output.write(name+' '+str(p.stat().st_size)+' '+h.hexdigest()+'\n')
'@
& $python -c $download
if ($LASTEXITCODE -ne 0) { throw 'Model download failed. Confirm the upstream revision and network access.' }
Write-Host "Model files downloaded into $modelDir" -ForegroundColor Green

# CausaVeri-Agent: Research 038 reproducibility and Visual Copilot 048

This repository preserves the CausaVeri-Agent research implementation, fixed Research 038 protocol, recorded evaluation evidence, and reviewer-facing application source. It is an experimental research prototype, not a validated real-world robot controller.

## What is in this repository?

| Path | Purpose |
| --- | --- |
| `validation_038/src/causaveri038/` | Fixed Research 038 runner and analysis |
| `validation_038/docs/FINAL_PROTOCOL038.md` | Final experimental protocol and boundaries |
| `validation_038/runs/` | Recorded results, claims, and SHA-256 evidence manifest |
| `validation_034/` to `validation_037/`, `validation_pathb/` | Earlier protocols and dependencies |
| `applications/MissionCockpit048/` | Reviewer-facing Visual Copilot and agentic interface |
| `patches/MissionCockpit048/` | Verified installer/launch artifacts |
| `tools/` | Available local tools and launcher source (see third-party binary manifest) |
| `scripts/` | New portable setup, evidence-check, research-run and reviewer-run helpers |
| `MODEL_MANIFEST.csv` | Local file identities, sizes, and SHA-256 hashes of model files from the author machine (if present) |
| `TOOL_BINARIES_NOT_INCLUDED.csv` | Third-party executable/library files requiring independent license or size review |

## Quick start (Windows, PowerShell, Python 3.11)

1. Clone this repository into a folder of your choice. For legacy desktop shortcuts, `G:\CausaVeri-Agent` is the original author's path, but the new scripts use their current path.
2. Install Python 3.11 and Git. You will also need a compatible NVIDIA driver and sufficient free disk space for Qwen3-VL if running live multimodal evaluations.
3. From the repository root, run:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Setup-CausaVeri.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Verify-Research038.ps1
```

4. To run the reviewer-facing software, install a compatible `llama-server.exe` from the official llama.cpp project, set `CAUSAVERI_LLAMA_SERVER` if needed, and run:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Start-VisualCopilot048.ps1
```

5. To attempt a *new* evaluation (never alters the frozen run), review the protocol and run:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Run-Research038.ps1 -Mode All
```

The full experiment needs a compatible local Qwen server, the exact software dependencies and required earlier records. It is not guaranteed to reproduce identical numerical results on a different hardware/software stack without environment matching. The audit mode verifies evidence without asserting a new experiment.

## Model weights and runtime

The expected upstream model is [Qwen/Qwen3-VL-4B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF), Q4_K_M language weights with Q8_0 vision projector. They are **not stored in Git**. Run `scripts\Download-Qwen3VL.ps1` or let `Setup-CausaVeri.ps1` fetch the pinned upstream files. See `MODEL_AND_DATA.md` for model revision, license/source and expected paths.

The GGUF model itself is a multi-gigabyte third-party artifact; duplicating it in Git would be fragile and might exceed GitHub LFS limits. The repository records the model identifiers and, when available locally, SHA-256 values instead. Original author machines may have additional fitted checkpoints that require separate rights and provenance review before redistribution.

## Data and outcomes

- Native and intervention experiments use simulator-generated cases and controlled seeds.
- RGB navigation uses official BabyAI environments supplied by Farama MiniGrid (not a separately packaged image dataset).
- Independently sourced real-camera data were **not** evaluated in the frozen final protocol.
- Small frozen evidence files remain in the repository. Large independent third-party datasets and private user image uploads are not redistributed.

**Scientific limitation:** `NO_GO_FOR_ALL_ORIGINAL_CLAIMS` is part of the preserved Research 038 record. The experiments do not establish independent causal-mechanism discovery, broadly reliable real-world 3D navigation, or a fair published-PPO superiority claim. Reports must not extrapolate beyond these endpoints.

## Installation compatibility and provenance

The research run was recorded with Python 3.11.9 and a Windows NVIDIA/CUDA-enabled Qwen runtime. Review `validation_038/docs/FINAL_PROTOCOL038.md`, `REPRODUCIBILITY_README.md`, `MODEL_AND_DATA.md`, and `requirements.txt` before executing experiments. The included install helpers are new convenience wrappers and do not change frozen experiment files. Installed dependencies are subject to their own licenses.

## Integrity and security

Check the SHA-256 manifest before interpreting the results:

```powershell
.\scripts\Verify-Research038.ps1
```

Do not upload credentials, private photographs, local API tokens, unredacted private logs or unlicensed third-party binaries. The original `tools/ReviewerLauncher048` shortcuts were Windows-path-specific; use `scripts/Start-VisualCopilot048.ps1` after cloning into another location.

No software license is granted here unless the repository owner explicitly adds a `LICENSE` file. Third-party components retain their own licenses.

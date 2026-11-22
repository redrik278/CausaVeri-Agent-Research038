# Model, runtime, dataset and reproducibility manifest

## Language and vision model

- Model: `Qwen/Qwen3-VL-4B-Instruct-GGUF`
- Source: https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF
- Source model-card license: Apache-2.0 (review its terms and any notices before redistributing)
- Pinned revision used by the convenience downloader: `1cd86afb9a95c410a6038ab3b40d8b578c892266` (verify upstream availability)
- Language file: `Qwen3VL-4B-Instruct-Q4_K_M.gguf`
- Projector file: `mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf`
- Expected directory: `models/Qwen3-VL-4B-Q4/`
- Original launcher also supports `CAUSAVERI_QWEN_MODEL` and `CAUSAVERI_QWEN_MMPROJ` environment overrides where implemented.

Use `scripts/Download-Qwen3VL.ps1` to download both official files without redistributing multi-gigabyte weights. The script writes local SHA-256 hashes. Compare them with `MODEL_MANIFEST.csv` if the author machine contained these exact artifacts. If they differ, do not call the run bit-for-bit reproduced; investigate the model revision.

## Runtime

- Inference server: `llama-server.exe` from [llama.cpp](https://github.com/ggml-org/llama.cpp/releases) (compatible Windows build required; verify its version/flags/GPU support).
- The launcher expects the server process to be supervised on localhost, and uses project relative paths.
- Third-party binaries in the author's `tools/` folder may require distinct license review and are not included by default.

## Evaluation environment

- Native experiment: project-provided deterministic gate simulation and policy comparisons.
- Intervention experiment: project-provided four engineered gate families and paired delay probes.
- RGB tasks: official BabyAI tasks in [Farama MiniGrid](https://github.com/Farama-Foundation/Minigrid), installed as a software dependency rather than a separate image download.
- No independently sourced external camera dataset was available for Research 038. Do not invent a downloadable external dataset or claim external-camera results.

Frozen evidence and checksums are at `validation_038/runs/`. Data-sharing statements in the paper should separately distinguish source/evidence, environment-generated observations, and model weights downloadable from the upstream provider.

## Reproduction boundaries

The recorded run is based on an earlier sequence of training and validation stages; new runs require equivalent prior artifacts, compatible dependencies, and the locked configuration. The original author's local `G:` and `F:` paths occur in historical scripts but should not be assumed to exist on a reviewer's machine. The new helper scripts use paths relative to the cloned repository. The original patch installer still requires a pre-existing ZIP and author-machine path; it is **not** the standard reviewer entry point.

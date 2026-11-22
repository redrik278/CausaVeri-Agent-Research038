CAUSAVERI-AGENT - HTTP 403 RECOVERY / CONTINUE
==========================================
The user-provided log shows that installing requirements and all 4 unit tests
passed. A request in the official llama.cpp runtime download section failed
with HTTP 403 Forbidden. The exact endpoint (API vs release asset) is not
identified in the log. This patch avoids GitHub API release discovery.

FILES:
  F:\Downloads\Repair-And-Resume-CausaVeri.ps1
  F:\Downloads\CausaVeri-Agent-ALL-STAGES.zip    (previous download)
  F:\Downloads\Run-CausaVeri-All.ps1           (previous download)

EXACT COMMAND IN POWERSHELL:
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "F:\Downloads\Repair-And-Resume-CausaVeri.ps1" -ProjectDir "G:\CausaVeri-Agent" -DownloadsDir "F:\Downloads" -PilotSeeds 4

This verifies existing installed Python, locates or downloads an official pinned
Windows CUDA 13.5 llama.cpp release directly without the GitHub API, extracts
its two archives under G:\CausaVeri-Agent\tools\llama, and resumes the original
script without reinstalling Python dependencies.

If your command-line connection still returns HTTP 403, the script prints the
official release page and the exact two ZIP filenames to download into
F:\Downloads using a browser. Then rerun the same repair command.

Pinned release: https://github.com/ggml-org/llama.cpp/releases/tag/b12430
Files:
  llama-b12430-bin-win-cuda-13.5-x64.zip
  cudart-llama-bin-win-cuda-13.5-x64.zip

All project content, extraction, models, logs, experiment data, and results
remain under G:\CausaVeri-Agent. Downloads supplied manually remain in F.
This repair has NOT been tested on the user's Windows GPU; success is not
claimed in advance. The manuscript is not automatically Q1-ready.

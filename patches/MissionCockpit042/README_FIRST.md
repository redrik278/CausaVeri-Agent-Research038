# CausaVeri Mission Cockpit 042 — Reviewer Mode (automatic Qwen3-VL)

## One launch, both services

Run the complete PowerShell installation command from the chat once, or extract this archive
and invoke `Run-CausaVeri-MissionCockpit042.ps1 -ProjectDir G:\CausaVeri-Agent`.
After first installation, you may double-click `Start-CausaVeri-Cockpit.cmd` in the
`G:\CausaVeri-Agent\patches\MissionCockpit042` launcher folder. It verifies the
installed files, starts the Cockpit server, automatically starts your **existing**
Qwen3-VL llama.cpp model, confirms Qwen readiness, then opens the local browser.

**No second PowerShell window for Qwen. No new research trials. No model download or
training.** The research archive is the exact frozen Research 038 file.

Expected success:

    [COCKPIT042/QWEN/READY] Local Qwen3-VL is running and automatically monitored.
    [COCKPIT042/READY] http://127.0.0.1:18792/

The Cockpit port searches 18792–18801 if Windows reserves one. The Qwen server
uses localhost port **18888**. The model can take some time to load initially;
launching waits for readiness (up to approximately 3 minutes) rather than opening
a known-offline review session. If an existing compatible Qwen server is already
running, it is *adopted*, not restarted or stopped.

## Resilience

- Background watchdog checks Qwen readiness every 4 seconds.
- If a managed llama-server exits, it is restarted with increasing backoff.
- If Qwen cannot start, the exact reason is visible in Visual Copilot and in
  `G:\CausaVeri-Agent\applications\MissionCockpit042\logs\qwen.stderr.log`.
- On an actual service conflict on port 18888, no unrelated process is killed.
- Use the included `Stop-CausaVeri-MissionCockpit042.ps1` to request a *graceful*
  shutdown. Only Qwen started by this Cockpit is stopped; an independently running
  Qwen server is not touched.

## Existing installation discovery

Model defaults (previously confirmed in your Research 034–038 runs):

    G:\CausaVeri-Agent\models\Qwen3-VL-4B-Q4\Qwen3VL-4B-Instruct-Q4_K_M.gguf
    G:\CausaVeri-Agent\models\Qwen3-VL-4B-Q4\mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf

The executable is resolved from your PATH, the project's common llama.cpp/build
folders, or a bounded directory search of the project. If the executable is
outside those places, configure its **existing** path *once* through the user
Windows environment variable `CAUSAVERI_LLAMA_SERVER` (no reinstallation).
`CAUSAVERI_QWEN_MODEL` and `CAUSAVERI_QWEN_MMPROJ` override model paths when needed.

If the launcher reports `[COCKPIT042/QWEN/ERROR]`, share the printed detail and
Qwen stderr log; it will not conceal missing models, executable files, GPU
failures, or conflicts. **A software package cannot guarantee service availability
when the physical GPU, files, or operating-system permissions are unavailable.**

## Interface

- Command Center: local known-map simulator with approval-gated actions.
- Visual Copilot: choose live simulator camera or upload an image. Images are review-only.
- Spatial Map: simulator occupancy, **not** reconstructed room geometry.
- Six-Agent Mesh / Mechanism Detective / Evidence Steward work as before.

The frozen Research 038 ZIP and Cockpits 040/041 are left untouched. This is
application-reliability engineering, not new validation of scientific claims.

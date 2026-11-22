# CausaVeri Mission Cockpit 041 — Visual Workspace Upgrade

This is a **separate, additive application** installed under `G:\CausaVeri-Agent\applications\MissionCockpit041`. It does not overwrite Mission Cockpit 040, Agent Studio 039 or the frozen Research 038 evidence.

## What changed

- Visual Copilot shows a prominent image upload file picker **without requiring a dropdown selection first**.
- The uploaded file automatically switches the source to **review-only** and displays an image preview.
- Visual Copilot now includes the **same live simulator spatial map / world model** as Command Center, including synchronized 2D and isometric 3D views.
- It also shows the **current simulated RGB camera** when no uploaded image is selected.
- Qwen3-VL suggestions based on uploaded images are review-only. They cannot be executed in the simulator. Approved actions based on the actual simulator camera still require the safety gate and human confirmation.
- The new Windows launcher tries ports `18791` through `18800`, skipping blocked ports; the existing `18790` dashboard remains untouched.

## Run on Windows PowerShell 5.1

1. Download and save ZIP as `F:\Downloads\CausaVeri-Agent-MissionCockpit041-VisualUpgrade.zip`.
2. Expand the ZIP into `G:\CausaVeri-Agent\patches\MissionCockpit041`.
3. Run `Run-CausaVeri-MissionCockpit041.ps1 -ProjectDir 'G:\CausaVeri-Agent'` in that extracted folder, using per-process PowerShell execution policy bypass if necessary.
4. The launcher prints `[COCKPIT041/READY] http://127.0.0.1:<port>/` and opens your browser. Default port is 18791; if it is blocked, the launcher tries the next ports.
5. Open **Visual Copilot**: choose an image from the visible file picker, observe the preview and the spatial map, then click **Ask local Qwen3-VL** if the existing server on port 18888 is running.

**Important:** The map always depicts the local deterministic simulator. Uploading a photograph does *not* reconstruct a real-world SLAM map, authorize robot motion, or run a scientific experiment. The Qwen server is optional; the map and image preview work offline.

If the launcher fails, inspect the output and `G:\CausaVeri-Agent\applications\MissionCockpit041\logs` (no retraining is ever needed).

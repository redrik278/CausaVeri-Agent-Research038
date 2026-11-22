# CausaVeri Mission Cockpit 045 — Photo Isometric Illustration

**Why this exists.** Previous Cockpit 044 drew a near/middle/far *semantic graph* from a photograph. The user expected an angled view similar in appearance to the simulator's isometric map. The old graph and the actual simulator map are based on fundamentally different types of information.

**What's changed.** The Visual Copilot now has two honest views of Qwen's *same* photo-derived observations:

1. **ISOMETRIC ILLUSTRATION** (default): a stylized, raised-object visualization of Qwen-reported image-relative positions and approximate near/middle/far classes, using an intentionally unmeasured grid. Objects are symbolic, with no true dimensions. No walls, navigable floor plan, robot pose, collision model or route are inferred.
2. **SEMANTIC LANES**: the original flat qualitative near/middle/far diagram for transparency and comparison.

The **SIMULATOR · EXACT** tab still shows the separate simulated arena. Neither the photo isometric view nor semantic view can issue execution commands. If Qwen cannot locate objects, their coordinates remain unknown and the interface displays an unlocated list rather than fabricating placement.

## Install (once) on the user's Windows PC

Save the downloaded `CausaVeri-Agent-MissionCockpit045-PhotoIsometric.zip` at `F:\Downloads\` and run in PowerShell 5.1:

```powershell
$ErrorActionPreference = 'Stop'
$Zip='F:\Downloads\CausaVeri-Agent-MissionCockpit045-PhotoIsometric.zip'
$Launcher='G:\CausaVeri-Agent\patches\MissionCockpit045'
New-Item -ItemType Directory -Force -Path $Launcher | Out-Null
Expand-Archive -LiteralPath $Zip -DestinationPath $Launcher -Force
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
& "$Launcher\Run-CausaVeri-MissionCockpit045.ps1" -ProjectDir 'G:\CausaVeri-Agent'
```

The launcher verifies checksums, installs alongside prior Cockpit versions, runs the test suite, starts the local Qwen3-VL service if needed, checks readiness, and opens the interface. Default port `18814`, falling back to the next free port. Qwen runs on port `18888` via the existing installed llama.cpp/model files. The frozen Research 038 evidence ZIP is byte-for-byte unchanged.

For later starts double-click `G:\CausaVeri-Agent\patches\MissionCockpit045\Start-CausaVeri-Cockpit.cmd`. The matching `Stop-CausaVeri-MissionCockpit045.ps1` requests a graceful shutdown of the app and only the managed Qwen process.

## How to use

Visual Copilot → upload JPEG/PNG/WebP (up to 5 MB) → **Analyze image and build photo map** → choose **PHOTO SCENE · ESTIMATED** → choose **ISOMETRIC ILLUSTRATION** or **SEMANTIC LANES**. Click **SIMULATOR · EXACT** to see the separate known simulated arena.

## Scientific boundaries and reviewer wording

The result is a **2.5D illustrative display of image-relative object observations from Qwen3-VL**. It is NOT a geometrically reconstructed room, depth map, SLAM map, measured 3D model, robot occupancy map, navigable floor plan, or empirical validation of spatial accuracy. The drawing's grid and block sizes are conventional symbols. A single image does not establish metric room dimensions or hidden space. The immutable Research 038 evidence and scientific conclusions are unchanged. Do not present these UI demonstrations as new research findings.

## Verification

The 63-unit-test suite and Chromium UI tests cover the isometric/semantic toggle, simulator separation, missing-coordinate fallback, existing execution safeguards, and project evidence integrity. Windows launcher and live 4B model recognition still need target-PC verification; source fixture screenshots are not validated live model outputs.

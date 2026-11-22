# CausaVeri Mission Cockpit 048 — Photo Route Usability Recovery

## What was broken in 047

A user could select a custom photo target (red T), but Preview estimated route was disabled until the user separately picked a start. The UI gave no clear explanation and appeared nonfunctional.

## What changed

- **Target-first:** Choosing any located landmark automatically previews a dashed virtual line. Clicking "Pick target on photo / map" then clicking the uploaded photo ALSO previews the line automatically.
- **Explicit virtual start default:** If no start was selected, the line begins at the **bottom centre of the uploaded PHOTO** (x=50%, y=92%). This is an *illustrative annotation*, NEVER a measured robot or camera pose.
- **One-click example:** Choose "One-click example route to a detected object" for a complete visualization without manual start/target setup. It chooses a visible located landmark where available. No located landmark? Use Pick target to place a point.
- **Customisation:** "Change virtual start (optional)" and manual waypoints rebuild the visible route. All input points remain image-relative.
- **Movement:** Route preview enables "Approve 1 virtual step" and "Run 12 approved virtual steps", each requiring confirmation. The virtual cursor advances only in the annotation, never the simulator or any robot.
- **Clear status:** START, TARGET and ROUTE indicators and an explanatory message remain visible.
- **Automatic Qwen startup** remains unchanged from 047. The legacy 047 app and previous research are untouched.

## Install once

Download to `F:\Downloads\CausaVeri-Agent-MissionCockpit048-RouteFix.zip` and run:

```powershell
$ErrorActionPreference = 'Stop'
$Root = 'G:\CausaVeri-Agent'
$Zip = 'F:\Downloads\CausaVeri-Agent-MissionCockpit048-RouteFix.zip'
$Launcher = "$Root\patches\MissionCockpit048"
if (-not (Test-Path -LiteralPath $Zip)) { throw "Missing ZIP: $Zip" }
New-Item -ItemType Directory -Force -Path $Launcher | Out-Null
Expand-Archive -LiteralPath $Zip -DestinationPath $Launcher -Force
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
& "$Launcher\Run-CausaVeri-MissionCockpit048.ps1" -ProjectDir $Root
```

The launcher verifies SHA256, runs local tests, starts Cockpit and supervises Qwen3-VL. Default address is `http://127.0.0.1:18844/`; fallback ports are tried as needed. Read the address printed by the launcher.

For later use, double-click `G:\CausaVeri-Agent\patches\MissionCockpit048\Start-CausaVeri-Cockpit.cmd`.

## Quick reviewer demo

1. Open **Visual Copilot**, upload a photograph, and run **Analyze scene and build photo map**.
2. Scroll down the right-side panel to **PHOTO TARGET WALKTHROUGH**.
3. Click **One-click example route to a detected object**. A dashed path, green start, red target, and golden virtual cursor should appear. Alternatively, select any target landmark or click **Pick target** then the photo: the path appears automatically.
4. Click **Approve 1 virtual step**, accept the confirmation, and see the cursor advance. Then click **Run 12 approved virtual steps** and confirm to move further.
5. To change the start, use **Change virtual start (optional)** and click the photograph or the isometric board. The line is regenerated.
6. Click **Clear walkthrough** to start over without repeating the Qwen image analysis.

If the route is not visible, inspect the **START / TARGET / ROUTE** status immediately above the controls and the detailed status below. A located target is enough to enable preview; you do not need to supply start manually.

## Scientific and safety boundary

All photo paths are **straight-line image-space cursor animations**, not route planning on measured geometry, not obstacle-aware, and not verified reachable. The default start point is NOT a physical position. Photo uploads do not affect MiniGrid, the simulator, a robot or ROS. Your Research 038 evidence ZIP remains SHA256-identical. This is an application usability repair, not an experiment or scientific finding.

QA: Python regression suite and a Chromium test of the exact target-first case (including drawn line and approved movement). The live model on Windows must still run in your own environment.

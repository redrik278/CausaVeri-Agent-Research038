# CausaVeri Mission Cockpit 047 — Photo Target Walkthrough

## What changed

Photo Scene · Estimated now supports an **operator-approved virtual target walkthrough**.

1. Upload a PNG/JPEG/WebP image in **Visual Copilot**.
2. Click **Analyze scene and build photo map**. The installed Qwen3-VL server is automatically managed (inherited from Cockpit 042–046).
3. In **PHOTO SCENE · ESTIMATED**, find **PHOTO TARGET WALKTHROUGH** beneath the rotatable isometric view.
4. Click **Set start on photo / map**, then click the uploaded photograph **or** the isometric board. This is an **operator-annotated virtual start**; it is **not** a robot pose.
5. Choose a named **Target landmark** detected by Qwen. Alternatively select **Pick target on photo / map**, then click the desired position on the photo or isometric board. Unlocated model objects cannot be selected as located targets.
6. Optionally click **Add waypoint on photo / map** and annotate up to six image-space waypoints. These are **manual indications, not obstacle avoidance**.
7. Click **Preview estimated route**. A dashed route and virtual marker appear both on the image overlay and the rotatable isometric board.
8. Click **Approve 1 virtual step** and accept the confirmation to advance. Or choose **Run 12 approved virtual steps**, confirm once, and advance the visual marker in a bounded batch.
9. **Clear walkthrough** removes the cursor and proposed route, leaving the photo analysis intact. Selecting another photo requires fresh image analysis and invalidates the prior plan.

The virtual marker cannot affect the actual simulator or a robot, camera, SLAM, remote service or research results. Completion is **image-space marker arrival only**.

## Install on existing Windows project

Download the ZIP to `F:\Downloads\CausaVeri-Agent-MissionCockpit047-PhotoTarget.zip`.

```powershell
$ErrorActionPreference = 'Stop'
$Root = 'G:\CausaVeri-Agent'
$Zip = 'F:\Downloads\CausaVeri-Agent-MissionCockpit047-PhotoTarget.zip'
$Launcher = "$Root\patches\MissionCockpit047"
if (-not (Test-Path -LiteralPath $Zip)) { throw "Missing $Zip" }
New-Item -ItemType Directory -Force -Path $Launcher | Out-Null
Expand-Archive -LiteralPath $Zip -DestinationPath $Launcher -Force
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
& "$Launcher\Run-CausaVeri-MissionCockpit047.ps1" -ProjectDir $Root
```

The launcher checks payload and installer SHA-256 hashes, runs all tests, starts Mission Cockpit 047 and manages the existing Qwen3-VL service. Default browser address is `http://127.0.0.1:18834/`, with a fallback to nearby ports; use the URL printed by PowerShell.

For later launches, double-click `G:\CausaVeri-Agent\patches\MissionCockpit047\Start-CausaVeri-Cockpit.cmd`.

To request shutdown, run `G:\CausaVeri-Agent\patches\MissionCockpit047\Stop-CausaVeri-MissionCockpit047.ps1`.

## Limitations and reviewer disclosure

**The photo is not a navigable world model.** Target coordinates and objects are Qwen-estimated *image-space positions*, not metric coordinates; an operator must choose a virtual starting point. Straight lines and operator waypoints are **not validated for collision, occlusion, accessibility or real-world reachability**. The virtual marker is a UI animation and is **not physical navigation**, real ROS/SLAM, robot control or a test of autonomous visual navigation.

The known-map simulator remains separately executable in Command Center. Photo walkthrough endpoints do not call its action methods and cannot modify its state. The frozen Research 038 evidence archive is unchanged, and no experiments or manuscripts are produced.

This upgrade was tested with controlled Qwen scene outputs in Chromium. It does **not** verify accuracy of the real local Qwen model or actual Windows GPU runtime.

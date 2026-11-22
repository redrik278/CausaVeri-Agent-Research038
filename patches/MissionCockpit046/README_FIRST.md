# CausaVeri Mission Cockpit 046 — Rotatable Photo Scene, Placement Review

This upgrade addresses the user's two requests: interactive rotation of the image-derived isometric scene and honest assessment of whether Qwen positioned objects correctly.

## Capabilities

- **Drag-to-orbit** photo model using mouse/touch. Drag horizontally to change yaw and vertically to change camera tilt (15–75°).
- **Rotate left**, **Rotate right**, **Reset view** buttons; scroll over the canvas to zoom. The yaw/tilt/zoom status is always shown.
- **SHOW IMAGE POINTS** overlays the exact image-relative coordinates `(x,y)` reported by Qwen over the uploaded photograph, accounting for image aspect ratio and letterboxing. Use this to inspect position mistakes.
- Both coordinates `(x,y)` are now retained in the symbolic 3D view; the former view discarded `y` whenever a near/middle/far class was present. No metric or world coordinates are inferred.
- **Surface/building features** such as ceilings, painting, floor, wall, lights and doors are rendered as location pins, *not* solid 3D obstacles. Furniture has small symbolic raised markers only.
- **SEMANTIC LANES** and **SIMULATOR · EXACT** remain separate views. Uploaded photos remain review-only and cannot issue simulator/robot commands.
- Qwen is automatically started/monitored by the inherited launcher, as in 042–045. Research 038 remains byte-for-byte unchanged.

## Install once on Windows

Save `CausaVeri-Agent-MissionCockpit046-RotatablePhotoWorld.zip` to `F:\Downloads\`.

```powershell
$ErrorActionPreference = 'Stop'
$Root = 'G:\CausaVeri-Agent'
$Zip = 'F:\Downloads\CausaVeri-Agent-MissionCockpit046-RotatablePhotoWorld.zip'
$Launcher = "$Root\patches\MissionCockpit046"
New-Item -ItemType Directory -Force -Path $Launcher | Out-Null
Expand-Archive -LiteralPath $Zip -DestinationPath $Launcher -Force
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
& "$Launcher\Run-CausaVeri-MissionCockpit046.ps1" -ProjectDir $Root
```

The launcher starts on port **18824** and tries nearby ports if needed; follow the printed `[COCKPIT046/READY]` address. It installs separately from all older versions.

## Use

1. Open **Visual Copilot** and upload a photograph.
2. Click **Analyze scene and build photo map**; the Qwen server starts automatically.
3. In **PHOTO SCENE · ESTIMATED**, choose **ISOMETRIC ILLUSTRATION**.
4. **Drag** the diagram, **scroll** to zoom, or click rotation/reset buttons.
5. Click **SHOW IMAGE POINTS** above the photo to compare Qwen's original `x,y` predictions to the visible items. These locations may be false; you should visually review each one.
6. Use **SIMULATOR · EXACT** to inspect the *separate* physically defined simulator arena.

## Scientific boundary and reviewer disclosure

**This is NOT a reconstructed 3D room.** The virtual camera rotates small illustrative markers placed on a board of image-relative coordinates; its vertical board coordinate is the image's vertical pixel position, *not measured depth*. No walls, exact metric scale, robot pose, collision map, true object size, occluded geometry, or traversable route can be inferred from this single photo. Rotation cannot create additional real viewpoints or new geometry. Qwen's confidence labels are uncalibrated, and all of its object descriptions can be wrong. The overlay is a placement inspection aid, not quantitative ground-truth validation.

This is an application/UI upgrade, not a new Research 038 experiment, and does not strengthen the original scientific claims.

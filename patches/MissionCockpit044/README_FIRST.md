# CausaVeri Mission Cockpit 044 — Reliable photo-scene extraction

This is a separate, additive installation; all Cockpit 043 files and frozen Research 038 evidence are retained without modification.

## Fixed

The former photo-analysis endpoint rejected any model response without `objects` containing 1–12 fully positioned entries. On a live local Qwen3-VL 4B model, that caused the red “Qwen must identify 1 to 12 visible scene objects” error even when the model returned meaningful scene information.

Cockpit 044 recognizes bounded JSON wrappers, alternative object names, explicit percent positions, center arrays, boxes, and simple labeled object lists. It makes **one more image-aware attempt** if the model provides no reliable positions. Missing positions remain `null`, never invented. The right-side panel shows either the objects at estimated image-relative positions, **an explicitly unlocated list**, or a partial textual scene report. A 2D/3D metric SLAM map is not claimed or fabricated. Photos remain review-only.

## Installation / launch

Extract `CausaVeri-Agent-MissionCockpit044-SceneRecovery.zip` into `G:\CausaVeri-Agent\patches\MissionCockpit044` and run:

`& "G:\CausaVeri-Agent\patches\MissionCockpit044\Run-CausaVeri-MissionCockpit044.ps1" -ProjectDir "G:\CausaVeri-Agent"`

Default port 18804, fallback tries ten consecutive ports if occupied. Auto-starts/reuses existing Qwen3-VL on 18888 and supervises its availability. Double-click `Start-CausaVeri-Cockpit.cmd` for subsequent starts. Run `Stop-CausaVeri-MissionCockpit044.ps1` to stop. No robot hardware is connected.

Open Visual Copilot, choose a photo and click **Analyze image and build semantic scene map**. The image stays local. Review the model-derived display on the right. If it says **positions unavailable**, Qwen did not identify coordinates, and the app will show only objects actually returned by the model. Use Simulator · Exact to return to the independent demo world.

## Reviewer boundary

This is an interface and output-handling repair, **not** evidence of externally validated world-model accuracy or 3D reconstruction. Live model response quality can vary. A valid visual observation and a successful software fallback do not establish reliable real-world mapping.

Local tests are regression and process tests; the real Windows/GPU Qwen call must be confirmed on the target PC. The immutable Research 038 evidence is not rewritten or augmented.

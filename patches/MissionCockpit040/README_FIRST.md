# CausaVeri Mission Cockpit 040 — ONE-SHOT WINDOWS INSTALL

## What this actually is

A local, browser-based **interactive multi-agent mission cockpit** inspired by robot-operation dashboards. It includes a simulated first-person RGB renderer, a 3D-style / 2D occupancy-map visualizer, virtual telemetry, six cooperating *software roles*, an approval-gated simulator executor, stopped/reset mission controls, a mission log, and the three CausaVeri application workflows. Research 038 is immutable and reused as evidence.

**This does not connect to a robot, ROS2, physical camera, or SLAM.** The camera and map are generated from a small, deterministic, explicitly labeled simulator arena. It is a functional orchestration prototype and product demo, not a scientific experiment or evidence of hardware navigation. The six roles include deterministic algorithms, a closed-set likelihood-based mechanism module, and an *optional* local Qwen vision suggestion service; they are not six independently trained LLMs.

## Installation (Windows PowerShell 5.1)

1. Download `CausaVeri-Agent-MissionCockpit040.zip` to `F:\Downloads`.
2. Open PowerShell and run:

```powershell
$ErrorActionPreference = 'Stop'
$Zip = 'F:\Downloads\CausaVeri-Agent-MissionCockpit040.zip'
$Launcher = 'G:\CausaVeri-Agent\patches\MissionCockpit040'
New-Item -ItemType Directory -Force -Path $Launcher | Out-Null
Expand-Archive -LiteralPath $Zip -DestinationPath $Launcher -Force
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
& "$Launcher\Run-CausaVeri-MissionCockpit040.ps1" -ProjectDir 'G:\CausaVeri-Agent'
```

This installs **only** to `G:\CausaVeri-Agent\applications\MissionCockpit040` and opens `http://127.0.0.1:18789/` in the default browser. It leaves the old Agent Studio 039 at port 18787 and Qwen at port 18888 unchanged. Stop script: `Stop-CausaVeri-MissionCockpit040.ps1`.

## Run a real action **in the simulator**

Open **Command Center**. Click **Plan next step**. Inspect the six roles and safety verdict. Click **Approve & execute**: this changes the simulator's state, map, and RGB scene. To run a bounded plan, plan again and click **Run 12 approved steps**, then explicitly confirm the dialog. Multiple batches can reach the red goal through a gate. The first gate probe fails; four wait actions make the retry succeed. You can manually turn, go forward, wait or toggle; unsafe commands are vetoed. **Stop / cancel** invalidates pending requests.

## Application workflows

- **Six-Agent Mesh**: inspect roles and reasons.
- **Mechanism Detective**: rank four researcher-designed hypotheses from frozen intervention fingerprints; replay archived intervention trials. This is not formal discovery of unknown SCMs.
- **Visual Copilot**: when your existing Qwen server is running on localhost:18888, ask for one action from the *current synthetic arena view*; a safe model proposal can be separately human-approved to operate the simulator. Uploaded photos are **review-only** and never create executable simulator proposals. Archived Qwen traces work without Qwen online.
- **Evidence Steward**: trace exact frozen Research 038 claims and download a traceable three-workflow handoff.

## Scientific and safety boundary

No new training or research experiment runs. Frozen Research 038 is embedded byte-identically, and the 39 source-file hashes are validated on startup. The frozen research verdict `NO_GO_FOR_ALL_ORIGINAL_CLAIMS` remains unchanged. The software prototype must not be described as robot hardware integration or demonstrated SLAM. Mission logs are ephemeral in local-server memory, but can be exported. Only localhost is bound. Never use it to control physical robots without a separate, engineered ROS adapter and safety review.

## Troubleshooting

- Port 18789 occupied: run the launcher with `-Port 18790`.
- Qwen offline: start the *existing* llama.cpp Qwen server on port 18888; planner and archived evidence still work offline.
- Tests fail: inspect the console log before doing anything else; the launcher will not run unverified files.
- Stop: use `& 'G:\CausaVeri-Agent\patches\MissionCockpit040\Stop-CausaVeri-MissionCockpit040.ps1'`.

## No manuscript yet

After the software demo, move to manuscript writing using frozen Research 038 results. App interactions are demonstrations, not additional scientific trials.

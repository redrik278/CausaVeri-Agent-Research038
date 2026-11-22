# Mission Cockpit 043 — Photo-derived semantic scene models

This is a separate, additive application. It preserves 042 and immutable Research 038.

## What changed

The existing Visual Copilot always displayed the simulator's fixed map, even
when a photo was uploaded. Cockpit 043 adds one independent photo-analysis
operation. Uploading a real image and selecting "Analyze image and build
semantic scene map" sends that image only to the locally supervised Qwen3-VL
server. The response is validated JSON describing visible objects, relative
screen-space positions (0..1), qualitative near/middle/far guesses, possible
visible floor, and explicit uncertainty.

The Spatial Map / World Model panel now has PHOTO SCENE · ESTIMATED and
SIMULATOR · EXACT tabs. The estimated scene diagram is rendered from the
actual local model response, not the simulator. The simulator map remains
separately available and unchanged. The semantic scene may be exported to
JSON for demonstration documentation.

**Not metric SLAM:** Image-relative coordinates and the estimated depth lanes
are neither a calibrated top-down plan nor real 3D reconstruction. Objects
might be wrong or omitted, especially on difficult photos. Nothing inferred
from an uploaded photo can be executed in the simulator or physical hardware.
There is no independent evaluation of real-world map correctness.

## Install and run

Place `CausaVeri-Agent-MissionCockpit043-PhotoWorld.zip` in `F:\Downloads`,
extract to `G:\CausaVeri-Agent\patches\MissionCockpit043`, and run
`Run-CausaVeri-MissionCockpit043.ps1 -ProjectDir G:\CausaVeri-Agent`.
The launch verifies all source hashes, runs tests, launches the local cockpit,
auto-starts/monitors the existing local Qwen3-VL, waits for readiness, and
opens Chrome. Default port 18794; tries nine consecutive fallback ports.

Subsequent launches: double-click `Start-CausaVeri-Cockpit.cmd` in the new
patches folder. To stop a launch-managed instance, run
`Stop-CausaVeri-MissionCockpit043.ps1`.

Open Visual Copilot, choose/upload PNG/JPEG/WebP <=5MB, click **Analyze image
and build semantic scene map**, and inspect the right-hand PHOTO SCENE tab.
Use SIMULATOR to see exact simulated world state. You can export the qualitative
photo scene JSON. Real Qwen inference happens only on your Windows machine;
our smoke test used a deterministic stub and does not certify map accuracy.

All Research 038 evidence remains frozen and verified. No manuscript writing
or scientific hypothesis-testing experiments are included.

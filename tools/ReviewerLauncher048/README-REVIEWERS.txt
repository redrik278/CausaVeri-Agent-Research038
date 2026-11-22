CAUSAVERI -- ONE-CLICK REVIEWER DEMO LAUNCHER (MISSION COCKPIT 048)
===================================================================

INSTALL ONCE (NO POWERSHELL TYPING)
  1. Copy the ZIP to the Windows PC where Mission Cockpit 048 ALREADY works.
  2. Right-click the ZIP and choose Extract All.
  3. Double-click INSTALL-REVIEWER-DESKTOP.cmd in the extracted folder.
     No administrator account is required if you can write to the project and your Desktop.
  4. You will see two icons on the Windows Desktop.

FOR EVERY REVIEWER SESSION
  Double-click: CausaVeri - START Reviewer Demo
  - If the app and Qwen are already running, opens the verified Cockpit browser.
  - Otherwise it uses the existing checked Mission Cockpit 048 launcher, starts
    and supervises local Qwen3-VL, waits for readiness, then opens your browser.
  - Windows may display a command window while the GPU model loads. It closes
    after successful startup. If startup fails, the error stays visible.

TO STOP
  Double-click: CausaVeri - STOP Reviewer Demo
  The existing stop script requests graceful shutdown of the Cockpit server
  and any Qwen process the server owns. It does not terminate unrelated apps.

KNOWN REQUIREMENTS / LIMITS
  - This launcher is configured for G:\CausaVeri-Agent on this Windows PC.
  - It does not bundle Python, llama.cpp, the Qwen GGUF files or a physical robot.
  - Giving the ZIP to a reviewer on ANOTHER computer does not make the project
    portable. That computer must have the required software/model and paths.
  - The current PHOTO TARGET WALKTHROUGH is an illustrative image-space route,
    not real-world metric 3D reconstruction or collision-safe navigation.
  - Research 038 remains frozen. No experiments run through this launcher.
  - The no-confirmation-dialog hotfix, if already installed in Cockpit 048,
    remains in place. This desktop launcher does not modify application code.

REVIEWER DEMO SUGGESTED FLOW
  Open Visual Copilot -> Upload RGB image -> Analyze scene -> Select target ->
  Preview virtual route -> Approve 1 virtual step -> Run 12 virtual steps.
  For exact simulated navigation, use Command Center instead.

IF SOMETHING FAILS
  The command window displays the error instead of hiding it.
  Logs: G:\CausaVeri-Agent\applications\MissionCockpit048\logs\

INTEGRITY
  The desktop installer validates SHA-256 hashes of its files and the existing
  project launcher will verify the original application and frozen evidence.

# CausaVeri Agent Studio — three-agent browser application

**Deliverable type:** product engineering demo; not a new scientific validation experiment. No manuscript creation. The exact three user-selected application definitions were never supplied to Research 038; these are **three provisional, configurable research-aligned workflows**, not claims to implement unspecified prior choices.

## How to run on Windows

1. Save `CausaVeri-Agent-AgentStudio039.zip` into `F:\Downloads\`.
2. In Windows PowerShell (not cmd), run:

```powershell
$ErrorActionPreference = 'Stop'
$Package = 'F:\Downloads\CausaVeri-Agent-AgentStudio039.zip'
$Extract = 'G:\CausaVeri-Agent\patches\AgentStudio039'
New-Item -ItemType Directory -Force -Path $Extract | Out-Null
Expand-Archive -LiteralPath $Package -DestinationPath $Extract -Force
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
& "$Extract\Run-CausaVeri-AgentStudio.ps1" -ProjectDir 'G:\CausaVeri-Agent'
```

The installer checks the package's SHA-256 manifest, writes only **new** files under `G:\CausaVeri-Agent\applications\AgentStudio039`, runs thirteen behavioral tests, starts a Python standard-library localhost server, and opens your default browser at **http://127.0.0.1:18787/**. Installation will **refuse to overwrite** an existing app file with different bytes. Research 038's original files remain untouched; an exact copy of the original frozen ZIP is packaged with this app for self-contained read-only inspection.

If your firewall or browser blocks the auto-open action, type `http://127.0.0.1:18787/` manually. To use another port add `-Port 18790`. Server writes logs to `applications\AgentStudio039\logs`.

To stop the process:

```powershell
& 'G:\CausaVeri-Agent\patches\AgentStudio039\Stop-CausaVeri-AgentStudio.ps1' -ProjectDir 'G:\CausaVeri-Agent'
```

## Use case 1 — Mechanism Detective

Go to **Mechanism Detective**. Choose the delay after a first failed door probe (0, 4, or 8 steps) and whether the second probe opened. Click **Add observation**. Read the posterior ranking for four known hypotheses; the most informative next delay is listed below. Alternatively, choose a reference family and archived trial and press **Load frozen sample**. This replays one of the 300 already recorded intervention trials; it does not run MiniGrid. All likelihoods are fitted to developer-designed gate families; two families are indistinguishable under wait-only interventions.

## Use case 2 — Visual Copilot

Open **Visual Copilot**. If your existing Qwen3-VL llama.cpp server is already running at `127.0.0.1:18888`, the interface displays **QWEN CONNECTED**. Type a navigation mission, upload one RGB screenshot (PNG/JPEG/WebP, <=5 MB), and choose **Ask Qwen for one action**. The model returns one proposed MiniGrid action (0 through 6). Inspect the image, rationale and proposed action, then **Approve suggestion** if appropriate. Approval **only records a proposed action in the browser session**. It does not step MiniGrid, click a browser, or control a physical robot. If the server is unavailable, choose an archived Research 038 trajectory and click **Inspect frozen trajectory**. The replay is fully offline.

## Use case 3 — Evidence Steward

Open **Evidence Steward**. Enter a question (e.g. "Is Qwen reliable on long-horizon tasks?") and click **Trace claim**. The agent retrieves direct rows from the frozen 10-claim matrix and shows each source and limitation. Review the full register. Click **Export Markdown handoff** to download a plain-text trace of all three workflows for product demonstration and later manuscript preparation.

## Frozen evidence and scientific cautions

The included archive is the original `Research038-Final-Results.zip`. At startup all **39 entries in `REPRODUCIBILITY038.json`** are checked against SHA-256. The source archive's scientific verdict remains `NO_GO_FOR_ALL_ORIGINAL_CLAIMS`. Four mechanism hypotheses are closed-set and engineered; the native benchmark has known-map access; external-camera generalization, an information/budget-matched published PPO comparison, formal unknown-SCM identification, and reliable long-horizon Qwen autonomy are unestablished.

**Safety:** The server binds to 127.0.0.1 only. No external web services, telemetry, writable research folders, robot actuators or shell actions are exposed over the API. Uploaded images are passed to the **local** Qwen API at 127.0.0.1:18888 only if requested. Session approval history exists only in browser memory. Reload to clear. This app does not retrain models, run experiments or draft manuscripts.

## Re-testing without experiments

```powershell
& 'G:\CausaVeri-Agent\.venv\Scripts\python.exe' -m unittest discover -s 'G:\CausaVeri-Agent\applications\AgentStudio039\tests' -v
```

The tests operate on the packaged frozen archive and an ephemeral local HTTP server. They do not run MiniGrid or Qwen.

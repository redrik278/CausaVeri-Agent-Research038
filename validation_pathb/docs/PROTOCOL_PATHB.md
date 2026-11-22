# CausaVeri-Agent — Path B research package 025–027

## What this single run actually does

- 025: independently pretrained, native MiniGrid mechanism-aware posterior vs equally parameter-counted logistic history learner, a **frozen** posterior and fixed route heuristic, with real held-out intervention conditions and native modified BabyAI parameter reuse. All matched training arms receive the same public attempts/outcomes, and no hidden environment mechanism label is passed to a policy.
- 026: separately evaluates Qwen3-VL raw image-only decisions, raw Qwen front-cell grounding, and a **different**, renderer-specific trained RGB tile decoder with its own image-only navigation controller. It never treats the RGB decoder as a Qwen improvement.
- 027: uses the already-installed, **unmodified upstream PPO** implementation, with a verified Windows compatibility wrapper, on a native train/test mechanism pair across independent random training seeds. PPO sees different observations and has different training budget from our planner. PPO is a published *algorithmic family* baseline, not a faithful published-paper BabyAI 1.1 or matched state-of-the-art score.
- Historical 024 data are independently rechecked by the existing exact-bootstrap audit implementation and included as prior evidence.

## Primary scientific test

The mechanism-based planner must achieve robust held-out cost or success gains over the 8-parameter generic baseline **AND** an online benefit over its trained frozen version. Differences in policy actions alone do not demonstrate causal mechanism identification.

The native experiment requires real MiniGrid + BabyAI installations. The `abstract` engine is a code-test emulator only and cannot substantiate any scientific claim.

## Preregistered concerns

- Same *number* of parameters ≠ equal capacity. 4-hypothesis mixture and logistic histories have different inductive biases and different hypothesis supports.
- Fixed public route map and known initial pose remain provided to the mechanism policy; it is **not** a map-free visual agent.
- Native BabyAI is modified to create two competing routes; claims must be restricted to this synthetic benchmark.
- Qwen's zero autonomous success, poor color robustness and slow inference from the earlier audit must be preserved if replicated. Visual template train labels come from training-seed public symbolic observations.
- Synthetic appearance/palette perturbations are not external cameras or novel game domains.
- PPO training and mechanism-planner adaptation have unequal data and observation access. No fair SOTA superiority inference is permitted.
- Historical fixed-profile intervals are exploratory; the original Patch020 two-stage interval differs from repeat-only cluster bootstrap by design, not an arithmetic error.
- Independent training repeats, rather than episode steps, are the primary uncertainty units; five repeats still give uncertain confidence bounds.

## Required project files

- `validation_003/004/005/006/007/007b` source (legacy RGB and navigation pipeline)
- `validation_020/src` and `validation_021/src` (known-route, native MiniGrid environment)
- `validation_024/src`, `validation_024/evidence` and `validation_024/vendor_site`
- `patches/Neural024EvalFix/src` and `patches/Neural024RenderFix/src` (installed Windows compatibility wrappers)
- Existing RTX 5060 CUDA-capable PyTorch, Qwen3-VL llama.cpp model and server; installer can start the latter.
- Existing `validation_024/upstream/rl-starter-files` at tested pinned commit.

## Software and experimental output

`G:\CausaVeri-Agent\validation_pathb\runs\pathb-<timestamp>-<suffix>\`

- `PROTOCOL_PATHB.json`, `PATHB_STATUS.json`, `PATHB_REPORT.md`
- `audit/AUDIT024_REPORT.md` and status
- `mechanisms/{MECHANISM025_REPORT.md,MECHANISM025_STATUS.json,MINIGRID025_EPISODES.csv,BABYAI025_EPISODES.csv,PAIRED_*.csv,TRAINING025.csv,TRACE_SAMPLES025.json}`
- `vision/{VISION025_REPORT.md,VISION025_STATUS.json,GROUNDING025.csv,TEMPLATE_POLICY025.csv,QWEN_POLICY025.csv,HYBRID_POLICY025.csv}`
- `neural/{NEURAL025_REPORT.md,NEURAL025_STATUS.json,train_seed*.log,evaluate_seed*.log}`

`G:\CausaVeri-Agent\validation_pathb\logs\` stores installer transcript and Qwen server logs. No prior manuscript or experiment is overwritten.

## Interpretation: what this does NOT guarantee

Completion of the installer cannot guarantee a better agent, a causally identified world model, reliable autonomous Qwen control, a faithful modern neural BabyAI baseline reproduction, external camera generalization, or Q1 submission readiness. These are the scientific hypotheses being evaluated, not known program outputs.

## GPU scheduling protection

Upstream PPO training/evaluation executes **before** real Qwen visual inference. If the server is unavailable, the Python Qwen session launcher starts the previously installed llama.cpp server only for the final vision stage and shuts down only that newly started server. A user-managed existing server is never terminated. Existing user-managed GPU memory use can still cause contention.

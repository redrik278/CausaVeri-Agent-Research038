# Patch 007 — Visual grounding repair and RGB-driven planning evaluation

This **additive** patch lives only in `G:\CausaVeri-Agent\validation_007`.
Earlier runs, models and code are not rewritten.

## Purpose

Prior Patch 006 front-cell VLM agreement was 12/39 on evaluable cases, while
all policy arms using MiniGrid symbolic states solved three easy episodes per
task. Patch 007 addresses the perception bottleneck before causal attribution.

1. Collect public local rendered RGB frames from separate audit seeds using
   the previously validated symbolic inventory planner.
2. Select cases deterministically using front-object reference classes **before
   any VLM inference**; no success-based sample selection.
3. Save the full RGB view with the front cell outlined, the magnified crop,
   and a composite for human auditing.
4. Call the actual local VLM twice per selected frame (full view and crop).
   Save raw outputs, parse failures, the reference label, and exact agreement.
5. Run three matched policies: (a) symbolic inventory planner, (b) hybrid
   symbolic map + freshly cropped VLM verifier, and (c) RGB-only VLM action
   policy. The latter gets **no symbolic state or simulator pose**. It has a
   declared RGB pixel-stall recovery heuristic, logged in the trace.
6. Report successes, per-arm time/steps, label accuracy, VLM calls and errors.

## Key limitations

- The RGB partial view is rendered by MiniGrid from its public observation. It
  is not an independent physical vision dataset.
- The front-cell pixel coordinates assume the standard 7x7 MiniGrid agent-pov
  RGB format. Inspect saved images before interpreting agreement. A bad crop
  is a rendering calibration failure, not an LLM accuracy result.
- Image-only action policy is intentionally unconstrained by privileged map.
  It may perform **worse** than the symbolic baseline. That is a valid finding.
- The hybrid arm retains the previous empirical action-outcome ensemble;
  this is not an identified causal structural model.
- This patch **does not** prove a causal advantage or produce a Q1-ready paper.
- Low seed counts and class-balanced audit selection are diagnostic only.
- Only controlled research outputs belong in the project folder on G:.

## Outputs

`G:\CausaVeri-Agent\validation_007\runs\grounding-YYYYMMDD-HHMMSS\`

- `audit/images/*` — actual annotated full, front crop and combined images
- `audit/responses/*` — unmodified live model outputs and errors
- `audit/grounding.csv`, `audit/grounding_summary.json`
- `rgb_only/<environment>_<seed>/trace.json` and selected RGB PNGs
- `symbolic_traces/`, `hybrid_traces/`
- `episodes.csv`, `summary.csv`
- `NAV007_REPORT.md`, `NAV007_STATUS.json`

## Prior dependencies

Uses installed Python venv and validation_003/005/006 modules, plus the local
llama.cpp server on port 18888. Dependencies are checked, never silently
reinstalled. The installer verifies the ZIP against a SHA-256 manifest before
copying files. Manual review of PowerShell scripts is always recommended.

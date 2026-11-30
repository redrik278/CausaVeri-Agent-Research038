# CausaVeri-Agent — research v2 release candidate

Local overlay for the existing repository `redrik278/CausaVeri-Agent-Research038`. Proposed tag `v2.0-research-reproducibility` (not created, availability unverified). Keep the entire `research_v2/` directory as a new subtree; never overwrite existing tracked sources or tags. Base execution commit `ca45204d0c6e10ba1a9e019f19263b644da1a393` (historical tag `research038-repro-tools-20261122`). The archived runtime reports Gymnasium 1.4.0, MiniGrid 3.2.0, NumPy 2.4.6. This is provenance, not a fresh installation test.

## Verify the archived evidence without running environments

From this directory, with Python and NumPy installed:

```bash
python3 analysis/audit.py
```

This regenerates the derived tables and JSON, validates archive integrity, matching, code signatures, trace and checkpoint consistency, training image hashes and the locked strengthening statistical comparisons. Does not download data or modify raw archives. NumPy 2.4.6 is the historical runtime; archive-only analysis was tested with the local installed version (see `analysis/environment.txt`). For byte checks, run `shasum -a 256 -c SHA256SUMS` **before** regenerating any derived artifacts; derived numeric floating-point formatting can differ across environments. The manifest excludes itself. No claim of independent native reproduction.

`archives/` contains unmodified original, repaired and strengthening result ZIPs. `launchers/` contains the exact original execution packages, including code, protocols, tests, model/input materials and instructions. To rerun on a new machine, first extract each launcher separately and read its README. The Mac strengthening launcher expects the historical campaign worktree/venv and pinned clean checkout; do not run it from the current repository HEAD. A separate detached worktree at the recorded commit plus compatible dependencies and historical training input is required. Native execution already completed on the user's Mac; no rerun is needed merely to audit or publish results.

`analysis/derived/` includes all new comparative tables, family failures, feedback analysis, image diversity and verified counts. `literature/` includes prior audit and new source checks; no full-text certification. `PHASE1_REPORT.md` states findings and limitations. Archive replay records and old forecast observations are distinct from new native episodes. No draft manuscript, editorial correspondence or author declarations are intentionally included in this overlay.

## Before release

Review all nested archive contents and licenses/author permissions, ensure no credentials or prohibited third-party assets, confirm repository remote/branch and tag availability, then add this new subtree in a separate branch. Inspect diff before committing; do not force push. Release only after author approval. DOI is optional and requires an actual archive service deposit. This candidate has not been uploaded to GitHub; repository rights, current state and end-to-end install are not verified here. Do not label the full-text or SOTA gates complete.

# CausaVeri-Agent: Research 038 reproducibility snapshot

This repository contains the research source code, locked protocols, experimental
records, and validation metadata for the CausaVeri-Agent manuscript.

Key locations:
- `validation_038/src/causaveri038/`: final experimental runner and analysis.
- `validation_038/docs/FINAL_PROTOCOL038.md`: locked Research 038 protocol.
- `validation_038/runs/`: frozen experimental outputs and SHA-256 manifest.
- `validation_037/`, `validation_036/`, and other `validation_*`: dependencies and preceding validation code.
- `applications/MissionCockpit048/`: local Visual Copilot and agentic demonstrator source.
- `src/`, `configs/`, `tests/`, `scripts/`: core research implementation and supporting code.

Read the protocol and individual package documentation before attempting reruns.
Reproducing live visual-model experiments additionally requires external model
weights, compatible CUDA/runtime binaries, and the original software environment.
Large weights, third-party upstream checkouts, environments, and caches are not bundled.

The frozen findings include a `NO_GO_FOR_ALL_ORIGINAL_CLAIMS` status. Not all
original superiority and generalization claims were supported; this repository
is an evidence record, not a claim of independently validated superiority.

Research 038 includes 39 files in its frozen checksum manifest. The publishing
script verifies their contents before pushing and retains even the exact two
server logs listed there.

Note: Any upstream code/dependency remains subject to its own license. No new
software license is granted merely by uploading this research snapshot.

# CausaVeri-Agent — Patch 012: novelty, evidence and manuscript audit

Patch 012 is a **research audit**, not a new scientific experiment or causal-method implementation. It never alters existing models, experiment results or task controllers.

Files:

- `docs/MANUSCRIPT_DRAFT.md`: complete working manuscript with evidence-bound conclusions and journal placeholders.
- `docs/LITERATURE_NOVELTY_AUDIT.md`: initial comparison with primary 2019–2025 literature; full-text close-neighbor review still needed.
- `docs/LITERATURE_REGISTRY.json`: publication URLs, verification scope and direct-novelty risks.
- `docs/EXPERIMENT_GAP_PLAN.md`: Patch 013 preregistration template and research gate definitions.
- `docs/REPRODUCIBILITY_CHECKLIST.md`: completed and missing reproducibility requirements.
- `docs/METHODS_VALIDITY_NOTES.md`: source-code-aware methodological limitations.
- `docs/REFERENCES.bib`: editable initial bibliographic records.
- `evidence/`: immutable copies of 14 earlier user-supplied reports and statuses, hashed in `EVIDENCE_SHA256.json`.
- `src/causaveri_audit012/`: standard-library evidence checking and report-generation tool.
- `tests/`: offline local tests.

Running `Run-CausaVeri-012.ps1` produces a timestamped folder under `G:\CausaVeri-Agent\validation_012\runs\` with `PATCH012_REPORT.md`, `PATCH012_STATUS.json`, `PROVENANCE.json` and a copy of the manuscript and planning documents. The script only validates supplied evidence; there is no GPU/LLM call, network download or new model training. It is safe to rerun and preserves old results.

**No target Q1 journal has been selected or verified.** Q1 is journal-/category-/year-dependent; this patch does not guarantee publication, relevance or acceptance.

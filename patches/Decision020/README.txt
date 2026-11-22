CAUSAVERI-AGENT PATCH 020 — SINGLE COMBINED DECISION-IMPROVEMENT EXPERIMENT

All in one ZIP: mechanism-aware route planning, retry-vs-detour-vs-wait,
paired six-parameter generic controls, frozen ablations, heuristic and oracle
references, a paint-only nuisance control, native MiniGrid physics, and a
separate RGB/BabyAI guarded-recovery continuity check.

Install/run requires the existing local CausaVeri-Agent project and Python
virtual environment on G:. It installs no new packages and downloads nothing.

1. Save ZIP to F:\Downloads\CausaVeri-Agent-Decision020.zip
2. Run the PowerShell block provided in chat.
3. Upload the reports from G:\CausaVeri-Agent\validation_020\runs\<run-id>:
   DECISION020_REPORT.md, DECISION020_STATUS.json,
   EVIDENCE_GATE020.md, babyai\BABYAI020_REPORT.md

Scientific boundaries:
- The Stage 015 fixed map and privileged localization are used.
- Structured models implement predefined mechanism hypotheses; no learned SCM.
- Six scalar params per arm, not guaranteed equivalent expressive power.
- Offline scripted matched-history decisions are diagnostic only.
- Oracle uses hidden profile as a privileged reference.
- The BabyAI experiment disables unnecessary waits but does not transfer
  the new two-door model weights. BabyAI no-wait may tie the original baseline.
- No claim of published-baseline reproduction, Qwen RGB autonomy, or Q1 readiness.
- The entire local dry run uses an emulator and is excluded from scientific claims.

Recovery: if BabyAI fails, native MiniGrid results are kept; status and logs
identify the failure. Do NOT alter earlier Patch 009–019 evidence or manuscripts.

CausaVeri-Agent -- Patch 011B: Corrected delayed-door experiment
==============================================================

WHY: The previous delayed-door benchmark replaced Door objects after BabyAI's
verifier had saved their identities, creating artificial 0% Unlock success.
MiniGrid 2.5.0 OpenInstr.verify_action requires front_cell is door and is_open.

This installer is additive: only validation_011b code is installed. Earlier
patches, models, data and reports remain untouched. It uses only the existing
G:\CausaVeri-Agent virtual environment. All caches and logs stay on G:.

Download ZIP to: F:\Downloads\CausaVeri-Agent-Validity011B.zip
Extract to: G:\CausaVeri-Agent\patches\Validity011B
Run included: Run-CausaVeri-011B.ps1 -ZipPath <zip> -ProjectDir G:\CausaVeri-Agent

Outputs: G:\CausaVeri-Agent\validation_011b\runs\identity-<timestamp>
   BENCHMARK011B_REPORT.md
   BENCHMARK011B_STATUS.json
   episodes.csv, summary.csv, paired_bootstrap.json
   screened_vs_unmasked_actions.json, traces, invalid_legacy_control

Default: 8 seeds x 2 tasks x 2 valid regimes x 5 policies = 160 valid
matched episodes, plus 2 separately flagged INVALID legacy-replacement
negative controls (Unlock only). Not a manuscript submission certificate.

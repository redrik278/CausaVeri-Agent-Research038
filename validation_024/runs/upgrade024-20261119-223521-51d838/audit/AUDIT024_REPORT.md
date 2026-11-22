# Stage 024A — Independent statistics reconciliation

- Historical paired evidence verified: 4200 Patch020, 2940 Patch021, 525 Patch022 policy episodes.
- Fixed MiniGrid structured minus generic: **-1.900 actions**.
- Original Patch020 two-stage bootstrap (600 resamples, seed 20520): **[-2.082, -1.712]** — *exactly reproduced*.
- Alternative resampling of just five training-repeat means (20,000 resamples): **[-1.918, -1.882]**.
- This explains the apparent discrepancy as **different bootstrap estimands/assumptions**; it does not demonstrate valid uncertainty for unseen mechanisms.
- Held-out MiniGrid: **+3.667**; modified BabyAI: **+2.920** actions (positive favors generic).
- Matched Brier: structured **0.272232**, generic **0.180191**.
- Structured vs frozen mismatched outcomes: Patch020 **250**, Patch021 **0**, Patch022 **0**.

## Scientific caveats

Five training-repeat clusters are insufficient for precise out-of-domain inference. Original CI cannot be taken as independent scientific validation; multiple seed cases sharing deterministic physics are not separate mechanism families. The prior oracle label was not a valid optimal ceiling for cooldowns. No effect establishes an identified SCM, neural visual autonomy, or general causal superiority.

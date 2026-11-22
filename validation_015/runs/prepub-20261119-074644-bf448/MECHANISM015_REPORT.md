# Stage 015 — Decision-sensitive MiniGrid mechanism pilot

**Scientific context:** all actual gate actions and rewards use MiniGrid only if `engine=minigrid`. 
The fixed public map and privileged localization make this a **route-choice isolate**, not a general visual agent.

- Engine: `minigrid`
- Hidden mechanism shifts: short_jam, detour_jam, load_penalty, paint_flip_only
- 3840 policy episodes; 480 matched settings.
- Local minus diffuse success: +0.0000
- Exploratory CI: [0.0, 0.0]
- Local minus diffuse steps: -0.811
- Common-feedback route disagreements: 372/3840
- Main comparison: same 12 active parameters, training records, features, priors and public feedback; only update locality changes.
- **No identified SCM, no VLM decision policy, no published-paper baseline replication.**

| Regime | Policy | N | Success | Mean steps |
|---|---|---:|---:|---:|
| short_jam | local | 120 | 100.0% | 13.19 |
| short_jam | diffuse | 120 | 100.0% | 14.86 |
| short_jam | local_frozen | 120 | 5.0% | 36.65 |
| short_jam | model_based_reference | 120 | 25.0% | 34.37 |
| short_jam | ucb_style | 120 | 3.3% | 37.10 |
| short_jam | thompson_style | 120 | 57.5% | 29.90 |
| short_jam | shortest | 120 | 100.0% | 14.00 |
| short_jam | oracle | 120 | 100.0% | 11.00 |
| detour_jam | local | 120 | 100.0% | 7.30 |
| detour_jam | diffuse | 120 | 100.0% | 7.72 |
| detour_jam | local_frozen | 120 | 87.5% | 10.38 |
| detour_jam | model_based_reference | 120 | 87.5% | 10.38 |
| detour_jam | ucb_style | 120 | 95.0% | 7.75 |
| detour_jam | thompson_style | 120 | 85.8% | 10.96 |
| detour_jam | shortest | 120 | 100.0% | 6.00 |
| detour_jam | oracle | 120 | 100.0% | 6.00 |
| load_penalty | local | 120 | 100.0% | 9.57 |
| load_penalty | diffuse | 120 | 100.0% | 9.92 |
| load_penalty | local_frozen | 120 | 60.8% | 19.18 |
| load_penalty | model_based_reference | 120 | 81.7% | 15.46 |
| load_penalty | ucb_style | 120 | 50.0% | 22.00 |
| load_penalty | thompson_style | 120 | 97.5% | 13.33 |
| load_penalty | shortest | 120 | 100.0% | 10.50 |
| load_penalty | oracle | 120 | 100.0% | 9.00 |
| paint_flip_only | local | 120 | 100.0% | 6.50 |
| paint_flip_only | diffuse | 120 | 100.0% | 6.50 |
| paint_flip_only | local_frozen | 120 | 100.0% | 6.50 |
| paint_flip_only | model_based_reference | 120 | 100.0% | 6.50 |
| paint_flip_only | ucb_style | 120 | 100.0% | 6.40 |
| paint_flip_only | thompson_style | 120 | 100.0% | 6.80 |
| paint_flip_only | shortest | 120 | 100.0% | 6.00 |
| paint_flip_only | oracle | 120 | 100.0% | 6.00 |

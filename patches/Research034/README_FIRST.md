# CausaVeri-Agent: Consolidated Technical Campaign 034 (NO MANUSCRIPT)

This package implements **a new mechanism learner and its independent evaluation**, **capacity-accounted controls**, **direct RGB-door-outcome feedback into the mechanism planner**, **native paired interventions**, **new Qwen-only evaluation calls**, **a provenance-aware external-image evaluation contract**, and **an explicit audit of still-unmatched neural evidence**.

**Nothing in this ZIP writes, formats, or edits a manuscript.** Prior source packages, checkpoints, and experimental results remain unchanged.

## Installation and single run

Download to `F:\Downloads\CausaVeri-Agent-Research034.zip`. Run the block in the assistant's reply with PowerShell 5.1 (call the installer directly with `&`, do not invoke `powershell.exe -File` with Boolean arguments).

Default Windows run: five independent training repeats reused from prior Phase2 public outcomes, 10 new test seeds per regime/repeat, 3 modified BabyAI test seeds/repeat, controlled 0- vs 4-wait action experiments, 2 new RGB integration seeds/repeat in two regimes under two appearance variants, and new Qwen-only calls if a local server is available.

All files remain on your requested `G:\CausaVeri-Agent` (models and caches) and `F:\Downloads` (installer ZIP). All new outputs go to `G:\CausaVeri-Agent\validation_034\runs\research034-*`; installer logs are in `validation_034\logs`.

No additional PPO training is scheduled. Earlier upstream PPO weights are only audited (the old 80k-frame training runs were observation-/budget-unmatched and not a faithful published method replication). The code does not represent this gap as solved.

## Separate evidence statuses

* **retrospective replay:** existing Phase2 attempt records, scored using prequential predictions. Post-hoc and missing elapsed/gap data; NOT an independent causal planning study.
* **native:** fresh independent seeds with the same known mechanism families exposed during earlier experiments. Test instances are new; mechanism families are NOT independently novel.
* **interventions:** controlled 0-vs-4-wait potential-outcome comparison in actual MiniGrid; NOT an independently identified structural causal model.
* **rgb_integration:** public-rendered RGB feeds door outcomes directly into model updates and route choices. Fixed public map and known start pose remain; this is NOT image-only navigation/localization. The RGB sprite decoder is trained using privileged symbolic labels on disjoint training seeds.
* **qwen:** genuine live Qwen-only action policy on new seeds and Qwen-assisted gate-action selection. Missing Qwen execution is explicitly a blocker, not a success.
* **external:** accepts a manually collected independent annotated image dataset; the package supplies no such images. `external_heldout/manifest.csv` requires `image,front_type,source_id,split`, where every split is `heldout`. File provenance and independent annotations require human review. Missing or unverified dataset is never treated as generalization.
* **neural fairness:** explicitly records the lack of a strict observation- and budget-matched strong published neural reference. Prior PPO is not retrained.

The output contains `MASTER034_STATUS.json`, `MASTER034_REPORT.md`, episode-level CSVs, RGB integration traces, and scientific gates. This is a software-and-research experiment, **not a guarantee that any original scientific hypothesis will hold**.

## Run options

- `-Mode all` (default): execute all new native and vision experiments, plus audits.
- `-Mode offline`: run source-record replay, status audits and self-contained tests, without native or Qwen experiments.
- `-EnableQwen $false`: run the renderer RGB integration only, no Qwen-only claims.
- `-AutoStartQwen $true`: auto-start the same existing llama.cpp Qwen model for the vision stage only (after CPU-heavy native experiments), and terminate only the process started by this run.
- `-ExternalDataset "G:\CausaVeri-Agent\validation_034\external_heldout"`: optional independently collected data (not included).

## Scientific red-line

This package CANNOT honestly mark all original objectives achieved just because it runs. Full cross-family causal identification, external-camera generalization, credible end-to-end VLM autonomy, and a strong matched published neural comparison remain empirical requirements. The report will say `NO_GO_FOR_ALL_ORIGINAL_CLAIMS` unless all real evidence gates pass.

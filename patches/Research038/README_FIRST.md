# CausaVeri-Agent — Research 038: FINAL evidence freeze

This is **one last scientific experimental campaign** after Research 037, followed by **three agentic-AI use cases**, followed by manuscript writing. **No manuscript is created here.**

## One-time Windows use

The project root is `G:\CausaVeri-Agent` and the downloaded ZIP must be placed at `F:\Downloads\CausaVeri-Agent-Research038-FINAL-Experiment.zip`. Extract this ZIP to a *new* `G:\CausaVeri-Agent\patches\Research038` folder. From Windows PowerShell 5.1, verify the extracted installer's SHA-256 against `manifest.json`, then invoke it with:

```powershell
& 'G:\CausaVeri-Agent\patches\Research038\Run-CausaVeri-Research038.ps1' `
  -ZipPath 'F:\Downloads\CausaVeri-Agent-Research038-FINAL-Experiment.zip' `
  -ProjectDir 'G:\CausaVeri-Agent' -Mode all `
  -EnableQwen $true -AutoStartQwen $true `
  -Repeats 5 -Seeds 10 -Budget 110 -Bootstrap 2000 `
  -BabyAISeeds 3 -InterventionSeeds 5 `
  -QwenSeeds 2 -QwenSteps 110 -VLMTimeout 180
```

If an **already-collected** independently annotated camera dataset is installed in the original accepted Research034 format, set `-ExternalDataset 'G:\absolute\path\to\dataset'` in this *same final run*. The image source provenance is not automatically certified even if image inference succeeds. Do not substitute synthetic MiniGrid images for external camera images.

## What this final run does

1. **Evidence audit**: exact source-file SHA and full Research037 statistical reanalysis of the observed 1,000 episodes. Repeat-sign-flip and Holm adjustment, penalty multipliers 0/1/2/4, leave-one-family-out comparisons.
2. **One locked new-seed replication**: same four 037 researcher-designed native mechanisms, new **038** evaluation seeds; same 42-parameter mixture, 42-parameter generic and neural predictors, frozen comparator and heuristic. 5 repeats x 4 families x 10 seeds x 5 policies = **1,000** new native episodes; plus 75 modified BabyAI policy episodes.
3. **Causal intervention fingerprints**: 5 repeats x 4 families x 5 seeds x 3 wait conditions = **300** native cloned-world intervention trials, checking how known engineered rules react to actual native actions. Not a learned unknown SCM.
4. **Official Farama visual transfer**: BabyAI-GoToRedBallGrey-v0, BabyAI-Unlock-v0 and BabyAI-GoToDoor-v0, with two new seeds each, evaluated independently for pure Qwen RGB actions vs Qwen with image-only collision guard. Maximum 12 episodes, up to 110 actions each. These are **official navigation tasks**, not independent causal-rule benchmarks.
5. **Published PPO and external images**: audit honest comparability using existing PPO evidence; evaluate genuine independent images **only if actually supplied**. No fake baseline or artificial dataset; missing evidence stays missing.
6. **Evidence freeze**: actual CSVs, independent-repeat statistics, success and cost summaries, claim matrix, SVG figure, 038 source SHA-256 inventory, `REPRODUCIBILITY038.json`, `FINAL_EVIDENCE_FREEZE.md`, agentic-use-case handoff and evidence map for later manuscript. No paper text is written.

**Result path:** `G:\CausaVeri-Agent\validation_038\runs\research038-*`.

To share the results, ZIP the **entire newest run directory** and upload it here. The console verdict `NO_GO_FOR_ALL_ORIGINAL_CLAIMS` is expected whenever independent causal, real-camera or fair published-PPO evidence is missing, even if the software completes successfully.

**Resume is only for recovering interrupted execution, never for adjusting test sizes or tuning against results.** Keep every protocol option identical and supply `-ResumeRun 'G:\CausaVeri-Agent\validation_038\runs\research038-...'`.

Research036/037 and PPO sources are not modified. New materials are installed only in `validation_038`.

# CausaVeri Patch 007B — RGB tile supervision + image-only stateful planning

## Objective

Separate poor visual recognition from poor planning. The Patch 007 run showed front-cell VLM exact agreement of 4/12 on full images and 7/12 on crops; the raw VLM action policy failed all three pilot episodes. This additive patch implements a **new, supervised pixel-to-tile decoder** trained with *public MiniGrid symbolic labels from training seeds only*. The test-time control policy receives RGB pixels, mission text and its own action history; it never reads test-time symbolic maps or hidden poses.

A separate paired Qwen audit still measures the VLM itself, without using symbolic answers for prompting. The trained RGB decoder is **not** a VLM and must not be described as a causal model or language-model visual reasoning.

## Evaluation

- Public symbolic planner reference vs. RGB-decoded inventory planner on identical held-out seeds, same native environment step budget.
- Independently held-out tile decoding accuracy (all three symbolic channels), front-cell type accuracy and margin diagnostics.
- Fresh paired VLM full-frame and cropped-front-cell audit; new test frames are not used to change prompts or templates.
- Logs include complete action traces and distinguish terminal failure from truncation.

## Inputs and locations

- Download ZIP in `F:\Downloads`.
- Install `G:\CausaVeri-Agent\validation_007b` only.
- Write new runs to `G:\CausaVeri-Agent\validation_007b\runs\...`.
- Preserve all previous patches and snapshots.

## Limitations

The RGB decoder is trained on MiniGrid's own deterministic renderer and is environment-specific. It does not demonstrate robust natural-image perception, an independently identified SCM, VLM-driven action planning, or high-impact journal readiness. If the decoder cannot accurately recover tiles on held-out episodes, results should remain a failure report rather than enabling symbolic fallback at test time.

## Run

The ZIP contains the PowerShell installer. Extract it to `G:\CausaVeri-Agent\patches\Nav007B` and run with `-ZipPath` and `-ProjectDir`. It checks checksums, uses your existing Qwen model, and leaves your existing environment alone.

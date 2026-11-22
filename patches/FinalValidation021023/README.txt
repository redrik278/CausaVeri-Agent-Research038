CausaVeri-Agent Final Validation 021-023
=======================================
Contains one PowerShell installer for all 3 remaining experiments:
021: randomized parameter shifts and new mechanism families on held-out two-gate layouts;
022: direct transfer of learned MiniGrid prior parameters to a modified real BabyAI mission;
023: Q-learning/Dyna-Q family controls, matched baselines, independent repeats, calibration, SHA256 audit.

Save ZIP to F:\Downloads\CausaVeri-Agent-FinalValidation021-023.zip.
Unzip locally (e.g. G:\CausaVeri-Agent\patches\FinalValidation021023).
The installer verifies source integrity and installs additive code under validation_021.
No internet or new packages needed. Use the existing G-drive Python virtual environment.

Scientific caveat: the experiment may show no positive generalization. Its native BabyAI
modified task is not a neural benchmark. The fixed public layout and known start pose
remain privileged; no general RGB/Qwen visual autonomy is demonstrated. The included
Q-learning and Dyna-Q algorithms are not published BabyAI checkpoints. This package
is designed to reveal remaining scientific limitations, not conceal them.

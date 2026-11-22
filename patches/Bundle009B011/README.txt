CausaVeri-Agent bundled milestones 009B + 010 + 011 (Windows PowerShell 5.1)

Contents: additive payload/validation_009b, payload/validation_010,
payload/validation_011; Run-CausaVeri-009B-011.ps1; manifest.json.

Important:
- Existing project must be G:\CausaVeri-Agent, with earlier patches already present.
- Archive downloaded under F:\Downloads.
- No project, cache, temporary or experiment output is written outside G:.
- Prior code and reports will not be overwritten.
- Stage 011 default 8 matched seeds is a pilot. Increase only after reviewing results.
- Runtime and success on Windows not verified before you run the bundle.
- Qwen3-VL is an independent optional audit only; its predictions never control
  the three benchmarked policies.
- Predictive parent screening is not a causally identified world model.

Run the installation command given by ChatGPT, which extracts this ZIP inside
G:\CausaVeri-Agent\patches\Bundle009B011, verifies the SHA256 installer hash
against manifest.json, then invokes Run-CausaVeri-009B-011.ps1.

CAUSAVERI REVIEWER 048 -- ONE-TIME WINDOWS UTF-8 STARTUP REPAIR

Symptoms:
  UnicodeDecodeError: 'charmap' codec can't decode byte 0x8f
  Python tests read static/index.html and static/app.js using Windows cp1252.
  Cockpit refuses to launch, though its functional tests otherwise pass.

HOW TO FIX (NO COMMANDS)
  1. Right-click the downloaded repair ZIP and choose Extract All.
  2. Double-click FIX-REVIEWER-STARTUP.cmd in the extracted folder.
  3. The repair fixes the EXISTING verified Cockpit 048 launcher and its
     installer SHA-256 manifest, then runs your existing reviewer launcher.
  4. From the next day onward, use your existing desktop
     'CausaVeri - START Reviewer Demo' shortcut. No repair rerun is needed.

What changes:
  Adds $env:PYTHONUTF8='1' and $env:PYTHONIOENCODING='utf-8' to the
  existing Cockpit 048 PowerShell launch script. This affects Python
  subprocesses that the launcher starts, including the test runner.

What does NOT change:
  Research 038 archive; source code; Python tests; Qwen weights;
  UI; no-popup hotfix; existing desktop shortcut; other applications.

Safe guards:
  Verifies installed version and frozen evidence identity, checks the
  original script SHA-256 against the installed manifest, and makes backups.
  Refuses to overwrite changed/unexpected launchers.
  Idempotent: running again is safe if the repair already succeeded.

NOTE: Only locally verified under Linux for script content and Python tests.
Windows PowerShell 5.1 startup must be checked on your PC.

# AR System

Designed & Developed by Ahmed Rabie · Intellectual Property © Ahmed Rabie

This repository starts from the C3.1 r4 development snapshot. The original delivery archives and raw test results remain outside Git.

- App1-Sensory-Assessment contains the unchanged 9.1.0 HTML used by the builder.
- App2/source contains AR Session Tracker. The builder uses LF output for reproducible trial builds on Windows.
- App3 contains the original and C3 Apps Script sources. No deployment is required for the trial.
- tests contains the development test suites and fixtures. See DESIGN-C3.1.md for sync behavior.

## Build the isolated trial

Use Python 3.10+ and Node.js. From the repository root in PowerShell run

```powershell
$env:AR_CHANNEL = "trial"
python -X utf8 App2/source/build.py
Get-FileHash App2/source/dist-trial/AR-Session-Tracker-TRIAL.html
```

Expected SHA-256 is `cc3885ca17b91876064854301ef6bcc28564a0a153cae80c1239519510295059`.

## Automatic deployment

Every push to main runs Trial Pages. It builds App2 with AR_CHANNEL=trial, checks the C3 sheet emulator suite and opens the trial in Chrome with isolated storage. Only a successful run can publish the generated index.html to https://mahmoudrabee.github.io/ar-system/. Use fictional data only. Sheet sync is disabled.

To retest the same commit, open Actions > Trial Pages > Run workflow and choose main. The SHA-256 above is the original r4 reference and will change when the application changes.

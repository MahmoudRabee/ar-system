# AR System

Designed & Developed by Ahmed Rabie · Intellectual Property © Ahmed Rabie

This private repository starts from the C3.1 r4 development snapshot. The original delivery archives and raw test results remain outside Git.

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

Use fictional data only. Trial storage is separate and sheet sync is disabled. Only the verified trial HTML belongs on the demo site as index.html. Keep the source repository private.

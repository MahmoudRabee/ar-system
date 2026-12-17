# Expectations frozen BEFORE the run — Phase 2 build 1.4.0 (index.html 026af9aa…)

Written 2026-12-15 02:05 (Cairo) before running any suite on 40-builds/1.4.0-p2-026af9aa.
The Phase 2 build = ported 1.3.2 code + integrity hardening (commit 88ea476) + version 1.4.0 (commit 59a1e8e).

What Phase 2 changed (and nothing else):
- Restore refuses a backup whose fingerprint is missing, empty, malformed or mismatched, a file of a newer
  format, a file that is not valid JSON, and a file whose records are missing ids/revs/content or are duplicated.
  Internal snapshots (no fingerprint by design) are still restored, but only through the snapshot screen.
- Import of .arplan (App1 plans) and the master file: an inner envelope without a fingerprint, or with an empty
  one, now shows a red warning and needs the "أفهم ده وعايز أكمّل" box, like a mismatch did before.
  Every .arplan made by App1 9.1.0 and by 1.3.x carries the fingerprint inside its (encrypted) envelope,
  so the test files are expected to read "ok", exactly as before.
- Version strings 1.3.2 -> 1.4.0 (no active suite asserts the version).

## Regression (delivered 1.2.0 tests, with the 3 documented adaptations in CHANGES.md)
- reg-app2 54/54, reg-gas 46/46, reg-sync 42/42 — identical to the ported 1.3.2 run (p2-port-p4-r2).
- E7 (tampered backup) is still refused; its check looks for «مش مطابقة», which the new message still contains.
- Any failure = regression caused by Phase 2: stop and trace it before changing anything.

## Lab (11 groups)
- Every group exits 0, and the 38 acceptance tests evaluate exactly as in the frozen 1.3.2 expectations
  (33 pass, 0 fail, 5 not run: q25 master-file decision, q32-q35 real device).
- The integrity values recorded by t130_imp / t130_master stay "ok" (and "mismatch" where a test tampers on purpose).
- Any different verdict = regression caused by Phase 2 (or a harness problem), investigated before any code change.

## p2-backup suite
- As frozen in p2-backup.md: on the new build every untrusted case is refused with the data fingerprint unchanged,
  the hashed file / snapshot / merge / replace / rollback cases pass; on the 1.3.2 control the missing/empty-hash
  and structure cases are expected to be ACCEPTED silently (that is the gap Phase 2 closes).

## Correction — written 2026-12-15 02:40, before any run on the Phase 2 build
While preparing the evaluation I found that eval132 compares *recorded values*, not only verdicts, so two kinds of
strings will differ on the Phase 2 build even when behaviour is right. They are named here before running:
1. The app version inside recorded strings (`versions`, the master-file source line «AR Session Tracker v…»,
   the restore dialog «من إصدار …» when the file was made by the build under test). These read 1.4.0.
   The comparison maps 1.4.0 -> 1.3.2 in the candidate's results first (tools/eval_norm.py); nothing else is mapped.
2. Texts that Phase 2 changed on purpose and that a lab group records verbatim:
   - restore dialog, integrity row: «✓ البصمة مطابقة» -> «✓ البصمة مطابقة (SHA-256)»;
   - snapshot restore dialog, integrity row: «— (لقطة داخلية)» -> «لقطة داخلية من الجهاز ده».
   Expected to appear only inside ق36 (all keys of all groups) and any test whose keys hold those dialogs.
Any other difference, or any of these appearing in a key that is not a dialog text, = regression to investigate.
The comparison baseline is the 1.3.0 step-7 control run TODAY (control-be8892ab-today), because the Dec-4 control
holds Dec-4 dates (see WORKLOG: r3 against the Dec-4 control showed 7 date-only differences).

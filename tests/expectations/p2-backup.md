# Phase 2 — backup, restore and plan-file integrity: expectations frozen BEFORE the first run

Written 2026-12-15 before tests/p2/test_p2_backup.py was ever run. Fake data only (names end in «(وهمي)»).
"new" = the Phase 2 build (branch p2-dev). "1.3.2" = the ported build p2-port-p4 (d22a97af), run as a control
so every behaviour change is shown against the code it replaces. "unchanged" = the device's data fingerprint
(children, plans, sessions) is identical before and after the attempt.

| ID | Case | Expected on new | Expected on 1.3.2 (control) |
|---|---|---|---|
| B1 | Backup file written by the app | format/formatVersion 1, SHA-256 of canonical data matches (checked independently in Python) | same |
| B2 | Restore on a new empty device (merge) | data fingerprint identical to the source device; audit entries present | same |
| B3 | integrity removed | refused («مالوش بصمة»), unchanged | accepted silently |
| B4 | integrity.hash = "" | refused («فاضية»), unchanged | accepted; dialog says «✓ البصمة مطابقة» |
| B5 | integrity alg/hash malformed | refused («صيغة الملف مش سليمة»), unchanged | malformed hash: refused as mismatch; wrong alg with good hash: accepted |
| B6 | data edited, hash kept | refused («مش مطابقة»), unchanged | refused, unchanged |
| B7 | data edited, hash recomputed | accepted (known limit: SHA-256 is not a signature) | accepted |
| B8 | file cut in half | refused («⛔ الملف تالف»), unchanged | refused with the raw parser error, unchanged |
| B9 | a plan file (UTP) chosen as a backup | refused («مش ملف نسخة احتياطية»), unchanged | same |
| B10 | formatVersion 2 | refused («إصدار أحدث»), unchanged | accepted |
| B11 | duplicate session id + session without childId, hash recomputed | refused («ناقصة أو مكررة»), unchanged | accepted |
| B12 | encrypted backup, wrong password 3 times | refused («كلمة السر غير صحيحة»), unchanged | same |
| B13 | same backup restored twice (merge) | second time: added 0, updated 0 | same |
| B14 | device has a newer revision of a session | newer revision kept | same |
| B15 | same session edited once on each device | both versions kept (conflict copy) | same |
| B16 | replace, then restore the safety snapshot | replace = source data; safety snapshot brings back the exact pre-replace data | same |
| B17 | backup from the build under test restored into pristine 1.2.0 | all children, plans and sessions arrive (rollback path) | same |
| B18 | backup made by 1.2.0 restored into the build under test | all children, plans and sessions arrive | same |
| I1 | App1 plan file (.arplan) with integrity removed | warning «مالوش بصمة سلامة», apply blocked until the box is ticked | no warning, applies |
| I2 | .arplan with empty hash | warning «فاضية», apply blocked until ticked | no warning, applies |
| I3 | valid .arplan | «✓ سلامة الملف مؤكدة» | same |

## Addendum — frozen 2026-12-15 02:20 (Cairo), before these cases were written or run

Why: B1–B18 only feed `verify`/`checkStructure` freshly seeded data. Real devices also hold trashed records,
sessions imported from App1 as legacy, conflict copies, sessions of children without a plan, data made by older
versions and upgraded in place, and internal snapshots made by 1.2.0. A backup the app itself wrote must never be
refused, whatever it contains.

| ID | Case | Expected on new | Expected on 1.3.2 (control) |
|---|---|---|---|
| V0 | version reported by the page under test | `ARST.APP.version` = 1.4.0 | 1.3.2 |
| B19 | app-made backup holding: a child moved to the trash (with plan and sessions), sessions imported from an App1 .arplan as legacy, a conflict copy, a child with no plan and its session — restored on an empty device (merge) | file contains each kind (asserted), restore accepted, data fingerprint identical to the source, trashed child still in the trash | same |
| B20 | internal snapshot made by 1.2.0 («قبل الاستيراد»), then the same browser profile opens the build under test (in-place upgrade) and restores that snapshot (replace) from «اللقطات الداخلية» | accepted; data = the 1.2.0 state at snapshot time (fingerprint identical) | same |
| B21 | upgrade chain on one profile: data made on 1.2.0 → opened and extended on 1.3.2 → opened on the build under test | every child and session survives each step (names and session ids); the 1.3.2-made backup restores on an empty device of the build under test; a backup made after the chain restores with an identical fingerprint | same (the last step is 1.3.2 → 1.3.2) |

Decision recorded with this addendum (item for the report, not a test): a file whose fingerprint is valid but
whose records are broken (B11) stays refused as a whole, with the list of broken records; there is no partial
restore. Reason: the app never writes such a file (B19/B21 check the real kinds), so it means an edit with a
recomputed hash or a bug, and restoring "the good part" would silently mix data. The user is told the device
data was not changed and is pointed to another backup or to the internal snapshots.

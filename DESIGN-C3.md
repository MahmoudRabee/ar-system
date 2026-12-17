# C3 — the sheet tells the device the truth about its stored copy (design note)

Written and committed **before any code change or test run** for C3 (branch `c3-dev`, from `v141-tests-2`).
Scope: D4f and every case with the same root cause. Out of scope (needs approval): which copy wins on the sheet, App1, the real sheet, publishing.

## 1. Root cause

`rev` is a **per-device counter**: every save does `rev = previous + 1` on the device that saves. Two devices that start from the same
version and each save once both produce `rev 2`, with different content. Yet every sync decision treats `(id, rev)` as a global version:

- Code.gs 1.0.0 answers `same` when the incoming `rev` equals the stored `rev`, without looking at which copy it holds.
- The client decides "delivered" or "conflict" from local evidence (earlier ack, restore marker, an earlier failed attempt), because the
  sheet never says whether its copy is the device's copy. 1.4.0 read `same` as "conflict" (false alarms after a lost reply, a restore,
  a new URL); 1.4.1 read `same` after a failed attempt as "delivered" (D4f: hides a real conflict). **Neither can be right, because the
  information is not on the device.**
- The client's own queue also uses `rev` alone: a session is "delivered" when the ack record's `rev ≥ local rev`. After a full-replace
  restore of an older backup the local copy can go back to `rev 1` (or to a different `rev 2`) while the record still says `rev 2`
  delivered → ☁️ is shown and the new copy is never sent.
- ☁️ is set once and never re-checked. If another device later writes `rev 3` (or uses «ابعت نسختي كأحدث»), the first device keeps ☁️
  while the sheet holds a different copy.

## 2. Candidate version tokens, judged against the cases that matter

| Token the sheet compares | Rows already in the real sheet | Restore to another device, same content (D4c) | Same device, same `rev`, different content (rollback restore, then edit) | 1.2.0 / 1.4.x clients (send nothing new) | Verdict |
|---|---|---|---|---|---|
| A1 stored **device id** (C3 as first proposed) | ✓ column exists | ✗ different device → false conflict | ✗ same device → false "match" | ✓ | rejected: device ≠ copy; the brief says not to confuse device with ownership |
| A2 sheet-side **hash of the normalized row** | ✗ no column | ✗ payload carries device-local fields that change without a new `rev` (`specialist` from `syncRecv`, `sendNames`, current-plan phase / perWeek / domain, center) | ✓ | ✓ | rejected: false conflicts after restore or a settings change |
| A3 client **content hash** stored in a new column | ✗ old rows have none | ✓ only if computed on plaintext (today's `h` is over stored `p`, i.e. ciphertext under a password) | ✓ | ✗ old clients send none | rejected as the main token: needs a new column and still falls back for every old row and old client |
| **A4 version stamp = (`rev`, `updatedAt`)**, compared by the sheet | ✓ `آخر تعديل (الجهاز)` is written by every Code.gs since 1.0.0 | ✓ restore keeps the record's `upd` (merge and replace `put` the backup record as is; re-encryption changes `p` only) | ✓ every save sets a new `upd` | ✓ every client since 1.2.0 sends `updatedAt = _upd` | **chosen** |
| A5 extra read-back request before deciding | — | — | — | — | not needed: the resend itself returns the stored stamp |
| A6 compare-and-set (refuse writes from a stale base) | — | — | — | — | different problem (lost update); changes who wins → **proposal, needs approval** |

`updatedAt` is set together with `rev` in `Repo.saveSession` (`s.updatedAt = now`, record `upd: now`) and is preserved by restore,
re-encryption (`Backup.recode`, `Sec.migrate`) and URL changes. The sheet stores it to the second (`slice(0, 19)`).
**Residual risk:** two devices saving the same session to the same `rev` within the same second would look identical. A stamp at
millisecond precision would need a new column or a change to a column the supervisor sees, so it is not done (noted in the report).

## 3. Protocol additions (additive only — status strings, columns and write rules unchanged)

Code.gs C3 (`version 1.1.0-c3-dev`), every session ack keeps `id, rev, status, serverRev` and **adds**:

- `match`: `true` = the sheet's current copy is exactly this version (same `rev` and same stamp); `false` = it is another copy
  (`older` is always `false`); `null` = the sheet cannot tell (stored or incoming stamp empty).
- `stored`: `{rev, upd, at, mine}` of the sheet's current copy — `at` = arrival time, `mine` = written by the same device id
  (used **only for wording**, never for the decision).
- Response: `sync: {api: 2}`. Old clients ignore unknown fields (they read `status`/`serverRev` only).
- **Read-only verification on the heartbeat ping:** a ping may carry `verify: [{id, rev, upd}]` (≤ 50). C3 answers
  `checks: [{id, have, match, stored}]` without writing anything. Code.gs 1.0.0 ignores the field (the ping already reads all session rows,
  so the cost is a lookup per id). This is what lets ☁️ mean "the sheet holds this copy now", not only "it was acknowledged once".
- Log sheet summary counts «نفس الإصدار بنسخة مختلفة» separately. Nothing else in the sheet changes (no new column, no new alert, no
  change to Dashboard.html / Pair.html).

## 4. Client decision rules (sync.js)

Precedence: **when the sheet gives a verdict (`match` is true/false), local evidence (`tried`, `syncRecv`, earlier acks) is ignored.**

| Sheet answer | State |
|---|---|
| `inserted` / `updated` | ☁️ delivered (how = `retry` if an earlier attempt existed) |
| `same` + `match:true` | ☁️ delivered (how = `lost-reply` if this device had sent it before without a reply) |
| `same` + `match:false` | ⚠️ «الشيت عنده نسخة تانية من الجلسة دي» (same `rev`) |
| `older` | ⚠️ «الشيت عنده نسخة تانية أحدث من الجلسة دي» |
| `rejected` / unknown status / no ack ×3 | unchanged from 1.4.1 (⛔ / ⚠️ «محتاج تأكيد») |
| `same` with **no verdict** (sheet 1.0.0, or a row without a stamp) | ☁️ only with evidence that a sheet acknowledged **this exact copy** (earlier ack of the same `rev` and same stored record hash, or restored unchanged from a backup); only a failed attempt → **⚠️ «محتاج تأكيد» (new: `unverified`)**; no evidence → ⚠️ conflict (as 1.4.1) |

The last row is the default chosen for the C3 client on the **old sheet** (the open أ/ب decision): it never claims ☁️ without proof
(requirement «لا يعلن نجاح المزامنة قبل التأكد») and never claims a conflict it cannot see. Cost: on the old sheet a lost reply shows
«محتاج تأكيد» where 1.4.1 showed ☁️. Mitigations: deploy the sheet first; when a reply shows `sync.api ≥ 2`, sessions marked
`unverified` under the old sheet are re-sent **once** automatically and get an exact verdict.

Verification results (ping `checks`): same stamp → stays ☁️; the sheet has a higher `rev` or another copy → ⚠️ (as above); the sheet
has no row → ⚠️ «محتاج تأكيد — الشيت مش لاقي الجلسة دي» (no automatic resend: the supervisor may have deleted it on purpose);
`match:null` → no change. Candidates: delivered/diverged sessions verified least recently, ≤ 50 per ping.

Records stay readable by 1.4.0 / 1.2.0 if the user goes back: `rev/u/st/div/srv` as before (`srv` stays a number); new fields
`pu` (stamp sent), `how`, `sv` (stored copy info), `vt` (verified at); `unverified` lives in `q` (older versions treat it as pending → resend).

## 5. Adjacent cases closed with the same idea

1. **Legacy 1.2.0 `older` records** (written as delivered by 1.2.0) are read as ⚠️ «نسخة تانية أحدث», not ☁️.
2. **Restore that rolls a session back** (full replace with an older backup): after the restore, an ack record whose `rev` is higher than
   the restored `rev`, or equal with a different stamp (`pu`, or the stored-record hash for records without `pu`), is dropped, so the
   session is sent again and the sheet decides. Merge restore never rolls back ("newer wins"), so it is unaffected.
3. **Stale ☁️ after a later overwrite** from another device (`rev 3` or «ابعت نسختي كأحدث»): detected by the ping verification.
4. **Wording:** the conflict message no longer says «من جهاز تاني» unless the sheet says so (`mine:false`); it says «من الجهاز ده» when
   the stored copy came from this same device (rollback case).

## 6. Not changed on purpose

Which copy wins (higher `rev` overwrites; equal or lower never writes), the request format, `status` strings, sheet columns, alerts,
dashboard, pairing, App1, the trial channel. Lost update from a stale base (B saves `rev 3` on top of its own `rev 2` after A's `rev 2`
reached the sheet) still overwrites A's copy on the sheet; with C3 A at least learns it (⚠️ after the next ping). Preventing the
overwrite = A6, needs approval.

## 7. Compatibility and deploy order

| Client \ sheet | 1.0.0 (today) | C3 |
|---|---|---|
| 1.2.0, 1.4.0, 1.4.1 | as today | identical behavior (extra fields ignored) — tested |
| C3 client | evidence rule above (no false ☁️, «محتاج تأكيد» when unsure) | exact |

Deploy order if approved: **sheet first** (Apps Script «Manage deployments → edit», same URL), then clients. Rolling the script back to
1.0.0 is safe (no schema change); tested by swapping the script under a populated sheet in the emulator.

## 8. Emulator vs real Apps Script (stated, not hidden)

Single-threaded emulator (no truly concurrent requests; `tryLock` never waits), cells keep JS types (real Sheets may return a `Date` for
a text-looking value if a column format was changed — the comparison formats `Date` values the same way Code.gs already does), no
quotas or execution time limits, lost replies and late arrivals are simulated by the harness. Real-sheet behavior needs a test deployment
(approval).

## 9. Tests

Expectations in `tests/expectations/c3.md` (frozen before the first run). Every row ends with an **invariant check on every device**:
☁️ only if the sheet row is that device's copy (same `rev`, same stamp, same notes text as an independent witness); ⚠️ «نسخة تانية» only if
it is not. Matrix: 1.4.0 and 1.4.1 on the old sheet (before), C3 client + C3 sheet (target), C3 client + old sheet, 1.4.1 and 1.2.0 +
C3 sheet (compatibility), plus the inherited suites on the C3 build and the frozen sheet unit tests (`test_gas.js`, unedited) on the C3
script.

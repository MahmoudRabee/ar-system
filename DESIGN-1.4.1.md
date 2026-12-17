# AR Session Tracker 1.4.1 — design note (written before any code change)

Base: `p6-done` = 1.4.0 as delivered (`a7e0db5`, release build `dc9fd089…`). App1 v9.1.0 and Code.gs 1.0.0 are not touched.
Muse's reports were not received. Every reproduction below comes from the task text plus reading the 1.4.0 code;
if Muse's scenarios differ, they get reconciled when the reports arrive.

## Which versions carry which defect (from the code; confirmed by the before-fix runs)

| # | Defect (task wording) | 1.2.0 (in real use) | 1.4.0 (candidate) |
|---|---|---|---|
| 1 | trial and real data mix through backup/restore + internal snapshots | no trial channel exists; but 1.2.0 accepts a 1.4.0 trial `.arbak` (it has no channel check) | yes |
| 2 | deleted goal/activity ids reused | yes (`PE.nid` is the same) | yes |
| 3 | editing a goal's wording rewrites history | yes for session-level goals | yes (session goals and per-activity goals) |
| 4 | false sync conflict after a lost reply | no (no divergence logic) | yes — introduced by 1.4.0 Phase 5 |
| 5 | session rejected by the server counted as sent | yes (`writeAcks` + `acked`) | yes |

## Root cause A — channel identity is a fail-open label checked at one door (defect 1)

Facts in 1.4.0:
- `Backup.validate`: `ch = body.app.channel || "release"` — a missing label is read as "real".
- `Backup.snapshot()` writes `app:{name,version}` with no channel. `Act.snapDownload` turns a snapshot into a backup-format
  file, copies that `app` object and adds a *valid* integrity hash → a trial snapshot downloaded from the trial build is
  accepted by the release build (merge or replace) and its fake data enters the real database.
- The trial build cannot restore its own internal snapshots: no label → "release" → refused.
- `app.channel` sits outside the hashed `data`, so deleting or editing it needs no re-hash.
- 1.2.0 has no channel check at all, so it accepts any trial `.arbak`.
- Folder backups use the same file names, the same rotation regex and the same picker id in both channels: a trial
  writing into the folder the release uses overwrites same-day files and its rotation (`slice(14)`) deletes real backups.
- Other exits: CSV template (static), report CSV/JSON (not importable as data), the master-file export (on hold — not changed).

Alternatives:
- A1 put the label into `snapDownload` only — closes one path, keeps the fail-open default, the unbound label, 1.2.0 and the folder.
- A2 **fail closed + bound label + different trial format + per-channel names + database tag** (chosen).
- A3 sign trial files with a trial-only key — more machinery for the same result.

Chosen A2:
- Snapshots carry `app.channel`; internal snapshots resolve to the database's own channel (the databases are already
  separate per channel, so a snapshot inside one can only come from that channel).
- Every file the app writes (download, share, folder, snapshot download) states its channel and binds it to the data hash:
  `integrity.bind = sha256("ar.channel:" + channel + ":" + integrity.hash)`. Release files keep `format`,
  `formatVersion:1` and `integrity.of:"data"` unchanged, so 1.2.0 and 1.4.0 still restore 1.4.1 release backups.
- Trial files use their own format id `ar.session-tracker.trial-backup`: every release build of every version refuses
  them (1.2.0 and 1.4.0 as "not a backup", 1.4.1 with the channel message).
- A file with no label is accepted as real only if it was made by a version older than 1.4.0 (before any trial channel
  existed). From 1.4.0 on, no label = unknown = refused.
- Folder backups, download names and the folder picker id are per channel; rotation only touches its own channel's files.
- The database records its channel (`meta.channel`) on first open; a build of another channel refuses to use it.

## Root cause B — records point at mutable plan items by ids that are neither unique nor tied to their meaning (defects 2, 3)

Facts in 1.4.0:
- Plan editor `PE.nid(list, prefix)` = first free number from `length+1` among the *current* items: deleting the
  highest-numbered goal (or activity) and adding a new one reuses its id.
- `UTP.normalize` gives positional ids (`g1…`, `a1…`) to items without ids; App1 exports per-category positional goal ids
  (`lg1`, `pg1`, `sg1…`), so a re-import after App1 drops a goal can shift ids onto other goals.
- Sessions store `goalId` per activity and `goals[]` per session — no record of what the goal said. Every display
  (session view, reports, CSV/JSON, search, form, progress) resolves the id through the *active* plan.
- Plan versions are immutable records `planId@localRev`, and every session stores `planRef` to the version it was
  recorded under — the historical meaning is still in the database.

Alternatives:
- B1 unique ids only — no new reuse, but rewording still rewrites history and existing reuse stays.
- B2 snapshot goal wording into new sessions — fixes new records only.
- B3 resolve history through `planRef` (immutable versions) — fixes old and new records with no data rewrite.
- B4 back-fill snapshots into old sessions on upgrade — rewrites user data; rejected.

Chosen B1 + B2 + B3 + an identity guard where plan versions are born:
- New ids from the editor are random (`g-xxxxxxxx`, `a-xxxxxxxx`); never derived from list length.
- `Repo.addPlanVersion` (the single door for editor saves and imports) keeps an id only when its meaning matches the
  earlier versions, adopts the earlier id when the same wording comes back under another id, and gives a fresh id when
  an incoming id was used before for different wording. Editor in-place rewording keeps the id and records the old
  wording in `was` (so progress continues).
- New sessions store `goal:{id,text,term}` per linked activity and `goalsAt` for session goals. The snapshot carries the id
  it describes; a snapshot whose id no longer matches `goalId` (e.g. changed on 1.2.0) is ignored.
- One resolver everywhere: snapshot → the plan version in `planRef` → current plan (marked as current wording) → unknown.
- Progress: an activity counts toward a current goal only if its goal-at-the-time is that goal (same id and a wording in
  that goal's chain). Anything else is shown as an earlier goal with its own wording, and data quality says why.
- No database migration and no rewrite of existing sessions.

## Root cause C — the sync layer collapses distinct server outcomes into one boolean (defects 4, 5)

Facts in 1.4.0 (`sync.js`):
- `writeAcks` stores every ack, `rejected` included, at the sent rev; `acked(id,rev)` only compares revs; an unknown
  status defaults to `"ok"` → a rejected session leaves the queue and shows ☁️ "وصلت للمشرف".
- `divergent()` calls `same` a conflict unless a prior ack at that rev exists or a merge-restore receipt matches:
  - reply lost after the sheet stored the session → retry → `same` → false conflict;
  - replace-mode restore (only the merge branch records receipts) → every session `same` → false conflicts;
  - re-pairing with a new `/exec` URL for the same sheet (new scope) → every session `same` → false conflicts.
- List badges and the status line use `acked()`, so diverged sessions show ☁️ and "كل الجلسات وصلت".
- A session the server never acknowledges (silently dropped, or id > 160 chars truncated in the ack) is re-sent every
  round (up to 40 per run) and the first 20 can starve the rest.
- Code.gs 1.0.0 acks are `{id, rev, status, serverRev}`; they do not say whose copy the sheet holds.

Alternatives:
- C1 skip storing rejected acks + treat `same` as fine — infinite 5-second retries and starvation; hides the real S6 conflict.
- C2 **explicit per-session sync state** with content-hash provenance (chosen).
- C3 server reports the stored row's device/hash — exact, but a Code.gs change and a new deployment (needs approval).

Chosen C2 (client), C3 proposed only:
- States: delivered · diverged · rejected · pending (incl. uncertain after a lost reply, and unconfirmed after repeated
  missing acks). Only delivered counts as "وصلت".
- Provenance by content hash of the decrypted session: a `same` answer is ours when the device already delivered that
  exact rev+content (any sheet URL), received it unchanged by a merge **or replace** restore, or sent that exact
  rev+content in an earlier attempt whose reply never came. Otherwise it is a real difference (S6 stays detected).
- Rejected is persisted, shown (⛔ + reason), kept out of automatic retries until the session changes or the user presses
  retry. Unknown statuses are not delivered. Missing acks are counted; after 3 the session waits for the next manual or
  timed run instead of looping, and never-tried sessions go first.
- Rollback: the `sync` store keeps its shape; a rejected record keeps `rev` at the last delivered rev (0 if none), so
  1.4.0/1.2.0 would re-send it instead of calling it delivered.
- Residual (open, needs server support): if an earlier attempt never reached the sheet **and** another device stored a
  different version under the same rev before the retry, the client cannot tell. C3 closes it.

## Versioning and compatibility rules
- Version 1.4.1 (corrective). IndexedDB stays version 2 — no store added or changed, so 1.4.0 and 1.2.0 can still open it.
- Release backup format unchanged (`formatVersion:1`, `of:"data"`); new fields are additions older versions ignore.
- App1 untouched; master-file code untouched (the hold stands).

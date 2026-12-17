# C3.1 — one honest sync status for every screen (design note)

Written and committed **before any code change or test run** for C3.1 (branch `c31-dev`, from tag `c3-done`).
Trigger: Muse's independent review of C3 — *"The global sync status, settings card, and «Send Now» toast may report that all sessions
reached the supervisor while known diverged/conflicted sessions still exist."*
Out of scope (per the brief): Code.gs and the sheet's write rule, L1, C22, App1, the real sheet, publishing.

## 1. Root cause

There are **two models of sync state** in the client, and only one of them knows about conflicts.

- **Per session** (badge on every session card, the session page): `stateOf(id, rev)` → `delivered | diverged | unconfirmed | rejected |
  pending`. This is the model C3 made honest.
- **Global** (home line, today line, settings card, «إرسال الآن» toast, backup reminders): counters filled as a side effect of
  `dirty()` inside the send loop — `pending` and `issues = {rejected, unconfirmed}`. **`diverged` was never added** when 1.4.1
  introduced it, so `state()` falls through to `k:"ok"` → «☁️ كل الجلسات وصلت للمشرف» while sessions show ⚠️.
- `acked(id, rev)` means "has a final answer, do not resend in this run" (`delivered` **or** `diverged`) — right for the send loop, but
  it is also used for the after-save toast «☁️ الجلسة وصلت للمشرف.» → a session the sheet holds **another** copy of is announced as
  delivered.
- `now()` («إرسال الآن») builds its toast from `pending` and `errKind` only → «☁️ كل الجلسات وصلت للمشرف.» even with **rejected** or
  **unconfirmed** sessions (this part predates C3), and with diverged ones.
- Backup safety reads the same global state as "the supervisor has everything": `Sync.state().k==="ok"` relaxes the reminder to
  ≥7 days / ≥50 changes and shows «☁️ الجلسات بتتحفظ عند المشرف أول بأول»; the post-save nudge uses 50 instead of 3 whenever there is
  no transport error (it ignores rejected/unconfirmed/diverged entirely).
- The counters are refreshed only when the send loop runs. Between a save and the next `dirty()` (and in another tab, until that tab
  runs its own loop) the global line can still show the old «كل الجلسات وصلت».

Pre-existing: 1.4.1 has the same counters and the same `acked`; 1.4.0 and 1.2.0 counted **any** ack (rejected, older) as delivered.
C3 made it matter more: the periodic verify now turns ☁️ into ⚠️ after the fact (C11, C20, L1), and the global model never hears it.

## 2. Surfaces that can announce success (all of them, from the code)

| # | Surface | Reads | False success today |
|---|---|---|---|
| 1 | Home line `#syncLine` (`ui1.js`) | `Sync.line()` ← `state()` | «كل الجلسات وصلت» with diverged; also hides conflicts while anything is pending |
| 2 | Today line (`ui2.js`, day page of today) | same | same |
| 3 | Settings card status + «تنتظر الإرسال» | `state()`, `pending` | «✓ متصل — كل الجلسات وصلت» with diverged |
| 4 | «إرسال الآن» toast (`Sync.now`) | `pending`, `errKind` | «☁️ كل الجلسات وصلت للمشرف.» with diverged, rejected or unconfirmed |
| 5 | After-save toast (in `send`) | `acked()` | «☁️ الجلسة وصلت للمشرف.» for a diverged session |
| 6 | Backup banner + reminder thresholds (`ui1.js`) | `state().k==="ok"` | «☁️ الجلسات بتتحفظ عند المشرف أول بأول» + 7 days / 50 changes with diverged |
| 7 | Post-save backup nudge (`ui1.js`) | `!errKind` | threshold 50 with any rejected/unconfirmed/diverged |
| 8 | Settings note on reminders (`ui2.js`) | sync on | «لأن الجلسات بتتحفظ عنده أول بأول» unconditionally |
| — | Session badge / session page / pairing toast / error toasts | `stateOf` / transport | honest (unchanged) |

## 3. Design

**One source.** `Sync.tally()` walks every local session at its **current** `rev` (cache `Sync.revs`, read from the `rev` index) and
classifies it with the **same** `stateOf` the badges use. Every global surface derives from it; nothing global reads the loop's
counters any more. The badge and the line cannot disagree, because they are the same function on the same inputs.

**Global state** (`state()`), in this order:
1. `off` / `lock` (line hidden, as today).
2. `auth` — sending stopped (bad code). Shows the breakdown too.
3. `issues` — any `diverged`, `unconfirmed` or `rejected`, **whatever else is going on** (pending sessions, a transport error).
4. `wait` (pending + transport error) / `busy` (pending).
5. `err` — nothing pending, but the last contact failed (no success claimed).
6. `ok` — **every** local session is `delivered` and the last contact succeeded. Only this state may say «كل الجلسات وصلت».
   With zero sessions: «متصل بالمشرف — مفيش جلسات لسه».

**One text.** The line, the settings card and every sync toast are rendered from one function (`summary()`), so a toast cannot say
something the line does not. Every non-`ok` text carries the breakdown (diverged «الشيت عنده نسخة تانية من …», unconfirmed «الشيت ما أكدش
استلام …», rejected «الشيت رفض …», pending «… لسه هتتبعت»), so no category can be hidden by another.

**Toasts.**
- «إرسال الآن»: the summary after the run (success only in `ok`).
- After save: the saved session's real outcome — ☁️ only for `delivered`; ⚠️/⛔ for diverged / unconfirmed / rejected; nothing while it is
  still pending (the line says so).
- Background change: when a run that the user did not start (heartbeat, periodic verify, a retry) creates a **new** issue, one warning
  toast, once per new issue. Not on first load (the line already shows it), not during «إرسال الآن» (its own toast covers it).

**Freshness.** The tally is recomputed on every render from the in-memory acks + revs. Revs are updated synchronously when a session is
saved on this tab (`Sync.noteSaved`), asynchronously on any local or remote session change, and on every run. Every write to the ack
store emits a `sync` message on the existing BroadcastChannel; other tabs reload acks + revs and repaint.

**Backup safety.** Reminder relaxation and the cloud banner use `state().k==="ok"` (now truthful). The post-save nudge keeps 50 only when
sync is healthy: no transport error **and** no issue (a session that is merely pending right after its own save does not count).
The settings note says the relaxation holds only while every session has reached the supervisor.

**Unchanged on purpose.** `stateOf`, `decide`, the protocol, Code.gs, `acked()` (send-loop semantics), `dirty()`'s list (what to send),
`pending` as used by the scheduler and reported to the sheet, the per-session texts. The fix is display/notification only.

## 4. Trade-offs considered

- *Patch: add `diverged` to `issues`.* Fixes surface 1–3 for one state but keeps two models (the next new state would repeat this),
  leaves surfaces 4–8 and the staleness. Rejected.
- *Store a global status record and update it on every ack write.* A second source that can drift from the acks. Rejected: derive.
- *Make `acked()` mean delivered.* Would change the send loop (diverged sessions would be retried every run). Rejected: new helper.
- *Count only sessions changed recently.* Hides old conflicts. Rejected: all local sessions, always.

## 5. Tests (written before the fix, run on C3 first to reproduce)

`tests/c31/test_c31.py`, rows G01–G10 (expectations: `tests/expectations/c31.md`). Each row checks every surface against the per-session
truth on every device: home line, today line, settings card, and the toasts the row triggers. Run on the C3 build first (must fail where
the expectations say "before ✗"), then on C3.1. Old suites re-run: c3 (C3 sheet and old sheet), v141, regression (1.2.0 inherited,
including the home-line checks), p5 (sync isolation), p2 (backup), full suite if time allows.

**Added after the first runs (self-review):** G11, four non-delivered states on one device at once (diverged + unconfirmed + rejected +
pending, offline). Its expectation was appended to `tests/expectations/c31.md` and committed before its first run. What ran, and every
difference from the expectations: `tests/c31/TEST-FIXES-C31.md`.

## 6. Review fixes (build r2)

A review after the final runs of build r1 (`5ff230c9`) found three behaviours no row covered. Each got a row that failed on r1 first
(G12, G13, G15; expectations in addenda 2 and 3), then the client changed:

- **Surfaces already on screen.** `emit()` refreshed only `#syncLine` and `#syncCard`, and skipped the card while it held focus. The backup
  banner (`UI.banner()`) and the settings reminder note were drawn with the page, so they kept their success wording until the next render.
  r2: the card's status part (`cardState()`, wrapped in `#syncCardState`) is refreshed even while focus is inside the card, so focus is kept
  and the status is current; the note (`#syncNote`, text from `noteText()`) is refreshed in place; the banner is redrawn whenever
  "everything delivered" flips (`_bannerOk`), not on every emit.
- **The first check after opening.** `seen` started empty and the first `notify()` only set it, so a conflict found by the first check after
  opening had no toast (and the home line is not on screen if the app opens elsewhere). r2: `init()` sets the baseline from the stored state
  (`seen = issueKeys(tally())`), so issues already known at opening stay line-only and anything new found by the first check gets its toast.
- **After «إرسال الآن».** `quiet` was already reset in a `finally`; G14 now checks that a save after «إرسال الآن» still gets its toast.

Unchanged: `stateOf`, `decide`, the protocol, Code.gs, `acked()`, the send loop. The bus message `{type:"sync"}` is ignored by every older
listener (1.2.0, 1.4.0, 1.4.1, C3: they act on `changed`, `wiped`, `crypto` only, or ignore remote messages).

## 7. Second review fixes (build r3)

A second review of r2 named three new code paths no row exercised (G16–G18, addendum 4; first runs on C3, r1, r2):

- **The banner across an ordinary save (G16).** r2 redrew the banner whenever "everything delivered" flipped, and `banner()` keyed on
  `state().k === "ok"`, so every save showed the 🛡️ warning until the session was delivered (r1: until the next render). r3: the banner, its
  reminder thresholds and the settings note key on `healthy()` (no transport error, no diverged/unconfirmed/rejected session), as the
  post-save nudge already did; a session that is merely being sent is not a problem. `healthy()` is false until the receipts are loaded,
  so nothing says ☁️ before the device knows. The note's wording follows (`noteText()`).
- **Unpair with focus in the card (G17).** r2's focused branch in `emit()` called `cardState()`, which read `cfg()` = null after unpairing
  and threw («Cannot read properties of null (reading 'owner')»). r3: when the device is not paired, `emit()` redraws the whole card (the
  pairing form) even with focus inside it, and `cardState()` returns nothing without a pairing.
- **Password lock with a known issue (G18).** No change needed: boot unlocks before `Sync.init()`, so the baseline sees the known issue,
  and `notify()` returns while locked without touching the baseline. G18 passes on r1, r2 and r3.

## 8. Third review fixes (build r4)

A third review of r3, before it was sent, named conditions no row exercised and asked for the banner to be sampled from page load
(G19–G21, addendum 5; first runs on r3, C3, r2, r1). The first runs show that only part of it was r3's own (G19 with focus in the box,
and the «فاشل» wording); G19 with the focus outside the box, the note at page load and the banner at page load already failed on r1 and r2:

- **The pairing form and another tab's save (G19).** C3.1 listens to other tabs (`Bus` → `soon()` → `refresh()` → `emit()`), so a session
  saved in a second tab reaches `emit()` on a device that is not paired. r3 redrew the whole card whenever the device was unpaired, so a
  code being pasted into the pairing form was wiped and the focus lost; r1 and r2 wiped it only when focus had left the box. C3 never
  reached `emit()` from another tab. r4: the card is redrawn whole only when its kind changes (pairing form ↔ paired card) or when focus is
  outside a paired card; a pairing form already on screen is never redrawn, since nothing in it depends on the sync state. Unpairing with
  focus in the paired card still turns it into the pairing form at once (the kind changes), so G17 holds.
- **The reminder note (G20).** The settings page renders the note only when the device is paired, but `emit()` kept writing into a note
  already on screen: after unpairing it said «⚠️ فيه جلسات مش واصلة … أو الاتصال بالشيت فاشل» (C3 and r1 left their old text). And the
  first frames after opening straight on settings, before the receipts load, claimed a failure (r1 kept that text until the next render).
  r4: `emit()` removes the note when the device is unpaired (as a fresh render), and until the receipts are loaded the note says the
  device is still checking («⏳ بنراجع حالة الجلسات على الجهاز…»), not that something failed.
- **The banner from page load (G21).** The first render happens before `Sync.init()` has loaded anything, so `healthy()` is false and the
  banner showed the 🛡️ reminder for the first frames and then switched to ☁️ (r2, r3: 2 frames in the lab; r1: until the next render).
  r4: `Sync.ready` is set when `init()` ends, success or failure (`try/finally`, then `emit()`), and the backup reminder is held while the
  device is paired and not ready, so it neither flashes 🛡️ nor claims ☁️ before the state is known. `emit()` redraws the banner when
  `ready` or `healthy()` changes. If loading fails, `ready` is still set and the reminder follows the user's own thresholds, as with any
  other problem. An unpaired device is not held at all.

Unchanged: `stateOf`, `decide`, the protocol, Code.gs, the write rule, `acked()`, the send loop. Test fix 3 (G20 (c) wording; before r4
ran) is recorded in `tests/c31/TEST-FIXES-C31.md`.

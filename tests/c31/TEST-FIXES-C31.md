# C3.1 — every test change after the first run, and every result that differed from the frozen expectation

The expectations (`tests/expectations/c31.md`) were frozen and committed (tag `c31-expectations`) before the test file existed.
The test file was committed (c02965d) and first run on the **C3 build**, before any client change. No expectation was edited afterwards.

## Test fix 1 — G07 read the backup banner from the wrong place (commit 7aeee6e)

- **Found in:** `c31-before-C3-S3` (the first run, on C3).
- **What was wrong:** `BANNER_JS` read `#view .bn`, but the app draws the backup banner in `#banner`. In that run `banner_honest`
  passed because nothing was read, not because the banner was honest.
- **Fix:** read `#banner .bn, #view .bn`, and require that a banner was seen (`banner_seen`).
- **Re-run on C3 after the fix:** `c31-before-C3-S3-G07` → `banner_honest` ✗, as the expectation said. Every C3.1 run used the fixed test.
- No expectation changed.

## Added row — G11 (commit 4979522)

The self-review found that no row held three issue states at once. G11 (diverged + unconfirmed + rejected + pending on one device)
was added after the first runs. Its expectation was appended to `tests/expectations/c31.md` and committed together with the row,
**before G11 first ran** (`c31-final-before-C3-S3`). It ran in the final runs on both builds.

## Checks the test file has beyond the expectation table

The test file (written before its first run) records three checks the frozen table does not list by name:
- **T1b** — the «إرسال الآن» toast names every issue left (diverged / unconfirmed / rejected) with its count.
- **T2b** — when a save ends in an issue, a toast names it. **T2c** — a delivered save says «☁️ الجلسة وصلت للمشرف.».
They are stricter versions of T1/T2 and count toward a row's pass/fail. They are why some C3 rows fail on more checks than the table predicted.

## Results on C3 ("before") that differed from the frozen table

Observed = the same failing checks in both C3 runs (`c31-before-C3-S3` with G07 from `c31-before-C3-S3-G07`, and `c31-final-before-C3-S3`).

| Row | Frozen expectation on C3 | Observed on C3 | Difference |
|---|---|---|---|
| G01 | ✗ F1, F2, T3, T1 | ✗ F1, F2, T3, T1, T1b | T1b (extra check) also ✗ |
| G02 | ✗ T2, F1, F2, T1 | ✗ T2, T2b, F1, F2, T1, T1b | T2b and T1b (extra checks) also ✗ |
| G03 | ✓ F1, F2, T2 · ✗ T1 | ✓ F1, F2, T2 · ✗ T1, T1b, T2b | T1b and T2b (extra checks) ✗ |
| G04 | ✓ F1, F2 · ✗ T1 | ✓ F1 · ✗ F2, T1, T1b | **F2 ✗ where ✓ was predicted.** The C3 settings card says «رفض أو من غير تأكيد» and never names «ما أكدش», so it hides which category the session is in. The defect was wider than predicted. |
| G05 | ✗ F2 offline, F1 after | ✗ F2 offline, F1 and F2 after | F2 after also ✗: «كل الجلسات وصلت» also hides the conflict |
| G06 | ✗ F1 before · ✓ after | ✗ F1 and F2 before · ✓ after | F2 before also ✗ (same reason) |
| G07 | ✗ banner, ✗ nudge | ✗ banner (after fix 1), note, nudge | note ✗ too. The table's "Checks" column lists "note conditional"; its "Before" column did not repeat it |
| G08 | ✗ | ✗ | — |
| G09 | ✗ (timing-dependent) | ✗ in both runs | — |
| G10 | ✓ | ✓ | — |
| G11 | ✗ F2 (diverged and pending hidden behind the issues line), ✗ T1b | ✓ F1, T1 · ✗ F2, T1b | Same checks, wider reason: while offline, C3's home line and card showed only the waiting session («⏳ 1 جلسة محفوظة على الجهاز…») and hid all three issue categories, because C3 puts "waiting for the internet" before issues |

**A limit of check F2 found on the way.** F2's keywords for a waiting session are «هتتبعت» / «بتتبعت» / «محفوظة على الجهاز».
The C3 settings card shows the waiting count as «تنتظر الإرسال 1» and «1 جلسة مستنية الإنترنت», so in G05 (offline) and G11 the C3 card was
also recorded as hiding the waiting session. That part is a false positive of the check, not of the app. It changes no verdict: both rows
fail on C3 for issues that were really hidden (recorded in the same `viol` lists). The C3.1 card says «بتتبعت N», which the check recognizes.
The keyword list was not changed.

On C3.1 ("after") every row was expected ✓; see `C3.1-BEFORE-AFTER.md` for what each run recorded.

## Review after the final runs of build r1 — rows G12–G15, build r2

After the final runs of build r1 (`5ff230c9`), a review found three behaviours no row covered: every `ui_check` navigates before it reads,
so no row read a surface that was already on screen when the state changed; no row reopened the app; nothing ran after «إرسال الآن».
Rows were added with their expectations committed before they ran:

- **G12–G14** — addendum 2, commit af3d70d. First run: `c31-review-C3-S3` and `c31-review-C31r1-S3`.
- **G15** — addendum 3, commit f8b2db7. Written after G12's first run showed that Chrome moves focus to the page body when
  «إرسال الآن» disables itself (recorded `focus_after`: BODY), so G12 never exercised the focus guard in `emit()`. G15 holds focus on the
  names checkbox inside the card on purpose. First run: `c31-review-G15-C3-S3` and `c31-review-G15-C31r1-S3`.

| Row | Expected on r1 | Observed on r1 | Expected on C3 | Observed on C3 |
|---|---|---|---|---|
| G12 | ✓ line · ✗ banner · card ✗ if focus stays in the card, else ✓ · ✗ note | ✓ line · ✗ banner · ✓ card (focus had moved to BODY) · ✗ note | ✗ line, banner, card, note | same |
| G13 | ✗ T3 · ✓ F1, F2 | same | ✗ T3, F1, F2 | same |
| G14 | ✓ | ✓ | ✓ | ✓ |
| G15 | ✗ card · ✓ focus kept | same | ✗ card | same (focus kept) |

Every r1 failure matched its expectation. The client was then changed (r2, commit fcc1c63, build `aa598397`; what changed and why:
`DESIGN-C3.1.md` §6). The whole suite then ran with the final test file (G01–G15) on C3, r1 and r2, and on r2 a second time:
`c31r2-c31-C3-S3`, `c31r2-c31-R1-S3`, `c31r2-c31-R2-S3`, `c31r2-c31-R2-S3-again` (table: `C3.1-BEFORE-AFTER.md`).
No test or expectation changed between the review runs and the final runs.

## Second review of r2 — rows G16–G18 and test fix 2

Rows G16–G18 (addendum 4, commit 961004e) ran first on C3, r1 and r2 (`c31-review2-C3-S3`, `c31-review2-R1-S3`, `c31-review2-R2-S3`).
Every result matched its expectation:

| Row | C3 | r1 | r2 |
|---|---|---|---|
| G16 banner across an ordinary save | ✓ | ✗ warning in 56 of 56 samples (home drawn while the save is pending, never redrawn) | ✗ warning in 8 of 55 samples (flash until delivery) |
| G17 unpair with focus in the card | ✗ card left saying «متصل» (no exception) | same as C3 | ✗ exception «Cannot read properties of null (reading 'owner')» and card left saying «متصل» |
| G18 password lock with a known issue | ✗ lines (C3 says ☁️), no toasts | ✓ | ✓ |

**Test fix 2 (before r3 ran).** r3 changes the success wording of the settings reminder note («☁️ طول ما الجلسات بتوصل للمشرف من غير مشاكل…»),
so the checks that look for a success note (`NOTE_OK`, used by G12's `note_in_place`; and G07's `note_honest`, which looked only for C3's
«بتتحفظ عنده أول بأول») now look for any «☁️ طول ما …» wording as well. This is a superset of the old wording lists: on C3, r1 and r2 the
recorded notes give the same verdicts as before (C3 and the stale r1 note contain «☁️ طول ما»; the r2 note after a conflict starts with ⚠️).
No expectation changed.

Every second-review result matched its expectation. The client was then changed (r3, commit 66aa70a, build `90d5f60c`; what changed
and why: `DESIGN-C3.1.md` §7). The whole suite then ran with the final test file (G01–G18) on C3, r1, r2 and r3, and on r3 a second
time: `c31r3-c31-C3-S3`, `c31r3-c31-R1-S3`, `c31r3-c31-R2-S3`, `c31r3-c31-R3-S3`, `c31r3-c31-R3-S3-again` (table: `C3.1-BEFORE-AFTER.md`).
Rows passed: C3 3 of 18, r1 13, r2 16 (one page error: the G17 exception), r3 18 of 18 in both runs with no page errors.
No test or expectation changed between the second-review runs and the final runs, apart from test fix 2 above, which was committed
before r3 ran.

## Third review of r3 — rows G19–G21 and test fix 3

A third review of r3, before it was sent, named two conditions it thought r3 had widened that no row exercised, and asked for the banner
to be sampled from page load. The first runs below show that only part of it was r3's own (G19 with focus in the box, and the «فاشل»
wording): G19 with the focus outside the box, G20 (c) and G21 (h) already fail on r1 and r2. Rows G19–G21 (addendum 5, commit 8d19064 for the expectations, 14a4879 for the rows) ran first on r3, C3, r2
and r1 (`c31-review3-R3-S3`, `c31-review3-C3-S3`, `c31-review3-R2-S3`, `c31-review3-R1-S3`):

| Row | C3 | r1 | r2 | r3 |
|---|---|---|---|---|
| G19 pasted code vs a second tab's save | ✓ | ✓ focused · ✗ unfocused (card redrawn) | same as r1 | ✗ focused and unfocused: code and focus lost |
| G20 the note: (a) never paired, (b) unpair flow, (b′) direct unpair, (c) reopened on settings | (a) ✓ (b) ✓ (b′) ✗ stale ☁️ note (c) ✓ | (a) ✓ (b) ✓ (b′) ✗ stale ⚠️ note (c) ✓ in this run, see test fix 3 | (a) ✓ (b) ✓ (b′) ✗ ⚠️ note (c) ✓ in this run, see test fix 3 | (a) ✓ (b) ✓ (b′) ✗ ⚠️ note (c) ✗ 4 frames (317–398 ms) |
| G21 the banner from page load: (h) healthy, (u) sheet unreachable | ✓ ✓ | (h) ✗ 🛡️ in 199 of 205 frames, never redrawn · (u) ✓ | (h) ✗ 🛡️ in 2 frames (232–256 ms) · (u) ✓ | (h) ✗ 🛡️ in 2 frames (259–291 ms) · (u) ✓ |

Every result matched its expectation except G20 (c) on r1 and r2, which passed where a failure was expected. The frames show the
failure is there: r1 shows «⚠️ مش كل الجلسات واصلة للمشرف دلوقتي…» in every frame, r2 the same text from 257 to 333 ms. The check
looked only for «مش واصلة» and «فاشل»; r1 and r2 word it «مش كل الجلسات واصلة», with words between «مش» and «واصلة».

**Test fix 3 (before r4 ran).** G20 (c) counts a frame as a failure claim when the note contains «⚠️», «مش واصلة», «مش كل الجلسات
واصلة» or «فاشل» (`FAIL_NOTE`). The device is checked healthy before it is reopened, so any of these is a false claim. On the frames
recorded in the first runs: C3 0 claims (✓, unchanged), r1 40 of 40 recorded frames (✗, as expected), r2 4 (✗, as expected), r3 4
(✗, unchanged). The fix makes r1 and r2 fail; it cannot make any build pass. No expectation changed.

Every third-review result matched its expectation, apart from G20 (c) on r1 and r2 (test fix 3 above). The client was then changed
(r4, commit cb1559d, build `26d6d6fc`; what changed and why: `DESIGN-C3.1.md` §8). G19–G21 ran on r4 first (`c31-review3-R4-S3`,
3 of 3, no page errors; the chain was set to stop there if any failed). The whole suite then ran with the final test file (G01–G21)
on r4, C3, r3, r2 and r1, and on r4 a second time: `c31r4-c31-R4-S3`, `c31r4-c31-C3-S3`, `c31r4-c31-R3-S3`, `c31r4-c31-R2-S3`,
`c31r4-c31-R1-S3`, `c31r4-c31-R4-S3-again` (table: `C3.1-BEFORE-AFTER.md`). Rows passed: C3 5 of 21, r1 13, r2 16 (one page error:
the G17 exception), r3 18, r4 21 of 21 in both runs with no page errors. On C3, r1, r2 and r3, rows G01–G18 gave the same verdicts and
the same failed checks as in the r3 chain. No test or expectation changed between the third-review runs and the final runs, apart from
test fix 3, which was committed before r4 ran.

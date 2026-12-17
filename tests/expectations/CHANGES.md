# Changes to inherited tests — each with the approved behaviour change that requires it

Rule: a test is changed only when an approved behaviour change makes its old input or expectation invalid.
The test's intent stays; the reason is recorded here. Anything else that fails is a regression.

| # | Date | Test | Change | Approved behaviour change that requires it |
|---|---|---|---|---|
| 1 | 2026-12-15 | regression/test_app2.py `apply_import` | Ticks "import old sessions" for each child and confirms the legacy-import question before applying. | 1.3.0 ت-ج (approved): old App1 sessions are imported only when ticked per child, then confirmed. The 1.2.0 suite assumed they were imported by default. Observed on p2-port-p4: A4, A5, A6, B1, B2, B8, D7 failed with legacy=0 (D7 counts the child's legacy sessions). |
| 2 | 2026-12-15 | regression/test_app2.py B9 | External test child IDs `EXT-77`/`EXT-88` → `ar:ext:77`/`ar:ext:88`. | 1.3.0 decision 1 (approved 2026-12-03): every child ID in a CSV must look like `ar:<center>:<number>`. Observed: the CSV was refused ("المعرّف مش بالشكل ar:المركز:الرقم"), aborting section B (B_exception). |
| 3 | 2026-12-15 | regression/nine-children.csv (used by test_sync_v120.py) | IDs `C-001`…`C-009` → `ar:test:c-001`…`ar:test:c-009`; names and plans unchanged. | Same rule as #2. Observed: the import was refused, so the whole sync suite aborted (1 pass, 1 fail). The suite never asserts on these IDs. |

## #4 — Phase 3 suite, after its first run (2026-12-15 15:34), expectations NOT changed
Run p3-suite: G1–G7, W1–W3, R1–R3, L2, L3 passed; L1 failed and L4, L5, C1, C2 errored. Root causes are in the test, not the app:
- L1: the selector `#lbL .lib-c b` also collected the bold field labels («الهدف من التمرين:»…); the search and the category
  filter each returned exactly the right single card (visible in the recorded output). Selector narrowed to the card title.
- L4: the plan editor's library picker panel was opened to check the removed exercise and never closed; the open panel
  («#modal … intercepts pointer events» in the trace) blocked every later click, so L4's restore click, L5, C1 and C2 timed out.
  The test now closes the panel.
The whole suite is re-run in a new run folder (p3-suite-r2); run 1 is kept as evidence.

## #5 — Phase 5 suite, after its first run (2026-12-15 15:57–16:00), expectations NOT changed
Run p5-suite: S4 passed; S1, S2, S3 and S5 errored with `TypeError: Cannot read properties of undefined (reading 'live')`;
S6 and S7 then timed out because device A was never paired (S5 stopped before `pair`), and S8 found no S5 session to edit.
Root cause is in the test, not the app:
- the helper `use_staff` and S5's check of the current name called `ARST.Staff.live()` / `ARST.Staff.current()`, but the
  app's debug handle `window.ARST` does not export `Staff` (the app uses it internally). The helper now reads the same meta
  record (`staff`) with the same rules as `Staff.live()` (not switched off) and `Staff.current()`.
- found while checking that fix against the frozen P5 build (file://, fake names): the staff card shows «اختيار» only for
  specialists who are not already current, so `use_staff` for the current one (S2 right after S1; the last call in S5) would
  have timed out. The helper now clicks only when needed and raises if the current specialist did not change.
The app was not changed (build c6e12b58… is the same file). The whole suite is re-run in a new folder (p5-suite-r2); run 1 is
kept as evidence.

## #6 — Phase 6 suite, after its first run (2026-12-15 16:22–16:23), expectations NOT changed
Run p6-suite: K1, K2, K3, K5, K7 passed; K4 and K6 errored at the first page load: `Page.goto: net::ERR_FAILED at file://…`.
Root cause is in the test set-up, not the app: the lab's network guard (`lab.py install_routes`, inherited) aborts every request
that is not `http://127.0.0.1`, `data:` or `blob:` — that also blocks `file://` pages, and K4/K6 are the two tests that open the
desktop file from disk. Reproduced in isolation with the same guard (ERR_FAILED) and fixed by letting only `file://` through for
the K4/K6 browser profiles (`allow_files`); the guard is unchanged for everything else. The app was not changed (build
dc9fd089… and the packages are the same files). The whole suite is re-run in a new folder (p6-suite-r2); run 1 is kept as evidence.

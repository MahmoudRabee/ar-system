# C3 — fixes in the tests and the harness (not in the app), in the order they were made

Every first run is kept as evidence. No expectation (tests/expectations/c3.md) and no verdict rule was changed.

1. **Harness timeout on late arrivals (C05, C10).** First seen in run `c3-before-141-S1` (rows C05 and C10 ended with
   `TimeoutError: Route.fetch: Timeout 30000ms exceeded`). The harness forwards each page request to the emulator with Playwright's
   `route.fetch`, whose default timeout is 30 s; the `slow1` mode answers after 40 s, so the harness gave up before the emulator replied
   and the error surfaced inside the test. Fix: `route.fetch(..., timeout=120000)` in `tests/lab/harness/lab.py`. The page still gives up
   at its own 30 s (that is the behavior under test). Rows C05 and C10 of runs that started before the fix are re-run.
2. **C22 imported no legacy session.** Runs `c3-before-141-S1` and `c3-before-140-S1` recorded `legacy: 0` in the import summary: the
   import screen imports App1's old sessions only when the row's «الجلسات القديمة» box is ticked, and it is unticked by default. The info
   row therefore never reached the scenario. Fix: tick the boxes before applying (the same click a user makes). C22 is re-run alone for the
   combinations whose full run started before this fix.
   Part 2 (run `c3-trans-C3-S1`): with the boxes ticked, «تطبيق الاستيراد» first asks to confirm the old sessions; the generic helper waits
   for the summary card and timed out. The row now answers the confirmation the way a user does. C22 of that run is re-run too.
3. **C01 never captured the sheet's reply.** In `c3-target-C3-S3` C01 failed only on `ack.match` being absent. The row listened for a
   response from `…/macros/echo`, but the harness follows the 302 itself and answers the page's POST with the JSON, so the page never sees
   an echo request. Fix: read the reply from the POST's own response. Before runs are unaffected (the original sheet has no `match`, so C01's
   target criterion fails there either way); C01 is re-run alone for the C3-sheet runs that started before this fix.

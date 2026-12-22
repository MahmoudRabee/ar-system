# Muse second review · pre-registered criteria

Frozen baseline d62a3f4. Historical oracle tests/regression/test_app2.py lines 295–364 stays intact. No production endpoints. Use fresh generated records only. Never publish backup content, row values or raw exception strings to logs. Fail on a missing assertion.

- E5. Build two independently edited equal revisions of the same session. Show the old live conflictOf search result before interpreting it. Require the entire incoming record in quarantine, the local record intact, no extra live session, +1 visible unresolved count, zero new holds on repeat, durable after reload. Export, restore into a fresh profile and recover the original incoming payload from quarantine. Distinguish preservation from user-directed promotion.
- D6. Unknown or unconfirmed release deletes must stay protected, including direct calls. Require a positive verified deletion with a prior durable safety copy in the authorized path. Check the existing acknowledgement and trash regressions separately.
- D7. Delete a child through the UI, verify hidden child and session, restore and compare identity and payload.
- E6. Use the current two previews and typed confirmation. Cancel without writing, replace an unlinked dataset, and recover the pre-replace state from its safety snapshot. Verify held data survives. Require linked removal to be blocked separately.
- E7. Modify a synthetic backup without resealing. Expect a visible rejection and unchanged data.
- E8. Independently compute the documented canonical digest in Python. This is a consistency check only.
- Regression. Run the pinned Batch 4 workflow suites including G01–G21. Separate all blocked, skipped and unsuccessful attempts. Passing emulator checks does not establish device or live sheet behavior.

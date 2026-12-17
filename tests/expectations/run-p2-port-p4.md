# Expectations frozen BEFORE the run — build p2-port-p4 (= archived 1.3.2 code, index.html d22a97af…)

Written 2026-12-15 before running tests/run_all.sh on the trunk at tag p2-port-p4.
The build is byte-identical to the archived 1.3.2 build, so:

## Lab suites (1.3.0/1.3.2 lab harness, 10 groups + t132_accept)
- Expected: the same outcomes as the frozen 1.3.2 candidate run of 2026-12-04 (33 pass, 0 fail, 5 not run
  of the 38 acceptance tests; the 5 not run = q25 (master-file decision) and q32-q35 (device)).
- Every group exits 0. Any different verdict = harness-portability problem, investigated before any code change.

## Regression suites (delivered 1.2.0 tests: test_app2 54, test_gas 46, test_sync_v120 42 = 142)
- test_gas.js tests the archived Code.gs only (no App2) -> expected 46/46, identical to the 1.2.0 baseline.
- test_app2.py / test_sync_v120.py on 1.3.2 behaviour. Allowed deviations ONLY where p1-p4 deliberately changed behaviour:
  1. legacy (App1) sessions: ت-ج marks them and keeps them out of "last 5" and out of sync by default
     -> tests that count imported legacy sessions or progress/reports over legacy months may change
     (candidates: A4, A6, B8, H1-H3 in test_app2; any legacy check in test_sync).
  2. CSV/UTP import rules (ت-ب mandatory id, ت1-ت4 recommendations-only plans saved as incoming)
     -> candidate: B9 (external CSV + UTP import).
  3. version strings "1.3.2" instead of "1.2.0" wherever a test asserts the version.
- Any failure outside these three areas = REGRESSION (stop, do not edit the test).
- Any failure inside them must be traced to the specific approved change before the test's expectation is
  updated, and the update is recorded with its reason in tests/expectations/CHANGES.md.

"""Run the existing online checks on this computer and compare them with a saved baseline.

Execute with the .venv Python: tests/local_suite.py [--save-baseline]
Logs and result files go to .local/out/, the baseline to .local/baseline.json.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT/".local/out"
BASELINE = ROOT/".local/baseline.json"
TMP = ROOT/".local/tmp"  # temp folders made here, and only these are deleted
APP = "App2/source/dist/AR-Session-Tracker.html"
TRIAL = "App2/source/dist-trial/AR-Session-Tracker-TRIAL.html"
ENV = dict(os.environ, PYTHONUTF8="1")
CHILDFILE = "childfile"  # new tests: must always pass, never saved in the baseline


def py(name, *args, timeout=600, env=None):
    return dict(name=name, cmd=[sys.executable, "-B", *args], timeout=timeout, env=env or {})


def c31(slot, first, last):
    """A share of the browser lab cases, with its own ports."""
    ids = [f"G{i:02}" for i in range(first, last + 1)]
    check = py(f"c31_slot{slot}", "tests/run_c31_local.py", *ids, timeout=1800, env={"AR_LAB_SLOT": str(slot)})
    return dict(check, own_tmp=True)  # the lab script never removes its temp folder


# Longest first, so the whole run is short.
CHECKS = [
    c31(0, 1, 6),
    c31(1, 7, 11),
    c31(2, 12, 16),
    c31(3, 17, 21),
    py("test_batch3", "tests/test_batch3.py", APP, str(OUT/"test_batch3.json")),
    py("test_integrity4", "tests/test_integrity4.py", APP, str(OUT/"test_integrity4.json")),
    py("test_batch2_recovery", "tests/test_batch2_recovery.py", APP, str(OUT/"test_batch2_recovery.json")),
    py("test_delete_reconcile", "tests/test_delete_reconcile.py", APP),
    py("test_delete_ack", "tests/test_delete_ack.py", APP),
    py("test_legacy_wire4", "tests/test_legacy_wire4.py", APP, str(OUT/"test_legacy_wire4.json")),
    py("test_recovery4", "tests/test_recovery4.py", APP, str(OUT/"test_recovery4.json")),
    py("check_trial", "tests/check_trial.py"),
    py("test_batch2_boundaries", "tests/test_batch2_boundaries.py", "site/index.html"),
    py("test_trash_ui", "tests/test_trash_ui.py", APP),
    py("test_two_tabs", "tests/test_two_tabs.py", APP),
    py("test_legacy4", "tests/test_legacy4.py", APP, str(OUT/"test_legacy4.json")),
    py("test_source_pin", "tests/test_source_pin.py"),
    py("test_qa_export", "tests/test_qa_export.py"),
    dict(name="test_gas_c3", timeout=300, env={}, result=OUT/"test_gas_c3.json",
         cmd=["node", "tests/c3/test_gas_c3.js", "App3/apps-script-c3", str(OUT/"test_gas_c3.json")]),
]


def build():
    for channel in ("release", "trial"):
        subprocess.run([sys.executable, "-B", "App2/source/build.py"], cwd=ROOT,
                       env=dict(ENV, AR_CHANNEL=channel), check=True)
    (ROOT/"site").mkdir(exist_ok=True)
    shutil.copyfile(ROOT/TRIAL, ROOT/"site/index.html")


def kill_tree(proc):
    """Stop this process and what it started, by id. Never by name."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    proc.kill()
    proc.wait()


def remove_tmp(folder):
    """Delete a check's temp folder, waiting a little for files still held."""
    # The prefix lets Windows delete paths longer than 260 characters.
    path = "\\\\?\\" + str(folder) if sys.platform == "win32" else str(folder)
    for _ in range(5):
        if not os.path.exists(path):
            return
        try:
            shutil.rmtree(path)
        except OSError:
            time.sleep(1)
    if os.path.exists(path):
        print(f"Could not remove temp folder: {folder}", flush=True)


def run_check(check):
    result = check.get("result")
    if result:
        result.unlink(missing_ok=True)  # an old file must not count
    env = dict(ENV, **check["env"])
    tmp = TMP/check["name"] if check.get("own_tmp") else None
    if tmp:
        remove_tmp(tmp)  # left by an interrupted run
        tmp.mkdir(parents=True, exist_ok=True)
        env.update(TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp))
    start = time.monotonic()
    with open(OUT/(check["name"] + ".log"), "wb") as log:
        proc = subprocess.Popen(check["cmd"], cwd=ROOT, env=env,
                                stdout=log, stderr=subprocess.STDOUT)
        try:
            ok = proc.wait(check["timeout"]) == 0
        except subprocess.TimeoutExpired:
            kill_tree(proc)
            ok = False
            log.write(f"\nlocal_suite: stopped after {check['timeout']} s\n".encode())
    if ok and result:  # same rule as the online workflow
        try:
            data = json.loads(result.read_text(encoding="utf8"))
            ok = data["total"] >= 12 and data["passed"] == data["total"]
        except (OSError, ValueError, KeyError):
            ok = False
    if tmp:
        remove_tmp(tmp)
    print(f"{'PASS' if ok else 'FAIL'}  {check['name']:<24}{time.monotonic() - start:6.0f}s", flush=True)
    return ok


def regressions(baseline, results):
    """Checks that fail now and passed in the baseline, plus any failure of the new tests."""
    return [name for name, ok in results.items()
            if not ok and (baseline.get(name) or name == CHILDFILE)]


def main(args):
    save = args == ["--save-baseline"]
    if args and not save:
        sys.exit("usage: local_suite.py [--save-baseline]")
    if not save and not BASELINE.exists():
        sys.exit("No baseline yet. Run with --save-baseline first.")
    baseline = {} if save else json.loads(BASELINE.read_text(encoding="utf8"))
    OUT.mkdir(parents=True, exist_ok=True)
    checks = list(CHECKS)
    if (ROOT/"tests/childfile").is_dir():
        checks.append(py(CHILDFILE, "-m", "unittest", "discover", "-s", "tests/childfile"))
    start = time.monotonic()
    build()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(zip((c["name"] for c in checks), pool.map(run_check, checks)))
    print(f"{sum(results.values())}/{len(results)} passed in {time.monotonic() - start:.0f}s. Logs: {OUT}")
    if save:
        saved = {name: ok for name, ok in results.items() if name != CHILDFILE}
        BASELINE.write_text(json.dumps(saved, indent=2) + "\n", encoding="utf8")
        print(f"Baseline saved: {BASELINE}")
    broken = regressions(baseline, results)
    if broken:
        print("Broken:", ", ".join(broken))
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

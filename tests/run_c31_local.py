"""Run existing C31 in a fresh local emulator. Launch from repository root."""
import os, pathlib, sys, tempfile, shutil, runpy, hashlib, json
P = pathlib.Path
lab = P(tempfile.mkdtemp(prefix="ar-lab-")).resolve()
print(lab, flush=True)
os.environ["AR_LAB"] = lab.as_posix()
for src, dest in [('tests/lab/harness','harness'),('tests/lab/fonts','fonts'),
                  ('App3/apps-script-c3','gas'),('App3/apps-script-c3','gas-s3'),
                  ('App3/apps-script-1.0.0','gas-s1')]:
    shutil.copytree(src, lab/dest)
(lab/'site/app2').mkdir(parents=True)
app = P('App2/source/dist/AR-Session-Tracker.html')
print(hashlib.sha256(app.read_bytes()).hexdigest(), flush=True)
shutil.copyfile(app, lab/'site/app2/index.html')
sys.path.insert(0, str(lab/'harness'))
import lab as harness
# Optional isolated shards have separate browser profiles, emulator and ports.
channel = int(os.environ.get("AR_LAB_SLOT", "0"))
assert 0 <= channel <= 10
harness.APORT += 100*channel
harness.GPORT += 100*channel
harness.GAS = f"http://127.0.0.1:{harness.GPORT}"
harness.BASE2 = f"http://127.0.0.1:{harness.APORT}/app2/index.html"

if sys.platform == 'win32':
    harness.CHROME = os.environ['ProgramFiles'] + '/Google/Chrome/Application/chrome.exe'
# Each fresh device gets a new profile. Reopen uses its latest profile.
original = harness.Device.__init__
profiles = {}
def isolated(self, pw, name, mobile=True, fresh=True):
    if fresh:
        profiles[name] = tempfile.mkdtemp(dir=lab/'profiles')
    harness.PROF = profiles[name]
    original(self, pw, name, mobile, fresh=False)
harness.Device.__init__ = isolated
try:
    runpy.run_path('tests/c31/test_c31.py',run_name='__main__')
finally:
    harness.gas_stop()
results = json.loads((lab/'out/results-c31.json').read_text(encoding='utf8'))
full = {f"G{i:02}" for i in range(1, 22)}
wanted = set(sys.argv[1:]) or full
if not wanted <= full or results["errors"] or any(
        results.get(k, {}).get("ok") is not True for k in wanted):
    sys.exit(1)

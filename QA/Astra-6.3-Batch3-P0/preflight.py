"""Offline publication check. Run before pushing and inspect files manually too."""
import hashlib, re, subprocess, sys, zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
def require(ok,msg):
    if not ok:raise SystemExit('BLOCK '+str(msg))
def digest(b):return hashlib.sha256(b).hexdigest()
def inspect(name,b):
    require(not re.search(rb'(?i)(?:[a-z]:[\\/]Users[\\/]|github[_]pat[_][a-z0-9_]{10}|gh[pousr]_[a-z0-9]{18}|AIza[\w-]{32}|AKIA[A-Z0-9]{16}|BEGIN [A-Z ]*PRIVATE KEY|AR1\.[\w-]{20}|macros/s/[\w-]{25}|[a-z0-9_.+-]+@[a-z0-9.-]+\.[a-z]{2,})',b),name)
    require(b'\x00' not in b,name)
files={'source/'+f for f in ["App2/source/src/core.js","App2/source/src/sync.js","App2/source/src/ui2.js","App3/apps-script-c3/Code.gs","tests/test_batch3.py","tests/test_trash_ui.py","tests/test_delete_ack.py",".github/workflows/batch3.yml"]}
files.update('evidence/'+s for s in (
    'candidate.json baseline.json ack.log newack.log boundary.log export.log gas.json pin.log protocol.json '
    'reconcile.log recovery.json slot5.json slot6.json slot7.json slot8.json snapshot.log summary.json tabs.log '
    'trial.log ui.log ci.json').split())
files.update('README.md Report.md changes.patch identity.json verify.py test_protocol.js test_recover_snapshot.py preflight.py SHA256SUMS'.split())
extra={'Muse-P0.zip','Muse-P0.zip.sha256'}
found=set()
for p in root.rglob('*'):
    require(not p.is_symlink() and not getattr(p,'is_junction',lambda:False)(),p.name)
    if not p.is_file():continue
    name=p.relative_to(root).as_posix()
    require(name in files|extra,name)
    if name not in extra:inspect(name,p.read_bytes())
    found.add(name)
require(found in (files,files|extra),'incomplete kit')
if found==files|extra:
    with zipfile.ZipFile(root/'Muse-P0.zip') as z:
        require(len(z.namelist())==len(files) and set(z.namelist())==files,'archive paths')
        for n in files:require(z.read(n)==(root/n).read_bytes(),n)
subprocess.run([sys.executable,'-B',str(root/'verify.py')],check=True)
if '--staged' in sys.argv:
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a])
    require(git('rev-parse','HEAD').strip()==b'8ad7a50bc2a574f07cd688ef1a175fe6cf2931f6','wrong code parent')
    prefix='QA/Astra-6.3-Batch3-P0/'
    require(set(git('diff','--cached','--name-only').decode().splitlines())=={prefix+n for n in files|extra},'staged paths')
    for n in files|extra:
        require(git('show',':'+prefix+n)==(root/n).read_bytes(),n)
print('Review inventory and content checks passed.')

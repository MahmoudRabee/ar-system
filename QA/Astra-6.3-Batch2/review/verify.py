"""Offline integrity and consistency. With --repo also reconstruct both builds."""
import argparse, hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path

root=Path(__file__).resolve().parent
def check(value,msg):
    if not value: raise SystemExit("FAIL "+str(msg))
def sha(b): return hashlib.sha256(b).hexdigest()
def read(name): return (root/name).read_bytes()
def obj(name): return json.loads(read(name))
def verify():
    files={p.relative_to(root).as_posix():sha(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
    files.pop("SHA256SUMS")
    manifest="".join(f"{files[n]}  {n}\n" for n in sorted(files))
    check(manifest.encode()==read("SHA256SUMS"),"inventory or digest")
    m=obj("identity.json")
    base=obj("evidence/batch1-identity.json")
    check(m["parent"]==base["dev"] and [r['file'] for r in base['runs'] if r['original']!=r['delivered']]==['baseline','candidate3','final4'] and all(r['redactionReproduced'] for r in base['runs']),"prior handoff")
    for f,digest in m['sourceFiles'].items(): check(files['source/'+f]==digest,f)
    check(m['gas']==files['source/App3/apps-script-c3/Code.gs'],"gas")
    for channel,name in [('trial','boundary'),('release','tabs')]:
        d=obj('evidence/'+name+'.log')
        check(d['sha256']==m[channel] and len(d['checks'])==(12 if name=='boundary' else 4) and all(x is True for x in d['checks'].values()),name)
    lines=read('evidence/reconcile.log').splitlines()
    check(json.loads(lines[0])==dict(app=m['release'],gas=m['gas']),"reconcile build")
    cases=[json.loads(l) for l in lines[1:]]
    check(len({r['actual']['mode'] for r in cases})==10,'reconcile coverage')
    for r in cases:
        a,e=r['actual'],r['expected']
        check(r['ok'] and a['kept']==e['held'] and a['after']==dict(rows=1,active=e['active']) and
              ('delete-pending' if a['kept'] else 'purge') in a['log'],a['mode'])
    for name,count in [('ack',18),('trial',26)]:
        lines=read('evidence/'+name+'.log').splitlines()
        check(len(lines)==count and all(l.startswith(b'PASS ') for l in lines),name)
    for name in ['pin','export']:check(read('evidence/'+name+'.log').strip().endswith(b'OK'),name)
    rec=obj('evidence/recovery.json')
    check(rec['build']==m['release'] and len(rec['cases'])==16 and all(r['ok'] and r['checks'] and all(v is True for v in r['checks'].values()) for r in rec['cases'].values()),'restore')
    gas=obj('evidence/gas.json')
    check(len(gas)==12 and all(r['pass'] is True for r in gas),'sheet mock')
    summary={}
    for shard in m['shards']:
        check(shard['release']==m['release'] and files[shard['path']]==shard['publicSha256'],'shard')
        for key,row in obj(shard['path']).items():
            check(key not in summary and row['checks'] and all(v is True for v in row['checks'].values()),key)
            summary[key]=row['ok']
    check(summary==obj('evidence/summary.json')=={f'G{i:02}':True for i in range(1,22)},'G01-G21')
    for run in m['runs']:
        check(run['build']==m[run['channel']] and files[run['evidence']]==run['sha256'] and files['source/'+run['test']]==run['testSha256'],run['test'])
    return m

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--repo',type=Path)
    args=cli.parse_args()
    m=verify()
    print("Consistent inventory, tests and build references",m['commit'])
    if args.repo:
        def git(*parts):return subprocess.check_output(['git','-C',str(args.repo.resolve()),*parts])
        c=m['commit']
        check(git('rev-parse',c+'^').decode().strip()==m['parent'],'parent')
        check(git('rev-parse',c+'^{tree}').decode().strip()==m['tree'],'tree')
        check(git('diff','--binary',m['parent'],c)==read('changes.patch'),'patch')
        check(not git('diff','--name-only',m['parent'],c,'--','App1-Sensory-Assessment','docs'),'protected')
        with tempfile.TemporaryDirectory() as temp:
            work=Path(temp)
            for f,digest in {**m['sourceFiles'],m['assessment']:m['pin']}.items():
                b=git('show',c+':'+f)
                check(sha(b)==digest,f)
                dst=(work/f).resolve()
                check(work.resolve() in dst.parents,f)
                dst.parent.mkdir(parents=True,exist_ok=True)
                dst.write_bytes(b)
            for channel in ['trial','release']:
                subprocess.run([sys.executable,'-B','App2/source/build.py'],cwd=work,env=dict(os.environ,AR_CHANNEL=channel),check=True)
                p=next((work/'App2/source'/('dist-trial' if channel=='trial' else 'dist')).glob('*.html'))
                check(sha(p.read_bytes())==m[channel],channel)
            print("Git blobs, patch, assessment pin and both rebuilt artifacts match.")

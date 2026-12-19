"""Offline consistency check. Add --repo PATH to reconstruct builds and validate Git."""
import argparse,hashlib,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
cli=argparse.ArgumentParser()
cli.add_argument('--repo',type=Path)
cli.add_argument('--delivery',help='Full delivery commit for cross-checking the public ZIP')
args=cli.parse_args()
def need(ok,label):
    if not ok:raise SystemExit("FAIL "+str(label))
def sha(b):return hashlib.sha256(b).hexdigest()
def raw(n):return (root/n).read_bytes()
def get(n):return json.loads(raw('evidence/'+n))
def lines(n):return raw('evidence/'+n).splitlines()
def passed(r):return bool(r) and all(v is True for v in r.values())
for p in root.rglob('*'):
    need(not p.is_symlink() and not getattr(p,'is_junction',lambda:False)(),'link')
files={f.relative_to(root).as_posix():sha(f.read_bytes()) for f in root.rglob('*') if f.is_file()}
files.pop('SHA256SUMS')
archive='Muse-Batch4.zip'
if archive in files:
    digest=files.pop(archive)
    files.pop(archive+'.sha256')
    need(raw(archive+'.sha256').decode().split()==[digest,archive],'ZIP checksum')
    with zipfile.ZipFile(root/archive) as z:
        need(set(z.namelist())==set(files)|{'SHA256SUMS'} and len(z.namelist())==len(files)+1,'zip members')
        for n in z.namelist():need(z.read(n)==raw(n),n)
need(raw('SHA256SUMS')==''.join(files[n]+'  '+n+'\n' for n in sorted(files)).encode(),'inventory')
m=json.loads(raw('identity.json'))
c=m['commit']; base=m['parent']
need(c=='b544c8b52fee67af0dd8575311a4275dcb9cafd1' and base=='2507095a869a3b3f6728bcc4cf5422f271726bb3','revision')
need(m['before']==m['after']=='82c63fa89cabfb058debe2413131fae12b13d300ab5ebb6c93a2389a014fa0af','App1 pin')
for n in files:
    if n.startswith('source/'):need(m['inputs'][n[7:]]==files[n],n)
need(m['gas']==m['inputs']['App3/apps-script-c3/Code.gs'],'gas')
expected={"integrity4.json":"test_integrity4.py","legacy4.json":"test_legacy4.py","wire.json":"test_legacy_wire4.py","recovery4.json":"test_recovery4.py","p0.json":"test_batch3.py","old32.json":"test_batch3.py","reconcile.log":"test_delete_reconcile.py","old10.log":"test_delete_reconcile.py","ack.log":"test_delete_ack.py","boundary.log":"test_batch2_boundaries.py","tabs.log":"test_two_tabs.py","trial.log":"check_trial.py","export.log":"test_qa_export.py","pin.log":"test_source_pin.py","recovery.json":"test_batch2_recovery.py","ui.log":"test_trash_ui.py","snapshot.json":"test_snapshot4.py","protocol.json":"test_protocol4.js","gas.json":"c3/test_gas_c3.js","summary.json":"c31/test_c31.py"}
need(m['tests'].keys()==expected.keys(),'test inventory')
for n,r in m['tests'].items():
    revision=base if n.startswith('old') else 'delivery' if n in ['snapshot.json','protocol.json'] else c
    need(r['revision']==revision and r['script']==('' if revision=='delivery' else 'tests/')+expected[n],n)
    need(files['evidence/'+n]==r['evidence'] and r['tested']==m[r['target']],n)
    if revision!=base:need((files if revision=='delivery' else m['inputs'])[r['script']]==r['sha256'],n)
    if n.endswith('.json'):
        d=get(n)
        if isinstance(d,dict):
            for k in ['app','build','sha256','gas']:
                if k in d:need(d[k]==(m['gas'] if k=='gas' else r['tested']),n)
for n,count in [('boundary.log',12),('ui.log',7),('tabs.log',4),('recovery4.json',8),('snapshot.json',5),('protocol.json',8),('wire.json',6)]:
    d=get(n)
    need(len(d['checks'])==count and passed(d['checks']),n)
    if n.endswith('.log'):need(d['sha256']==m['tests'][n]['tested'],n)
need(get('snapshot.json')['late']['remote']['active']==1,'late manual edit')
need(get('wire.json')['statuses']==['inserted','same','same'] and get('wire.json')['remote']['rows']==1,'legacy sheet')
need(len(set(get('legacy4.json')['passed']))==20,'legacy')
for n,count in [('ack.log',18),('trial.log',26)]:
    rows=lines(n);need(len(rows)==count and all(x.startswith(b'PASS ') for x in rows),n)
for n in ['pin.log','export.log']:need(lines(n)[-1]==b'OK',n)
for n,count in [('recovery.json',16),('p0.json',32),('integrity4.json',16)]:
    rows=get(n)['cases'];need(len(rows)==count,n)
    for key,r in rows.items():
        need(r['ok'] is True and r.get('stages',[r]) and all(passed(v['checks']) for v in r.get('stages',[r])),key)
        if n=='p0.json':
            a=r['actual'];x=r['expected']
            need(a['remote']==dict(rows=1,active=x['active']) and a['local']==x['local'] and not a['wrong'],key)
cas=get('integrity4.json')['cases']
need(cas['late-edit']['stages'][0]['remote']['active']==0 and cas['manual-after-read']['stages'][0]['checks']['alert'],'late edit')
need(cas['resolve']['stages'][0]['remote']['history']==['original','winner'],'history')
old=get('old32.json')['cases']
need(len(old)==32 and [k for k,r in old.items() if not r['ok']]==['late-edit'],'old32')
for n in ['old10.log','reconcile.log']:
    rows=lines(n)
    need(json.loads(rows[0])==dict(app=m['release'],gas=m['gas']),n)
    d=[json.loads(l) for l in rows[1:] if l.startswith(b'{')]
    need(len(d)==10 and [x['actual']['mode'] for x in d if not x['ok']]==(['remote-edit'] if n.startswith('old') else []),n)
need(len(get('gas.json'))==12 and all(r['ok'] for r in get('gas.json')),'sheet')
summary={}
for shard in m['shards']:
    need(shard['release']==m['release'] and shard['public']==files['evidence/'+shard['name']],'shard')
    for k,r in get(shard['name']).items():
        need(k not in summary and passed(r['checks']),k)
        summary[k]=r['ok']
need(summary==get('summary.json')=={f'G{i:02}':True for i in range(1,22)},'G tests')
ci=get('ci.json')
need(ci['id']==50551490980 and ci['head_sha']==c and ci['status']=='completed' and len(ci['jobs'])==6 and all(j['head_sha']==c for j in ci['jobs']),'CI commit')
need(ci['conclusion']=='success' and all(j['conclusion']=='success' for j in ci['jobs']),'CI result')
print('Consistent kit and tests. Two documented superseded expectations retained.')
if args.repo:
    def git(*a):return subprocess.check_output(['git','-C',str(args.repo),*a])
    need(git('rev-parse',c+'^').decode().strip()==base and git('rev-parse',c+'^{tree}').decode().strip()==m['tree'],'ancestry')
    need(git('diff','--binary',base,c)==raw('changes.patch'),'patch')
    need(set(git('diff','--name-only',base,c).decode().splitlines())=={n[7:] for n in files if n.startswith('source/')},'changed files')
    for n in ['old10.log','old32.json']:
        r=m['tests'][n];need(sha(git('show',base+':'+r['script']))==r['sha256'],n)
    need(sha(git('show',base+':'+m['assessment']))==m['before'],'before')
    with tempfile.TemporaryDirectory() as tmp:
        for f,want in {**m['inputs'],m['assessment']:m['after']}.items():
            b=git('show',c+':'+f)
            need(sha(b)==want,f)
            dest=(Path(tmp)/f).resolve();need(Path(tmp).resolve() in dest.parents,f)
            dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
        for ch in ['trial','release']:
            env=dict(os.environ,AR_CHANNEL=ch);env.pop('AR_APP1',None)
            subprocess.run([sys.executable,'-B','App2/source/build.py'],cwd=tmp,env=env,check=True)
            path=Path(tmp)/'App2/source'/('dist' if ch=='release' else 'dist-trial')
            need(sha(next(path.glob('AR-*.html')).read_bytes())==m[ch],ch)
    print('Verified Git, App1, test sources and both builds.')
    if args.delivery:
        d=args.delivery
        need(len(d)==40 and all(x in 'abcdef0123456789' for x in d),'delivery id')
        prefix='QA/Astra-6.3-Batch4-Final-Integrity/'
        need(git('rev-parse',d+'^').decode().strip()==c,'delivery parent')
        names=set(files)|{'SHA256SUMS',archive,archive+'.sha256'}
        need(set(git('diff','--name-only',c,d).decode().splitlines())=={prefix+n for n in names},'delivery paths')
        for n in set(files)|{'SHA256SUMS'}:need(git('show',d+':'+prefix+n)==raw(n),n)
        h=sha(git('show',d+':'+prefix+archive))
        need(git('show',d+':'+prefix+archive+'.sha256').decode().split()==[h,archive],'delivery ZIP')
        print('Delivery',d,'ZIP',h)
elif args.delivery:raise SystemExit('--delivery requires --repo')

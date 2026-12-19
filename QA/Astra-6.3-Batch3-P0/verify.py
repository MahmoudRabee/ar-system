"""Check the independent review kit. Optional --repo additionally rebuilds both channels."""
import argparse, hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path

root=Path(__file__).resolve().parent
cli=argparse.ArgumentParser()
cli.add_argument('--repo',type=Path)
args=cli.parse_args()
def require(ok,label):
    if not ok: raise SystemExit('FAIL '+str(label))
def sha(b): return hashlib.sha256(b).hexdigest()
def raw(name): return (root/name).read_bytes()
def obj(name): return json.loads(raw(name))
def log(name): return raw('evidence/'+name).splitlines()
def data(name): return obj('evidence/'+name)
def passed(checks):
    return bool(checks) and all(v is True for v in checks.values())

files={f.relative_to(root).as_posix():sha(f.read_bytes()) for f in root.rglob('*') if f.is_file()}
files.pop('SHA256SUMS')
# Public Git directory additionally contains a ZIP and its detached checksum.
if 'Muse-P0.zip' in files:
    digest=files.pop('Muse-P0.zip')
    files.pop('Muse-P0.zip.sha256')
    require(raw('Muse-P0.zip.sha256').decode().split()==[digest,'Muse-P0.zip'],'outer archive')
require(raw('SHA256SUMS')==''.join(files[n]+'  '+n+'\n' for n in sorted(files)).encode(),'inventory')
m=obj('identity.json')
require(m['before']==m['after']=='82c63fa89cabfb058debe2413131fae12b13d300ab5ebb6c93a2389a014fa0af','assessment')
require(m['commit']=='8ad7a50bc2a574f07cd688ef1a175fe6cf2931f6','code')
for n in files:
    if n.startswith('source/'):require(files[n]==m['inputs'][n[7:]],n)
require(m['gas']==m['inputs']['App3/apps-script-c3/Code.gs'],'gas')
for name,r in m['runs'].items():
    require(files['evidence/'+name]==r['evidence'],name)
    if name!='ack.log':
        require(m['inputs'].get(r['test'],files.get(r['test']))==r['script'],r['test'])
p=data('candidate.json')
b=data('baseline.json')
require(p['app']==m['release'] and p['gas']==m['gas'] and b['app']==m['baseline'],'P0 hashes')
require(len(p['cases'])==32 and p['cases'].keys()==b['cases'].keys(),'scenarios')
for key,r in p['cases'].items():
    require(r['ok'] and passed(r['checks']) and r['expected']==b['cases'][key]['expected'],key)
    a,x=r['actual'],r['expected']
    require(a['remote']==dict(rows=1,active=x['active']) and not a['wrong'],key)
    require((a['local']==x['local'] or x['local']=='recoverable' and a['snap']) and
            (a['local']!='purged' or a['snap'] and a['purges']==1),key)
require(sum(v['ok'] for v in b['cases'].values())==17 and b['cases']['unlink']['actual']['local']=='purged','baseline')
require(len(log('ack.log'))>=18 and len([x for x in log('ack.log') if x.startswith(b'FAIL ') and b'offline-only' in x])==1,'prior contract')
for n,count in [('newack.log',18),('trial.log',26)]:
    require(len(log(n))==count and all(x.startswith(b'PASS ') for x in log(n)),n)
for n in ('export.log','pin.log'):require(raw('evidence/'+n).strip().endswith(b'OK'),n)
for n,size,channel in [('boundary.log',12,'trial'),('ui.log',7,'release'),('tabs.log',4,'release')]:
    d=data(n)
    require(d['sha256']==m[channel] and len(d['checks'])==size and passed(d['checks']),n)
d=data('snapshot.log')
require(d['app']==m['release'] and d['late']['remote']['active']==1 and passed(d['checks']),'snapshot')
d=data('recovery.json')
require(d['build']==m['release'] and len(d['cases'])==16 and all(v['ok'] and passed(v['checks']) for v in d['cases'].values()),'recovery')
d=log('reconcile.log')
require(len(d)==11 and json.loads(d[0])==dict(app=m['release'],gas=m['gas']) and all(json.loads(l)['ok'] for l in d[1:]),'reconcile')
d=data('gas.json')
require(len(d)==12 and all(v['pass'] for v in d),'gas mock')
summary={}
for s in m['shards']:
    require(files['evidence/'+s['name']]==s['public'] and s['release']==m['release'],'G input')
    for k,v in data(s['name']).items():
        require(k not in summary and passed(v['checks']),k)
        summary[k]=v['ok']
require(summary==data('summary.json')=={f'G{i:02}':True for i in range(1,22)},'G01-G21')
d=data('protocol.json')
require(d['gas']==m['gas'] and len(d['checks'])==7 and passed(d['checks']),'book binding')
ci=data('ci.json')
require(ci['head_sha']==m['commit'] and ci['id']==50543677355 and ci['status']=='completed','CI identity')
print('CI recorded result:',ci['conclusion'])
print('Local evidence consistent. Explicit historical failures retained.')
if args.repo:
    def git(*a):return subprocess.check_output(['git','-C',str(args.repo),*a])
    c=m['commit']
    require(git('rev-parse',c+'^').decode().strip()==m['parent'],'parent')
    require(git('rev-parse',c+'^{tree}').decode().strip()==m['tree'],'tree')
    require(git('diff','--binary',m['parent'],c)==raw('changes.patch'),'patch')
    require(sha(git('show',m['parent']+':tests/test_delete_ack.py'))==m['runs']['ack.log']['script'],'old test')
    require(sha(git('show',m['parent']+':'+m['assessment']))==m['before'],'prior assessment')
    with tempfile.TemporaryDirectory() as tmp:
        for f,want in {**m['inputs'],m['assessment']:m['after']}.items():
            value=git('show',c+':'+f)
            require(sha(value)==want,f)
            dest=(Path(tmp)/f).resolve()
            require(Path(tmp).resolve() in dest.parents,f)
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(value)
        for ch in ['trial','release']:
            env=dict(os.environ,AR_CHANNEL=ch)
            env.pop('AR_APP1',None)
            subprocess.run([sys.executable,'-B','App2/source/build.py'],cwd=tmp,env=env,check=True)
            dist=Path(tmp)/'App2/source'/('dist' if ch=='release' else 'dist-trial')
            require(sha(next(dist.glob('AR-*.html')).read_bytes())==m[ch],ch)
    print('Git tree, sources, patch, App1 and both rebuilt HTML files matched.')

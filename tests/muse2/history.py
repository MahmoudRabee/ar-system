"""Run only selected generated scenarios. Publish labels, never payloads."""
import os,sys,json,subprocess,tempfile,shutil,re
from pathlib import Path
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    (root/'site/app2').mkdir(parents=True)
    shutil.copyfile('App2/source/dist/AR-Session-Tracker.html',root/'site/app2/index.html')
    for src,dst in [('tests/lab/harness','harness'),('tests/lab/fonts','fonts'),('App3/apps-script-c3','gas'),('App3/apps-script-1.0.0','gas-s1'),('App3/apps-script-c3','gas-s3')]:
        shutil.copytree(src,root/dst)
    for n in ('profiles','out','data'):
        (root/n).mkdir()
    env=dict(os.environ,AR_LAB=td,AR_TRIAL=str(Path('site/index.html').resolve()),AR_V140='',V141_OLDFILES='')
    for suite,ids in [('c3','C05 C06 C16 C18 C21'),('v141','D1b D4d')]:
        ids=os.environ.get('ONLY',ids)
        if ids[0]!=('C' if suite=='c3' else 'D'): continue
        p=subprocess.run([sys.executable,'-B',f'tests/{suite}/test_{suite}.py',*ids.split()],env=env,capture_output=True,timeout=800)
        f=root/f'out/results-{suite}.json'
        cases=json.loads(f.read_text()) if f.exists() else {}
        for name in ids.split():
            r=cases.get(name,{})
            status='NOT_RUN' if not r else 'SKIP' if 'skipped' in r else 'ERROR' if 'error' in r else 'PASS' if r.get('ok',r.get('passed')) is True else 'UNMET'
            where=re.findall(r'line (\d+), in (\w+)',r.get('trace',''))[:4]
            print('HIST',name,status,where,flush=True)
            for field in ('late_request_wrote','stored_before_error','accepted','sessions_at_snapshot','after_extra_session','after_restore','fixed','defect'):
                if type(r.get(field)) in (int,bool): print('DETAIL',name,field,r[field])
            for field in ('inv','on_old_sheet','after_upgrade','inv_final'):
                item=r.get(field,{})
                if 'sheet_rows' in item: print('DETAIL',name,'rows',int(item['sheet_rows']),'violations',len(item.get('viol',[])))
                for v in [item,*item.get('dev',{}).values()]:
                    if v.get('st') in ('delivered','pending','unconfirmed','diverged','rejected'): print('DETAIL',name,field,v['st'])
            print('DETAIL',name,'timeout','TimeoutError' in r.get('error',''))
        if p.returncode or not all(k in cases for k in ids.split()):
            print('INCOMPLETE',suite,p.returncode,re.findall(rb'line (\d+), in (\w+)',p.stderr)[:4])
            sys.exit(1)

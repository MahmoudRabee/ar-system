"""Run from repository root with python -B tests/test_integrity4.py APP.html OUTPUT.json.
Synthetic Chrome/IndexedDB clients and an isolated Apps Script emulator per case.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from playwright.sync_api import sync_playwright
from observe_sync import NODE

# Check content in the independent Sheet, not only echoed acknowledgements.
LAB = NODE.replace("rows:rows.length,", """rows:rows.length,
  history:(sheetDump(ctx)['تاريخ المراجعات']||[]).slice(1).map(r=>r.includes('winner')?'winner':r.includes('original')?'original':'other'),
  notes:['original','local','winner','tab-edit'].filter(n=>rows.some(r=>r.includes(n))),""").replace(
    "if(line==='null'){", """if(line==='"manual"'){
      const sh=ctx.__state.ss.getSheetByName('الجلسات');
      sh.getRange(2,sh.dump()[1].indexOf('محذوفة')+1).setValue('نشطة');
      console.log('true');return;
    } if(line==='null'){""")
CASES = ("two-stale-devices", "missing-base", "same-time", "before-delete",
         "during-delete", "late-edit", "lost-retry", "restart", "stale-proof",
         "offline", "conflict-reload", "two-tabs", "resolve", "resolve-stale", "manual", "manual-after-read")

SETUP = """async ([code,mode,first])=>{
 const {Repo:R,Sync:S,DB,U}=ARST,id='case-session',childId='case-child';
 clearTimeout(S.timer); S.kick=()=>{};
 const info=S.decode(code);
 const t=window.test4={id,R,S,DB,mode,log:[],faults:0,offline:false};
 t.get=()=>DB.get('sessions',id);
 t.sync=()=>S.run(true);
 t.mark=()=>R.setDeleted('sessions',id,true,'session');
 t.edit=async(notes='local',cur)=>{cur=cur||await R.session(id);
   return R.saveSession({...cur,notes},{expectRev:cur._rev})};
 t.other=async(patch={},device='second')=>{
   const p={...t.original,rev:2,notes:'winner',base:t.initial,...patch};
   const body=await S.body('sessions',[p]);
   body.device.id=device;body.requireDestination=t.destination;
   const res=await mockPost(body);
   if(!res.ok||!res.acks?.length)throw Error('no remote acknowledgement');
   const a=res.acks[0];t.log.push(device+'-'+a.status);return a
 };
 t.win=async()=>{const a=await t.other();
   if(a.status!=='updated'||!a.version||a.version===t.initial)throw Error('remote setup failed');
   t.winner=a.version};
 S.transport={post:async(url,body)=>{
   if(url!==info.url)throw Error('unexpected destination');
   if(t.offline){t.faults++;throw Error('offline')}
   const p=body.sessions?.[0];
   if(p?.del&&mode==='during-delete'&&!t.faults){await t.win();t.faults++}
   const res=await mockPost(body);
   if(p){
     const a=res.acks?.[0];t.log.push(a?.status||'no-ack');
     if(a?.status==='inserted'){t.original=structuredClone(p);t.initial=a.version;t.destination=res.destination}
     if(p.del)t.tomb=a?.version;
     if((a?.status==='updated'&&['lost-retry','restart'].includes(mode))||
        (mode==='lost-retry'&&a?.status==='same'&&t.faults<3)){
       t.faults++;
       if(mode==='restart')return new Promise(()=>{});
       throw Error('dropped after commit')
     }
   }
   if(t.purging&&body.kind==='ping'&&mode==='late-edit'&&!t.faults){
     t.faults++;t.late=(await t.other({rev:9,base:t.tomb})).status
   }
   if(t.purging&&body.kind==='ping'&&mode==='manual-after-read'&&!t.faults){
     await mockPost('manual');t.faults++
   }
   return res
 }};
 if(first){
   await S.pair(info);
   await R.saveChild({id:childId,name:'Synthetic'},{isNew:true});
   await R.saveSession({id,childId,nonce:'fixture',date:U.today(),notes:'original',activities:[]},{isNew:true});
   await t.sync();
   if(!t.initial||!t.destination||S.stateOf(id,1)!=='delivered')throw Error('missing initial receipt')
 }
}"""

ACTION = """async final=>{
 const t=test4,{R,S,id,mode}=t;
 const checks={};
 if(final)await t.sync();
 else if(mode==='two-stale-devices'){
   await t.win();
   for(const dev of ['first','third']){
     const a=await t.other({rev:99,notes:'local'},dev);
     checks[dev]=a.status==='conflict'
   }
 }else if(mode==='missing-base'){
   for(const base of [undefined,'']){
     const a=await t.other({base,rev:99});checks[base===undefined?'absent':'empty']=a.status==='conflict'
   }
 }else if(mode==='same-time'){
   const a=await t.other({rev:1});checks.mismatch=a.match===false&&a.status==='same'
 }else if(['before-delete','during-delete','late-edit','stale-proof','manual','manual-after-read'].includes(mode)){
   if(mode==='before-delete')await t.win();
   await t.mark();await t.sync();
   if(mode==='manual')checks.injected=await mockPost('manual');
   if(mode==='stale-proof'){
     const a=await t.DB.get('sync',id);a.deleteAck.digest='0'.repeat(64);await S.record([a])
   }
   t.purging=true;let blocked=false;
   try{await R.purge('sessions',id,'session')}catch(e){blocked=true}
   const row=await t.get();
   if(mode==='manual-after-read'){
     checks.injected=t.faults===1;
     checks.alert=!!(await t.DB.get('meta','late:'+id))?.v.unresolved;
     checks.honest=!S.allDelivered()&&!S.healthy();
     checks.snapshot=(await t.DB.getAll('snapshots')).some(s=>s.p?.data?.sessions?.some(x=>x.id===id&&x.p.notes==='original'));
   }else if(mode==='late-edit'){
     checks.injected=t.faults===1&&['rejected','conflict'].includes(t.late);
     checks.recoverable=!!row?.del||(await t.DB.getAll('snapshots')).some(s=>s.p?.data?.sessions?.some(x=>x.id===id&&x.p.notes==='original'))
   }else{
     checks.held=blocked&&!!row?.del&&row.p.notes==='original';
     if(mode==='during-delete')checks.injected=t.faults===1;
     if(!['manual','stale-proof'].includes(mode))checks.unresolved=S.stateOf(id,row?.rev)==='diverged'
   }
 }else if(mode==='two-tabs'){
   let blocked=false;
   try{await t.edit('local',window.openForm)}catch(e){blocked=true}
   checks.staleForm=blocked;
   await t.sync();checks.local=(await t.get()).p.notes==='tab-edit'
 }else{
   await t.edit();
   if(mode==='offline'){
     t.offline=true;await t.sync();t.offline=false;
     checks.disconnected=t.faults>0&&S.stateOf(id,2)!=='delivered'
   }
   if(['offline','conflict-reload','resolve','resolve-stale'].includes(mode))await t.win();
   await t.sync();
   if(mode.startsWith('resolve')){
     checks.detected=S.stateOf(id,2)==='diverged'&&(await t.get()).p.notes==='local';
     if(mode==='resolve-stale'){
       const next=await t.other({base:t.winner,rev:3,notes:'tab-edit'});
       checks.changed=next.status==='updated'
     }
     checks.bound=await S.force(id,'stale')===false;
     checks.authorized=await S.force(id,t.winner)===true;
     await t.sync()
   }
   if(['restart','lost-retry'].includes(mode)){
     checks.interrupted=t.faults===1&&S.stateOf(id,2)!=='delivered'&&(await mockPost(null)).notes[0]==='local';
     if(mode==='lost-retry'){
       for(let i=0;i<3;i++)await t.sync();
       checks.retries=t.faults===3&&t.log.filter(x=>x==='same').length===3
     }
   }
 }
 const row=await t.get(),state=row&&S.stateOf(id,row.rev);
 if(['offline','conflict-reload'].includes(mode))checks.preserved=row?.p.notes==='local'&&state==='diverged';
 if(final||mode==='lost-retry'){
   if(mode!=='conflict-reload')checks.recovered=state==='delivered'&&row?.p.notes==='local'&&t.log.includes('same')
 }
 const remote=await mockPost(null);
 if(mode.startsWith('resolve')){
   checks.recovery=row?.p.notes==='local'&&state===(mode==='resolve'?'delivered':'diverged');
   checks.history=remote.history.join()==='original,winner'
 }
 if(['restart','lost-retry'].includes(mode))checks.once=remote.history.join()==='original';
 const deleted=['late-edit','stale-proof'].includes(mode);
 const want=['lost-retry','restart','resolve'].includes(mode)?'local':['two-tabs','resolve-stale'].includes(mode)?'tab-edit':
   ['manual','manual-after-read','missing-base','same-time'].includes(mode)?'original':'winner';
 checks.remote=remote.rows===1&&remote.active===Number(!deleted)&&(deleted||remote.notes.join()===want);
 return {checks,remote,state,log:t.log,faults:t.faults}
}"""


def run(browser, html, mode):
    ctx = browser.new_context(service_workers="block")
    url = "http://127.0.0.1:8897/"
    ctx.route("**/*", lambda route: route.fulfill(body=html, content_type="text/html; charset=utf-8")
              if route.request.url == url else route.abort())
    with subprocess.Popen(["node", "-e", LAB], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, encoding="utf8") as proc:
        try:
            code = json.loads(proc.stdout.readline())

            def post(data):
                proc.stdin.write(json.dumps(data)+"\n")
                proc.stdin.flush()
                return json.loads(proc.stdout.readline())

            ctx.expose_function("mockPost", post)

            def load(page, first=False):
                page.goto(url) if first or page.url == "about:blank" else page.reload()
                page.wait_for_function("()=>window.ARST?.Sync.ready && document.querySelector('#view')?.textContent.trim()")
                page.evaluate(SETUP, [code, mode, first])

            page = ctx.new_page()
            load(page, True)
            if mode == "two-tabs":
                other = ctx.new_page()
                load(other)
                other.evaluate("async()=>{window.openForm=await test4.R.session(test4.id)}")
                page.evaluate("async()=>{await test4.edit('tab-edit');await test4.sync()}")
                page = other
            if mode == "restart":
                # Abandon the page with the committed write still awaiting a response.
                page.evaluate("async()=>{await test4.edit();void test4.sync()}")
                page.wait_for_function("()=>test4.faults===1", timeout=5000)
                stages = [page.evaluate("""async()=>({
                  checks:{interrupted:test4.S.stateOf(test4.id,2)!=='delivered'&&
                    (await mockPost(null)).notes.join()==='local'},log:test4.log})""")]
            else:
                stages = [page.evaluate(ACTION, False)]
            if mode in ("restart", "conflict-reload"):
                load(page)
                stages.append(page.evaluate(ACTION, True))
            return dict(ok=all(all(s["checks"].values()) for s in stages), stages=stages)
        finally:
            proc.terminate()
            ctx.close()


if __name__ == "__main__":
    html = Path(sys.argv[1]).read_bytes()
    out = Path(sys.argv[2])
    cases = {}
    result = dict(app=hashlib.sha256(html).hexdigest(), cases=cases,
                  gas=hashlib.sha256(Path("App3/apps-script-c3/Code.gs").read_bytes()).hexdigest())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        result["chrome"] = browser.version
        for mode in CASES:
            try:
                cases[mode] = run(browser, html, mode)
            except Exception as exc:
                cases[mode] = dict(ok=False, error=str(exc).splitlines()[0][:150])
            out.write_text(json.dumps(result, indent=2), encoding="utf8")
            print(mode, cases[mode]["ok"], cases[mode].get("error", ""), flush=True)
        browser.close()
    sys.exit(int(not all(row["ok"] for row in cases.values())))

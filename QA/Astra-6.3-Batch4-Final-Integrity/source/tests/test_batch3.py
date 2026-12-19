"""Batch 3 P0, isolated Chrome and local Apps Script emulator only.
python -B tests/test_batch3.py FILE.html OUTPUT.json [case ...]
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from playwright.sync_api import sync_playwright
from observe_sync import NODE

# Each tuple is (action, expected local result, expected active rows on A).
# Held = available in trash. Purged = recoverable via snapshot, one audit event.
CASES = {
    "clear": ("clear sync cache and delete before transfer", "held", 1),
    "unlink": ("clear sync cache, unpair, delete and purge", "held", 1),
    "trash-unlink": ("unpair while in trash", "held", 1),
    "empty-origin": ("erase route and sync, unpair and delete", "held", 1),
    "corrupt": ("damage receipt, unpair, delete", "held", 1),
    "reopen": ("clear sync cache, unpair, reload and delete", "held", 1),
    "switch": ("switch URL after confirmation", "held", 0),
    "reroute": ("clear sync cache, pair B before delete, attempt transfer", "held", 1),
    "lost": ("original sheet has no matching row on verification", "held", 0),
    "nonce": ("replay a response to a different challenge", "held", 0),
    "book": ("same deployment URL now points at another sheet", "held", 0),
    "pin-lost": ("clear route and sync active row again, then try deletion", "held", 1),
    "unavailable": ("verification network failure", "held", 0),
    "old": ("verification without receipt metadata", "held", 0),
    "retry": ("three offline verification failures, restore network", "purged", 0),
    "child": ("purge parent of pending session", "held", 1),
    "draft": ("purge parent with existing draft despite session delivery", "held", 0),
    "late-edit": ("remote revision rejected after verify read", "purged", 0),
    "changed": ("change local content without revision bump", "held", 0),
    "late-response": ("unpair during verification round trip", "held", 0),
    "duplicate": ("send identical deletion twice after losing first reply", "purged", 0),
    "concurrent": ("race two local purge requests", "purged", 0),
    "clock": ("advance client clock one day with remote row still active", "held", 1),
    "backup": ("merge trash backup after blocked purge", "held", 1),
    "undo": ("restore from trash after blocked purge", "active", 1),
    "replay": ("replay old receipt after undo and second delete", "held", 0),
    "foreign": ("substitute foreign scope on proof", "held", 0),
    "incomplete": ("remove digest from proof", "held", 0),
    "restart": ("lose cache and pairing, trash, reload, restore original route and retry", "purged", 0),
    "archive": ("hold pending record, send and attempt purge", "archive", 1),
    "resume": ("hold, skip transmission then resume with original destination", "purged", 0),
    "archive-reopen": ("hold and reload, attempt transfer and purge", "archive", 1),
}

SCRIPT = """async ([code,mode,stage])=>{
 const {Repo:R,Sync:S,DB,U,Backup:B}=ARST;
 S.kick=()=>{};
 const info=S.decode(code),id='p0-session',childId='p0-child';
 const get=()=>DB.get('sessions',id);
 const mark=del=>R.setDeleted('sessions',id,del,'session');
 const clear=()=>DB.tx(['sync'],'readwrite',s=>s.sync.clear());
 const child=['child','draft'].includes(mode);
 let verifying=false, posts=0, wrong=0, checks=0, fails=0, attempts=0, blocked=0, faults=0;
 const purge=async()=>{
   attempts++;
   try{if(child)await R.purgeChild(childId);else await R.purge('sessions',id,'session')}
   catch(e){blocked++;return false}
   return true
 };
 S.transport={post:async(url,body)=>{
   if(url!==info.url){wrong++;throw Error('wrong destination')}
   const reply=await window.mockPost(body);
   if(body.sessions.some(x=>x.del)){
     posts++;
     if(mode==='duplicate'&&posts===1){faults++;throw Error('lost response')}
   }
   if(verifying && body.kind==='ping'){
     checks++;
     if(mode==='nonce'){reply.challenge='prior';faults++}
     if(mode==='book'){reply.destination='0'.repeat(64);faults++}
     if(mode==='unavailable'||mode==='retry'&&fails++<3){faults++;throw Error('offline')}
     if(mode==='old'){delete reply.checks;faults++}
     if(mode==='lost'){reply.checks=[{id,have:0,match:false,stored:null}];faults++}
     if(mode==='late-response'){await S.unpair();faults++}
     if(mode==='late-edit'&&!faults){
       const row={...await S.payload(id),del:0,rev:3,notes:'synthetic remote edit'};
       const data=await S.body('sessions',[row]);
       data.device.id='other-device';
       const rejected=await window.mockPost(data);
       if(rejected.acks[0]?.status!=="conflict")throw Error("resurrection accepted");
       faults++
     }
   }
   return reply
 }};
 if(stage===0){
   await S.pair(info);
   await R.saveChild({id:childId,name:'Synthetic fixture'},{isNew:true});
   await R.saveSession({id,childId,activities:[],nonce:'synthetic',date:U.today(),notes:'fixture'},{isNew:true});
   await S.run(true);
   const before=await window.mockPost(null);
   if(before.active!==1||before.rows!==1||!(await get()))throw Error('setup');
   if(['clear','unlink','empty-origin','reopen','restart','reroute'].includes(mode))await clear();
   if(mode==='empty-origin')await DB.tx(['meta'],'readwrite',s=>s.meta.delete('route:'+id));
   if(mode==='corrupt')await DB.tx(['sync'],'readwrite',s=>s.sync.put({id,u:'',rev:'bad'}));
   if(['unlink','empty-origin','corrupt','reopen','restart','reroute'].includes(mode))await S.unpair();
   if(mode==='pin-lost'){
     await clear();
     await DB.tx(['meta'],'readwrite',s=>s.meta.delete('route:'+id));
     await S.run(true)
   }
   if(mode==='reroute')await S.pair({...info,url:info.url+'changed'});
   if(mode!=='reopen')await mark(true);
   if(mode==='archive-reopen')await R.holdDelete(id,true);
   if(['reopen','restart','archive-reopen'].includes(mode))return {reload:true};
 }else if(mode==='reopen')await mark(true);
 else if(mode==='restart')await S.pair(info);
 if(mode==='trash-unlink')await S.unpair();
 if(child)await R.setDeleted('children',childId,true,'child');
 if(mode==='draft')await DB.tx(['drafts'],'readwrite',s=>s.drafts.put({key:'pending-draft',childId}));
 if(mode==='clock'){const now=Date.now;Date.now=()=>now()+86400000}
 if(['archive','resume'].includes(mode)){
   await R.holdDelete(id,true);
   await S.run(true);
   if(posts||!(await get()).deleteHold)throw Error('archive failed');
   if(mode==='resume')await R.holdDelete(id,false)
 }
 if(!['clear','unlink','empty-origin','corrupt','reopen','trash-unlink','child','backup','undo','clock'].includes(mode))await S.run(true);
 if(mode==='duplicate')await S.run(true);
 if(mode==='switch'){await S.unpair();await S.pair({...info,url:info.url+'changed'})}
 if(mode==='changed'){
   const row=await get();row.p.notes='new';
   await DB.tx(['sessions'],'readwrite',s=>s.sessions.put(row))
 }
 if(['replay','foreign','incomplete'].includes(mode)){
   const ack=await DB.get('sync',id);
   if(mode==='replay'){await mark(false);await mark(true)}
   if(mode==='foreign')ack.deleteAck.u='foreign';
   if(mode==='incomplete')delete ack.deleteAck.digest;
   await S.record([ack])
 }
 verifying=true;
 if(mode==='retry')for(let i=0;i<3;i++)if(await purge()||!(await get()))throw Error('early purge');
 if(mode==='concurrent')await Promise.all([purge(),purge()]);
 else await purge();
 if(mode==='undo')await mark(false);
 if(mode==='backup'){
   const file=await B.fileBody();
   const preview=await B.preview(file,'merge',null,'synthetic');
   await B.restore(file,'merge',null,null,{preview})
 }
 const row=await get(),local=!row?'purged':!row.del?'active':row.deleteHold?'archive':'held';
 const snap=(await DB.getAll('snapshots')).some(x=>x.p?.data?.sessions?.some(r=>r.id===id&&r.del&&r.p.notes==='fixture'));
 const log=(await DB.getAll('audit')).filter(x=>x.entityId===(child?childId:id));
 return {local,snap,attempts,blocked,posts,wrong,checks,faults,
   purges:log.filter(x=>x.action==='purge').length,
   child:!!await DB.get('children',childId),draft:!!await DB.get('drafts','pending-draft'),
   remote:await window.mockPost(null)}
}"""

def run(browser, html, mode):
    ctx = browser.new_context(service_workers="block")
    url = "http://127.0.0.1:8897/"
    with subprocess.Popen(["node", "-e", NODE], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          encoding="utf8") as proc:
        try:
            code = json.loads(proc.stdout.readline())

            def post(data):
                proc.stdin.write(json.dumps(data)+"\n")
                proc.stdin.flush()
                return json.loads(proc.stdout.readline())

            page = ctx.new_page()
            page.expose_function("mockPost", post)
            ctx.route("**/*", lambda r: r.fulfill(body=html, content_type="text/html; charset=utf-8")
                      if r.request.url == url else r.abort())
            for stage in (0, 1):
                if stage:
                    page.reload()
                else:
                    page.goto(url)
                page.wait_for_function("()=>window.ARST && document.querySelector('#view')?.textContent.trim()")
                result = page.evaluate(SCRIPT, [code, mode, stage])
                if not result.get("reload"):
                    return result
            raise RuntimeError("reload loop")
        finally:
            proc.terminate()
            ctx.close()


def assess(mode, r, local, active):
    success = local == "purged"
    checks = dict(
        remote=r["remote"] == {"rows": 1, "active": active},
        child=r["child"] and (mode != "draft" or r["draft"]),
        destination=r["wrong"] == 0,
        local=r["local"] == local,
        count=r["purges"] == int(success),
        gate=r["attempts"]-r["blocked"] == int(success),
    )
    if local == "recoverable":
        checks.update(local=r["local"] == "held" or r["local"] == "purged" and r["snap"],
                      count=r["purges"] == int(r["local"] == "purged"),
                      gate=r["attempts"] == 1)
    if success:
        checks.update(retained=r["snap"], verified=r["checks"] >= 1)
    if mode in ("nonce","book","lost","unavailable","old","late-response","duplicate","late-edit","retry"):
        checks["injected"] = r["faults"] == (3 if mode == "retry" else 1)
    if mode == "duplicate":
        checks["repeated"] = r["posts"] == 2
    if mode in ("archive","archive-reopen"):
        checks["unsent"] = r["posts"] == 0
    return checks


if __name__ == "__main__":
    html = Path(sys.argv[1]).read_bytes()
    out = Path(sys.argv[2])
    cases = {}
    result = dict(app=hashlib.sha256(html).hexdigest(),
                  gas=hashlib.sha256(Path("App3/apps-script-c3/Code.gs").read_bytes()).hexdigest(),
                  cases=cases)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        result["chrome"] = browser.version
        for mode in sys.argv[3:] or CASES:
            action, local, active = CASES[mode]
            record = dict(before="one local session and one active row on mock A", action=action,
                          expected=dict(local=local, active=active, rows=1))
            try:
                actual = run(browser, html, mode)
                checks = assess(mode, actual, local, active)
                record.update(actual=actual, checks=checks, ok=all(checks.values()))
            except Exception as exc:
                record.update(ok=False, error=type(exc).__name__)
            cases[mode] = record
            out.write_text(json.dumps(result, indent=2), encoding="utf8")
            print(mode, record["ok"], record.get("error",""), flush=True)
        browser.close()
    sys.exit(int(not all(row["ok"] for row in cases.values())))

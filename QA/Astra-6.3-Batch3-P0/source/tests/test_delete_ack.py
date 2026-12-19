"""Deletion contract in a disposable profile with the local C3 emulator."""
from pathlib import Path
import sys
import json
from playwright.sync_api import sync_playwright
from observe_sync import observe

CONTRACT = """async ([code,mode])=>{
 const {Repo:R,DB,Sync:S,Meta:M,U}=ARST;
 S.kick=()=>{};
 const linked=mode!=='offline-only';
 if(linked)await S.pair(S.decode(code));
 S.transport={post:(_,body)=>window.mockPost(body)};
 const id='test-session',childId='ar:test:child';
 const purge=()=>R.purge('sessions',id,'session');
 await R.saveChild({id:childId,name:'اختبار وهمي'},{isNew:true});
 await R.saveSession({id,childId,nonce:'unique',date:U.today(),activities:[]},{isNew:true});
 if(linked&&mode!=='unlink-before-send'){
   await S.run(true);
   if((await window.mockPost(null)).active!==1)throw Error('fixture missing');
 }
 if(mode!=='child-active')await R.setDeleted('sessions',id,true,'session');
 if(mode.startsWith('child'))await R.setDeleted('children',childId,true,'child');
 if(['confirmed','child-confirmed','child-race','restore-again','scope-change','diverged','unpaired'].includes(mode)){
    await S.run(true);
    if((await window.mockPost(null)).active!==0)throw Error('mock deletion missing');
 }
 if(mode==='scope-change'){
   const cfg=S.cfg();
   await M.set('sync',{...cfg,url:cfg.url+'changed'});
 }
 if(mode==='diverged'){
   const ack=await DB.get('sync',id);await S.record([{...ack,div:1}]);
 }
 if(mode==='restore-again'){
    await R.setDeleted('sessions',id,false,'session');
    await R.setDeleted('sessions',id,true,'session');
 }
 if(mode==='unpaired'||mode==='unlink-pending'||mode==='unlink-before-send')await S.unpair();
 if(['same','rejected','wrong-rev','unknown','negative-match'].includes(mode)){
   S.transport={post:async(_,body)=>({ok:true,acks:body.sessions.map(p=>({
     id:p.id,rev:mode==='wrong-rev'?42:p.rev,status:['negative-match','wrong-rev'].includes(mode)?'updated':mode,
     match:mode!=='negative-match',serverRev:p.rev
   }))})};
   await S.run(true);
 }
 if(mode==='child-race')S.transport={post:async(_,body)=>{
   const reply=await window.mockPost(body);
   await DB.tx(['drafts'],'readwrite',s=>s.drafts.put({key:'late',childId}));
   return reply
 }};
 let error='';
 try{if(mode.startsWith('child'))await R.purgeChild(childId);else await purge()}
 catch(e){error=e.code||e.message}
 const child=!!await DB.get('children',childId),rec=await DB.get('sessions',id);
 let undo=false;
 if(mode==='pending'&&rec){
    await R.setDeleted('sessions',id,false,'session');
    undo=!(await DB.get('sessions',id)).del;
 }
 return {mode,error,reported:S.stateOf(id,2),kept:!!rec,child,undo};
}"""

if __name__ == "__main__":
    data=Path(sys.argv[1]).read_bytes()
    failed=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome")
        for case in sys.argv[2:] or ("pending","confirmed","restore-again","scope-change","diverged","same",
                     "rejected","wrong-rev","unknown","offline-only","unpaired","unlink-pending",
                     "child-race","child-pending","child-active","child-confirmed","unlink-before-send","negative-match"):
            r=observe(browser,data,case,CONTRACT)
            # Batch 2 mandates immediate revalidation even after an earlier
            # acknowledgement. "unpaired" cannot pass until the original is linked.
            # Batch 3 requires fresh proof even when an empty history looks offline-only.
            block=case not in ("confirmed","child-confirmed")
            ok=(r["kept"]==block and r["child"]==(case!="child-confirmed")
                and r["error"]==("DELETE_NOT_CONFIRMED" if block else "")
                and (case!="pending" or r["undo"])
                and (case not in ("wrong-rev","negative-match","same") or r["reported"]!="delivered"))
            print("PASS" if ok else "FAIL",json.dumps(r),flush=True)
            if not ok:
                failed.append(case)
        browser.close()
    if failed:
        sys.exit(str(failed))

"""P1 recovery contract. Synthetic data, fresh Chrome storage and no external traffic.
Run: python tests/test_batch2_recovery.py FILE.html OUTPUT.json [case ...]
"""
import hashlib
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright


CASES = {
    "require": ("replace without preview", "PREVIEW_REQUIRED, unchanged"),
    "snapshot": ("force null safety snapshot", "SNAPSHOT_FAILED, unchanged"),
    "readback": ("return nonexistent snapshot id", "SNAPSHOT_FAILED, unchanged"),
    "quota": ("throw QuotaExceededError at snapshot write", "SNAPSHOT_FAILED, unchanged"),
    "wipe": ("force snapshot failure before wipe", "SNAPSHOT_FAILED, unchanged"),
    "race": ("other IndexedDB connection edits session after snapshot", "PREVIEW_STALE, preserve edit"),
    "wipe-safe": ("wipe with local-only safety copy", "WIPE_REQUIRES_EXTERNAL, unchanged"),
    "stale": ("modify stored session content with same timestamp after preview", "PREVIEW_STALE, preserve edit"),
    "file": ("swap valid input after preview", "PREVIEW_STALE, unchanged"),
    "linked": ("omit session after actual write on local C3 mock", "visible source and state, LINKED_REMOVAL, one active sheet row"),
    "replace": ("preview and replace unlinked data", "old session absent, recoverable from snapshot"),
    "plain": ("merge divergent child, plan and session twice", "three quarantined, unchanged live rows, no duplicate"),
    "encrypted": ("merge independently encrypted child, plan and session twice into encrypted DB", "three encrypted conflicts; one live session"),
    "wrong": ("attempt encrypted merge with incorrect password", "no writes and no conflicts"),
    "reload": ("inject stats index failure after successful merge write", "explicit RELOAD_FAILED with committed flag"),
    "large": ("merge 500 different sessions then repeat", "501 unique sessions and no quarantine"),
}
JS = """async ([code,mode])=>{
 const {Backup:B,Repo:R,DB,Store,Codec:C,Sec,Sync:S,U}=ARST;
 S.kick=()=>{};
 const key=crypto.randomUUID(), ask=async()=>mode==="wrong"?"":key;
 const childId="qa-fake", session={id:"qa-session",childId,nonce:"qa",date:U.today(),activities:[],notes:"original"};
 const enc=mode==="encrypted"||mode==="wrong";
 if(enc)await Sec.migrate({enabled:true,pass:crypto.randomUUID()});
 const empty=await B.fileBody();
 await R.saveChild({id:childId,name:"Synthetic fixture"},{isNew:true});
 await R.addPlanVersion(childId,{id:"qa-plan",domain:"generic",title:"fixture",goals:[],activities:[]},{});
 await R.saveSession(session,{isNew:true});
 const get=()=>DB.get("sessions",session.id);
 const snap=async()=>Object.fromEntries(await Promise.all(["children","sessions","plans","audit"].map(async n=>[n,await DB.getAll(n)])));
 const q=async()=>typeof B.quarantine==="function"?await B.quarantine():[];
 const merging=["plain","encrypted","wrong","large","reload"].includes(mode);
 const strategy=merging?"merge":"replace";
 const file=merging?await B.fileBody():empty;
 if(mode==="linked"){
    await S.pair(S.decode(code));
    S.transport={post:(_,body)=>window.mockPost(body)};
    await S.run(true);
    if((await window.mockPost(null)).active!==1||!S.allDelivered())throw Error("FixtureDelivery");
 }
 if(merging){
   const d=file.data;
   if(mode==="large"||mode==="reload"){
      const row=d.sessions[0];
      d.sessions=Array.from({length:mode==="large"?500:1},(_,i)=>{
        const id="extra-"+i;
        return {...row,id,nonce:id,p:{...row.p,id,nonce:id}};
      });
   }else{
     const salt=C.newSalt();
     d.audit=[];
     for(const [n,k] of [["children","name"],["plans","title"],["sessions","notes"]]){
       const r=d[n][0], p=await C.dec(r.p);
       p[k]="incoming-"+n;
       r.p=enc?await C.encWith(p,key,salt):p;
     }
     if(enc)file.crypto={salt};
   }
   file.counts.sessions=d.sessions.length;
   await B.seal(file);
 }
 const source="synthetic.arbak", before=await snap();
 let expected=before, preview=null, failure="", committed=false, applied=null;
 const read=()=>B.preview?B.preview(file,strategy,ask,source):null;
 const commit=()=>B.restore(file,strategy,ask,null,{preview});
 let quotaSeen=false;
 try{
   if(mode!=="require"&&!mode.startsWith("wipe"))preview=await read();
   if(mode==="file"){
     file.data.children=structuredClone(before.children);file.counts.children=1;await B.seal(file);
   }
   if(mode==="stale"){
     const row=await get();row.p.notes="concurrent";
     await Store.commit({puts:[{store:"sessions",rec:row}]});
     expected=await snap();
   }
   if(mode==="race"){
     const take=B.snapshot.bind(B);
     B.snapshot=async(...args)=>{
       const id=await take(...args);
       await new Promise((resolve,reject)=>{
         const op=indexedDB.open(DB.name);
         op.onerror=()=>reject(op.error);
         op.onsuccess=()=>{
           const db=op.result,t=db.transaction('sessions','readwrite');
           const store=t.objectStore('sessions'),q=store.get(session.id);
           q.onsuccess=()=>{const row=q.result;row.p.notes="second";store.put(row)};
           t.oncomplete=()=>{db.close();resolve()};
           t.onabort=()=>{db.close();reject(t.error)};
         };
       });
       expected=await snap();
       return id;
     };
   }
   if(mode==="snapshot"||mode==="wipe")B.snapshot=async()=>null;
   if(mode==="readback")B.snapshot=async()=>"fake-missing";
   if(mode==="quota"){
     for(const method of ["put","add"]){
       const old=IDBObjectStore.prototype[method];
       IDBObjectStore.prototype[method]=function(...args){
         if(this.name==="snapshots"){
            quotaSeen=true;
            throw new DOMException("Synthetic quota","QuotaExceededError")
         }
         return old.apply(this,args)
       }
     }
   }
   if(mode==="reload")R.loadStats=async()=>{throw Error("SyntheticIndexFailure")};
   if(mode.startsWith("wipe"))await B.wipe();else applied=await commit();
 }catch(e){failure=e.code||e.name;committed=!!e.committed}
 const facts={failure,committed,before:before.sessions.length};
 const checks={};
 if(mode==="plain"||mode==="encrypted"||mode==="large"){
   const first=(await q()).map(x=>x.id).sort();
   checks.first=!failure;
   if(!failure){
     preview=await read();await commit();
   }
   const conflicts=await q(), ids=conflicts.map(x=>x.id).sort();
   facts.conflicts=ids.length;
   checks.stable=JSON.stringify(first)===JSON.stringify(ids);
   if(mode==="large"){
     checks.noConflicts=ids.length===0;
     checks.noDuplicates=(await DB.count("sessions"))===501;
   }else{
     checks.quarantine=ids.length===3&&new Set(ids).size===3;
     checks.payloads=["sessions","children","plans"].every(n=>{
       const item=conflicts.find(c=>c.store===n);
       return !!item&&JSON.stringify(item.record).includes("incoming-"+n);
     });
     checks.active=!!(await get())&&(await DB.count("sessions"))===1;
     const after=await snap();
     checks.original=["sessions","children","plans"].every(n=>U.canon(before[n])===U.canon(after[n]));
     checks.visible=(await R.sessions({childId})).length===1&&R.stats.get(childId)?.count===1;
     await S.loadRevs();
     checks.sync=S.tally().total===1;
     if(enc)checks.noPlaintext=!JSON.stringify(after).includes("incoming-");
   }
 }else if(mode==="replace"){
   checks.preview=preview?.removed?.some(x=>x.id===session.id)===true;
   checks.removed=!failure&&!(await get());
   checks.recoverable=!!applied?.safety&&(await DB.get("snapshots",applied.safety))?.p?.data.sessions.length===1;
 }else if(mode==="reload"){
   checks.disclosed=failure==="RELOAD_FAILED"&&committed;
   checks.written=!!await DB.get("sessions","extra-0");
 }else{
   const codes={race:"PREVIEW_STALE","wipe-safe":"WIPE_REQUIRES_EXTERNAL",require:"PREVIEW_REQUIRED",file:"PREVIEW_STALE",stale:"PREVIEW_STALE",linked:"LINKED_REMOVAL"};
   checks.failure=mode==="wrong"?!!failure&&failure!=="TypeError":failure===(codes[mode]||"SNAPSHOT_FAILED");
   checks.unchanged=U.canon(expected)===U.canon(await snap());
   if(mode==="race")checks.changed=expected.sessions[0].p.notes==="second";
   if(mode==="quota")checks.injected=quotaSeen;
   if(mode==="linked"){
      checks.source=preview?.source===source;
      checks.verified=preview?.removed?.some(x=>x.id===session.id&&x.state==="delivered")===true;
      facts.activeSheet=(await window.mockPost(null)).active;
      checks.sheet=facts.activeSheet===1;
   }
 }
 facts.after=await DB.count("sessions");
 return {checks,facts};
}"""


def main():
    from observe_sync import observe
    html = Path(sys.argv[1]).read_bytes()
    out = Path(sys.argv[2])
    rows = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for case in sys.argv[3:] or CASES:
            action, expected = CASES[case]
            try:
                result = observe(browser, html, case, JS)
                result["ok"] = bool(result["checks"]) and all(v is True for v in result["checks"].values())
            except Exception as exc:
                result = {"ok":False, "error":type(exc).__name__}
                print(case, str(exc)[:250], flush=True)
            rows[case] = {"action":action, "expected":expected, **result}
            print(case, json.dumps(result), flush=True)
            out.write_text(json.dumps({"build":hashlib.sha256(html).hexdigest(), "chrome":browser.version,
                                        "cases":rows}, indent=2), encoding="utf8")
        browser.close()
    return 0 if all(r["ok"] for r in rows.values()) else 1


if __name__ == "__main__":
    sys.exit(main())

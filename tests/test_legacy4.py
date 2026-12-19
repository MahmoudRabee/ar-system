"""Synthetic App1 v9.1.0 export shapes in an offline disposable browser."""
import hashlib
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

CASES = """async()=>{
 const {Repo,Importers,ImportApply:I,Backup,DB,Domains}=ARST;
 const results=[],ok=(name,value)=>{if(!value)throw Error(name);results.push(name)};
 const child={id:"ar:test:7",name:"Synthetic"},source={center:{id:"test"}};
 const ex=Domains.byId["sensory-integration"].library.items[0];
 const ref={library:"ar.sensory.exlib",id:ex.id};
 const item={ref,title:ex.title,response:0};
 const l={id:"s",date:"2026-01-01",stage:1,items:[item,item]};
 const read=data=>Importers.read(new File([JSON.stringify(data)],"synthetic.json"));
 const plans=(...rows)=>read({format:"ar.treatment-plans",formatVersion:1,source,
   items:[{child,legacySessions:rows}]});
 const apply=async res=>{
   const rows=await I.analyze(res);
   rows[0].withLegacy=true;
   return I.apply(rows,res)
 };
 const first=await apply(await plans(l,l));
 const id=I.legacyId(child.id,l.id),a=await Repo.session(id);
 ok("duplicate import inserts once",first.legacy===1&&a.activities.length===2);
 ok("original retained",a.source.original.items[0].ref.id===ex.id);
 const hash=s=>Repo.legacyDigest(s),h=await hash(a);
 ok("digest",/^[a-f0-9]{64}$/.test(h));
 const raw={id:"s",d:l.date,stage:1,abs:false,note:"",items:[{e:ex.id,r:0,n:""},{e:ex.id,r:0}]};
 const alt=await read({format:"ar.legacy-sessions",formatVersion:1,source,
   children:[{childId:child.id,name:child.name,sessions:[raw]}]});
 const b=I.legacySession(child.id,alt.items[0].legacy[0],{id:"p",activities:[{id:"different",ref}]},alt.source);
 b.rev=1;ok("App1 formats, optional defaults and local IDs",a.activities[0].k!==b.activities[0].k&&
    b.activities[0].activityId==="different"&&await hash(b)===h);
 ok("repeat import",(await apply(alt)).legacy===0&&!(await Backup.quarantine()).length);
 for(const [name,change] of Object.entries({
   response:x=>x.activities[0].response=2,notes:x=>x.notes="edited",
   multiplicity:x=>x.activities.pop(),library:x=>x.source.original.items[0].ref.library="custom",
   sameTitleDistinctRef:x=>x.source.original.items[0].ref.id=9999,
   stage:x=>x.source.stage=2,child:x=>x.source.childId="other",
   missingRef:x=>delete x.source.original.items[0].ref,
   preBatch4:x=>delete x.source.original,
   normal:x=>x.source.type="local"
 })){const x=structuredClone(a);change(x);ok(name,await hash(x)!==h)}
 const body=await Backup.fileBody(),r=body.data.sessions.find(x=>x.id===id);
 r.p={...b,rev:1,updatedAt:r.upd};r.createdAt=b.createdAt;
 const preview=async()=>Backup.preview(await Backup.seal(body));
 ok("merge equivalent",(await preview()).conflicts===0);
 r.p.activities[1].notes="different";
 ok("merge changed",(await preview()).conflicts===1);
 const changed={...l,items:[item,{...item,response:2}]};
 await apply(await plans(changed,changed));await apply(await plans(changed));
 const held=await Backup.quarantine();
 ok("changed duplicate quarantined once",held.length===1&&held[0].record.p.activities[1].response===3);
 ok("live preserved",await hash(await Repo.session(id))===h);
 const normal={...r,id:"ordinary",nonce:"new",p:{...r.p,id:"ordinary",nonce:"new",source:{type:"local"}}};
 await ARST.Store.commit({puts:[{store:"sessions",rec:normal}]});
 const mixed=await Backup.fileBody();
 const prior=await Backup.preview(mixed);
 mixed.data.sessions.find(x=>x.id==="ordinary").p.activities[0].k="changed";
 ok("mixed backup retains strict ordinary comparison",(await Backup.preview(await Backup.seal(mixed))).conflicts===prior.conflicts+1);
 return results
}"""

if __name__ == "__main__":
    app, output = map(Path, sys.argv[1:])
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(offline=True)
        page.goto(app.resolve().as_uri())
        page.wait_for_function("()=>window.ARST && document.querySelector('#view')?.textContent.trim()")
        passed = page.evaluate(CASES)
        browser.close()
    report = {"sha256": hashlib.sha256(app.read_bytes()).hexdigest(), "passed": passed}
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report)

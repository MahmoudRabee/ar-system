"""Exercise the same legacy import through two client representations and the sheet emulator."""
import hashlib
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from observe_sync import observe

SCENARIO = """async ([code])=>{
 const {Repo:R,Importers,ImportApply:I,DB,Sync:S,Domains,U}=ARST;
 S.kick=()=>{};
 await S.pair(S.decode(code));
 const checks={},statuses=[];
 S.transport={post:async(_,body)=>{
   const r=await window.mockPost(body);
   for(const p of body.sessions){
     checks.noRawProvenance=!JSON.stringify(p).includes('original')&&!!p.legacyKey;
     statuses.push(r.acks[0].status)
   }
   return r
 }};
 const ex=Domains.byId["sensory-integration"].library.items[0];
 const child={id:"ar:test:22",name:"Synthetic"};
 const source={center:{id:"test"}};
 const file={format:"ar.treatment-plans",formatVersion:1,source,items:[{child,legacySessions:[
   {id:'s22',date:'2026-01-01',stage:1,items:[{ref:{library:'ar.sensory.exlib',id:ex.id},title:ex.title,response:0}]}]}]};
 const parsed=await Importers.read(new File([JSON.stringify(file)],"synthetic.json"));
 const rows=await I.analyze(parsed);rows[0].withLegacy=true;await I.apply(rows,parsed);
 const id=I.legacyId(child.id,'s22');
 await S.run(true);checks.created=S.stateOf(id,1)==='delivered';
 const r=await DB.get('sessions',id);
 const reset=async()=>{await DB.tx(['sessions','sync'],'readwrite',s=>{s.sessions.put(r);s.sync.clear()});await S.run(true)};
 r.p.activities[0].k=U.uuid();r.p.activities[0].activityId="local-only";
 r.p.source.importedAt="2099-01-01";r.upd="2099-01-01T00:00:00.000Z";
 await reset();checks.equivalent=S.stateOf(id,1)==='delivered';
 r.p.source.original.items[0].ref.id="other-library-item";
 await reset();checks.conflict=S.stateOf(id,1)==='diverged';
 const remote=await mockPost(null);
 checks.unique=remote.rows===1&&remote.active===1;
 checks.repeats=statuses.join()==="inserted,same,same";
 return {checks,statuses,remote}
}"""

if __name__ == "__main__":
    html=Path(sys.argv[1]).read_bytes()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        result=observe(browser,html,'legacy',SCENARIO)
        browser.close()
    result.update(app=hashlib.sha256(html).hexdigest(),
                  gas=hashlib.sha256(Path('App3/apps-script-c3/Code.gs').read_bytes()).hexdigest())
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2),encoding='utf8')
    print(result)
    sys.exit(int(not all(result["checks"].values())))

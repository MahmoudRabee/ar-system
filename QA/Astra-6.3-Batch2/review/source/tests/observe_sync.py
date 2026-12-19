"""Diagnostic, not an acceptance test. All records and credentials are disposable.
Execute from repository root with a local release-channel file path.
"""
import json
import hashlib
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

NODE = """
const {makeContext,sheetDump}=require('./tests/lab/harness/gas_mock.js');
const ctx=makeContext('App3/apps-script-c3',{execUrl:'https://script.google.com/macros/s/TEST_ONLY_0123456789/exec'});
ctx.setup();
console.log(JSON.stringify(ctx.createPairing({specialist:'اختبار وهمي',centerId:'nextstep'}).code));
require('readline').createInterface({input:process.stdin}).on('line',line=>{
 if(line==='null'){
   const rows=sheetDump(ctx)['الجلسات'].slice(1);
   console.log(JSON.stringify({rows:rows.length,active:rows.filter(r=>r.includes('نشطة')).length}));
 } else console.log(ctx.doPost({postData:{contents:line}}).getContent());
});
"""
SCENARIO = """async ([code,mode])=>{
 const {Repo:R,Backup:B,Sync:S,U,DB,Codec}=ARST;
 S.kick=()=>{}; // deterministic manual flush
 await S.pair(S.decode(code));
 S.transport={post:(_,b)=>window.mockPost(b)};
 const retain=mode.endsWith('-retain');
 if(mode==='encrypted')Object.assign(Codec,{enabled:true,pass:'synthetic only',salt:Codec.newSalt()});
 const session={id:'fake-session-001',childId:'ar:test:fake001',date:U.today(),time:'10:00',
   attendance:'present',nonce:'synthetic',activities:[],notes:'وهمي'};
 if(retain)await R.saveSession({...session,id:'keep-fake',nonce:'keep'},{isNew:true});
 const previous=(await B.dump()).data;
 await R.saveSession(session,{isNew:true});
 await S.loadRevs();
 const healthyPending=S.healthy();
 await S.run(true);
 const before=await window.mockPost(null);
 if(before.active!==(retain?2:1)||!S.allDelivered())throw Error('initial delivery failed '+JSON.stringify(S.state()));
 let conflicts=null, safety=null, held=false;
 if(mode.startsWith('purge')){
    await R.setDeleted('sessions',session.id,true,'session');
    try{await R.purge('sessions',session.id,'session')}catch(e){if(e.code!=='DELETE_NOT_CONFIRMED')throw e;held=true}
 } else if(mode.startsWith('replace')){
    B.snapshot=async()=>null; // simulate storage failure
    safety=(await B.restore({},'replace',null,previous)).safety;
 } else {
    const incoming=(await B.dump()).data;
    const alt=await Codec.dec(incoming.sessions[0].p);
    alt.notes='نسخة بديلة وهمية';
    incoming.sessions[0].p=await Codec.enc(alt);
    conflicts=(await B.restore({},'merge',null,incoming)).conflicts;
 }
 await S.run(true);await S.refresh();
 const state=S.state();
 return {mode,before,held,healthyPending,conflicts,safety,after:await window.mockPost(null),
   local:state.c.total,status:state.k,summary:S.summary(state,false),pending:state.c.pending};
}"""


def observe(browser, html, mode, scenario=SCENARIO):
    with subprocess.Popen(["node", "-e", NODE], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          encoding="utf8") as proc:
        try:
            code = json.loads(proc.stdout.readline())

            def post(data):
                proc.stdin.write(json.dumps(data)+"\n")
                proc.stdin.flush()
                return json.loads(proc.stdout.readline())

            page = browser.new_page(service_workers="block")
            page.expose_function("mockPost", post)
            url = "http://127.0.0.1:8897/"
            page.route("**/*", lambda route: route.fulfill(body=html, content_type="text/html; charset=utf-8")
                       if route.request.url == url else route.abort())
            page.goto(url)
            page.locator("#view").get_by_text("طفل جديد", exact=False).first.wait_for()
            result = page.evaluate(scenario, [code, mode])
            page.context.close()
            return result
        finally:
            proc.terminate()


if __name__ == "__main__":
    data = Path(sys.argv[1]).read_bytes()
    print(hashlib.sha256(data).hexdigest())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for mode in ("purge", "replace", "merge", "encrypted", "purge-retain", "replace-retain"):
            print(json.dumps(observe(browser, data, mode), ensure_ascii=False))
        browser.close()

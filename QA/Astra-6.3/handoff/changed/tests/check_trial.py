"""Check built trial in a new profile. External traffic always intercepted."""
from pathlib import Path
from playwright.sync_api import sync_playwright


def check(origin):
    html = Path("site/index.html").read_bytes()
    failures = []
    def expect(label, passed):
        print("PASS" if passed else "FAIL", label)
        if not passed:
            failures.append(label)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for width in [1280, 390]:
            errors, outgoing = [], []
            page = browser.new_page(viewport={"width": width, "height": 844},
                                    is_mobile=width == 390, has_touch=width == 390,
                                    service_workers="block")
            page.on("pageerror", lambda err: errors.append(str(err)))

            def guard(route):
                if route.request.url == origin:
                    return route.fulfill(body=html, content_type="text/html; charset=utf-8")
                outgoing.append(route.request.resource_type)
                route.abort()

            page.route("**/*", guard)
            response = page.goto(origin)
            expect("load", response.ok)
            page.locator("#view").get_by_text("طفل جديد", exact=False).first.wait_for(timeout=15000)
            csp = page.locator('meta[http-equiv="Content-Security-Policy"]').get_attribute("content")
            expect("CSP", "connect-src 'none'" in [s.strip() for s in csp.split(";")])
            expect("storage", page.evaluate("ARST.APP.channel==='trial' && ARST.DB.name==='ar_session_tracker__trial' && !ARST.Sync.on()"))
            expect("no remote fonts in app or report templates",
                   all(host not in response.text() for host in ["fonts.googleapis.com", "fonts.gstatic.com"]))
            page.evaluate("ARST.UI.go('#/settings')")
            page.wait_for_selector("#voiceCard", state="attached")
            expect("no pairing form", page.locator("#syncCode,[data-a=syncPair]").count() == 0)
            # Local ASR simulation only. Never access the microphone.
            page.evaluate("""async()=>{
              const V=ARST.Voice;
              V.Rec=()=>class FakeRecognition {
                constructor(){this.processLocally=false}
                start(){
                  if(!this.processLocally || this.lang!=='ar-EG')throw Error('local ar-EG required');
                  this.onstart();
                  const row=[{transcript:'نص للتجربة'}];row.isFinal=true;
                  this.onresult({resultIndex:0,results:[row]});this.onend();
                }
              };
              V.cfg=()=>({mode:'local',lang:'ar-EG'});
              V.local=async()=> 'available';
              const t=document.createElement('textarea');t.id='testNote';document.body.appendChild(t);
              await V.open(t,'تجربة');
            }""")
            page.locator("#vStart").click(timeout=5000)
            expect("Egyptian text waits for review", page.locator("#vText").input_value()=="نص للتجربة"
                   and not page.locator("#testNote").input_value())
            page.locator("#vText").fill("نص بعد المراجعة")
            page.locator("#vAdd").click()
            expect("only reviewed text appended", page.locator("#testNote").input_value()=="نص بعد المراجعة")
            info = page.evaluate("""async()=>{
              const {Sync:S,Meta:M,Voice:V}=ARST;
              const u='https://script.google.com/macros/s/FAKE_LOCAL_TEST/exec';
              const t='x'.repeat(30);
              const code='AR1.'+btoa(JSON.stringify({u,t})).replace(/=+$/,'');
              let blocked=false;
              try{await S.pair({url:u,token:t})}catch(e){blocked=true}
              const stored=!!M.get("sync",null);
              await M.set('sync',{enabled:true,url:u,token:t});
              const active=S.on();
              let sent=false;S.transport={...S.transport,post:async()=>{sent=true;throw Error('mock')}};
              try{await S.send('ping',[])}catch(e){}
              await M.set('sync',null);
              V.cfg=()=>({mode:'online',lang:'ar-EG'});
              V.supported=()=>true;V.local=async()=> 'unavailable';
              let cloud=false;V.panel=(target,label,lang,local)=>{cloud=!local};
              const modal=ARST.UI.modal;ARST.UI.modal=async()=>null;
              await V.open(document.createElement('textarea'),'test');
              ARST.UI.modal=modal;
              return {blocked,stored,active,sent,cloud,code}
            }""")
            expect("pair API refuses and writes nothing", info["blocked"] and not info["stored"])
            expect("stale pairing ignored", not info["active"] and not info["sent"])
            expect("no cloud speech fallback", not info["cloud"])
            page.evaluate("code=>ARST.UI.go('#/pair/'+code)", info["code"])
            page.wait_for_function("!location.hash.includes('AR1.') && !document.querySelector('#syncCode') || !!document.querySelector('.pairc')")
            expect("pair link cleared", "AR1." not in page.url and not page.locator(".pairc").count())
            expect("zero external requests", not outgoing)
            expect("no JS errors", not errors)
            page.context.close()
        browser.close()
    if failures:
        raise RuntimeError(str(failures))


if __name__ == "__main__":
    check("http://127.0.0.1:8786/")

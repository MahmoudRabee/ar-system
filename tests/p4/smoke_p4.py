"""Developer smoke for the voice module (NOT acceptance): fake SpeechRecognition injected; port 8799."""
import os, sys, json, threading, functools, http.server, subprocess
from playwright.sync_api import sync_playwright
DIST, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8799), functools.partial(H, directory=DIST)); threading.Thread(target=srv.serve_forever, daemon=True).start()
FAKE = r"""
(()=>{window.__v={starts:0,opts:[],mr:0,gum:0};
const MR=window.MediaRecorder;window.MediaRecorder=function(){window.__v.mr++;return new MR(...arguments)};
if(navigator.mediaDevices){const g=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);navigator.mediaDevices.getUserMedia=c=>{window.__v.gum++;return g(c)}}
class FR{constructor(){this.lang="";this.continuous=false;this.interimResults=false;this.processLocally=false}
 static available(o){return Promise.resolve(window.__vAvail||"unavailable")}
 static install(o){return Promise.resolve(true)}
 start(){window.__v.starts++;window.__v.opts.push({lang:this.lang,local:this.processLocally,cont:this.continuous,interim:this.interimResults});
  const script=(window.__vScript||["جملة تجربة (وهمي)"]);setTimeout(()=>this.onstart&&this.onstart(),10);let k=0;
  const res=(t,fin)=>{const r=[{transcript:t,confidence:.9}];r.isFinal=fin;return r};
  const all=[];script.forEach((t,i)=>{setTimeout(()=>{this.onresult&&this.onresult({resultIndex:all.length,results:[...all,res(t.slice(0,Math.ceil(t.length/2)),false)]})},40+i*60);
     setTimeout(()=>{all.push(res(t,true));this.onresult&&this.onresult({resultIndex:all.length-1,results:all.slice()})},70+i*60)});
  if(window.__vErr)setTimeout(()=>{this.onerror&&this.onerror({error:window.__vErr})},80+script.length*60);
  setTimeout(()=>this.onend&&this.onend(),120+script.length*60)}
 stop(){} abort(){this.onerror&&this.onerror({error:"aborted"});this.onend&&this.onend()}}
window.SpeechRecognition=FR;window.webkitSpeechRecognition=FR})();"""
R = {}; ERR = []
with sync_playwright() as pw:
    subprocess.run(["rm", "-rf", "/tmp/p4smoke"])
    ctx = pw.chromium.launch_persistent_context("/tmp/p4smoke", executable_path="/usr/bin/google-chrome", args=["--no-sandbox"], locale="ar-EG", viewport={"width": 1280, "height": 900})
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1:8799/") or r.request.url.startswith(("data:", "blob:")) else r.abort())
    ctx.add_init_script(FAKE)
    pg = ctx.pages[0]; pg.on("pageerror", lambda e: ERR.append(str(e)[:300]))
    pg.goto("http://127.0.0.1:8799/index.html"); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); pg.wait_for_timeout(600)
    for _ in range(3):
        if pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-mv]')"): pg.click('#modal [data-mv="0"]'); pg.wait_for_timeout(300)
    pg.evaluate("h=>ARST.UI.go(h)", "#/childform/new"); pg.wait_for_timeout(600); pg.fill("#cfName", "طفل تجربة الصوت (وهمي)"); pg.click('[data-a="saveChild"]'); pg.wait_for_timeout(900)
    cid = pg.evaluate("()=>ARST.Repo.childList()[0].id")
    pg.evaluate("h=>ARST.UI.go(h)", "#/session/new/" + cid); pg.wait_for_timeout(800)
    R["mics"] = pg.evaluate("()=>[...document.querySelectorAll('.vmic')].map(b=>b.dataset.vlabel)")
    pg.fill('[data-f="notes"]:not([data-alt])', "ملاحظة موجودة قبل الإملاء (وهمي)"); pg.wait_for_timeout(200)
    pg.evaluate("()=>{window.__vScript=['الطفل اتجاوب كويس النهارده','وكمّل النشاط للآخر (وهمي)']}")
    pg.click('textarea[data-f="notes"]:not([data-alt]) + .vmic'); pg.wait_for_timeout(500)
    R["consent"] = pg.inner_text("#modal")[:500] if pg.evaluate("!!document.querySelector('#modal:not([hidden])')") else ""
    pg.click('#modal [data-mv="0"]'); pg.wait_for_timeout(600)
    pg.click("#vStart"); pg.wait_for_timeout(900)
    R["status"] = pg.inner_text("#vStatus"); R["text"] = pg.input_value("#vText")
    pg.click("#vAdd"); pg.wait_for_timeout(500)
    R["notes_after"] = pg.input_value('[data-f="notes"]:not([data-alt])'); R["form_notes"] = pg.evaluate("ARST.UI.form&&ARST.UI.form.notes")
    R["cfg"] = pg.evaluate("ARST.Voice.cfg()"); R["spy"] = pg.evaluate("window.__v")
    pg.evaluate("h=>ARST.UI.go(h)", "#/settings"); pg.wait_for_timeout(800); R["settings_card"] = pg.inner_text("#voiceCard")[:300]
    R["errors"] = ERR; ctx.close()
srv.shutdown(); print(json.dumps(R, ensure_ascii=False, indent=1))

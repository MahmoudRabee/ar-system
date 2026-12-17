"""Developer smoke for specialists/authorship (NOT acceptance). Port 8799."""
import os, sys, json, threading, functools, http.server, subprocess
from playwright.sync_api import sync_playwright
DIST, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8799), functools.partial(H, directory=DIST)); threading.Thread(target=srv.serve_forever, daemon=True).start()
R = {}; ERR = []
W = lambda pg, ms=400: pg.wait_for_timeout(ms)
def clear(pg):
    for _ in range(4):
        if pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-mv]')"): pg.click('#modal [data-mv="0"]'); W(pg, 300)
with sync_playwright() as pw:
    subprocess.run(["rm", "-rf", "/tmp/p5smoke"])
    ctx = pw.chromium.launch_persistent_context("/tmp/p5smoke", executable_path="/usr/bin/google-chrome", args=["--no-sandbox"], locale="ar-EG", viewport={"width": 1280, "height": 900})
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1:8799/") or r.request.url.startswith(("data:", "blob:")) else r.abort())
    pg = ctx.pages[0]; pg.on("pageerror", lambda e: ERR.append(str(e)[:300]))
    pg.goto("http://127.0.0.1:8799/index.html"); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 600); clear(pg)
    go = lambda h, ms=700: (pg.evaluate("h=>ARST.UI.go(h)", h), W(pg, ms), clear(pg))
    go("#/settings"); pg.fill("#sSpec", "أخصائية أولى (وهمي)"); pg.click('[data-a="saveSettings"]'); W(pg, 600)
    R["staff_after_settings"] = pg.evaluate("ARST.Staff? null : null")
    go("#/settings"); R["staff_card"] = pg.inner_text("#staffCard")[:400]
    pg.fill("#stName", "مشرف تجربة (وهمي)"); pg.select_option("#stRole", "supervisor"); pg.click('[data-a="staffAdd"]'); W(pg, 600)
    go("#/settings"); sp = pg.evaluate("()=>[...document.querySelectorAll('#staffCard [data-a=staffCur]')].map(b=>b.dataset.id)")
    pg.click(f'[data-a="staffCur"][data-id="{sp[0]}"]'); W(pg, 500)   # back to the specialist
    go("#/childform/new"); pg.fill("#cfName", "طفل المرحلة 5 (وهمي)"); pg.click('[data-a="saveChild"]'); W(pg, 900); clear(pg)
    cid = pg.evaluate("()=>ARST.Repo.childList()[0].id")
    go("#/session/new/" + cid, 800); R["form_header"] = pg.inner_text(".sf-h")[:200]
    pg.fill('[data-f="notes"]:not([data-alt])', "جلسة الأخصائية (وهمي)"); pg.click("#saveBtn"); W(pg, 700); clear(pg); W(pg, 500)
    sid = pg.evaluate("async id=>(await ARST.Repo.sessions({childId:id}))[0].id", cid)
    R["saved_by"] = pg.evaluate("async id=>{const s=await ARST.Repo.session(id);return {by:s.by,editedBy:s.editedBy||null}}", sid)
    go("#/settings"); sup = pg.evaluate("()=>[...document.querySelectorAll('#staffCard [data-a=staffCur]')].map(b=>b.dataset.id)")
    pg.click(f'[data-a="staffCur"][data-id="{sup[0]}"]'); W(pg, 500)
    go("#/session/edit/" + sid, 800); R["edit_banner"] = pg.evaluate("()=>(document.querySelector('.bn.warn')||{}).innerText||''")[:200]
    pg.fill('[data-f="notes"]:not([data-alt])', "اتعدّلت من المشرف (وهمي)"); pg.click("#saveBtn"); W(pg, 700); clear(pg); W(pg, 500)
    R["after_edit"] = pg.evaluate("async id=>{const s=await ARST.Repo.session(id);return {by:s.by,editedBy:s.editedBy}}", sid)
    go("#/session/view/" + sid, 800); R["who_card"] = pg.inner_text(".card.who")[:300]
    pg.click('[data-a="reviewSession"]'); W(pg, 800)
    R["after_review"] = pg.evaluate("async id=>{const s=await ARST.Repo.session(id);return s.reviewedBy}", sid)
    go("#/session/view/" + sid, 800); R["history"] = pg.evaluate("()=>[...document.querySelectorAll('.hist')].map(h=>h.innerText)")
    R["audit_by"] = pg.evaluate("async()=>(await ARST.DB.getAll('audit')).filter(a=>a.entity==='session').map(a=>a.by&&a.by.name)")
    R["errors"] = ERR; ctx.close()
srv.shutdown(); print(json.dumps(R, ensure_ascii=False, indent=1))

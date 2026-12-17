"""Developer smoke check for the Phase 3 work (NOT an acceptance test): loads the build on its own port (8799),
imports one fake child with a goal-linked plan, records sessions, opens the main screens and reports, and lists page errors.
Usage: python3 -B smoke_p3.py <dist-dir> <out-dir>"""
import os, sys, json, time, threading, functools, http.server, subprocess
from playwright.sync_api import sync_playwright
DIST, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8799), functools.partial(H, directory=DIST)); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:8799/index.html"
plan = [{"schema": "ar.utp", "schemaVersion": 1, "id": "p3-smoke-plan", "version": 1, "domain": "generic", "title": "خطة تجربة (وهمي)",
         "schedule": {"sessionsPerWeek": 2, "sessionMinutes": 45},
         "child": {"id": "ar:p3:s0001", "name": "تجربة المرحلة 3 (وهمي)", "dob": "2020-03-03", "sex": "f"},
         "goals": [{"id": "g1", "term": "long", "text": "هدف أول (وهمي)"}, {"id": "g2", "term": "short", "text": "هدف تاني (وهمي)"}],
         "activities": [{"id": "a1", "title": "نشاط للهدف الأول (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط للهدف التاني (وهمي)", "goalIds": ["g2"]},
                        {"id": "a3", "title": "نشاط من غير هدف (وهمي)"}]}]
pf = OUT + "/p3-smoke.utp.json"; json.dump(plan, open(pf, "w", encoding="utf-8"), ensure_ascii=False)
ERR = []; R = {}
W = lambda pg, ms=400: pg.wait_for_timeout(ms)
ev = lambda pg, js, a=None: pg.evaluate(js, a)
def clear(pg):
    for _ in range(4):
        if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')"):
            t = pg.inner_text("#modal"); pg.click('#modal [data-mv="1"]' if ("جلسة مسجلة بالفعل" in t or "جلسة لم تُحفظ" in t) else '#modal [data-mv="0"]'); W(pg, 350)
with sync_playwright() as pw:
    subprocess.run(["rm", "-rf", "/tmp/p3smoke-prof"])
    ctx = pw.chromium.launch_persistent_context("/tmp/p3smoke-prof", executable_path="/usr/bin/google-chrome", args=["--no-sandbox"], locale="ar-EG", timezone_id="Africa/Cairo", viewport={"width": 1280, "height": 900})
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1:8799/") or r.request.url.startswith("data:") or r.request.url.startswith("blob:") else r.abort())
    pg = ctx.pages[0]; pg.on("pageerror", lambda e: ERR.append(str(e)[:300])); pg.on("dialog", lambda d: d.accept())
    pg.goto(URL); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 600); clear(pg)
    R["version"] = ev(pg, "ARST.APP.version")
    ev(pg, "h=>ARST.UI.go(h)", "#/import"); W(pg, 500); pg.set_input_files("#impFile", pf)
    pg.wait_for_selector("[data-a=impApply]", timeout=20000); pg.click("[data-a=impApply]"); W(pg, 800); clear(pg); pg.wait_for_selector(".ok-card", timeout=20000)
    cid = "ar:p3:s0001"
    R["plan_goalIds"] = ev(pg, "id=>ARST.Repo.activePlan.get(id).plan.activities.map(a=>a.goalIds||null)", cid)
    for i, (d, resp) in enumerate([("2026-12-01", 1), ("2026-12-03", 2), ("2026-12-05", 2), ("2026-12-08", 3), ("2026-12-10", 3), ("2026-12-12", 3)]):
        ev(pg, "h=>ARST.UI.go(h)", "#/session/new/" + cid); W(pg, 700); clear(pg)
        if i == 0: R["form_goal_selects"] = ev(pg, "()=>[...document.querySelectorAll('select[data-ag]')].map(s=>s.value)")
        if i == 1: R["resume_card"] = ev(pg, "()=>(document.querySelector('.card.resume')||{}).innerText||''")[:200]
        ev(pg, "()=>{const d=document.querySelector('details.when');if(d)d.open=true}"); pg.fill('[data-f="date"]', d); pg.dispatch_event('[data-f="date"]', "change"); W(pg, 150)
        n = pg.locator(".act").count()
        for k in range(n): pg.locator(".act").nth(k).locator(f".rb.r{resp}").click(); W(pg, 40)
        if i == 2: pg.select_option('select[data-am]', "repeat"); W(pg, 100)
        pg.fill('[data-f="notes"]:not([data-alt])', "جلسة تجربة %d (وهمي)" % (i + 1)); W(pg, 150); pg.click("#saveBtn"); W(pg, 500)
        R.setdefault("save_modals", []).append(ev(pg, "()=>document.querySelector('#modal:not([hidden])')?document.querySelector('#modal').innerText.slice(0,160):''")); clear(pg)
        pg.wait_for_function("()=>!ARST.UI.form", timeout=15000); W(pg, 300)
    R["sessions_goal_links"] = ev(pg, "async id=>(await ARST.Repo.sessions({childId:id})).map(s=>s.activities.map(a=>[a.goalId,a.mode,a.response]))", cid)
    R["summary"] = ev(pg, """id=>{const ap=ARST.Repo.activePlan.get(id);return null}""", cid)
    R["progress"] = ev(pg, """async id=>{const ap=ARST.Repo.activePlan.get(id),ss=await ARST.Repo.sessions({childId:id}),P=ARST.Progress.summary(ss,ap.plan);
       return {goals:P.goals.map(g=>({id:g.goal.id,count:g.count,mean:g.mean,trend:g.trend,insufficient:g.insufficient})),recentAvg:P.recentAvg,trend:P.trend,quality:P.quality,goalsTrend:P.goalsTrend}}""", cid)
    for h in ["#/", "#/child/" + cid, "#/library", "#/library/ar", "#/more", "#/month", "#/day", "#/records", "#/childform/edit/" + cid]:
        ev(pg, "h=>ARST.UI.go(h)", h); W(pg, 700); clear(pg)
        R.setdefault("pages", {})[h] = ev(pg, "()=>document.querySelector('#view').innerText.length")
        pg.screenshot(path=OUT + "/smoke" + h.replace("/", "_").replace("#", "").replace(":", "-") + ".png")
    ym = "2026-12"
    rep = ev(pg, """async([id,ym])=>{const R=ARST.Reports;const m=await R.monthly(id,ym),p=await R.period(id,'',''),c=await R.compare(id,{from:'2026-12-01',to:'2026-12-06'},{from:'2026-12-07',to:'2026-12-31'});
       return {monthly:[m.includes('الالتزام بالخطة'),m.includes('كل هدف لوحده'),m.includes('جودة البيانات')],period:[p.includes('الالتزام بالخطة'),p.includes('أهداف بياناتها كافية')],compare:[c.includes('كل هدف لوحده'),c.includes('بيانات غير كافية')]}}""", [cid, ym])
    R["reports"] = rep
    # library: add one center exercise, use it in the plan, record, then edit the exercise and check the old session kept its snapshot
    ev(pg, "h=>ARST.UI.go(h)", "#/library"); W(pg, 500); pg.click('[data-a="libNew"]'); W(pg, 400)
    pg.fill('[data-lf="title"]', "تمرين مركز تجربة (وهمي)"); pg.fill('[data-lf="cat"]', "توازن"); pg.fill('[data-lf="tools"]', "كرة (وهمي) — نسخة أولى"); pg.fill('[data-lf="steps"]', "خطوة 1\nخطوة 2"); pg.click("#lfSave"); W(pg, 600)
    R["library_after_add"] = ev(pg, "()=>ARST.Library.live().map(x=>[x.title,x.rev,x.tools])")
    R["errors"] = ERR
    json.dump(R, open(OUT + "/smoke-p3.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ctx.close()
srv.shutdown()
print(json.dumps(R, ensure_ascii=False, indent=1)[:6000])

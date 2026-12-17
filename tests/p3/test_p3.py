"""Phase 3 — App2 functions (expectations: tests/expectations/p3.md, frozen before this file ran).
Fake data only: every child name ends in «(وهمي)». Runs on the lab helpers inside a run folder made by tests/run_all.sh (AR_LAB).
Writes OUT/results-p3.json with one entry per test id. Usage: AR_LAB=<run> python3 -B test_p3.py [G1 W1 ...]"""
import os, sys, json, time, copy, datetime, traceback, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lab", "harness"))
from lab import *
from playwright.sync_api import sync_playwright

ONLY = set(a for a in sys.argv[1:] if a[:1] in "GWRLC")
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "build": BASE2}
G = OUT + "/p3"; os.makedirs(G, exist_ok=True)
PW_APP1 = "Test-Pass-2026"
def want(k): return not ONLY or k in ONLY
def res(k, passed, **info):
    R[k] = dict(passed=bool(passed), **info); log(("  ✓ " if passed else "  ✗ ") + k, json.dumps(info, ensure_ascii=False)[:500]); save_json("results-p3.json", R)
def guard(k, fn):
    if not want(k): return
    try: fn()
    except Exception as e:
        R[k] = {"passed": False, "error": repr(e)[:400], "trace": traceback.format_exc()[-1500:]}; log("  ✗ " + k, "ERROR", repr(e)[:300]); save_json("results-p3.json", R)

def boot(pg, url):
    pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 500); clear_modals(pg)
def utp(name, kids, links=True, spw=2, renamed=None, goal_text=None):
    plans = []
    for i, (cid, nm) in enumerate(kids):
        a1 = {"id": "a1", "title": (renamed or "نشاط الهدف الأول (وهمي)")}; a2 = {"id": "a2", "title": "نشاط الهدف التاني (وهمي)"}; a3 = {"id": "a3", "title": "نشاط حر (وهمي)"}
        if links: a1["goalIds"] = ["g1"]; a2["goalIds"] = ["g2"]
        plans.append({"schema": "ar.utp", "schemaVersion": 1, "id": "p3-plan-" + cid.split(":")[-1], "version": 1, "domain": "generic", "title": "خطة اختبار المرحلة 3 (وهمي)",
                      "schedule": {"sessionsPerWeek": spw, "sessionMinutes": 45}, "child": {"id": cid, "name": nm, "dob": "2020-05-0%d" % (i + 1), "sex": "m" if i % 2 else "f"},
                      "goals": [{"id": "g1", "term": "long", "text": goal_text or "هدف أول (وهمي)"}, {"id": "g2", "term": "short", "text": "هدف تاني (وهمي)"}],
                      "activities": [a1, a2, a3]})
    p = G + "/" + name; json.dump(plans, open(p, "w", encoding="utf-8"), ensure_ascii=False); return p
def imp(pg, path, pw=None, legacy=False, activate=False):
    rows = import_file(pg, path, pw)
    for i, r_ in enumerate((rows or {}).get("rows") or []):
        if legacy and r_.get("legacy"): set_row(pg, i, legacy=True)
        if activate and "تفعيل" in " ".join(r_.get("planOptions") or []):
            opt = next(o for o in r_["planOptions"] if "تفعيل" in o)
            pg.select_option(f'.imp-plan[data-i="{i}"]', label=opt); W(pg, 200)
    pg.click("[data-a=impApply]"); W(pg, 800)
    for _ in range(3):
        if modal_open(pg):
            btns = ev(pg, "()=>[...document.querySelectorAll('#modal [data-mv]')].map(b=>b.innerText)")
            j = next((x for x, t in enumerate(btns) if "استيراد" in t or "تفعيل" in t), 0); modal_btn(pg, j); W(pg, 500)
    pg.wait_for_selector(".ok-card", timeout=30000); W(pg, 400)
    return ev(pg, "()=>({summary:ARST.UI.imp&&ARST.UI.imp.summary||null,text:document.querySelector('.ok-card').innerText})")
def session(pg, cid, date, resps, note=None, nxt=None, goal_change=None, mode=None, save=True):
    """Records a session through the form. resps: one response per activity (by position). goal_change: {position: goalId}; mode: {position: mode}."""
    go(pg, "#/session/new/" + cid, 700); clear_modals(pg)
    ev(pg, "()=>{const d=document.querySelector('details.when');if(d)d.open=true}"); pg.fill('[data-f="date"]', date); pg.dispatch_event('[data-f="date"]', "change"); W(pg, 150)
    acts = pg.locator(".act"); n = acts.count()
    for i in range(n):
        if i < len(resps) and resps[i] is not None: acts.nth(i).locator(f".rb.r{resps[i]}").click(); W(pg, 40)
    for i, g in (goal_change or {}).items(): acts.nth(i).locator("select[data-ag]").select_option(g); W(pg, 80)
    for i, m in (mode or {}).items(): acts.nth(i).locator("select[data-am]").select_option(m); W(pg, 80)
    if note: pg.fill('[data-f="notes"]:not([data-alt])', note)
    if nxt: ev(pg, "()=>{const d=document.querySelector('details.more');if(d)d.open=true}"); pg.fill('[data-f="next"]', nxt)
    if not save: return None
    W(pg, 150); pg.click("#saveBtn"); W(pg, 500); seen = clear_modals(pg)
    pg.wait_for_function("()=>!ARST.UI.form", timeout=15000); W(pg, 250)
    return seen
def prog(pg, cid):
    return ev(pg, """async id=>{const ap=ARST.Repo.activePlan.get(id),ss=await ARST.Repo.sessions({childId:id}),P=ARST.Progress.summary(ss,ap&&ap.plan);
      return {goals:P.goals.map(g=>({id:g.goal.id,count:g.count,mean:g.mean,avg:g.avg,trend:g.trend,insufficient:g.insufficient})),counted:P.counted,present:P.present,
              recentAvg:P.recentAvg,trend:P.trend,quality:P.quality,goalsTrend:P.goalsTrend}}""", cid)
def view_text(pg, h):
    go(pg, h, 800); clear_modals(pg); return pg.inner_text("#view")
def report(pg, js, args):
    html = ev(pg, js, args); txt = ev(pg, "h=>new DOMParser().parseFromString(h,'text/html').body.innerText", html); return html, txt
def table_after(pg, html, heading):
    return ev(pg, """([h,t])=>{const d=new DOMParser().parseFromString(h,'text/html');const x=[...d.querySelectorAll('h2,h3')].find(e=>e.textContent.includes(t));
      let n=x&&x.nextElementSibling;while(n&&n.tagName!=='TABLE')n=n.nextElementSibling;return n?[...n.querySelectorAll('tbody tr')].map(r=>[...r.children].map(c=>c.innerText.trim())):null}""", [html, heading])
TODAY = datetime.date.today(); WD = (TODAY.weekday() + 1) % 7   # JS getDay(): Sunday=0
def d(n): return (TODAY - datetime.timedelta(days=n)).isoformat()

with sync_playwright() as pw:
    serve()
    A = Device(pw, "p3-A", mobile=False); boot(A.pg, BASE2); pg = A.pg
    R["version"] = ev(pg, "ARST.APP.version")
    KG = ("ar:p3:g0001", "جنى اختبار التقدم (وهمي)"); KI = ("ar:p3:g0002", "مازن اختبار بيانات قليلة (وهمي)"); KJ = ("ar:p3:g0003", "رنا اختبار جلسة واحدة (وهمي)")

    def g1():
        imp(pg, utp("p3-nolinks.utp.json", [KG, KI, KJ], links=False))
        before = ev(pg, "id=>ARST.Repo.activePlan.get(id).plan.activities.map(a=>a.goalIds||[])", KG[0])
        go(pg, "#/plan/" + KG[0], 800); clear_modals(pg)
        pg.select_option('select[data-pa="goal"][data-id="a1"]', "g1"); pg.select_option('select[data-pa="goal"][data-id="a2"]', "g2"); W(pg, 200)
        pg.click('[data-a="peSave"]'); W(pg, 1200); clear_modals(pg)
        boot(pg, BASE2)
        after = ev(pg, "id=>{const a=ARST.Repo.activePlan.get(id);return {links:a.plan.activities.map(x=>x.goalIds||[]),localRev:a.rec.localRev}}", KG[0])
        for k in (KI[0], KJ[0]):   # same links for the two other children, through the editor too
            go(pg, "#/plan/" + k, 800); clear_modals(pg)
            pg.select_option('select[data-pa="goal"][data-id="a1"]', "g1"); pg.select_option('select[data-pa="goal"][data-id="a2"]', "g2"); pg.click('[data-a="peSave"]'); W(pg, 1200); clear_modals(pg)
        res("G1", before == [[], [], []] and after["links"] == [["g1"], ["g2"], []], before=before, after=after)
    guard("G1", g1)

    def g2():
        go(pg, "#/session/new/" + KG[0], 700); clear_modals(pg)
        pre = ev(pg, "()=>[...document.querySelectorAll('select[data-ag]')].map(s=>s.value)")
        go(pg, "#/", 400)   # leave without saving; the draft is dropped below by recording through the helper
        seen = session(pg, KG[0], d(20), [1, 3, 0], note="G2 (وهمي)", goal_change={1: "g1"}, mode={1: "repeat"})
        s = ev(pg, "async id=>(await ARST.Repo.sessions({childId:id})).find(x=>x.notes==='G2 (وهمي)')", KG[0])
        acts = [[a.get("goalId"), a.get("mode")] for a in s["activities"]]
        vt = view_text(pg, "#/session/view/" + s["id"])
        rep_warn = [x for x in seen if "تكرار" in x]
        res("G2", pre == ["g1", "g2", ""] and acts[1] == ["g1", "repeat"] and acts[0] == ["g1", None] and "تكرار مقصود" in vt and "هدف أول (وهمي)" in vt and not rep_warn,
            preselected=pre, saved=acts, view_has_mode="تكرار مقصود" in vt, dialogs=seen)
        # G2's session is part of G3's series? No: G3 uses its own six dates; G2's session is deleted to keep G3's arithmetic exact.
        ev(pg, "async id=>{await ARST.Repo.setDeleted('sessions',id,true,'session');await ARST.Repo.reload();return 1}", s["id"])
    guard("G2", g2)

    SERIES = [(10, [1, 3, 0]), (9, [1, 3, 0]), (8, [2, 2, 0]), (7, [3, 1, 0]), (6, [3, 1, 0]), (5, [3, 1, 0])]
    def g3():
        for n, r_ in SERIES: session(pg, KG[0], d(n), r_, note="G3 day-%d (وهمي)" % n)
        P = prog(pg, KG[0]); g = {x["id"]: x for x in P["goals"]}
        vt = view_text(pg, "#/child/" + urllib.parse.quote(KG[0], safe="") + "/progress")
        rows = ev(pg, "()=>[...document.querySelectorAll('table.t tbody tr')].map(r=>r.innerText.replace(/\\s+/g,' '))")
        r1 = next((r for r in rows if "هدف أول (وهمي)" in r), ""); r2 = next((r for r in rows if "هدف تاني (وهمي)" in r), "")
        kpis = ev(pg, "()=>[...document.querySelectorAll('.kpi')].map(k=>k.innerText.replace(/\\s+/g,' '))")
        res("G3", g["g1"]["trend"] > 0 and g["g2"]["trend"] < 0 and abs(g["g1"]["mean"] - 13 / 6) < 1e-9 and abs(g["g2"]["mean"] - 11 / 6) < 1e-9
            and P["quality"]["unlinkedActs"] == 6 and "▲" in r1 and "▼" in r2 and not any(("▲" in k or "▼" in k) for k in kpis),
            goals=P["goals"], quality=P["quality"], goal_rows=[r1[:160], r2[:160]], kpis=kpis)
    guard("G3", g3)

    def g4():
        for n in (4, 3): session(pg, KI[0], d(n), [2, 2, 1], note="G4 (وهمي)")
        session(pg, KJ[0], d(3), [2, 2, 1], note="G4 واحدة (وهمي)")
        PI, PJ = prog(pg, KI[0]), prog(pg, KJ[0])
        vI = view_text(pg, "#/child/" + urllib.parse.quote(KI[0], safe="") + "/progress"); vJ = view_text(pg, "#/child/" + urllib.parse.quote(KJ[0], safe="") + "/progress")
        ok_ = all(x["insufficient"] and x["trend"] is None for x in PI["goals"] + PJ["goals"]) and all(x["avg"] is not None for x in PI["goals"]) and all(x["avg"] is None for x in PJ["goals"])
        res("G4", ok_ and "بيانات غير كافية" in vI and "بيانات غير كافية" in vJ, two_sessions=PI["goals"], one_session=PJ["goals"])
    guard("G4", g4)

    def g5():
        r = imp(pg, DATA + "/gen/app1-plans-legacy.arplan", PW_APP1, legacy=True)
        kids = ev(pg, "async()=>{const out=[];for(const c of ARST.Repo.childList()){const ss=await ARST.Repo.sessions({childId:c.id});const lg=ss.filter(s=>s.source&&s.source.type==='ar-assessment-legacy');if(lg.length)out.push({id:c.id,legacy:lg.length,present:ss.filter(s=>s.attendance==='present').length})}return out}")
        k = kids[0] if kids else None; P = prog(pg, k["id"]) if k else {}
        lp = ev(pg, "async id=>(await ARST.Repo.sessions({childId:id})).filter(s=>s.attendance==='present'&&s.source&&s.source.type==='ar-assessment-legacy').length", k["id"]) if k else 0
        res("G5", bool(k) and P["quality"]["legacy"] == lp and P["counted"] == P["present"] - lp and lp > 0, child=k, counted=P.get("counted"), present=P.get("present"), legacy_present=lp, summary=(r["summary"] or {}).get("legacyImported") if r else None)
    guard("G5", g5)

    def g6():
        U_ = Device(pw, "p3-U", mobile=False); boot(U_.pg, BASE2OLD); q = U_.pg
        KO = ("ar:p3:o0001", "سيف من 1.2.0 (وهمي)")
        import_file(q, utp("p3-old.utp.json", [KO], links=False)); apply_import(q)
        for n, r_ in ((12, [1, 2, 3]), (11, [2, 2, 3]), (10, [3, 1, 3])): record(q, KO[0], resp=r_, note="جلسة على 1.2.0 (وهمي)", date=d(n), from_home=False)
        go(q, "#/session/new/" + urllib.parse.quote(KO[0], safe=""), 700); clear_modals(q)   # one session with an extra free activity on 1.2.0
        q.fill("#freeAct", "نشاط حر إضافي (وهمي)"); q.click('[data-a="addFree"]'); W(q, 300)
        ev(q, "()=>{const d=document.querySelector('details.when');if(d)d.open=true}"); q.fill('[data-f="date"]', d(9)); q.dispatch_event('[data-f="date"]', "change")
        acts = q.locator(".act")
        for i in range(acts.count()): acts.nth(i).locator(".rb.r2").click(); W(q, 40)
        q.fill('[data-f="notes"]:not([data-alt])', "جلسة فيها نشاط حر على 1.2.0 (وهمي)"); q.click("#saveBtn"); W(q, 500); clear_modals(q); q.wait_for_function("()=>!ARST.UI.form", timeout=15000)
        boot(q, BASE2)
        go(q, "#/plan/" + urllib.parse.quote(KO[0], safe=""), 800); clear_modals(q)
        q.select_option('select[data-pa="goal"][data-id="a1"]', "g1"); q.select_option('select[data-pa="goal"][data-id="a2"]', "g2"); q.click('[data-a="peSave"]'); W(q, 1200); clear_modals(q)
        # one activity linked by hand before the bulk action — must not be changed
        first = ev(q, "async id=>{const ss=(await ARST.Repo.sessions({childId:id})).filter(s=>s.notes==='جلسة على 1.2.0 (وهمي)');return ss[ss.length-1]}", KO[0])
        manual = dict(first); manual["activities"] = [dict(a, goalId=("g2" if a["activityId"] == "a1" else a.get("goalId"))) for a in first["activities"]]
        ev(q, "async s=>{await ARST.Repo.saveSession(s,{expectRev:s._rev});return 1}", manual)
        P0 = prog(q, KO[0])
        go(q, "#/child/" + urllib.parse.quote(KO[0], safe="") + "/progress", 800); clear_modals(q)
        has_btn = ev(q, "!!document.querySelector('[data-a=linkOld]')")
        q.click('[data-a="linkOld"]'); W(q, 800); preview = modal_text(q)
        btns = ev(q, "()=>[...document.querySelectorAll('#modal [data-mv]')].map(b=>b.innerText)"); modal_btn(q, next(i for i, t in enumerate(btns) if "اربط" in t)); W(q, 1500); clear_modals(q)
        ss = ev(q, "async id=>(await ARST.Repo.sessions({childId:id})).map(s=>({id:s.id,notes:s.notes,acts:s.activities.map(a=>[a.activityId,a.goalId||null])}))", KO[0])
        audits = ev(q, "async()=>(await ARST.DB.getAll('audit')).filter(a=>a.entity==='session'&&a.p&&String(a.p.note).includes('ربط الأنشطة بالأهداف')).length")
        snaps = ev(q, "async()=>(await ARST.DB.getAll('snapshots')).map(s=>s.reason)")
        P1 = prog(q, KO[0])
        man_after = next(s for s in ss if s["id"] == first["id"])
        others = [s for s in ss if s["id"] != first["id"]]
        linked_ok = all(([a, g] == ["a1", "g1"] or [a, g] == ["a2", "g2"] or (a in ("a3", None) and g is None)) for s in others for a, g in s["acts"])
        res("G6", has_btn and "هيتربط" in preview and "هيفضل من غير هدف" in preview and linked_ok and dict(map(tuple, man_after["acts"])).get("a1") == "g2"
            and audits == len(ss) and "قبل ربط الجلسات السابقة بالأهداف" in snaps and {g["id"]: g["count"] for g in P1["goals"]} == {"g1": 3, "g2": 4},
            preview=preview[:400], sessions=ss, audit_entries=audits, snapshots=snaps, before=P0["goals"], after=P1["goals"])
        U_.close()
    guard("G6", g6)

    def g7():
        r = imp(pg, utp("p3-v2.utp.json", [KG], links=False, renamed="نشاط الهدف الأول — اسم جديد (وهمي)", goal_text=None), activate=True)
        links = ev(pg, "id=>ARST.Repo.activePlan.get(id).plan.activities.map(a=>[a.id,a.title,a.goalIds||[]])", KG[0])
        # second re-import: same titles, but goal 2's text changed -> a2 must not carry
        p3 = utp("p3-v3.utp.json", [KG], links=False); x = json.load(open(p3, encoding="utf-8")); x[0]["goals"][1]["text"] = "هدف تاني بنص جديد (وهمي)"; x[0]["version"] = 3
        json.dump(x, open(p3, "w", encoding="utf-8"), ensure_ascii=False)
        r3 = imp(pg, p3, activate=True)
        links3 = ev(pg, "id=>ARST.Repo.activePlan.get(id).plan.activities.map(a=>[a.id,a.goalIds||[]])", KG[0])
        res("G7", links == [["a1", "نشاط الهدف الأول — اسم جديد (وهمي)", []], ["a2", "نشاط الهدف التاني (وهمي)", ["g2"]], ["a3", "نشاط حر (وهمي)", []]]
            and "اتنقل" in r["text"] and links3 == [["a1", []], ["a2", []], ["a3", []]],
            after_v2=links, summary_v2=r["text"][:300], after_v3=links3, summary_v3=r3["text"][:200])
    guard("G7", g7)

    # ---------------- workflow ----------------
    def w1():
        W_ = Device(pw, "p3-W", mobile=False); boot(W_.pg, BASE2); q = W_.pg
        kids = [("ar:p3:w0001", "أطفال اليوم 1 (وهمي)", "11:00"), ("ar:p3:w0002", "أطفال اليوم 2 (وهمي)", "09:00"), ("ar:p3:w0003", "أطفال اليوم 3 (وهمي)", "10:00")]
        imp(q, utp("p3-w.utp.json", [(k, n) for k, n, _ in kids]))
        for k, n, t in kids:
            go(q, "#/childform/edit/" + urllib.parse.quote(k, safe=""), 800); clear_modals(q)
            q.check(f'#cfDays input[value="{WD}"]'); q.fill("#cfTime", t); q.click('[data-a="saveChild"]'); W(q, 900); clear_modals(q)
        boot(q, BASE2)   # reload: the schedule must be stored
        sched = ev(q, "()=>ARST.Repo.childList().map(c=>[c.name,c.schedule||null])")
        go(q, "#/", 700); h0 = ev(q, "()=>(document.querySelector('.today-list')||{}).innerText||''")
        order = ev(q, "()=>[...document.querySelectorAll('.today-list .tk b')].map(b=>b.innerText)")
        session(q, "ar:p3:w0002", TODAY.isoformat(), [2, 2, 2], note="W1 أول طفل (وهمي)")   # the app returns home after saving
        nxt = ev(q, "()=>{const a=document.querySelector('.next-kid');return a?{text:a.innerText,href:a.getAttribute('href')}:null}")
        h1 = ev(q, "()=>(document.querySelector('.today-list h2')||{}).innerText||''")
        W_.close()
        res("W1", "(0 / 3)" in h0 and order == ["أطفال اليوم 2 (وهمي)", "أطفال اليوم 3 (وهمي)", "أطفال اليوم 1 (وهمي)"] and nxt and "أطفال اليوم 3 (وهمي)" in nxt["text"]
            and "(1 / 3)" in h1 and all(s and WD in s["days"] for _, s in sched), schedules=sched, order=order, next_child=nxt, header_after=h1)
    guard("W1", w1)

    def w2():
        session(pg, KI[0], d(2), [2, 2, 1], note="W2 (وهمي)", nxt="ركّز على التوازن (وهمي)")
        go(pg, "#/session/new/" + KI[0], 700); clear_modals(pg)
        card = ev(pg, "()=>(document.querySelector('.card.resume')||{}).innerText||''")
        go(pg, "#/", 300); ev(pg, "async k=>{await ARST.Repo.dropDraft(k);return 1}", "new:" + KI[0])
        res("W2", "ركّز على التوازن (وهمي)" in card and "نقطة التوقف" in card, card=card[:300])
    guard("W2", w2)

    def w3():
        n0 = ev(pg, "async id=>(await ARST.Repo.sessions({childId:id})).length", KJ[0])
        tomorrow = (TODAY + datetime.timedelta(days=1)).isoformat()
        session(pg, KJ[0], tomorrow, [1, 1, 1], note="W3 بكرة (وهمي)", save=False)
        pg.click("#saveBtn"); W(pg, 600); t1 = modal_text(pg)
        btns = ev(pg, "()=>[...document.querySelectorAll('#modal [data-mv]')].map(b=>b.innerText)")
        modal_btn(pg, next(i for i, t in enumerate(btns) if "رجوع" in t)); W(pg, 400)
        still = ev(pg, "!!ARST.UI.form"); n1 = ev(pg, "async id=>(await ARST.Repo.sessions({childId:id})).length", KJ[0])
        pg.click("#saveBtn"); W(pg, 600); btns = ev(pg, "()=>[...document.querySelectorAll('#modal [data-mv]')].map(b=>b.innerText)")
        modal_btn(pg, next(i for i, t in enumerate(btns) if "حفظ كده" in t)); W(pg, 800); clear_modals(pg)
        pg.wait_for_function("()=>!ARST.UI.form", timeout=15000)
        n2 = ev(pg, "async id=>(await ARST.Repo.sessions({childId:id})).length", KJ[0])
        sid = ev(pg, "async id=>(await ARST.Repo.sessions({childId:id})).find(s=>s.notes==='W3 بكرة (وهمي)').id", KJ[0])
        ev(pg, "async id=>{await ARST.Repo.setDeleted('sessions',id,true,'session');await ARST.Repo.reload();return 1}", sid)   # keep G4/R3 counts exact
        res("W3", "بعد النهارده" in t1 and t1.count("•") == 1 and still and n1 == n0 and n2 == n0 + 1, dialog=t1[:300], kept_form=still, counts=[n0, n1, n2])
    guard("W3", w3)

    # ---------------- reports ----------------
    def r1():
        ym = d(10)[:7]; months = sorted(set(dd[:7] for dd in [d(n) for n, _ in SERIES]))
        html, txt = report(pg, "async([k,m])=>await ARST.Reports.monthly(k,m)", [KG[0], months[-1]])
        cmp_rows = table_after(pg, html, "المقارنة بالشهر السابق")
        avg_row = next((r for r in (cmp_rows or []) if "متوسط كل الاستجابات" in r[0]), None)
        open(G + "/R1-monthly.html", "w", encoding="utf-8").write(html)
        res("R1", "كل هدف لوحده" in txt and "الالتزام بالخطة" in txt and "مخطط" in txt and "جودة البيانات" in txt and "المصدر" in txt and avg_row and "▲" not in "".join(avg_row) and "▼" not in "".join(avg_row),
            months=months, compare_rows=cmp_rows, adherence="مخطط" in txt)
    guard("R1", r1)

    def r2():
        html, txt = report(pg, "async([k])=>await ARST.Reports.period(k,'','')", [KG[0]])
        kp = ev(pg, "h=>[...new DOMParser().parseFromString(h,'text/html').querySelectorAll('.kpi')].map(k=>k.innerText.replace(/\\s+/g,' '))", html)
        open(G + "/R2-period.html", "w", encoding="utf-8").write(html)
        res("R2", any("أهداف بياناتها كافية للاتجاه" in k for k in kp) and "الالتزام بالخطة" in txt and "جودة البيانات" in txt and "القرار المهني للأخصائي" in txt, kpis=kp)
    guard("R2", r2)

    def r3():
        a = {"from": d(10), "to": d(8)}; b = {"from": d(7), "to": d(5)}
        html, txt = report(pg, "async([k,a,b])=>await ARST.Reports.compare(k,a,b)", [KG[0], a, b])
        rows = table_after(pg, html, "كل هدف لوحده")
        g1r = next((r for r in rows or [] if "هدف أول" in r[0]), None); g2r = next((r for r in rows or [] if "هدف تاني" in r[0]), None)   # G7 changed goal 2's text
        html2, txt2 = report(pg, "async([k,a,b])=>await ARST.Reports.compare(k,a,b)", [KI[0], {"from": d(4), "to": d(4)}, {"from": d(3), "to": d(2)}])
        rows2 = table_after(pg, html2, "كل هدف لوحده")
        res("R3", g1r and "▲" in g1r[-1] and g2r and "▼" in g2r[-1] and rows2 and all("بيانات غير كافية" in r[-1] for r in rows2), g3_rows=rows, g4_rows=rows2)
    guard("R3", r3)

    # ---------------- library ----------------
    def new_ex(q, f):
        go(q, "#/library", 600); q.click('[data-a="libNew"]'); W(q, 400)
        for k, v in f.items(): q.fill(f'[data-lf="{k}"]', v)
        q.click("#lfSave"); W(q, 700)
    def l1():
        new_ex(pg, {"title": "تمرين توازن (وهمي)", "cat": "توازن", "goal": "تحسين الثبات على قدم واحدة (وهمي)", "tools": "لوح توازن (وهمي)", "steps": "1\n2", "progression": "زيادة المدة", "precautions": "وجود مساعد"})
        new_ex(pg, {"title": "تمرين لمس (وهمي)", "cat": "لمس", "goal": "تقبل الملمس الخشن (وهمي)", "tools": "قماش (وهمي)"})
        go(pg, "#/library", 600); pg.fill("#lbQ", "الملمس الخشن"); pg.dispatch_event("#lbQ", "input"); W(pg, 300)
        found = ev(pg, "()=>[...document.querySelectorAll('#lbL .lib-c > .row > b')].map(b=>b.innerText)")   # titles only (fix after run 1: '.lib-c b' also caught the field labels)
        pg.fill("#lbQ", ""); pg.dispatch_event("#lbQ", "input"); pg.click('[data-lcat="توازن"]'); W(pg, 300)
        bycat = ev(pg, "()=>[...document.querySelectorAll('#lbL .lib-c > .row > b')].map(b=>b.innerText)")
        pg.click('[data-lcat=""]'); W(pg, 200)
        xid = ev(pg, "()=>ARST.Library.live().find(x=>x.title==='تمرين لمس (وهمي)').id")
        pg.click(f'[data-a="libEdit"][data-id="{xid}"]'); W(pg, 400); pg.fill('[data-lf="tools"]', "قماش وفرشاة (وهمي)"); pg.click("#lfSave"); W(pg, 700)
        x = ev(pg, "id=>ARST.Library.get(id)", xid)
        res("L1", found == ["تمرين لمس (وهمي)"] and bycat == ["تمرين توازن (وهمي)"] and x["rev"] == 2 and x["tools"] == "قماش وفرشاة (وهمي)", search=found, by_category=bycat, edited=x)
    guard("L1", l1)

    def l2():
        go(pg, "#/library/ar", 700); n = ev(pg, "()=>document.querySelectorAll('#lbL .tk').length")
        first = ev(pg, "()=>{const b=document.querySelector('[data-a=libFork]');return b?b.dataset.id:null}")
        pg.click(f'[data-a="libFork"][data-id="{first}"]'); W(pg, 400); title = ev(pg, "()=>document.querySelector('[data-lf=title]').value")
        pg.click("#lfSave"); W(pg, 700)
        x = ev(pg, "t=>ARST.Library.live().find(i=>i.title===t)", title)
        res("L2", n == 118 and x and x["basedOn"] and str(x["basedOn"]["id"]) == str(first), ar_items=n, forked=x)
    guard("L2", l2)

    def l3():
        KL = ("ar:p3:l0001", "مكتبة اختبار (وهمي)"); imp(pg, utp("p3-lib.utp.json", [KL]))
        go(pg, "#/plan/" + KL[0], 800); clear_modals(pg); pg.click('[data-a="peCLib"]'); W(pg, 500)
        xid = ev(pg, "()=>ARST.Library.live().find(x=>x.title==='تمرين توازن (وهمي)').id")
        pg.check(f'#clL input[value="{xid}"]'); pg.click("#clAdd"); W(pg, 500); pg.click('[data-a="peSave"]'); W(pg, 1200); clear_modals(pg)
        session(pg, KL[0], d(3), [2, 2, 2, 2], note="L3 قبل التعديل (وهمي)")
        go(pg, "#/library", 600); pg.click(f'[data-a="libEdit"][data-id="{xid}"]'); W(pg, 400); pg.fill('[data-lf="tools"]', "لوح توازن + وسادة (وهمي)"); pg.click("#lfSave"); W(pg, 700)
        session(pg, KL[0], d(2), [2, 2, 2, 2], note="L3 بعد التعديل (وهمي)")
        ss = ev(pg, "async id=>(await ARST.Repo.sessions({childId:id})).map(s=>({id:s.id,notes:s.notes,ex:s.activities.filter(a=>a.ex).map(a=>a.ex)}))", KL[0])
        s1 = next(s for s in ss if s["notes"] == "L3 قبل التعديل (وهمي)"); s2 = next(s for s in ss if s["notes"] == "L3 بعد التعديل (وهمي)")
        go(pg, "#/session/view/" + s1["id"], 800); ev(pg, "()=>document.querySelectorAll('details.exs').forEach(d=>d.open=true)"); v1 = pg.inner_text("#view")
        R["_L"] = {"xid": xid, "s1": s1["id"], "KL": KL[0]}
        res("L3", s1["ex"] and s1["ex"][0]["tools"] == "لوح توازن (وهمي)" and s2["ex"] and s2["ex"][0]["tools"] == "لوح توازن + وسادة (وهمي)" and "لوح توازن (وهمي)" in v1 and "وسادة" not in v1,
            s1_snapshot=s1["ex"], s2_snapshot=s2["ex"])
    guard("L3", l3)

    def l4():
        L = R.get("_L") or {}; xid = L.get("xid")
        go(pg, "#/library", 600); pg.click(f'[data-a="libDel"][data-id="{xid}"]'); W(pg, 400)
        btns = ev(pg, "()=>[...document.querySelectorAll('#modal [data-mv]')].map(b=>b.innerText)"); modal_btn(pg, next(i for i, t in enumerate(btns) if "شيل" in t)); W(pg, 600)
        listed = ev(pg, "id=>!!document.querySelector('[data-a=libEdit][data-id=\"'+id+'\"]')", xid)
        go(pg, "#/plan/" + L["KL"], 800); clear_modals(pg); has_btn = ev(pg, "!!document.querySelector('[data-a=peCLib]')")
        in_picker = False
        if has_btn:
            pg.click('[data-a="peCLib"]'); W(pg, 400); in_picker = ev(pg, "id=>!!document.querySelector('#clL input[value=\"'+id+'\"]')", xid)
            if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-close]')"): pg.click('#modal [data-close]'); W(pg, 300)   # fix after run 1: close the picker panel
        ev(pg, "()=>{if(ARST.PE.st){ARST.PE.st.dirty=false}}"); go(pg, "#/", 400); clear_modals(pg)
        go(pg, "#/session/view/" + L["s1"], 800); ev(pg, "()=>document.querySelectorAll('details.exs').forEach(d=>d.open=true)"); v1 = pg.inner_text("#view")
        go(pg, "#/library", 600); ev(pg, "()=>document.querySelectorAll('details.card').forEach(d=>d.open=true)")
        pg.click(f'[data-a="libUndel"][data-id="{xid}"]'); W(pg, 600); back = ev(pg, "id=>!!ARST.Library.live().find(x=>x.id===id)", xid)
        res("L4", not listed and not in_picker and "لوح توازن (وهمي)" in v1 and back, listed_after_remove=listed, in_plan_picker=in_picker, old_session_shows_details="لوح توازن (وهمي)" in v1, restored=back)
    guard("L4", l4)

    def l5():
        lib = lambda q: ev(q, "()=>ARST.Library.all().map(x=>[x.id,x.rev,x.del||0]).sort()")
        go(pg, "#/backup", 600)
        with pg.expect_download() as dl: pg.click('[data-a="downloadBackup"]')
        bak = G + "/p3-with-library.arbak"; dl.value.save_as(bak); W(pg, 300); clear_modals(pg)
        body = json.load(open(bak, encoding="utf-8")); in_file = next((m for m in body["data"].get("meta", []) if m.get("key") == "library"), None)
        M = Device(pw, "p3-M", mobile=False); boot(M.pg, BASE2); q = M.pg
        new_ex(q, {"title": "تمرين على جهاز تاني (وهمي)", "cat": "تاني"}); mine = lib(q)
        def rst(path, mode):
            go(q, "#/backup", 600); q.set_input_files("#rstFile", path); W(q, 900)
            for _ in range(40):
                if modal_open(q): break
                W(q, 250)
            if mode == "merge": modal_btn(q, 0)
            else: modal_btn(q, 1); q.wait_for_selector("#mIn", timeout=10000); q.fill("#mIn", "استبدال"); q.click('#modal [data-mv="0"]')
            W(q, 2500); clear_modals(q)
        rst(bak, "merge"); merged = lib(q)
        rst(bak, "replace"); replaced = lib(q)
        snaps = ev(q, "async()=>(await ARST.DB.getAll('snapshots')).map(s=>({id:s.id,at:s.at,reason:s.reason})).sort((a,b)=>String(b.at).localeCompare(a.at))")
        safety = next((s for s in snaps if "استبدال" in (s["reason"] or "")), None)
        go(q, "#/backup", 600); q.click(f'[data-a="snapRestore"][data-id="{safety["id"]}"]'); W(q, 900); modal_btn(q, 1); q.wait_for_selector("#mIn", timeout=10000); q.fill("#mIn", "استبدال"); q.click('#modal [data-mv="0"]'); W(q, 2500); clear_modals(q)
        back = lib(q)
        rst(DATA + "/gen/dev2-backup.arbak", "replace"); after_120 = lib(q)
        M.close(); src = lib(pg)
        res("L5", in_file and set(map(tuple, src)) | set(map(tuple, mine)) == set(map(tuple, merged)) and replaced == src and back == merged and after_120 == merged,
            library_in_file=bool(in_file), device_own=mine, after_merge=merged, after_replace=replaced, after_safety_snapshot=back, after_120_backup_replace=after_120)
    guard("L5", l5)

    # ---------------- child file / compatibility ----------------
    def c1():
        go(pg, "#/childform/edit/" + urllib.parse.quote(KG[0], safe=""), 800); clear_modals(pg)
        pg.check(f'#cfDays input[value="{WD}"]'); pg.fill("#cfTime", "08:30"); pg.click('[data-a="saveChild"]'); W(pg, 900); clear_modals(pg)
        boot(pg, BASE2); s1 = ev(pg, "id=>ARST.Repo.children.get(id).schedule||null", KG[0])
        imp(pg, utp("p3-reimport.utp.json", [KG], links=True)); s2 = ev(pg, "id=>ARST.Repo.children.get(id).schedule||null", KG[0])
        res("C1", s1 and WD in s1["days"] and s1["time"] == "08:30" and s2 == s1, after_reload=s1, after_reimport=s2)
    guard("C1", c1)

    def c2():
        go(pg, "#/backup", 600)
        with pg.expect_download() as dl: pg.click('[data-a="downloadBackup"]')
        bak = G + "/p3-for-120.arbak"; dl.value.save_as(bak); W(pg, 300); clear_modals(pg)
        O = Device(pw, "p3-O", mobile=False); boot(O.pg, BASE2OLD); q = O.pg
        go(q, "#/backup", 600); q.set_input_files("#rstFile", bak); W(q, 900)
        for _ in range(40):
            if modal_open(q): break
            W(q, 250)
        modal_btn(q, 0); W(q, 2500); clear_modals(q)
        cO = counts(q); cA = counts(pg)
        L = R.get("_L") or {}; sid = L.get("s1")
        edit_session(q, sid, "اتعدّلت على 1.2.0 (وهمي)")
        go(q, "#/backup", 600)
        with q.expect_download() as dl: q.click('[data-a="downloadBackup"]')
        bak2 = G + "/p3-from-120.arbak"; dl.value.save_as(bak2); W(q, 300); O.close()
        N = Device(pw, "p3-N", mobile=False); boot(N.pg, BASE2); q = N.pg
        go(q, "#/backup", 600); q.set_input_files("#rstFile", bak2); W(q, 900)
        for _ in range(40):
            if modal_open(q): break
            W(q, 250)
        modal_btn(q, 0); W(q, 2500); clear_modals(q)
        s = ev(q, "async id=>{const s=await ARST.Repo.session(id);return {notes:s.notes,acts:s.activities.map(a=>[a.goalId||null,a.mode||null,!!a.ex])}}", sid)
        sched = ev(q, "id=>(ARST.Repo.children.get(id)||{}).schedule||null", KG[0]); N.close()
        res("C2", cO["children"] == cA["children"] and cO["sessions"] == cA["sessions"] and cO["plans"] == cA["plans"] and s["notes"] == "اتعدّلت على 1.2.0 (وهمي)"
            and any(x[2] for x in s["acts"]) and any(x[0] for x in s["acts"]) and sched, counts_120=cO, counts_source=cA, session_back=s, schedule_back=sched)
    guard("C2", c2)

    A.close()

R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
keys = [k for k in R if k[:1] in "GWRLC" and isinstance(R[k], dict) and "passed" in R[k]]
R["summary"] = {"passed": sum(R[k]["passed"] for k in keys), "total": len(keys), "failed": [k for k in keys if not R[k]["passed"]]}
R.pop("_L", None); save_json("results-p3.json", R); log("\nRESULT", R["summary"], "page errors:", len(R["page_errors"]))

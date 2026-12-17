"""AR Session Tracker v1.2.0 — live sync end-to-end (real Chrome + the real Code.gs in a local Apps Script stand-in).
   Google's network path is reproduced: POST script.google.com/…/exec → 302 → GET script.googleusercontent.com/macros/echo (CORS *).
   Usage: python3 test_sync_v120.py   (writes results JSON + screenshots to OUT)"""
import sys, os, json, time, subprocess, urllib.request, traceback, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serve import start
from fonts import install_routes
from playwright.sync_api import sync_playwright

DIST = os.environ.get("AR_DIST", "/home/claude/work/sys/app2/dist")
OUT = os.environ.get("AR_OUT", "/home/claude/work/out/sync"); os.makedirs(OUT, exist_ok=True)
CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nine-children.csv")
APORT, GPORT = 8781, 8790
BASE = f"http://127.0.0.1:{APORT}/AR-Session-Tracker.html"
GAS = f"http://127.0.0.1:{GPORT}"
R, ERRS = {}, []
def ok(k, c, info=None):
    R[k] = {"pass": bool(c), "info": info}
    print(("  ✓ " if c else "  ✗ ") + k + ("" if info is None else "  → " + json.dumps(info, ensure_ascii=False)[:280])); return c
def admin(op, **kw):
    req = urllib.request.Request(GAS + "/__admin", data=json.dumps(dict(op=op, **kw)).encode(), method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=20).read())
def sheet(name):
    d = admin("state")["sheets"].get(name) or []
    return {"head": d[0] if d else [], "rows": d[1:]}
def colv(t, h, row): return row[t["head"].index(h)]

gas = subprocess.Popen(["node", os.path.join(os.path.dirname(os.path.abspath(__file__)), "gas_server.js"), str(GPORT), os.environ.get("AR_LIVESYNC", "/home/claude/work/sys/live-sync")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
for _ in range(50):
    try: urllib.request.urlopen(GAS + "/__nope", timeout=1)
    except urllib.error.HTTPError: break
    except Exception: time.sleep(0.2)
httpd = start(DIST, APORT)
REQS = {"post": 0}
OFFLINE = {"on": False}   # المسارات المعترضة بتتجاهل وضع offline في Playwright، فبنقطعها بإيدينا
def routes(ctx):
    install_routes(ctx)
    def g(route):
        # Google: POST /exec → 302 → GET script.googleusercontent.com/macros/echo → JSON (CORS *).
        # Chromium doesn't re-intercept the hop of a fulfilled redirect, so the stand-in proxy follows it (like Google's edge) and returns the final JSON.
        u = route.request.url; path = u.split("script.google.com", 1)[1]
        if OFFLINE["on"]: route.abort("internetdisconnected"); return
        if route.request.method == "POST": REQS["post"] += 1
        resp = route.fetch(url=GAS + path, max_redirects=0)
        if resp.status in (301, 302, 303):
            p2 = resp.headers.get("location", "").split("script.googleusercontent.com", 1)[1]
            body = urllib.request.urlopen(GAS + p2, timeout=20).read()
            route.fulfill(status=200, headers={"access-control-allow-origin": "*", "content-type": "application/json; charset=utf-8"}, body=body)
        else:
            route.fulfill(response=resp)
    def gu(route):
        u = route.request.url; path = u.split("script.googleusercontent.com", 1)[1]
        route.fulfill(response=route.fetch(url=GAS + path))
    ctx.route("https://script.google.com/**", g)
    ctx.route("https://script.googleusercontent.com/**", gu)

def mk(b, mobile=True):
    kw = dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True) if mobile else dict(viewport={"width": 1280, "height": 900})
    c = b.new_context(locale="ar-EG", timezone_id="Africa/Cairo", accept_downloads=True, **kw); routes(c); return c
def op(c, url=BASE, tag="p"):
    pg = c.new_page(); pg.on("pageerror", lambda e: ERRS.append((tag, str(e)[:200]))); pg.on("console", lambda m: ERRS.append((tag, "console", m.text[:200])) if m.type == "error" and "ERR_INTERNET_DISCONNECTED" not in m.text and "Failed to load resource" not in m.text else None)
    pg.goto(url); pg.wait_for_function("()=>!document.body.classList.contains('booting')", timeout=20000); pg.wait_for_timeout(400); return pg
W = lambda pg, ms=350: pg.wait_for_timeout(ms)
go = lambda pg, h, ms=500: (pg.evaluate("h=>ARST.UI.go(h)", h), W(pg, ms))
ev = lambda pg, js, a=None: pg.evaluate(js, a)
def imp(pg):
    go(pg, "#/import", 400); pg.set_input_files("#impFile", CSV); pg.wait_for_selector("[data-a=impApply]", timeout=20000); pg.click("[data-a=impApply]"); pg.wait_for_selector(".ok-card", timeout=20000); W(pg, 300)
def clear(pg):
    for _ in range(4):
        if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')"):
            t = pg.inner_text("#modal"); pg.click('#modal [data-mv="1"]' if "جلسة مسجلة بالفعل" in t or "جلسة لم تُحفظ" in t else '#modal [data-mv="0"]'); W(pg, 350)
def record(pg, kid, resp=3, note=None, flag=False, absent=False, taps=None):
    """يسجّل جلسة من الشاشة السريعة ويرجّع عدد الضغطات اللي احتاجها الأخصائي"""
    go(pg, "#/session/new/" + kid, 700); clear(pg); n = 0
    if absent: pg.click('[data-a=att][data-v=absent]'); n += 1
    else:
        acts = pg.locator(".act"); k = acts.count()
        for i in range(k): acts.nth(i).locator(f".rb.r{resp if isinstance(resp,int) else resp[i%len(resp)]}").click(); n += 1; W(pg, 30)
    if note: pg.fill('[data-f="notes"]:not([data-alt])' if not absent else '[data-f="notes"][data-alt]', note)
    if flag: pg.click("[data-a=flag]"); n += 1
    W(pg, 150); pg.click("#saveBtn"); n += 1; W(pg, 300); clear(pg)
    pg.wait_for_function("()=>!ARST.UI.form", timeout=15000); W(pg, 200)
    return n
def wait_sync(pg, timeout=20000):
    pg.wait_for_function("async()=>ARST.Sync.on()&&(await ARST.Sync.dirty()).length===0&&!ARST.Sync.running", timeout=timeout); W(pg, 200)
def sess_rows(): return sheet("الجلسات")

try:
    admin("reset"); code = admin("pair", form={"specialist": "أ/ سارة محمد", "centerId": "nextstep"})["code"]
    vk = admin("state")["viewKey"]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--disable-background-networking"])
        c = mk(b); pg = op(c); imp(pg); go(pg, "#/", 600)
        kids = ev(pg, "ARST.Repo.childList().map(c=>c.id)")
        print("\n[A] الربط")
        ok("A1 not paired → no sync line, settings shows paste box", ev(pg, "(document.getElementById('syncLine')||{innerHTML:''}).innerHTML.trim()===''") and (go(pg, "#/settings", 500) or True) and ev(pg, "!!document.getElementById('syncCode')"))
        pg.fill("#syncCode", "نص من واتساب: " + code + " (كود الربط)"); pg.click("[data-a=syncPair]"); W(pg, 600)
        conf = pg.inner_text("#view")
        ok("A2 pasted code (inside WhatsApp text) → confirmation shows sheet, owner, center, specialist", "AR — متابعة الجلسات" in conf and "supervisor@example.org" in conf and "NextStep" in conf and "أ/ سارة محمد" in conf, conf[:160])
        pg.screenshot(path=OUT + "/A-pair-confirm.png")
        pg.click("#pairGo"); pg.wait_for_function("()=>location.hash==='#/settings'", timeout=15000); W(pg, 1200)
        card = pg.inner_text("#syncCard")
        ok("A3 paired + connection verified (ping reached the sheet) + code removed from the URL", "متصل" in card and len(sheet("الأجهزة")["rows"]) == 1 and "AR1." not in ev(pg, "location.href"), card[:140])
        ok("A4 specialist name taken from the code when empty", ev(pg, "ARST.Meta.settings().specialist") == "أ/ سارة محمد")
        pg.screenshot(path=OUT + "/A-settings-paired.png", full_page=True)
        bad = admin("pair", form={"specialist": "x", "centerId": "nextstep"})["code"][:-12] + "AAAAAAAAAAAA"
        ok("A5 corrupted / foreign code rejected with a clear message", "ده مش كود" in ev(pg, "c=>{try{ARST.Sync.decode(c);return ''}catch(e){return e.message}}", "hello") and ev(pg, "c=>{try{ARST.Sync.decode(c);return ''}catch(e){return e.message}}", bad) != "")

        print("\n[B] تسجيل سريع + وصول لحظي")
        go(pg, "#/", 500)
        t0 = time.time(); taps = record(pg, kids[0], resp=[3, 2, 3, 1, 3]); t_saved = time.time()
        home_hash = ev(pg, "location.hash")
        wait_sync(pg); t_acked = time.time()
        S = sess_rows()
        ok("B1 one session = (activities + save) taps; back to the children list", home_hash in ("#/", "") and taps <= 6, {"taps": taps, "hash": home_hash})
        ok("B2 session reached the sheet (1 row, server avg computed)", len(S["rows"]) == 1 and colv(S, "اسم الطفل", S["rows"][0]) and colv(S, "المتوسط ٪", S["rows"][0]) != "", {"avg": colv(S, "المتوسط ٪", S["rows"][0]), "child": colv(S, "اسم الطفل", S["rows"][0])})
        ok("B3 delivered within seconds of saving (local stand-in)", t_acked - t_saved < 6, round(t_acked - t_saved, 2))
        line = pg.inner_text("#syncLine")
        ok("B4 home line: كل الجلسات وصلت", "كل الجلسات وصلت" in line, line)
        first = ev(pg, "document.querySelector('#kids .kid')&&document.querySelector('#kids .kid').classList.contains('done')")
        ok("B5 recorded child moved below the ones still waiting today", first is False and ev(pg, "!!document.querySelector('.kdiv')"))
        pg.screenshot(path=OUT + "/B-home-after-save.png", full_page=True)
        go(pg, "#/child/" + kids[0] + "/sessions", 600); W(pg, 400)
        ok("B6 session card shows ☁️ delivered badge", ev(pg, "(document.querySelector('.cl')||{}).textContent") == "☁️")
        sid = ev(pg, "document.querySelector('.cl').dataset.sid")
        go(pg, "#/session/view/" + sid, 600); W(pg, 300)
        ok("B7 session view: «وصلت للمشرف»", "وصلت للمشرف" in pg.inner_text(".syncs"))
        go(pg, "#/session/new/" + kids[1], 700); clear(pg)
        ok("B8 quick form: activities first, details folded, legend shown", ev(pg, "!document.querySelector('details.more').open&&!document.querySelector('details.when').open&&!!document.querySelector('.rkey')&&document.querySelector('#whenTxt').textContent.startsWith('النهارده')"))
        pg.screenshot(path=OUT + "/B-quick-form.png", full_page=True)
        go(pg, "#/", 400)

        print("\n[C] انقطاع النت → طابور → إرسال تلقائي")
        c.set_offline(True); OFFLINE["on"] = True; W(pg, 300)
        for i in (2, 3, 4): record(pg, kids[i], resp=2, note="جلسة أثناء انقطاع النت " + str(i))
        W(pg, 2500); line = pg.inner_text("#syncLine")
        pend = ev(pg, "async()=>(await ARST.Sync.dirty()).length")
        ok("C1 offline: 3 sessions saved on device, queued, clear message", pend == 3 and "3 جلسات محفوظة على الجهاز" in line and len(sess_rows()["rows"]) == 1, {"pending": pend, "line": line[:90]})
        pg.screenshot(path=OUT + "/C-offline-queue.png", full_page=True)
        pg.reload(); pg.wait_for_function("()=>!document.body.classList.contains('booting')"); W(pg, 1500)
        ok("C2 reload while offline → queue survives (computed from the DB)", ev(pg, "async()=>(await ARST.Sync.dirty()).length") == 3)
        OFFLINE["on"] = False; c.set_offline(False); W(pg, 400)
        wait_sync(pg, 25000)
        S = sess_rows()
        ok("C3 back online → all 3 delivered automatically, no duplicates", len(S["rows"]) == 4 and len({r[0] for r in S["rows"]}) == 4, len(S["rows"]))

        print("\n[D] تعديل / حذف / حفظ مزدوج")
        sid2 = ev(pg, "async(k)=>(await ARST.Repo.sessions({childId:k}))[0].id", kids[2])
        go(pg, "#/session/edit/" + sid2, 800); clear(pg)
        pg.fill('[data-f="notes"]:not([data-alt])', "تعديل بعد الإرسال"); W(pg, 200); pg.click("#saveBtn"); W(pg, 500); clear(pg)
        wait_sync(pg)
        S = sess_rows(); row = [r for r in S["rows"] if r[0] == sid2][0]
        A = sheet("الأنشطة")
        ok("D1 edit after delivery → same row updated to rev 2 (no duplicate)", len(S["rows"]) == 4 and colv(S, "الإصدار", row) == 2 and colv(S, "ملاحظة الجلسة", row) == "تعديل بعد الإرسال")
        ok("D2 activities: old rev kept as حالي=لا, new rev current", any(r[0] == sid2 and r[2] == "لا" for r in A["rows"]) and any(r[0] == sid2 and r[2] == "نعم" for r in A["rows"]))
        ev(pg, "async(id)=>ARST.Repo.setDeleted('sessions',id,true,'session')", sid2); W(pg, 300); ev(pg, "ARST.Sync.kick(0)")
        wait_sync(pg)
        row = [r for r in sess_rows()["rows"] if r[0] == sid2][0]
        ok("D3 move to trash → row marked محذوفة on the sheet", colv(sess_rows(), "الحالة", row) == "محذوفة")
        go(pg, "#/session/new/" + kids[5], 700); clear(pg)
        for i in range(pg.locator(".act").count()): pg.locator(".act").nth(i).locator(".rb.r3").click()
        n0 = len(sess_rows()["rows"]); pg.dblclick("#saveBtn"); W(pg, 600); clear(pg); wait_sync(pg)
        ok("D4 double-tap save → exactly one row on the sheet", len(sess_rows()["rows"]) == n0 + 1)

        print("\n[E] تنبيهات المشرف")
        record(pg, kids[6], resp=1, note="الطفل رفض أغلب الأنشطة ومحتاج رأيك", flag=True); wait_sync(pg)
        record(pg, kids[7], absent=True, note="سفر"); wait_sync(pg)
        AL = sheet("التنبيهات"); mails = admin("state")["mails"]
        ok("E1 «أحتاج رأي المشرف» → alert row + email", any("رأي المشرف" in r[1] and "رفض أغلب الأنشطة" in r[5] for r in AL["rows"]) and any("رأي المشرف" in m["subject"] for m in mails), [m["subject"] for m in mails])
        ok("E2 absence → alert row + email", any("غياب" in r[1] for r in AL["rows"]) and any("غياب" in m["subject"] for m in mails))
        go(pg, "#/day", 600)
        ok("E3 day view counts flagged sessions", "طلب رأي المشرف" in pg.inner_text("#view"))

        print("\n[F] أعطال الخادم وإلغاء الكود")
        admin("mode", mode="html"); record(pg, kids[8], resp=3); W(pg, 2500)
        line = pg.evaluate("ARST.Sync.line()")
        ok("F1 server returns a Google HTML page → kept on device, explained, retried", "على الجهاز" in line and "Anyone" in json.dumps(ev(pg, "ARST.Sync.st()"), ensure_ascii=False), line[:140])
        admin("mode", mode="ok"); ev(pg, "ARST.Sync.now()"); wait_sync(pg)
        ok("F2 server back → delivered", ev(pg, "async()=>(await ARST.Sync.dirty()).length") == 0)
        pid = [x for x in admin("call", fn="listPairings")["result"] if x["active"] and x["specialist"] == "أ/ سارة محمد"][0]["id"]
        admin("call", fn="revokePairing", args=[pid])
        record(pg, kids[0], resp=2, note="بعد إلغاء الكود"); W(pg, 2500); go(pg, "#/", 500)
        before = REQS["post"]; W(pg, 8000); ev(pg, "ARST.Sync.kick(0)"); W(pg, 1500)
        line = pg.inner_text("#syncLine")
        ok("F3 revoked code → red line, session safe on device, no automatic retry storm", "متوقف" in line and REQS["post"] - before == 0 and ev(pg, "async()=>(await ARST.Repo.sessions()).some(s=>s.notes==='بعد إلغاء الكود')"), {"line": line[:100], "posts_during_wait": REQS["post"] - before})
        pg.screenshot(path=OUT + "/F-revoked.png", full_page=True)
        code2 = admin("pair", form={"specialist": "أ/ سارة محمد", "centerId": "nextstep"})["code"]
        go(pg, "#/pair/" + code2, 700); pg.click("#pairGo"); W(pg, 1500); wait_sync(pg)
        ok("F4 re-pair with a new code → queued session delivered", any(colv(sess_rows(), "ملاحظة الجلسة", r) == "بعد إلغاء الكود" for r in sess_rows()["rows"]))

        print("\n[G] الحماية بالرقم السري + القفل")
        go(pg, "#/settings", 500); pg.click("[data-a=pwEnable]"); W(pg, 400)
        pg.select_option('[data-k="kind"]', "pin"); pg.fill('[data-k="p1"]', "123456"); pg.fill('[data-k="p2"]', "123456")
        with pg.expect_download(): pg.click("#f2ok")
        pg.wait_for_function("()=>ARST.Codec.enabled", timeout=20000); W(pg, 800)
        ok("G1 6-digit PIN accepted (stored kind=pin)", ev(pg, "ARST.Sec.state().kind") == "pin")
        ev(pg, "()=>{ARST.Idle.lockNow();return true}"); W(pg, 600)
        ok("G2 lock screen uses the numeric keypad", ev(pg, "document.getElementById('lkIn').getAttribute('inputmode')") == "numeric")
        n_before = len(sess_rows()["rows"])
        pg.fill("#lkIn", "123456"); pg.click("#lkGo"); W(pg, 1200)
        record(pg, kids[1], resp=3, note="بعد التشفير"); wait_sync(pg)
        S = sess_rows(); r2 = [r for r in S["rows"] if colv(S, "ملاحظة الجلسة", r) == "بعد التشفير"]
        ok("G3 encrypted on device, still delivered readable to the sheet", len(S["rows"]) == n_before + 1 and r2 and colv(S, "اسم الطفل", r2[0]) not in ("", None), colv(S, "اسم الطفل", r2[0]) if r2 else None)
        ev(pg, "()=>{ARST.Idle.lockNow();return true}"); W(pg, 500)
        ok("G4 while locked: nothing is sent (state=lock)", ev(pg, "ARST.Sync.state().k") == "lock")
        pg.fill("#lkIn", "123456"); pg.click("#lkGo"); W(pg, 800)

        print("\n[H] الأسماء — جهاز جديد واستعادة")
        go(pg, "#/settings", 500); pg.uncheck("#syncNames"); W(pg, 400)
        record(pg, kids[3], resp=3, note="بدون اسم"); wait_sync(pg)
        S = sess_rows(); rr = [r for r in S["rows"] if colv(S, "ملاحظة الجلسة", r) == "بدون اسم"][0]
        ok("H1 «إرسال الأسماء» off → sheet gets the child code only", re.match(r"^[A-Z]{2}-[A-Z0-9]{1,5}$", str(colv(S, "اسم الطفل", rr))) is not None, colv(S, "اسم الطفل", rr))
        go(pg, "#/settings", 500); pg.check("#syncNames"); W(pg, 300)
        go(pg, "#/backup", 600)
        with pg.expect_download() as d: pg.click("[data-a=downloadBackup]")
        bak = OUT + "/H-backup.arbak"; d.value.save_as(bak)
        rows_before = len(sess_rows()["rows"])
        c2 = mk(b); p2 = op(c2, tag="p2")
        go(p2, "#/backup", 500); p2.set_input_files("#rstFile", bak); W(p2, 600)
        p2.fill("#pwIn", "123456"); p2.click("#pwOk"); W(p2, 900)
        p2.click('#modal [data-mv="0"]'); W(p2, 1500)
        if not ev(p2, "document.querySelector('#modal').hidden"): p2.click('#modal [data-mv="0"]'); W(p2, 300)
        go(p2, "#/pair/" + code2, 700); p2.click("#pairGo"); W(p2, 1500)
        if ev(p2, "!!document.getElementById('lock')&&!document.getElementById('lock').hidden"): pass
        wait_sync(p2, 30000)
        S = sess_rows(); nrows = len(S["rows"])
        ok("H2 restore on a new device + pair → resends everything, sheet has no duplicates", nrows == rows_before and len({r[0] for r in S["rows"]}) == nrows, {"before": rows_before, "after": nrows})
        ok("H3 server alerts not re-fired by the restore", len(sheet("التنبيهات")["rows"]) == len(AL["rows"]))
        c2.close()

        print("\n[I] لوحة المتابعة (المشرف)")
        cd = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, locale="ar-EG", timezone_id="Africa/Cairo"); install_routes(cd)
        dp = cd.new_page(); dp.on("pageerror", lambda e: ERRS.append(("dash", str(e)[:200])))
        dp.goto(GAS + "/dash?k=" + vk); dp.wait_for_selector(".kpi", timeout=15000); dp.wait_for_function("()=>document.querySelectorAll('#feed .it').length>0", timeout=15000); W(dp, 600)
        kp = dp.inner_text("#kpis"); fd = dp.locator("#feed .it").count(); al = dp.locator("#alerts .al").count()
        ok("I1 dashboard: today KPIs, live feed, open alerts", fd >= 8 and al >= 2 and "جلسات اليوم" in kp, {"feed": fd, "alerts": al})
        dp.screenshot(path=OUT + "/I-dashboard-mobile.png", full_page=True)
        dp.locator("[data-res]").first.click(); W(dp, 1500)
        ok("I2 «تمت المراجعة» resolves the alert", dp.locator("#alerts .al").count() == al - 1)
        dp.locator("#feed .it").first.click(); dp.wait_for_selector("#drB .sr", timeout=10000); W(dp, 500)
        ok("I3 child drawer: history + activities", dp.locator("#drB .sr").count() >= 1 and "✓" in dp.inner_text("#drB"))
        dp.screenshot(path=OUT + "/I-dashboard-child.png", full_page=False)
        dp.click("#drX"); n_feed = dp.locator("#feed .it").count()
        record(pg, kids[4], resp=3, note="جلسة جديدة أثناء فتح اللوحة"); wait_sync(pg)
        dp.click("#rf"); W(dp, 1500)
        ok("I4 new session appears on refresh (auto every 15s), highlighted", dp.locator("#feed .it").count() == n_feed + 1 and dp.locator("#feed .it.new").count() >= 1)
        dp.set_viewport_size({"width": 1280, "height": 900}); dp.evaluate("scrollTo(0,0)"); W(dp, 400); dp.screenshot(path=OUT + "/I-dashboard-desktop.png", full_page=False)
        bad = cd.new_page(); bad.goto(GAS + "/dash?k=wrong"); W(bad, 1500)
        ok("I5 wrong key → no data", "مفتاح" in bad.inner_text("body") and bad.locator("#feed .it").count() == 0)
        cd.close()
        st = admin("state")
        ok("I6 no device text ever became a sheet formula", not st["formulaHits"])
        ok("I7 requests were simple text/plain POSTs (no CORS preflight)", all(x["ct"].startswith("text/plain") for x in st["posts"]))
        b.close()
except Exception as e:
    traceback.print_exc(); ok("exception", False, str(e)[:300])
finally:
    gas.terminate()
ok("Z no page errors", not [e for e in ERRS], ERRS[:5])
n = sum(1 for v in R.values() if v["pass"]); print(f"\nRESULT: {n}/{len(R)} passed")
json.dump(R, open(OUT + "/test-results-sync-v120.json", "w"), ensure_ascii=False, indent=1)

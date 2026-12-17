"""C3 suite — expectations: tests/expectations/c3.md (frozen before this file first ran).
Fake data only: every child name ends in «(وهمي)». Runs inside a run folder made by tests/run_all.sh (AR_LAB) against ONE client build
(site/app2) and the run's sheet script (AR_GAS; <run>/gas-s1 and <run>/gas-s3 are used by the in-place upgrade row C21).
Each row records what every device shows, the sheet row, and the invariant I1–I3; `ok` = the row's TARGET criterion (C3 client + C3 sheet).
Writes OUT/results-c3.json. Usage: AR_LAB=<run> python3 -B test_c3.py [C01 C08 ...]   (or C3_ONLY="C01 C08")"""
import os, sys, re, json, time, base64, datetime, traceback, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lab", "harness"))
from lab import *
from playwright.sync_api import sync_playwright

ARGS = [a for a in sys.argv[1:] if re.match(r"^[CL]\d", a)] or os.environ.get("C3_ONLY", "").split()
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "build": BASE2}
G = OUT + "/c3"; os.makedirs(G, exist_ok=True)
HAS_S3 = os.path.exists(LAB + "/gas-s3/Code.gs")
PW1 = "Test-Pass-2026"

def want(k): return not ARGS or any(k.startswith(a) for a in ARGS)
def res(k, ok, **info):
    R[k] = dict(ok=bool(ok), **info)
    log(("  ✓ " if ok else "  ✗ ") + k, json.dumps(info, ensure_ascii=False)[:700]); save_json("results-c3.json", R)
def note(k, **info):
    R[k] = dict(info=True, ok=None, **info); log("  ℹ " + k, json.dumps(info, ensure_ascii=False)[:700]); save_json("results-c3.json", R)
def skip(k, why):
    R[k] = {"skipped": why}; log("  - " + k, "skipped:", why); save_json("results-c3.json", R)
def guard(k, fn, cond=True, why=""):
    if not want(k): return
    if not cond: skip(k, why); return
    try: fn()
    except Exception as e:
        R[k] = {"error": repr(e)[:400], "trace": traceback.format_exc()[-1800:], "ok": False}; log("  ✗ " + k, "ERROR", repr(e)[:300]); save_json("results-c3.json", R)

# ------------------------------------------------------------------ app helpers (same steps as the v141 suite)
def boot(pg, url):
    pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 500); clear_modals(pg)
def today(pg): return ev(pg, "ARST.U.today()")
def day(pg, n): return (datetime.date.fromisoformat(today(pg)) - datetime.timedelta(days=n)).isoformat()
G1 = [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": "هدف قصير (وهمي)"}]
A2 = [{"id": "a1", "title": "نشاط أول (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط تاني (وهمي)", "goalIds": ["g2"]}]
def plan_file(kid):
    p = {"schema": "ar.utp", "schemaVersion": 1, "id": "c3-plan-" + kid[0].split(":")[-1], "version": 1, "domain": "generic", "title": "خطة اختبار C3 (وهمي)",
         "schedule": {"sessionsPerWeek": 2, "sessionMinutes": 45}, "child": {"id": kid[0], "name": kid[1], "dob": "2020-03-03", "sex": "f"}, "goals": G1, "activities": A2}
    path = G + "/plan-%s.utp.json" % kid[0].split(":")[-1]; json.dump([p], open(path, "w", encoding="utf-8"), ensure_ascii=False); return path
def imp(pg, path):
    import_file(pg, path); pg.click("[data-a=impApply]"); W(pg, 800)
    for _ in range(3):
        if modal_open(pg):
            btns = ev(pg, "()=>[...document.querySelectorAll('#modal [data-mv]')].map(b=>b.innerText)")
            j = next((x for x, t in enumerate(btns) if "استيراد" in t or "تفعيل" in t), 0); modal_btn(pg, j); W(pg, 500)
    pg.wait_for_selector(".ok-card", timeout=30000); W(pg, 400)
def sids(pg, cid): return ev(pg, "async id=>(await ARST.Repo.sessions({childId:id})).map(s=>s.id)", cid)
def version(pg): return ev(pg, "ARST.APP.version")
def session(pg, cid, date, note):
    """records a session through the form; 1.2.0 has the older form (goals as chips) — same fields used here"""
    before = set(sids(pg, cid))
    go(pg, "#/session/new/" + cid, 700); clear_modals(pg)
    ev(pg, "()=>{document.querySelectorAll('details').forEach(d=>d.open=true);return 1}"); pg.fill('[data-f="date"]', date); pg.dispatch_event('[data-f="date"]', "change"); W(pg, 150)
    acts = pg.locator(".act")
    for i in range(acts.count()): acts.nth(i).locator(".rb.r2").click(); W(pg, 40)
    pg.fill('[data-f="notes"]:not([data-alt])', note); W(pg, 150); pg.click("#saveBtn"); W(pg, 500); clear_modals(pg)
    pg.wait_for_function("()=>!ARST.UI.form", timeout=15000); W(pg, 250)
    new = [x for x in sids(pg, cid) if x not in before]; return new[0] if new else None
def download_backup(pg, name):
    go(pg, "#/backup", 600)
    with pg.expect_download() as d: pg.click('[data-a="downloadBackup"]')
    p = G + "/" + name; d.value.save_as(p); W(pg, 300); clear_modals(pg); return p
def restore(pg, path, mode="merge"):
    go(pg, "#/backup", 600); clear_modals(pg); pg.set_input_files("#rstFile", path); W(pg, 900)
    for _ in range(60):
        if modal_open(pg): break
        W(pg, 250)
    txt = modal_text(pg); out = {"done": None, "refused": None}
    if "دمج (موصى به)" in txt and "استبدال كامل" in txt:
        if mode == "merge": modal_btn(pg, 0)
        else:
            modal_btn(pg, 1); pg.wait_for_selector("#mIn", timeout=10000); pg.fill("#mIn", "استبدال"); W(pg, 100); pg.click('#modal [data-mv="0"]')
        for _ in range(80):
            t = modal_text(pg)
            if "تمت الاستعادة" in t or "فشل" in t: break
            W(pg, 250)
        out["done"] = modal_text(pg)[:160]; clear_modals(pg)
    else: out["refused"] = txt[:200]; clear_modals(pg)
    return out
def syncs_text(pg, sid):
    go(pg, "#/session/view/" + sid, 900); clear_modals(pg); W(pg, 300)
    return ev(pg, "()=>{const e=document.querySelector('[data-syncs]');return e?e.innerText:''}")
def new_code(): return admin("pair", form={"specialist": "أخصائي تجريبي C3 (وهمي)", "centerId": "nextstep"})["code"]
def token_of(code):
    b = code.split("AR1.", 1)[1]; b += "=" * (-len(b) % 4); return json.loads(base64.urlsafe_b64decode(b).decode("utf-8"))
def recode(code, new_url):
    o = token_of(code); o["u"] = new_url; return "AR1." + base64.urlsafe_b64encode(json.dumps(o, ensure_ascii=False).encode("utf-8")).decode().rstrip("=")
def kick(pg): ev(pg, "async()=>{try{await ARST.Sync.run(true)}catch(e){}return 1}"); W(pg, 800)
def auto(pg): ev(pg, "()=>{ARST.Sync.kick(0);return 1}")

# ------------------------------------------------------------------ what a device shows, what the sheet holds, and the invariant
ST_JS = """async id=>{const S=ARST.Sync,s=await ARST.Repo.session(id),rev=s?s._rev:0,a=S.acks.get(id)||null;
  let st=S.stateOf?S.stateOf(id,rev):null;
  if(!st){const div=S.diverged?S.diverged().some(x=>x.id===id):false,ack=S.acked(id,rev),pend=(await S.dirty()).includes(id);st=div?"diverged":ack?"delivered":pend?"pending":"other"}
  const q=a&&a.q||{};
  return {st,rev,upd:String((s&&(s._upd||s.updatedAt))||"").replace("T"," ").slice(0,19),notes:String(s&&s.notes||""),
          how:a&&a.how||null,why:a&&a.sv&&a.sv.why||null,mine:a&&a.sv&&a.sv.mine!=null?a.sv.mine:null,qst:q.st||null,qwhy:q.why||null,raw:a?(a.st||null):null}}"""
def st_of(pg, sid): return ev(pg, ST_JS, sid)
def rows_of(sid): return [x for x in sheet("الجلسات") if x["معرف الجلسة"] == sid]
def inv(devs, sid, texts=True):
    rows = rows_of(sid); r = rows[0] if rows else None
    out = {"sheet_rows": len(rows), "sheet": ({"rev": r["الإصدار"], "stamp": r["آخر تعديل (الجهاز)"], "notes": r["ملاحظة الجلسة"]} if r else None), "viol": [], "dev": {}}
    if len(rows) > 1: out["viol"].append("I3 duplicate rows")
    for name, pg in devs:
        s = st_of(pg, sid)
        eq = bool(r) and str(r["الإصدار"]) == str(s["rev"]) and str(r["آخر تعديل (الجهاز)"]) == s["upd"] and str(r["ملاحظة الجلسة"]) == s["notes"]
        if s["st"] == "delivered" and not eq: out["viol"].append("I1 %s: ☁️ but the sheet holds another copy" % name)
        if s["st"] == "diverged" and eq: out["viol"].append("I2 %s: ⚠️ but the sheet holds this copy" % name)
        s["eq"] = eq
        if texts: s["text"] = syncs_text(pg, sid)[:220]
        out["dev"][name] = s
    return out
def lbl(o): return " ".join("%s:%s" % (n, d["st"] + ("/" + d["qst"] if d.get("qst") else "")) for n, d in o["dev"].items())

with sync_playwright() as pw:
    serve(); gas_start()
    probe = Device(pw, "c3-probe", mobile=False); boot(probe.pg, BASE2)
    R["version"] = version(probe.pg); R["channel"] = ev(probe.pg, "ARST.APP.channel||'release'"); probe.close()
    c0 = new_code(); t0 = token_of(c0)["t"]
    pr = post_raw({"format": "ar.session-sync", "v": 1, "kind": "ping", "token": t0, "device": {"id": "dev-probe"}, "app": {"version": "probe"}, "sessions": []})
    R["sheet"] = {"version": (pr.get("app") or {}).get("version"), "api": (pr.get("sync") or {}).get("api", 1)}
    IS120 = R["version"].startswith("1.2"); IS_C3 = "c3" in R["version"]
    log("client", R["version"], "sheet", R["sheet"])

    def dev(name, url=BASE2): d = Device(pw, name, mobile=False); boot(d.pg, url); return d
    def paired(name, K, code=None, url=BASE2):
        d = dev(name, url); imp(d.pg, plan_file(K)); pair(d.pg, code or new_code()); wait_sync(d.pg); return d
    def shared(K, tag, two=True, code=None):
        """A records a session; B gets it by a merge restore of A's backup and pairs with the same code (two devices, one session)"""
        code = code or new_code(); A = paired("c3-A", K, code=code); pa = A.pg
        sid = session(pa, K[0], day(pa, 3), "%s — أصل الجلسة على A (وهمي)" % tag); wait_sync(pa)
        if not two: return code, A, None, sid
        bak = download_backup(pa, "%s-A.arbak" % tag); B = dev("c3-B"); restore(B.pg, bak); pair(B.pg, code); wait_sync(B.pg, 60000)
        return code, A, B, sid
    def edit(pg, sid, note): edit_session(pg, sid, note)

    # ============================================================== one device
    def c01():
        admin("reset"); K = ("ar:c3:k0001", "طفل C3 نجاح (وهمي)"); A = paired("c3-A", K); pa = A.pg
        box = {}
        def on_resp(r):
            # (C3 test fix 3) the harness answers the POST itself (it follows the 302 to the emulator), so the reply is the POST's response
            if "script.google.com" in r.url and r.request.method == "POST":
                try: j = r.json(); box["ack"] = (j.get("acks") or [None])[0] or box.get("ack")
                except Exception: pass
        pa.on("response", on_resp)
        sid = session(pa, K[0], day(pa, 2), "C01 جلسة عادية (وهمي)"); wait_sync(pa); o = inv([("A", pa)], sid); A.close()
        ack = box.get("ack") or {}
        res("C01", not o["viol"] and o["dev"]["A"]["st"] == "delivered" and o["sheet_rows"] == 1 and ack.get("match") is True, label=lbl(o), inv=o, ack=ack)
    guard("C01", c01)

    def c02():
        admin("reset"); K = ("ar:c3:k0002", "طفل C3 ضياع الرد (وهمي)"); A = paired("c3-A", K); pa = A.pg
        A.offline["drop_reply"] = 1; sid = session(pa, K[0], day(pa, 2), "C02 الرد ضاع (وهمي)")
        for _ in range(60):
            if A.offline.get("dropped"): break
            W(pa, 250)
        wait_sync(pa, 120000); o = inv([("A", pa)], sid); A.close()
        d = o["dev"]["A"]
        res("C02", not o["viol"] and d["st"] == "delivered" and d["how"] == "lost-reply" and o["sheet_rows"] == 1 and "الرد الأول ضاع" in d["text"],
            label=lbl(o), reply_dropped=A.offline.get("dropped"), inv=o)
    guard("C02", c02)

    def c03():
        admin("reset"); K = ("ar:c3:k0003", "طفل C3 طلب ما وصلش (وهمي)"); A = paired("c3-A", K); pa = A.pg
        A.offline["on"] = True; sid = session(pa, K[0], day(pa, 2), "C03 الطلب ما وصلش (وهمي)"); kick(pa); online = ev(pa, "()=>navigator.onLine")
        rows_while = len(rows_of(sid)); A.offline["on"] = False; auto(pa); wait_sync(pa, 120000); o = inv([("A", pa)], sid); A.close()
        res("C03", not o["viol"] and o["dev"]["A"]["st"] == "delivered" and o["sheet_rows"] == 1 and rows_while == 0, label=lbl(o), online_while_failing=online, rows_while_failing=rows_while, inv=o)
    guard("C03", c03)

    def c04():
        admin("reset"); K = ("ar:c3:k0004", "طفل C3 أوفلاين (وهمي)"); A = paired("c3-A", K); pa = A.pg
        A.set_offline(True); W(pa, 400); sid = session(pa, K[0], day(pa, 2), "C04 اتسجلت أوفلاين (وهمي)"); kick(pa)
        before = st_of(pa, sid)["st"]; A.set_offline(False); W(pa, 600); auto(pa); wait_sync(pa, 120000); o = inv([("A", pa)], sid); A.close()
        res("C04", not o["viol"] and before == "pending" and o["dev"]["A"]["st"] == "delivered" and o["sheet_rows"] == 1, label=lbl(o), while_offline=before, inv=o)
    guard("C04", c04)

    def c05():
        admin("reset"); K = ("ar:c3:k0005", "طفل C3 وصول متأخر (وهمي)"); A = paired("c3-A", K); pa = A.pg
        gas_mode("slow1"); sid = session(pa, K[0], day(pa, 2), "C05 الطلب وصل بعد ما الجهاز استسلم (وهمي)")
        W(pa, 42000); rows_after_late = len(rows_of(sid)); wait_sync(pa, 150000); o = inv([("A", pa)], sid); A.close()
        d = o["dev"]["A"]
        res("C05", not o["viol"] and d["st"] == "delivered" and o["sheet_rows"] == 1 and rows_after_late == 1 and d["eq"], label=lbl(o), late_request_wrote=rows_after_late == 1, inv=o)
    guard("C05", c05)

    def c06():
        admin("reset"); K = ("ar:c3:k0006", "طفل C3 حفظ ثم خطأ (وهمي)"); A = paired("c3-A", K); pa = A.pg
        gas_mode("storeerr"); sid = session(pa, K[0], day(pa, 2), "C06 الشيت حفظ ورد بخطأ (وهمي)"); W(pa, 3000)
        rows_after_err = len(rows_of(sid)); err = ev(pa, "()=>ARST.Sync.st().lastError||''"); wait_sync(pa, 120000); o = inv([("A", pa)], sid); A.close()
        res("C06", not o["viol"] and o["dev"]["A"]["st"] == "delivered" and o["sheet_rows"] == 1 and rows_after_err == 1, label=lbl(o), stored_before_error=rows_after_err == 1, error_shown=err[:80], inv=o)
    guard("C06", c06)

    # ============================================================== two devices, one session
    def c07():
        admin("reset"); K = ("ar:c3:k0007", "طفل C3 تعارض حقيقي (وهمي)"); code, A, B, sid = shared(K, "C07"); pa, pb = A.pg, B.pg
        edit(pa, sid, "C07 تعديل A (وهمي)"); wait_sync(pa); edit(pb, sid, "C07 تعديل B (وهمي)"); wait_sync(pb)
        o = inv([("A", pa), ("B", pb)], sid); A.close(); B.close()
        res("C07", not o["viol"] and o["dev"]["A"]["st"] == "delivered" and o["dev"]["B"]["st"] == "diverged" and "نسخة تانية" in o["dev"]["B"]["text"], label=lbl(o), inv=o)
    guard("C07", c07, not IS120, "two-device rows need the 1.4 backup screen")

    def c08():
        admin("reset"); K = ("ar:c3:k0008", "طفل C3 D4f (وهمي)"); code, A, B, sid = shared(K, "C08"); pa, pb = A.pg, B.pg
        B.offline["on"] = True; edit(pb, sid, "C08 تعديل B والنت ضعيف (وهمي)"); kick(pb); online = ev(pb, "()=>navigator.onLine")
        edit(pa, sid, "C08 تعديل A (وهمي)"); wait_sync(pa)
        B.offline["on"] = False; auto(pb); wait_sync(pb, 120000); o = inv([("A", pa), ("B", pb)], sid); A.close(); B.close()
        res("C08", not o["viol"] and o["dev"]["A"]["st"] == "delivered" and o["dev"]["B"]["st"] == "diverged" and "نسخة تانية" in o["dev"]["B"]["text"],
            label=lbl(o), browser_online_while_failing=online, inv=o)
    guard("C08", c08, not IS120, "two-device rows need the 1.4 backup screen")

    def c09():
        admin("reset"); K = ("ar:c3:k0009", "طفل C3 الترتيب العكسي (وهمي)"); code, A, B, sid = shared(K, "C09"); pa, pb = A.pg, B.pg
        B.offline["drop_reply"] = 1; edit(pb, sid, "C09 تعديل B وصل ورده ضاع (وهمي)")
        for _ in range(60):
            if B.offline.get("dropped"): break
            W(pb, 250)
        edit(pa, sid, "C09 تعديل A بعده (وهمي)"); wait_sync(pa); wait_sync(pb, 120000)
        o = inv([("A", pa), ("B", pb)], sid); A.close(); B.close()
        res("C09", not o["viol"] and o["dev"]["A"]["st"] == "diverged" and o["dev"]["B"]["st"] == "delivered", label=lbl(o), b_reply_dropped=B.offline.get("dropped"), inv=o)
    guard("C09", c09, not IS120, "two-device rows need the 1.4 backup screen")

    def c10():
        admin("reset"); K = ("ar:c3:k0010", "طفل C3 D4f متأخر (وهمي)"); code, A, B, sid = shared(K, "C10"); pa, pb = A.pg, B.pg
        gas_mode("slow1"); edit(pb, sid, "C10 تعديل B وطلبه اتأخر (وهمي)"); W(pb, 2500)
        edit(pa, sid, "C10 تعديل A وصل الأول (وهمي)"); wait_sync(pa); sheet_after_a = (rows_of(sid) or [{}])[0].get("ملاحظة الجلسة")
        W(pb, 40000); wait_sync(pb, 150000); o = inv([("A", pa), ("B", pb)], sid); A.close(); B.close()
        res("C10", not o["viol"] and o["dev"]["A"]["st"] == "delivered" and o["dev"]["B"]["st"] == "diverged", label=lbl(o), sheet_after_A=sheet_after_a, inv=o)
    guard("C10", c10, not IS120, "two-device rows need the 1.4 backup screen")

    def c11():
        admin("reset"); K = ("ar:c3:k0011", "طفل C3 نسخة أحدث (وهمي)"); code, A, B, sid = shared(K, "C11"); pa, pb = A.pg, B.pg
        edit(pa, sid, "C11 تعديل A أول (وهمي)"); wait_sync(pa); edit(pa, sid, "C11 تعديل A تاني (وهمي)"); wait_sync(pa)
        edit(pb, sid, "C11 تعديل B على نسخة قديمة (وهمي)"); wait_sync(pb); o = inv([("A", pa), ("B", pb)], sid); A.close(); B.close()
        t = o["dev"]["B"]["text"]
        res("C11", not o["viol"] and o["dev"]["B"]["st"] == "diverged" and "نسخة تانية" in t and "أحدث" in t and o["dev"]["A"]["st"] == "delivered", label=lbl(o), inv=o)
    guard("C11", c11, not IS120, "two-device rows need the 1.4 backup screen")

    BAD_ID_JS = """async([src,id,note])=>{const s=await ARST.Repo.session(src);const n=Object.assign({},s,{id,nonce:'',notes:note});delete n._rev;delete n._upd;
      await ARST.Repo.saveSession(n,{isNew:true,note:'C3: جلسة بمعرف غير معتاد (محاكاة)'});ARST.Sync.kick(0);return id}"""
    def c12():
        admin("reset"); K = ("ar:c3:k0012", "طفل C3 مرفوضة (وهمي)"); A = paired("c3-A", K); pa = A.pg
        ok_id = session(pa, K[0], day(pa, 3), "C12 جلسة عادية (وهمي)"); wait_sync(pa)
        bad = ev(pa, BAD_ID_JS, [ok_id, "s-مرفوضة-" + str(int(time.time())), "C12 جلسة معرفها مرفوض (وهمي)"])
        n = {"n": 0}
        pa.on("request", lambda rq: n.__setitem__("n", n["n"] + (1 if rq.method == "POST" and "script.google.com" in rq.url and bad in (rq.post_data or "") else 0)))
        W(pa, 2500); wait_sync(pa, 60000); n1 = n["n"]; W(pa, 12000); n2 = n["n"]
        sb = st_of(pa, bad); so = st_of(pa, ok_id); txt = syncs_text(pa, bad); rows = rows_of(bad); A.close()
        res("C12", sb["st"] == "rejected" and "رفض" in txt and so["st"] == "delivered" and not rows and n2 == n1, bad=sb, other=so, text=txt[:160], sheet_rows=len(rows), sends=[n1, n2])
    guard("C12", c12)

    def c13():
        admin("reset"); K = ("ar:c3:k0013", "طفل C3 تكرار الطلب (وهمي)"); A = paired("c3-A", K); pa = A.pg
        box = {}
        def on_req(rq):
            if rq.method == "POST" and "script.google.com" in rq.url and '"kind":"sessions"' in (rq.post_data or "") and "body" not in box: box["body"] = rq.post_data
        pa.on("request", on_req)
        sid = session(pa, K[0], day(pa, 2), "C13 طلب هيتكرر (وهمي)"); wait_sync(pa); kick(pa); kick(pa)
        replays = [post_raw(json.loads(box["body"])) for _ in range(2)] if box.get("body") else []
        acks = [(r.get("acks") or [{}])[0] for r in replays]; kick(pa); o = inv([("A", pa)], sid); A.close()
        res("C13", not o["viol"] and o["sheet_rows"] == 1 and o["dev"]["A"]["st"] == "delivered" and len(acks) == 2 and all(a.get("status") == "same" and a.get("match") is True for a in acks),
            label=lbl(o), replay_acks=acks, inv=o)
    guard("C13", c13)

    def c14():
        admin("reset"); K = ("ar:c3:k0014", "طفل C3 أوفلاين ثم رد ضايع (وهمي)"); A = paired("c3-A", K); pa = A.pg
        A.set_offline(True); W(pa, 400); sid = session(pa, K[0], day(pa, 2), "C14 أوفلاين ثم الرد ضاع (وهمي)"); kick(pa)
        A.offline["drop_reply"] = 1; A.set_offline(False); W(pa, 600); auto(pa)
        for _ in range(80):
            if A.offline.get("dropped"): break
            W(pa, 250)
        wait_sync(pa, 120000); o = inv([("A", pa)], sid); A.close(); d = o["dev"]["A"]
        res("C14", not o["viol"] and d["st"] == "delivered" and d["how"] == "lost-reply" and o["sheet_rows"] == 1, label=lbl(o), reply_dropped=A.offline.get("dropped"), inv=o)
    guard("C14", c14)

    # ============================================================== restore, URL, local evidence
    def c15():
        admin("reset"); K = ("ar:c3:k0015", "طفل C3 دمج مع كلمة سر (وهمي)"); code = new_code(); A = paired("c3-A", K, code=code); pa = A.pg
        ids = [session(pa, K[0], day(pa, n), "C15 جلسة %d (وهمي)" % n) for n in (4, 3)]; wait_sync(pa); bak = download_backup(pa, "C15-A.arbak")
        B = dev("c3-B"); pb = B.pg
        enc = ev(pb, "async()=>{try{await ARST.Sec.migrate({enabled:true,pass:'كلمة-سر-وهمية-C3',kind:'pass'});await ARST.Repo.reload();return ARST.Codec.enabled}catch(e){return 'ERR '+e.message}}")
        out = restore(pb, bak, "merge"); pair(pb, code); wait_sync(pb, 60000)
        os_ = {i: inv([("A", pa), ("B", pb)], i, texts=False) for i in ids}; A.close(); B.close()
        allok = all(not o["viol"] and o["dev"]["B"]["st"] == "delivered" and o["sheet_rows"] == 1 for o in os_.values())
        res("C15", allok and enc is True, b_encrypted=enc, restore=out, label={i: lbl(o) for i, o in os_.items()}, inv=os_)
    guard("C15", c15, not IS120, "two-device rows need the 1.4 backup screen")

    def c16():
        admin("reset"); K = ("ar:c3:k0016", "طفل C3 استبدال ورابط جديد (وهمي)"); code = new_code(); A = paired("c3-A", K, code=code); pa = A.pg
        ids = [session(pa, K[0], day(pa, n), "C16 جلسة %d (وهمي)" % n) for n in (4, 3)]; wait_sync(pa); bak = download_backup(pa, "C16-A.arbak")
        B = dev("c3-B"); pb = B.pg; out = restore(pb, bak, "replace"); pair(pb, code); wait_sync(pb, 60000)
        after_replace = {i: inv([("B", pb)], i, texts=False) for i in ids}
        c2 = recode(new_code(), "https://script.google.com/macros/s/AKfycbNEW_DEPLOYMENT_ID_9876543210/exec")
        ev(pa, "async()=>{await ARST.Sync.unpair();return 1}"); W(pa, 400); pair(pa, c2); wait_sync(pa, 60000)
        after_url = {i: inv([("A", pa)], i, texts=False) for i in ids}; A.close(); B.close()
        ok1 = all(not o["viol"] and o["dev"]["B"]["st"] == "delivered" and o["sheet_rows"] == 1 for o in after_replace.values())
        ok2 = all(not o["viol"] and o["dev"]["A"]["st"] == "delivered" and o["sheet_rows"] == 1 for o in after_url.values())
        res("C16", ok1 and ok2, replace=out, label_replace={i: lbl(o) for i, o in after_replace.items()}, label_new_url={i: lbl(o) for i, o in after_url.items()}, inv_replace=after_replace, inv_url=after_url)
    guard("C16", c16, not IS120, "two-device rows need the 1.4 backup screen")

    def c17():
        admin("reset"); K = ("ar:c3:k0017", "طفل C3 أدلة محلية اتمسحت (وهمي)"); A = paired("c3-A", K); pa = A.pg
        ids = [session(pa, K[0], day(pa, n), "C17 جلسة %d (وهمي)" % n) for n in (4, 3)]; wait_sync(pa)
        ev(pa, "async()=>{await ARST.DB.tx(['sync'],'readwrite',S=>S.sync.clear());await ARST.Meta.set('syncRecv',{});await ARST.Sync.loadAcks();ARST.Sync.kick(0);return 1}")
        W(pa, 1500); wait_sync(pa, 60000); os_ = {i: inv([("A", pa)], i, texts=False) for i in ids}; A.close()
        res("C17", all(not o["viol"] and o["dev"]["A"]["st"] == "delivered" and o["sheet_rows"] == 1 for o in os_.values()), label={i: lbl(o) for i, o in os_.items()}, inv=os_)
    guard("C17", c17)

    def c18():
        admin("reset"); K = ("ar:c3:k0018", "طفل C3 رجوع لنسخة أقدم (وهمي)"); A = paired("c3-A", K); pa = A.pg
        sid = session(pa, K[0], day(pa, 3), "C18 النسخة 1 (وهمي)"); wait_sync(pa); bak = download_backup(pa, "C18-v1.arbak")
        edit(pa, sid, "C18 النسخة 2 اتسلمت (وهمي)"); wait_sync(pa)
        out = restore(pa, bak, "replace"); W(pa, 1500); auto(pa); wait_sync(pa, 60000); o1 = inv([("A", pa)], sid)
        edit(pa, sid, "C18 تعديل بعد الرجوع (وهمي)"); wait_sync(pa, 60000); o2 = inv([("A", pa)], sid); A.close()
        d1, d2 = o1["dev"]["A"], o2["dev"]["A"]
        res("C18", not o1["viol"] and not o2["viol"] and d1["st"] == "diverged" and "أحدث" in d1["text"] and d2["st"] == "diverged" and "الجهاز ده" in d2["text"] and "جهاز تاني" not in d2["text"],
            restore=out, label_after_restore=lbl(o1), label_after_edit=lbl(o2), inv_after_restore=o1, inv_after_edit=o2)
    guard("C18", c18)

    def c19():
        admin("reset"); K = ("ar:c3:k0019", "طفل C3 سجل older من 1.2.0 (وهمي)"); code = new_code(); O = paired("c3-O120", K, code=code, url=BASE2OLD); po = O.pg
        v_old = version(po); sid = session(po, K[0], day(po, 3), "C19 من 1.2.0 (وهمي)"); wait_sync(po)
        tok = token_of(code)["t"]; now = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.000Z")
        r3 = post_raw({"format": "ar.session-sync", "v": 1, "kind": "sessions", "token": tok, "device": {"id": "dev-other"}, "app": {"version": "test"},
                       "sessions": [{"id": sid, "rev": 3, "date": day(po, 3), "attendance": "present", "updatedAt": now, "notes": "C19 نسخة أحدث من جهاز تاني (وهمي)", "activities": []}]})
        edit(po, sid, "C19 تعديل على 1.2.0 (وهمي)"); wait_sync(po); in120 = ev(po, "id=>{const a=ARST.Sync.acks.get(id);return a?{rev:a.rev,st:a.st||null}:null}", sid)
        boot(po, BASE2); W(po, 1500); o = inv([("O", po)], sid); O.close(); t = o["dev"]["O"]["text"]
        res("C19", in120 and in120.get("st") == "older" and o["dev"]["O"]["st"] == "diverged" and "أحدث" in t and not o["viol"],
            made_with=v_old, record_in_120=in120, crafted_rev3=(r3.get("acks") or [{}])[0].get("status"), label=lbl(o), inv=o)
    guard("C19", c19, not IS120, "the row opens a 1.2.0 record with the build under test")

    def c20():
        admin("reset"); K = ("ar:c3:k0020", "طفل C3 ☁️ قديمة (وهمي)"); code = new_code(); A = paired("c3-A", K, code=code); pa = A.pg
        sid = session(pa, K[0], day(pa, 3), "C20 أصل (وهمي)"); wait_sync(pa); edit(pa, sid, "C20 النسخة 2 من A (وهمي)"); wait_sync(pa)
        bak = download_backup(pa, "C20-A.arbak"); B = dev("c3-B"); pb = B.pg; restore(pb, bak); pair(pb, code); wait_sync(pb, 60000)
        edit(pb, sid, "C20 النسخة 3 من B (وهمي)"); wait_sync(pb); before = st_of(pa, sid)["st"]
        kick(pa); wait_sync(pa, 60000); o = inv([("A", pa), ("B", pb)], sid); A.close(); B.close()
        res("C20", not o["viol"] and o["dev"]["A"]["st"] == "diverged" and "أحدث" in o["dev"]["A"]["text"] and o["dev"]["B"]["st"] == "delivered",
            a_before_ping=before, label=lbl(o), inv=o)
    guard("C20", c20, not IS120, "two-device rows need the 1.4 backup screen")

    def c21():
        admin("reset"); swap_code("s1"); K = ("ar:c3:k0021", "طفل C3 تحديث الشيت (وهمي)"); code = new_code(); A = paired("c3-A", K, code=code); pa = A.pg
        ids = [session(pa, K[0], day(pa, n), "C21 جلسة %d (وهمي)" % n) for n in (6, 5, 4)]; wait_sync(pa)
        A.offline["drop_reply"] = 1; lost = session(pa, K[0], day(pa, 3), "C21 الرد ضاع على الشيت القديم (وهمي)")
        for _ in range(60):
            if A.offline.get("dropped"): break
            W(pa, 250)
        wait_sync(pa, 120000); on_old = st_of(pa, lost); bak = download_backup(pa, "C21-A.arbak")
        up = swap_code("s3"); extra = session(pa, K[0], day(pa, 2), "C21 أول جلسة بعد تحديث الشيت (وهمي)"); wait_sync(pa, 60000); W(pa, 1500); wait_sync(pa, 60000)
        rechecked = st_of(pa, lost)
        C = dev("c3-C"); pc = C.pg; restore(pc, bak); pair(pc, code); wait_sync(pc, 60000)
        allids = ids + [lost]; on_c = {i: inv([("C", pc)], i, texts=False) for i in allids}
        back = swap_code("s1"); edit(pa, ids[0], "C21 تعديل والشيت رجع للقديم (وهمي)"); wait_sync(pa, 60000); kick(pc)
        fwd = swap_code("s3"); kick(pa); kick(pc); wait_sync(pa, 60000)
        final = {i: inv([("A", pa), ("C", pc)], i, texts=False) for i in allids + [extra]}
        errs = [e for e in ERRS if e[0] in ("c3-A", "c3-C") and e[1] == "pageerror"]; A.close(); C.close(); swap_code("gas")
        c_ok = all(not o["viol"] and o["dev"]["C"]["st"] == "delivered" for o in on_c.values())
        f_ok = all(not o["viol"] and o["sheet_rows"] == 1 for o in final.values())
        res("C21", on_old["st"] == "unconfirmed" and rechecked["st"] == "delivered" and c_ok and f_ok and not errs,
            on_old_sheet=on_old, after_upgrade=rechecked, swaps=[up, back, fwd], restored_device_C={i: lbl(o) for i, o in on_c.items()},
            final={i: lbl(o) for i, o in final.items()}, page_errors=errs[:3], inv_final=final)
    guard("C21", c21, IS_C3 and HAS_S3, "in-place upgrade row: C3 client and <run>/gas-s3 needed")

    def c22():
        admin("reset"); code = new_code(); out = {}
        A = dev("c3-A"); B = dev("c3-B"); pa, pb = A.pg, B.pg
        for nm, d in (("A", pa), ("B", pb)):
            pair(d, code); import_file(d, GEN + "/app1-plans-legacy.arplan", pw=PW1)
            # (C3 test fix 2) the legacy sessions are imported only when their box is ticked (unticked by default)
            out[nm + "_legacy_boxes"] = ev(d, "()=>{let n=0;document.querySelectorAll('.imp-leg').forEach(c=>{if(!c.checked){c.click();n++}});return n}"); W(d, 300)
            # (C3 test fix 2, part 2) with the boxes ticked, «تطبيق» first asks to confirm the old sessions (a modal), then shows the summary card
            d.click("[data-a=impApply]"); W(d, 800)
            if modal_open(d):
                btns = ev(d, "()=>[...document.querySelectorAll('#modal [data-mv]')].map(b=>b.innerText)"); out[nm + "_confirm"] = btns
                modal_btn(d, next((x for x, tx in enumerate(btns) if "استيراد" in tx or "تمام" in tx or "نعم" in tx or "متابعة" in tx), 0))
            d.wait_for_selector(".ok-card", timeout=30000); W(d, 400)
            s = ev(d, "()=>({summary:ARST.UI.imp&&ARST.UI.imp.summary||null})"); out[nm + "_import"] = str(s.get("summary") if isinstance(s, dict) else s)[:200]; wait_sync(d, 60000)
        leg = [x["معرف الجلسة"] for x in sheet("الجلسات") if "قديمة" in str(x["المصدر"])]
        obs = {i: inv([("A", pa), ("B", pb)], i, texts=False) for i in leg[:4]}; A.close(); B.close()
        note("C22", legacy_rows_in_sheet=len(leg), label={i: lbl(o) for i, o in obs.items()}, viol={i: o["viol"] for i, o in obs.items()}, imports=out)
    guard("C22", c22, not IS120, "1.4 import screen")

    def l1():
        admin("reset"); K = ("ar:c3:k0101", "طفل C3 كتابة فوق نسخة (وهمي)"); code, A, B, sid = shared(K, "L1"); pa, pb = A.pg, B.pg
        B.offline["on"] = True; edit(pb, sid, "L1 تعديل B والنت ضعيف (وهمي)"); kick(pb)
        edit(pa, sid, "L1 تعديل A وصل (وهمي)"); wait_sync(pa)
        edit(pb, sid, "L1 تعديل B تاني فوق نسخته (وهمي)"); B.offline["on"] = False; auto(pb); wait_sync(pb, 120000)
        kick(pa); wait_sync(pa, 60000); o = inv([("A", pa), ("B", pb)], sid); A.close(); B.close()
        note("L1", label=lbl(o), sheet=o["sheet"], viol=o["viol"], inv=o)
    guard("L1", l1, not IS120, "two-device rows need the 1.4 backup screen")

    gas_stop()
R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S"); R["net"] = {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}; R["errors"] = ERRS[:20]
save_json("results-c3.json", R)
rows = {k: v for k, v in R.items() if re.match(r"^[CL]\d", k)}
log("SUMMARY", json.dumps({k: ("skip" if "skipped" in v else "error" if "error" in v else "info" if v.get("info") else ("ok" if v["ok"] else "NOT OK")) for k, v in rows.items()}, ensure_ascii=False))

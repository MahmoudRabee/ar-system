"""C3.1 suite — expectations: tests/expectations/c31.md (frozen before this file first ran, tag c31-expectations).
One honest sync status on every screen. Fake data only: every child name ends in «(وهمي)».
Every row reads the global surfaces (home line, today line, settings card, the toasts it triggers) and compares them with the
per-session truth: the same Sync.stateOf the badges use, on every local session at its current rev. Works on any 1.4.x client:
the C3 build reproduces Muse's defect, the C3.1 build must close it. Writes OUT/results-c31.json.
Helpers marked (copied from c3) are copies of tests/c3/test_c3.py, which runs at import and stays unchanged.
Usage: AR_LAB=<run> python3 -B test_c31.py [G01 G05 ...]   (or C31_ONLY="G01 G05")"""
import os, sys, re, json, time, datetime, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lab", "harness"))
from lab import *
from playwright.sync_api import sync_playwright

ARGS = [a for a in sys.argv[1:] if re.match(r"^G\d", a)] or os.environ.get("C31_ONLY", "").split()
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "build": BASE2}
G = OUT + "/c31"; os.makedirs(G, exist_ok=True)
HAS_S1 = os.path.exists(LAB + "/gas-s1/Code.gs")
ALL = "كل الجلسات وصلت"
KW = {"diverged": ("نسخة تانية",), "unconfirmed": ("ما أكدش",), "rejected": ("رفض",), "pending": ("هتتبعت", "بتتبعت", "محفوظة على الجهاز")}

def want(k): return not ARGS or any(k.startswith(a) for a in ARGS)
def res(k, ok, **info):
    R[k] = dict(ok=bool(ok), **info)
    log(("  ✓ " if ok else "  ✗ ") + k, json.dumps(info.get("checks", {}), ensure_ascii=False)[:600]); save_json("results-c31.json", R)
def skip(k, why):
    R[k] = {"skipped": why}; log("  - " + k, "skipped:", why); save_json("results-c31.json", R)
def guard(k, fn, cond=True, why=""):
    if not want(k): return
    if not cond: skip(k, why); return
    try: fn()
    except Exception as e:
        R[k] = {"error": repr(e)[:400], "trace": traceback.format_exc()[-1800:], "ok": False}; log("  ✗ " + k, "ERROR", repr(e)[:300]); save_json("results-c31.json", R)

# ------------------------------------------------------------------ app helpers (copied from c3)
HOOK_JS = """()=>{if(window.__th)return 1;window.__toasts=[];const U=ARST.UI,T=U.toast.bind(U),N=U.nudge.bind(U);
  U.toast=(m,k,d)=>{window.__toasts.push({m:String(m),k:k||'ok',t:Date.now(),h:location.hash});return T(m,k,d)};
  U.nudge=(m,b,a,d)=>{window.__toasts.push({m:String(m),k:'nudge',t:Date.now(),h:location.hash});return N(m,b,a,d)};window.__th=1;return 1}"""
def hook(pg): ev(pg, HOOK_JS)
def boot(pg, url):
    pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 500); clear_modals(pg); hook(pg)
def today(pg): return ev(pg, "ARST.U.today()")
def day(pg, n): return (datetime.date.fromisoformat(today(pg)) - datetime.timedelta(days=n)).isoformat()
G1 = [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": "هدف قصير (وهمي)"}]
A2 = [{"id": "a1", "title": "نشاط أول (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط تاني (وهمي)", "goalIds": ["g2"]}]
def plan_file(kid):
    p = {"schema": "ar.utp", "schemaVersion": 1, "id": "c31-plan-" + kid[0].split(":")[-1], "version": 1, "domain": "generic", "title": "خطة اختبار C3.1 (وهمي)",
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
def fill_session(pg, cid, date, note):
    go(pg, "#/session/new/" + cid, 700); clear_modals(pg)
    ev(pg, "()=>{document.querySelectorAll('details').forEach(d=>d.open=true);return 1}"); pg.fill('[data-f="date"]', date); pg.dispatch_event('[data-f="date"]', "change"); W(pg, 150)
    acts = pg.locator(".act")
    for i in range(acts.count()): acts.nth(i).locator(".rb.r2").click(); W(pg, 40)
    pg.fill('[data-f="notes"]:not([data-alt])', note); W(pg, 150)
def session(pg, cid, date, note):
    before = set(sids(pg, cid)); fill_session(pg, cid, date, note)
    pg.click("#saveBtn"); W(pg, 500); clear_modals(pg); pg.wait_for_function("()=>!ARST.UI.form", timeout=15000); W(pg, 250)
    new = [x for x in sids(pg, cid) if x not in before]; return new[0] if new else None
def download_backup(pg, name):
    go(pg, "#/backup", 600)
    with pg.expect_download() as d: pg.click('[data-a="downloadBackup"]')
    p = G + "/" + name; d.value.save_as(p); W(pg, 300); clear_modals(pg); return p
def restore(pg, path):
    go(pg, "#/backup", 600); clear_modals(pg); pg.set_input_files("#rstFile", path); W(pg, 900)
    for _ in range(60):
        if modal_open(pg): break
        W(pg, 250)
    txt = modal_text(pg)
    if "دمج (موصى به)" in txt:
        modal_btn(pg, 0)
        for _ in range(80):
            t = modal_text(pg)
            if "تمت الاستعادة" in t or "فشل" in t: break
            W(pg, 250)
    clear_modals(pg)
def new_code(): return admin("pair", form={"specialist": "أخصائي تجريبي C3.1 (وهمي)", "centerId": "nextstep"})["code"]
def kick(pg): ev(pg, "async()=>{try{await ARST.Sync.run(true)}catch(e){}return 1}"); W(pg, 800)
def auto(pg): ev(pg, "()=>{ARST.Sync.kick(0);return 1}")
def btn_with(pg, word):
    btns = ev(pg, "()=>[...document.querySelectorAll('#modal:not([hidden]) [data-mv]')].map(b=>b.innerText)")
    i = next((j for j, t in enumerate(btns) if word in t), None)
    if i is None: raise AssertionError("no button «%s» in %s" % (word, btns))
    modal_btn(pg, i)
BAD_ID_JS = """async([src,id,note])=>{const s=await ARST.Repo.session(src);const n=Object.assign({},s,{id,nonce:'',notes:note});delete n._rev;delete n._upd;
  await ARST.Repo.saveSession(n,{isNew:true,note:'C3.1: جلسة بمعرف غير معتاد (محاكاة)'});ARST.Sync.lastSaved={id,rev:1};ARST.Sync.kick(0);return id}"""

# ------------------------------------------------------------------ per-session truth and invariant (copied from c3)
ST_JS = """async id=>{const S=ARST.Sync,s=await ARST.Repo.session(id),rev=s?s._rev:0,a=S.acks.get(id)||null;const st=S.stateOf(id,rev),q=a&&a.q||{};
  return {st,rev,upd:String((s&&(s._upd||s.updatedAt))||"").replace("T"," ").slice(0,19),notes:String(s&&s.notes||""),qst:q.st||null}}"""
def st_of(pg, sid): return ev(pg, ST_JS, sid)
def rows_of(sid): return [x for x in sheet("الجلسات") if x["معرف الجلسة"] == sid]
def inv(devs, sid):
    rows = rows_of(sid); r = rows[0] if rows else None
    out = {"sheet_rows": len(rows), "sheet": ({"rev": r["الإصدار"], "stamp": r["آخر تعديل (الجهاز)"]} if r else None), "viol": [], "dev": {}}
    if len(rows) > 1: out["viol"].append("I3 duplicate rows")
    for name, pg in devs:
        s = st_of(pg, sid)
        eq = bool(r) and str(r["الإصدار"]) == str(s["rev"]) and str(r["آخر تعديل (الجهاز)"]) == s["upd"] and str(r["ملاحظة الجلسة"]) == s["notes"]
        if s["st"] == "delivered" and not eq: out["viol"].append("I1 %s" % name)
        if s["st"] == "diverged" and eq: out["viol"].append("I2 %s" % name)
        out["dev"][name] = {"st": s["st"], "rev": s["rev"], "eq": eq, "qst": s["qst"]}
    return out
def lbl(o): return " ".join("%s:%s" % (n, d["st"]) for n, d in o["dev"].items())

# ------------------------------------------------------------------ the new checks
TRUTH_JS = """async()=>{const S=ARST.Sync,all=await ARST.DB.getAll('sessions'),c={delivered:0,diverged:0,unconfirmed:0,rejected:0,pending:0};
  for(const s of all){const k=S.stateOf(s.id,s.rev);c[k]=(c[k]||0)+1}
  const st=S.st();return {c,total:all.length,err:st.errKind||'',running:!!S.running}}"""
LINE_JS = "()=>{const e=document.querySelector('#syncLine');return e?e.innerText.replace(/\\s+/g,' ').trim():null}"
CARD_JS = "()=>{const e=document.querySelector('#syncCard');return e?e.innerText.replace(/\\s+/g,' ').trim():null}"
def truth(pg): return ev(pg, TRUTH_JS)
def all_ok(t): return t["c"]["delivered"] == t["total"] and not t["err"]
def toasts(pg): hook(pg); return ev(pg, "()=>window.__toasts||[]")
def mark(pg): return len(toasts(pg))
def since(pg, n): return toasts(pg)[n:]
def mentions(txt, kws, n):
    """the keyword appears with its count within 70 characters (the app writes the counts as digits)"""
    for k in kws:
        for m in re.finditer(re.escape(k), txt or ""):
            if re.search(r"(?<![\d:])%d(?![\d:])" % n, txt[max(0, m.start() - 70): m.end() + 70]): return True
    return False
def surfaces(pg):
    go(pg, "#/", 700); clear_modals(pg); home = ev(pg, LINE_JS)
    go(pg, "#/day/" + today(pg), 700); clear_modals(pg); dayl = ev(pg, LINE_JS)
    go(pg, "#/settings", 700); clear_modals(pg); card = ev(pg, CARD_JS)
    return home or "", dayl or "", card or ""
def ui_check(pg, tag):
    """F1 no surface says «كل الجلسات وصلت» unless everything is delivered · F2 every non-zero state is named with its count
    (home line and settings card) · F0 (control) everything delivered ⇒ the home line says so"""
    W(pg, 300); t1 = truth(pg); home, dayl, card = surfaces(pg); t = truth(pg); ok_all = all_ok(t)
    f1 = ["F1 %s" % n for n, x in (("home", home), ("today", dayl), ("card", card)) if ALL in x and not ok_all]
    f2 = ["F2 %s hides %d %s" % (nm, t["c"][cat], cat) for cat, kws in KW.items() if t["c"].get(cat) for nm, x in (("home", home), ("card", card)) if not mentions(x, kws, t["c"][cat])]
    f0 = ["F0 home"] if ok_all and t["total"] and ALL not in home else []
    return {"tag": tag, "truth": t["c"], "total": t["total"], "err": t["err"], "stable": t1["c"] == t["c"], "home": home[:300], "today": dayl[:300], "card": card[:420],
            "F1": not f1, "F2": not f2, "F0": not f0, "viol": f1 + f2 + f0}
def send_now(pg):
    """T1: the «إرسال الآن» toast says «كل الجلسات وصلت» only if everything is delivered after the run · T1b it names every issue left"""
    go(pg, "#/settings", 700); clear_modals(pg); n = mark(pg); pg.click("#syncCard [data-a=syncNow]"); W(pg, 400)
    t0 = time.time(); new = []
    while time.time() - t0 < 60:
        new = [x for x in since(pg, n) if x["k"] != "nudge"]
        if new and not ev(pg, "()=>!!ARST.Sync.running"): break
        W(pg, 250)
    W(pg, 400); t = truth(pg); msg = new[-1]["m"] if new else ""
    t1b = all(mentions(msg, KW[c], t["c"][c]) for c in ("diverged", "unconfirmed", "rejected") if t["c"].get(c))
    return {"T1": bool(new) and not (ALL in msg and not all_ok(t)), "T1b": bool(new) and t1b, "toast": msg[:240], "truth": t["c"], "err": t["err"]}
def after_save(pg, n0, sid):
    """T2: «الجلسة وصلت للمشرف» only for a delivered session · T2b an issue outcome is named in a toast · T2c a delivered save says so"""
    W(pg, 1500); s = st_of(pg, sid)["st"]; new = [x["m"] for x in since(pg, n0)]
    kw = {"diverged": "نسخة تانية", "rejected": "رفض", "unconfirmed": "تأكيد"}.get(s)
    return {"T2": not (s != "delivered" and any("الجلسة وصلت للمشرف" in m for m in new)), "T2b": kw is None or any(kw in m for m in new),
            "T2c": s != "delivered" or any("الجلسة وصلت للمشرف" in m for m in new), "state": s, "toasts": [m[:180] for m in new]}
def bg_verify(pg, n0):
    """a run the user did not start: the heartbeat (lastPing reset) → ping with the verify list. T3: a new issue is announced"""
    ev(pg, "()=>{ARST.Sync.lastPing=0;ARST.Sync.kick(0);return 1}"); W(pg, 600); t0 = time.time()
    while time.time() - t0 < 40:
        if ev(pg, "()=>!ARST.Sync.running&&ARST.Sync.lastPing>0"): break
        W(pg, 250)
    W(pg, 1500); new = [x for x in since(pg, n0)]
    return {"T3": any("نسخة تانية" in x["m"] for x in new), "toasts": [(x["k"], x["m"][:180], x["h"]) for x in new], "page": ev(pg, "location.hash")}
# (C3.1 test fix 1) the app draws the backup banner in #banner, outside #view: the first version read #view only and found nothing
BANNER_JS = "()=>[...document.querySelectorAll('#banner .bn, #view .bn')].map(b=>b.textContent.replace(/\\s+/g,' ').trim())"
CARD_JS = "()=>{const e=document.getElementById('syncCard');return e?e.innerText.replace(/\\s+/g,' ').trim():''}"
NOTE_JS = "()=>[...document.querySelectorAll('p.muted.small')].map(p=>p.innerText.replace(/\\s+/g,' ').trim()).filter(t=>t.includes('التذكير')).join(' ‖ ')"
NOTE_OK = ("بتتحفظ عنده أول بأول", "☁️ طول ما")   # the success wording of the reminder note: C3 («… أول بأول»), and every «☁️ طول ما …» variant (C3, r1/r2, r3) — test fix 2
EARLY_HOOK_JS = "(()=>{const i=setInterval(()=>{try{if(window.ARST&&ARST.UI&&ARST.UI.toast&&!window.__th){(" + HOOK_JS + ")();clearInterval(i)}}catch(e){}},5)})()"
SAMPLE_JS = """async()=>{const e=document.querySelector('#syncLine'),S=ARST.Sync,all=await ARST.DB.getAll('sessions');let nd=0;
  for(const s of all)if(S.stateOf(s.id,s.rev)!=='delivered')nd++;return {h:location.hash,l:e?e.innerText.replace(/\\s+/g,' ').trim():null,nd,t:Date.now()}}"""

with sync_playwright() as pw:
    serve(); gas_start()
    probe = Device(pw, "c31-probe", mobile=False); boot(probe.pg, BASE2); R["version"] = version(probe.pg); probe.close()
    log("client", R["version"])

    def dev(name, url=BASE2): d = Device(pw, name, mobile=False); boot(d.pg, url); return d
    def paired(name, K, code=None):
        d = dev(name); imp(d.pg, plan_file(K)); pair(d.pg, code or new_code()); wait_sync(d.pg); hook(d.pg); return d
    def shared(K, tag):
        """A records a session; B gets it by a merge restore of A's backup and pairs with the same code (as c3)"""
        code = new_code(); A = paired("c31-A", K, code=code); pa = A.pg
        sid = session(pa, K[0], day(pa, 3), "%s — أصل الجلسة على A (وهمي)" % tag); wait_sync(pa)
        bak = download_backup(pa, "%s-A.arbak" % tag); B = dev("c31-B"); restore(B.pg, bak); pair(B.pg, code); wait_sync(B.pg, 60000); hook(B.pg)
        return code, A, B, sid
    def conflict_on_A(K, tag):
        """G01's state without the background part: B writes rev 2, A verifies → A ⚠️ «أحدث» (as c3 C20)"""
        code, A, B, sid = shared(K, tag); pa, pb = A.pg, B.pg
        edit_session(pb, sid, "%s النسخة 2 من B (وهمي)" % tag); wait_sync(pb); kick(pa); wait_sync(pa, 60000)
        return A, B, sid

    def g01():
        admin("reset"); K = ("ar:c31:k0001", "طفل C3.1 تعارض بعد النجاح (وهمي)"); code, A, B, sid = shared(K, "G01"); pa, pb = A.pg, B.pg
        go(pa, "#/child/" + K[0], 800); n = mark(pa)
        edit_session(pb, sid, "G01 النسخة 2 من B (وهمي)"); wait_sync(pb)
        bg = bg_verify(pa, n); u = ui_check(pa, "A after the background verify"); t1 = send_now(pa); o = inv([("A", pa), ("B", pb)], sid); A.close(); B.close()
        c = {"A_diverged": o["dev"]["A"]["st"] == "diverged", "F1": u["F1"], "F2": u["F2"], "T3": bg["T3"], "T1": t1["T1"], "T1b": t1["T1b"], "I1-I3": not o["viol"]}
        res("G01", all(c.values()), checks=c, background=bg, ui=u, send_now=t1, label=lbl(o), inv=o)
    guard("G01", g01)

    def g02():
        admin("reset"); K = ("ar:c31:k0002", "طفل C3.1 تعارض وقت الإرسال (وهمي)"); code, A, B, sid = shared(K, "G02"); pa, pb = A.pg, B.pg
        edit_session(pa, sid, "G02 تعديل A (وهمي)"); wait_sync(pa)
        n = mark(pb); edit_session(pb, sid, "G02 تعديل B (وهمي)"); wait_sync(pb); t2 = after_save(pb, n, sid)
        u = ui_check(pb, "B after its edit"); t1 = send_now(pb); o = inv([("A", pa), ("B", pb)], sid); A.close(); B.close()
        c = {"B_diverged": o["dev"]["B"]["st"] == "diverged", "T2": t2["T2"], "T2b": t2["T2b"], "F1": u["F1"], "F2": u["F2"], "T1": t1["T1"], "T1b": t1["T1b"], "I1-I3": not o["viol"]}
        res("G02", all(c.values()), checks=c, after_save=t2, ui=u, send_now=t1, label=lbl(o), inv=o)
    guard("G02", g02)

    def g03():
        admin("reset"); K = ("ar:c31:k0003", "طفل C3.1 مرفوضة (وهمي)"); A = paired("c31-A", K); pa = A.pg
        ok_id = session(pa, K[0], day(pa, 3), "G03 جلسة عادية (وهمي)"); wait_sync(pa); n = mark(pa)
        bad = ev(pa, BAD_ID_JS, [ok_id, "s-مرفوضة-" + str(int(time.time())), "G03 جلسة معرفها مرفوض (وهمي)"]); W(pa, 2500); wait_sync(pa, 60000)
        t2 = after_save(pa, n, bad); u = ui_check(pa, "one ☁️ + one rejected"); t1 = send_now(pa); A.close()
        c = {"rejected": t2["state"] == "rejected", "F1": u["F1"], "F2": u["F2"], "T1": t1["T1"], "T1b": t1["T1b"], "T2": t2["T2"], "T2b": t2["T2b"]}
        res("G03", all(c.values()), checks=c, after_save=t2, ui=u, send_now=t1)
    guard("G03", g03)

    def g04():
        admin("reset"); swap_code("s1")
        try:
            K = ("ar:c31:k0004", "طفل C3.1 محتاجة تأكيد (وهمي)"); A = paired("c31-A", K); pa = A.pg
            A.offline["drop_reply"] = 1; sid = session(pa, K[0], day(pa, 2), "G04 الرد ضاع والشيت قديم (وهمي)")
            for _ in range(60):
                if A.offline.get("dropped"): break
                W(pa, 250)
            wait_sync(pa, 120000); s = st_of(pa, sid); u = ui_check(pa, "unconfirmed on the old sheet"); t1 = send_now(pa); A.close()
            c = {"unconfirmed": s["st"] == "unconfirmed", "F1": u["F1"], "F2": u["F2"], "T1": t1["T1"], "T1b": t1["T1b"]}
            res("G04", all(c.values()), checks=c, state=s, ui=u, send_now=t1, reply_dropped=A.offline.get("dropped"))
        finally: swap_code("gas")
    guard("G04", g04, HAS_S1, "needs <run>/gas-s1")

    def g05():
        admin("reset"); K = ("ar:c31:k0005", "طفل C3.1 تعارض ومستنية (وهمي)"); A, B, sid = conflict_on_A(K, "G05"); pa = A.pg
        A.set_offline(True); W(pa, 400); sid2 = session(pa, K[0], day(pa, 1), "G05 جلسة جديدة أوفلاين (وهمي)"); kick(pa)
        u1 = ui_check(pa, "offline: one pending + one conflict"); A.set_offline(False); W(pa, 600); auto(pa); wait_sync(pa, 120000)
        u2 = ui_check(pa, "online: the conflict only"); s1, s2 = st_of(pa, sid)["st"], st_of(pa, sid2)["st"]; A.close(); B.close()
        c = {"states": s1 == "diverged" and s2 == "delivered", "F1_offline": u1["F1"], "F2_offline": u1["F2"], "F1_online": u2["F1"], "F2_online": u2["F2"]}
        res("G05", all(c.values()), checks=c, offline=u1, online=u2, final=[s1, s2])
    guard("G05", g05)

    def g06():
        admin("reset"); K = ("ar:c31:k0006", "طفل C3.1 حل التعارض (وهمي)"); A, B, sid = conflict_on_A(K, "G06"); pa = A.pg
        u0 = ui_check(pa, "A ⚠️ before resolving"); go(pa, "#/session/view/" + sid, 900); clear_modals(pa)
        has_btn = ev(pa, "!!document.querySelector('[data-a=syncForce]')")
        pa.click('[data-a="syncForce"]'); W(pa, 500); btn_with(pa, "ابعت نسختي"); W(pa, 800); wait_sync(pa, 60000)
        s = st_of(pa, sid)["st"]; u1 = ui_check(pa, "after «ابعت نسختي كأحدث»"); t1 = send_now(pa); A.close(); B.close()
        c = {"button": has_btn, "F1_before": u0["F1"], "F2_before": u0["F2"], "delivered_after": s == "delivered", "F1_after": u1["F1"], "F0_after": u1["F0"],
             "T1_after_success": ALL in t1["toast"]}
        res("G06", all(c.values()), checks=c, before=u0, after=u1, send_now=t1)
    guard("G06", g06)

    def g07():
        admin("reset"); K = ("ar:c31:k0007", "طفل C3.1 النسخ الاحتياطي (وهمي)"); code, A, B, sid = shared(K, "G07"); pa, pb = A.pg, B.pg
        edit_session(pa, sid, "G07 تعديل A (وهمي)"); wait_sync(pa); edit_session(pb, sid, "G07 تعديل B (وهمي)"); wait_sync(pb)
        st_b = st_of(pb, sid)["st"]; ext = ev(pb, "()=>(ARST.Meta.get('backup',{})||{}).lastExternalAt||''")
        go(pb, "#/", 900); clear_modals(pb); banner = ev(pb, BANNER_JS)
        go(pb, "#/settings", 800); clear_modals(pb); notes = ev(pb, "()=>[...document.querySelectorAll('p.muted.small')].map(p=>p.innerText.replace(/\\s+/g,' ').trim())")
        n = mark(pb); nudged = False; saves = []
        for i in range(4):
            sid_i = session(pb, K[0], day(pb, 1 + i), "G07 تسجيل %d (وهمي)" % (i + 1)); W(pb, 3000)
            saves.append(ev(pb, "()=>(ARST.Meta.get('backup',{})||{}).changesSinceExternal||0"))
            if any(x["k"] == "nudge" for x in since(pb, n)): nudged = True; break
        A.close(); B.close()
        c = {"B_diverged": st_b == "diverged", "no_external_backup_yet": not ext, "banner_seen": bool(banner), "banner_honest": not any("بتتحفظ عند المشرف" in b for b in banner),
             "note_honest": not any(w in x for x in notes for w in NOTE_OK), "nudge_shows": nudged}
        res("G07", all(c.values()), checks=c, banner=banner, notes=[x[:200] for x in notes if "التذكير" in x], changes_after_each_save=saves)
    guard("G07", g07)

    def g08():
        admin("reset"); K = ("ar:c31:k0008", "طفل C3.1 تبويب تاني (وهمي)"); code, A, B, sid = shared(K, "G08"); pa, pb = A.pg, B.pg
        p2 = A.ctx.new_page(); p2.set_default_timeout(30000); boot(p2, BASE2); go(p2, "#/", 900); clear_modals(p2); W(p2, 1500); line0 = ev(p2, LINE_JS) or ""
        edit_session(pb, sid, "G08 النسخة 2 من B (وهمي)"); wait_sync(pb); kick(pa); wait_sync(pa, 60000); st_a = st_of(pa, sid)["st"]
        samples = []; seen = False; t0 = time.time()
        while time.time() - t0 < 5:
            l = ev(p2, LINE_JS) or ""; samples.append(round(time.time() - t0, 2)); samples.append(l[:110])
            if "نسخة تانية" in l: seen = True; break
            W(p2, 250)
        final = ev(p2, LINE_JS) or ""; A.close(); B.close()
        c = {"A_diverged": st_a == "diverged", "tab2_names_conflict_within_5s": seen, "tab2_no_false_all": ALL not in final}
        res("G08", all(c.values()), checks=c, tab2_before=line0[:160], tab2_final=final[:200], samples=samples[:24])
    guard("G08", g08)

    def g09():
        admin("reset"); K = ("ar:c31:k0009", "طفل C3.1 بعد الحفظ مباشرة (وهمي)"); A = paired("c31-A", K); pa = A.pg
        session(pa, K[0], day(pa, 3), "G09 أول جلسة (وهمي)"); wait_sync(pa); go(pa, "#/", 700); line0 = ev(pa, LINE_JS) or ""
        fill_session(pa, K[0], day(pa, 1), "G09 جلسة جديدة (وهمي)"); pa.click("#saveBtn"); samples = []; t0 = time.time()
        while time.time() - t0 < 1.5: samples.append(ev(pa, SAMPLE_JS)); W(pa, 50)
        clear_modals(pa); wait_sync(pa); A.close()
        bad = [s for s in samples if s["l"] and ALL in s["l"] and s["nd"] > 0]
        home = [s for s in samples if s["l"] is not None]
        c = {"before_all_delivered": ALL in line0, "sampled_home_after_save": bool(home), "no_false_all_while_pending": not bad}
        res("G09", all(c.values()), checks=c, false_samples=len(bad), samples=[(s["t"] - samples[0]["t"], s["h"], s["nd"], (s["l"] or "")[:70]) for s in samples][:30])
    guard("G09", g09)

    def g10():
        admin("reset"); K = ("ar:c31:k0010", "طفل C3.1 كله تمام (وهمي)"); A = paired("c31-A", K); pa = A.pg
        n = mark(pa); sid = session(pa, K[0], day(pa, 2), "G10 جلسة عادية (وهمي)"); wait_sync(pa); t2 = after_save(pa, n, sid)
        u = ui_check(pa, "all delivered"); t1 = send_now(pa); A.close()
        c = {"delivered": t2["state"] == "delivered", "F1": u["F1"], "F0_home_says_all": u["F0"], "card_says_all": ALL in u["card"],
             "T1_success_toast": ALL in t1["toast"], "T2c_delivered_toast": t2["T2c"]}
        res("G10", all(c.values()), checks=c, after_save=t2, ui=u, send_now=t1)
    guard("G10", g10)

    def g11():
        """(added after the first runs; expectation written before its first run, see the addendum in tests/expectations/c31.md)
        four states on one device at once: diverged (C3 sheet), then on the old sheet an unconfirmed and a rejected session, then offline a pending one"""
        admin("reset"); K = ("ar:c31:k0011", "طفل C3.1 كل الحالات (وهمي)"); A, B, sid = conflict_on_A(K, "G11"); pa = A.pg; B.close()
        swap_code("s1")
        try:
            A.offline["drop_reply"] = 1; s_unc = session(pa, K[0], day(pa, 2), "G11 الرد ضاع والشيت قديم (وهمي)")
            for _ in range(60):
                if A.offline.get("dropped"): break
                W(pa, 250)
            wait_sync(pa, 120000)
            bad = ev(pa, BAD_ID_JS, [s_unc, "s-مرفوضة-" + str(int(time.time())), "G11 جلسة معرفها مرفوض (وهمي)"]); W(pa, 2500); wait_sync(pa, 60000)
            A.set_offline(True); W(pa, 400); s_pen = session(pa, K[0], day(pa, 1), "G11 جلسة جديدة أوفلاين (وهمي)"); kick(pa)
            states = {"diverged": st_of(pa, sid)["st"], "unconfirmed": st_of(pa, s_unc)["st"], "rejected": st_of(pa, bad)["st"], "pending": st_of(pa, s_pen)["st"]}
            u = ui_check(pa, "four states at once, offline"); t1 = send_now(pa); A.close()
            c = {"four_states": all(k == v for k, v in states.items()), "F1": u["F1"], "F2": u["F2"], "T1": t1["T1"], "T1b": t1["T1b"]}
            res("G11", all(c.values()), checks=c, states=states, ui=u, send_now=t1)
        finally: swap_code("gas")
    guard("G11", g11, HAS_S1, "needs <run>/gas-s1")

    # ---- G12-G14: added by the review after the final runs; expectations in tests/expectations/c31.md (addendum 2), committed before they ran
    def g12():
        """surfaces already on screen when the state changes, read with no navigation between the change and the read.
        Part 1: B on home with the ☁️ backup banner; A edits; B's background check finds the conflict → B's line and banner in place.
        Part 2: A on settings, all delivered; B sends its copy as newest; A presses «إرسال الآن» (focus stays on the button) → A's card and note in place."""
        admin("reset"); K = ("ar:c31:k0012", "طفل C3.1 الشاشة المفتوحة (وهمي)"); code, A, B, sid = shared(K, "G12"); pa, pb = A.pg, B.pg
        go(pb, "#/", 900); clear_modals(pb); ban0 = ev(pb, BANNER_JS)
        edit_session(pa, sid, "G12 النسخة 2 من A (وهمي)"); wait_sync(pa)
        n = mark(pb); bg = bg_verify(pb, n)
        ban1 = ev(pb, BANNER_JS); line1 = ev(pb, "()=>{const e=document.getElementById('syncLine');return e?e.innerText.replace(/\\s+/g,' ').trim():''}")
        hash1 = ev(pb, "()=>location.hash"); stb = st_of(pb, sid)["st"]
        go(pa, "#/settings", 900); clear_modals(pa); card0 = ev(pa, CARD_JS); note0 = ev(pa, NOTE_JS)
        go(pb, "#/session/view/" + sid, 900); clear_modals(pb); pb.click('[data-a="syncForce"]'); W(pb, 500); btn_with(pb, "ابعت نسختي"); W(pb, 800); wait_sync(pb, 60000)
        n2 = mark(pa); pa.click("#syncCard [data-a=syncNow]"); W(pa, 400); t0 = time.time()
        while time.time() - t0 < 60:
            if [x for x in since(pa, n2) if x["k"] != "nudge"] and not ev(pa, "()=>!!ARST.Sync.running"): break
            W(pa, 250)
        W(pa, 800)
        card1 = ev(pa, CARD_JS); note1 = ev(pa, NOTE_JS)
        focus = ev(pa, "()=>{const c=document.getElementById('syncCard'),a=document.activeElement;return {in_card:!!(c&&a&&c.contains(a)),tag:a?a.tagName:'',act:a&&a.dataset?a.dataset.a||'':''}}")
        hash2 = ev(pa, "()=>location.hash"); sta = st_of(pa, sid)["st"]; toast = ([x["m"] for x in since(pa, n2) if x["k"] != "nudge"] or [""])[-1]
        A.close(); B.close()
        c = {"B_diverged": stb == "diverged", "banner_cloud_before": any("بتتحفظ عند المشرف" in x for x in ban0), "stayed_on_home": hash1 in ("", "#/"),
             "line_in_place": mentions(line1, KW["diverged"], 1) and ALL not in line1, "banner_in_place": bool(ban1) and not any("بتتحفظ عند المشرف" in x for x in ban1),
             "A_diverged": sta == "diverged", "card_all_before": ALL in card0, "stayed_on_settings": hash2 == "#/settings",
             "card_in_place": ALL not in card1 and mentions(card1, KW["diverged"], 1), "note_in_place": bool(note1) and not any(w in note1 for w in NOTE_OK)}
        res("G12", all(c.values()), checks=c, banner_before=ban0, banner_after=ban1, line_after=line1[:260], card_before=card0[:260], card_after=card1[:320],
            note_before=note0[:220], note_after=note1[:220], focus_after=focus, toast=toast[:260], background=bg)
    guard("G12", g12)

    def g13():
        """the first check after reopening: A is closed, B edits, A is reopened straight on the child page → the first run finds the conflict
        and announces it in a toast (the home line, which would show it, is not on screen)"""
        admin("reset"); K = ("ar:c31:k0013", "طفل C3.1 بعد إعادة الفتح (وهمي)"); code, A, B, sid = shared(K, "G13"); pb = B.pg
        A.close()
        edit_session(pb, sid, "G13 النسخة 2 من B وA مقفول (وهمي)"); wait_sync(pb)
        A2 = Device(pw, "c31-A", mobile=False, fresh=False); A2.ctx.add_init_script(EARLY_HOOK_JS); pa = A2.pg
        pa.goto(BASE2 + "#/child/" + K[0]); pa.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000)
        t0 = time.time()
        while time.time() - t0 < 40:
            if ev(pa, "()=>!ARST.Sync.running&&ARST.Sync.lastPing>0"): break
            W(pa, 250)
        W(pa, 1500)
        ts = [x for x in (ev(pa, "()=>window.__toasts||[]") or []) if x["k"] in ("warn", "bad")]
        s = st_of(pa, sid)["st"]; page = ev(pa, "()=>location.hash"); hooked = ev(pa, "()=>!!window.__th")
        named = any(mentions(x["m"], KW["diverged"], 1) for x in ts)
        clear_modals(pa); u = ui_check(pa, "A after reopening"); A2.close(); B.close()
        c = {"A_diverged": s == "diverged", "opened_on_child_page": page.startswith("#/child/"), "toast_hook_early": hooked, "T3_first_run": named, "F1": u["F1"], "F2": u["F2"]}
        res("G13", all(c.values()), checks=c, toasts=ts, ui=u)
    guard("G13", g13)

    def g14():
        """after «إرسال الآن» later events are still announced: a save right after it gets its own toast
        (the run «إرسال الآن» starts keeps the other toasts quiet only while it runs)"""
        admin("reset"); K = ("ar:c31:k0014", "طفل C3.1 بعد إرسال الآن (وهمي)"); A = paired("c31-A", K); pa = A.pg
        session(pa, K[0], day(pa, 3), "G14 جلسة أولى (وهمي)"); wait_sync(pa)
        t1 = send_now(pa)
        n = mark(pa); s2 = session(pa, K[0], day(pa, 2), "G14 جلسة بعد إرسال الآن (وهمي)"); wait_sync(pa); t2 = after_save(pa, n, s2)
        quiet = ev(pa, "()=>ARST.Sync.quiet===true"); A.close()
        c = {"T1_success": ALL in t1["toast"], "delivered": t2["state"] == "delivered", "T2c_after_send_now": t2["T2c"], "not_quiet": not quiet}
        res("G14", all(c.values()), checks=c, send_now=t1, after_save=t2)
    guard("G14", g14)

    def g15():
        """(review, focus case; expectation in addendum 3) A on settings with focus held on the names checkbox inside the card, as a keyboard
        user would; B sends its copy as newest; A's background check finds the conflict while focus stays in the card →
        the card's status names the conflict, and focus stays where it was"""
        admin("reset"); K = ("ar:c31:k0015", "طفل C3.1 التركيز جوه الكارت (وهمي)"); code, A, B, sid = shared(K, "G15"); pa, pb = A.pg, B.pg
        edit_session(pa, sid, "G15 النسخة 2 من A (وهمي)"); wait_sync(pa)
        ev(pb, "()=>{ARST.Sync.lastPing=0;ARST.Sync.kick(0);return 1}"); W(pb, 600); wait_sync(pb, 60000)
        go(pa, "#/settings", 900); clear_modals(pa); card0 = ev(pa, CARD_JS)
        focus_set = ev(pa, "()=>{const x=document.getElementById('syncNames');if(!x)return false;x.focus();return document.activeElement===x}")
        go(pb, "#/session/view/" + sid, 900); clear_modals(pb); pb.click('[data-a="syncForce"]'); W(pb, 500); btn_with(pb, "ابعت نسختي"); W(pb, 800); wait_sync(pb, 60000)
        ev(pa, "()=>{ARST.Sync.lastPing=0;ARST.Sync.kick(0);return 1}"); W(pa, 600); t0 = time.time()
        while time.time() - t0 < 40:
            if ev(pa, "()=>!ARST.Sync.running&&ARST.Sync.lastPing>0"): break
            W(pa, 250)
        W(pa, 1500)
        card1 = ev(pa, CARD_JS); kept = ev(pa, "()=>!!document.activeElement&&document.activeElement.id==='syncNames'"); sta = st_of(pa, sid)["st"]
        hash1 = ev(pa, "()=>location.hash"); A.close(); B.close()
        c = {"A_diverged": sta == "diverged", "card_all_before": ALL in card0, "focus_set": focus_set, "stayed_on_settings": hash1 == "#/settings",
             "card_in_place_focused": ALL not in card1 and mentions(card1, KW["diverged"], 1), "focus_kept": kept}
        res("G15", all(c.values()), checks=c, card_before=card0[:260], card_after=card1[:320])
    guard("G15", g15)

    # ---- G16-G18: second review of r2; expectations in tests/expectations/c31.md (addendum 4), committed before they ran
    def g16():
        """the home backup banner across an ordinary save (everything delivered, no external backup), sampled every 50 ms for 3 s from the save:
        it must not switch to the 🛡️ «لسه ما اتعملتش» warning just because the new session is on its way (no error, no issue)"""
        admin("reset"); K = ("ar:c31:k0016", "طفل C3.1 البانر وقت الحفظ (وهمي)"); A = paired("c31-A", K); pa = A.pg
        session(pa, K[0], day(pa, 3), "G16 أول جلسة (وهمي)"); wait_sync(pa)
        ext = ev(pa, "()=>(ARST.Meta.get('backup',{})||{}).lastExternalAt||''")
        go(pa, "#/", 900); clear_modals(pa); ban0 = ev(pa, BANNER_JS)
        fill_session(pa, K[0], day(pa, 1), "G16 جلسة جديدة (وهمي)"); pa.click("#saveBtn"); samples = []; t0 = time.time()
        while time.time() - t0 < 3.0:
            samples.append(ev(pa, "()=>({h:location.hash,b:[...document.querySelectorAll('#banner .bn')].map(b=>b.textContent.replace(/\\s+/g,' ').trim()).join(' ‖ '),t:Date.now()})")); W(pa, 50)
        clear_modals(pa); wait_sync(pa); go(pa, "#/", 900); ban2 = ev(pa, BANNER_JS); A.close()
        home = [x for x in samples if x["h"] in ("", "#/")]; warn = [x for x in home if "لسه ما اتعملتش" in x["b"]]
        c = {"no_external_backup": not ext, "cloud_before": any("بتتحفظ عند المشرف" in b for b in ban0), "sampled_home_after_save": bool(home),
             "no_warning_while_sending": not warn, "cloud_after": any("بتتحفظ عند المشرف" in b for b in ban2)}
        res("G16", all(c.values()), checks=c, warning_samples=len(warn), home_samples=len(home), samples=[(x["t"] - samples[0]["t"], x["h"], x["b"][:60]) for x in samples][:60])
    guard("G16", g16)

    def g17():
        """unpairing while focus is inside the settings card: (direct) focus on the names checkbox, then Sync.unpair() — no exception, and no card left
        saying «متصل»; (flow) the button and the dialog with clicks — no page error, the toast, and the pairing form"""
        admin("reset"); K = ("ar:c31:k0017", "طفل C3.1 إلغاء الربط (وهمي)"); A = paired("c31-A", K); pa = A.pg
        session(pa, K[0], day(pa, 2), "G17 جلسة (وهمي)"); wait_sync(pa); e0 = len(ERRS)
        go(pa, "#/settings", 900); clear_modals(pa)
        focus_set = ev(pa, "()=>{const x=document.getElementById('syncNames');if(!x)return false;x.focus();return document.activeElement===x}")
        err = ev(pa, "async()=>{try{await ARST.Sync.unpair();return ''}catch(e){return String(e&&e.message||e)}}"); W(pa, 600)
        card_direct = ev(pa, CARD_JS)
        A.close(); admin("reset"); A = paired("c31-A2", K); pa = A.pg; session(pa, K[0], day(pa, 2), "G17 جلسة تانية (وهمي)"); wait_sync(pa); e1 = len(ERRS)
        go(pa, "#/settings", 900); clear_modals(pa); n = mark(pa); pa.click("#syncCard [data-a=syncUnpair]"); W(pa, 500); btn_with(pa, "إلغاء الربط"); W(pa, 1200)
        toasts = [x["m"] for x in since(pa, n)]; pairing_form = ev(pa, "()=>!!document.querySelector('#syncCard #syncCode')"); card_flow = ev(pa, CARD_JS); A.close()
        c = {"focus_set": focus_set, "no_exception_direct": err == "", "no_connected_card_direct": "متصل" not in card_direct,
             "flow_toast": any("اتلغى الربط" in m for m in toasts), "flow_pairing_form": pairing_form, "flow_no_page_error": len(ERRS) == e1}
        res("G17", all(c.values()), checks=c, error_direct=err[:200], card_direct=card_direct[:200], card_flow=card_flow[:200], page_errors_direct=len(ERRS[e0:e1]))
    guard("G17", g17)

    def g18():
        """password lock with an issue already known: (idle) lock, a heartbeat while locked, unlock, a heartbeat — no toast for the old issue, the line
        still shows it; (reload) reload while locked, unlock — the first check after opening gives no toast for the old issue, the line shows it"""
        admin("reset"); K = ("ar:c31:k0018", "طفل C3.1 القفل (وهمي)"); A, B, sid = conflict_on_A(K, "G18"); pa = A.pg; B.close(); PW = "كلمة-سر-وهمية-C31"
        enc = ev(pa, "async(p)=>{try{await ARST.Sec.migrate({enabled:true,pass:p,kind:'pass'});await ARST.Repo.reload();return ARST.Codec.enabled===true}catch(e){return 'ERR '+e.message}}", PW)
        e0 = len(ERRS); go(pa, "#/", 800); clear_modals(pa); known = st_of(pa, sid)["st"]
        n = mark(pa); ev(pa, "()=>{ARST.Idle.lockNow();return 1}"); W(pa, 800); locked = ev(pa, "()=>!!ARST.Sec.locked")
        ev(pa, "()=>{ARST.Sync.lastPing=0;ARST.Sync.kick(0);return 1}"); W(pa, 2500); ban_locked = ev(pa, BANNER_JS)
        pa.fill("#lkIn", PW); pa.click("#lkGo"); W(pa, 1500)
        ev(pa, "()=>{ARST.Sync.lastPing=0;ARST.Sync.kick(0);return 1}"); W(pa, 600); t0 = time.time()
        while time.time() - t0 < 40:
            if ev(pa, "()=>!ARST.Sync.running&&ARST.Sync.lastPing>0"): break
            W(pa, 250)
        W(pa, 1500); ta = [x["m"] for x in since(pa, n) if x["k"] in ("warn", "bad")]; go(pa, "#/", 800); line_a = ev(pa, LINE_JS) or ""
        A.ctx.add_init_script(EARLY_HOOK_JS); pa.reload(); pa.wait_for_selector("#lkIn", timeout=30000); pa.fill("#lkIn", PW); pa.click("#lkGo")
        pa.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')&&!document.body.classList.contains('locked')", timeout=30000); t0 = time.time()
        while time.time() - t0 < 40:
            if ev(pa, "()=>ARST.Sync.lastPing>0&&!ARST.Sync.running"): break
            W(pa, 250)
        W(pa, 1500); tb = [x["m"] for x in (ev(pa, "()=>window.__toasts||[]") or []) if x["k"] in ("warn", "bad")]; go(pa, "#/", 800); line_b = ev(pa, LINE_JS) or ""
        A.close()
        named = lambda ms: any(mentions(m, KW["diverged"], 1) for m in ms)
        c = {"encrypted": enc is True, "known_issue": known == "diverged", "locked": locked, "no_toast_after_unlock": not named(ta), "line_after_unlock": mentions(line_a, KW["diverged"], 1),
             "no_toast_after_reload": not named(tb), "line_after_reload": mentions(line_b, KW["diverged"], 1), "no_page_error": len(ERRS) == e0}
        res("G18", all(c.values()), checks=c, enc=enc, toasts_unlock=ta, toasts_reload=tb, line_unlock=line_a[:200], line_reload=line_b[:200], banner_locked=ban_locked)
    guard("G18", g18)

    # ---- G19-G21: added by the third review of r3 (before sending); expectations in tests/expectations/c31.md (addendum 5), committed before they ran
    CODE_JS = "()=>{const x=document.getElementById('syncCode');return x?x.value:null}"
    FAIL_NOTE = ("⚠️", "مش واصلة", "مش كل الجلسات واصلة", "فاشل")   # a note claiming a failure (r1/r2: «⚠️ مش كل الجلسات واصلة», r3: «⚠️ فيه جلسات مش واصلة … فاشل») — test fix 3
    FOCUS_JS = "()=>document.activeElement?(document.activeElement.id||document.activeElement.tagName):null"
    # every animation frame for 3.5 s from the start of the page: the banner (outside #view, so visible even while booting), the reminder note
    # (inside #view, hidden while booting), and whether the receipts are loaded
    FRAMES_JS = """(()=>{window.__fr=[];const t0=performance.now();const f=()=>{try{const b=document.getElementById('banner'),
      n=[...document.querySelectorAll('p.muted.small')].map(p=>p.innerText.replace(/\\s+/g,' ').trim()).filter(t=>t.includes('التذكير')).join(' ‖ ');
      window.__fr.push({t:Math.round(performance.now()),h:location.hash,boot:!document.body||document.body.classList.contains('booting'),
        b:b?[...b.querySelectorAll('.bn')].map(x=>x.textContent.replace(/\\s+/g,' ').trim()).join(' ‖ '):null,n,
        r:!!(window.ARST&&ARST.Sync&&ARST.Sync.revsLoaded)})}catch(e){}if(performance.now()-t0<3500)requestAnimationFrame(f)};requestAnimationFrame(f)})()"""
    def reopen(name, hash_, offline=False):
        d = Device(pw, name, mobile=False, fresh=False)
        if offline: d.offline["on"] = True
        d.ctx.add_init_script(FRAMES_JS); d.pg.goto(BASE2 + hash_)
        d.pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(d.pg, 3800)
        return d, ev(d.pg, "()=>window.__fr||[]")

    def g19():
        """the pairing form on an unpaired device while a second tab of the same app saves a session: the pasted code stays,
        with the focus in the code box and after the focus left it"""
        admin("reset"); K = ("ar:c31:k0019", "طفل C3.1 شاشة الربط (وهمي)"); A = dev("c31-A"); pa = A.pg; imp(pa, plan_file(K)); e0 = len(ERRS)
        session(pa, K[0], day(pa, 4), "G19 جلسة على جهاز مش مربوط (وهمي)")
        p2 = A.ctx.new_page(); p2.set_default_timeout(30000); p2.on("pageerror", lambda e: ERRS.append(("c31-A tab2", "pageerror", str(e)[:200]))); boot(p2, BASE2)
        go(pa, "#/settings", 900); clear_modals(pa); form0 = ev(pa, "()=>!ARST.Sync.on()&&!!document.querySelector('#syncCard #syncCode')")
        CODE = "AR1.G19-pasted-but-not-submitted-yet"; pa.fill("#syncCode", CODE); W(pa, 200); f0 = ev(pa, FOCUS_JS)
        session(p2, K[0], day(p2, 3), "G19 جلسة من التبويب التاني (وهمي)"); W(pa, 2500)
        kept_f, f1 = ev(pa, CODE_JS), ev(pa, FOCUS_JS)
        ev(pa, "()=>{const a=document.activeElement;if(a&&a.blur)a.blur();return 1}"); W(pa, 300); f2 = ev(pa, FOCUS_JS)
        session(p2, K[0], day(p2, 2), "G19 جلسة تانية من التبويب التاني (وهمي)"); W(pa, 2500)
        kept_u = ev(pa, CODE_JS); A.close()
        c = {"unpaired_form": bool(form0), "focus_in_box": f0 == "syncCode", "code_kept_focused": kept_f == CODE, "focus_kept": f1 == "syncCode",
             "focus_left": f2 != "syncCode", "code_kept_unfocused": kept_u == CODE, "no_page_error": len(ERRS) == e0}
        res("G19", all(c.values()), checks=c, code_focused=kept_f, code_unfocused=kept_u, focus=[f0, f1, f2])
    guard("G19", g19)

    def g20():
        """the reminder note: (a) never paired, (b) unpaired with the button and dialog, (b2) Sync.unpair() called directly (not a user path:
        the in-place refresh must match a fresh render, which has no note when unpaired), (c) the app reopened straight on settings,
        every animation frame — no note when unpaired, and no frame where the note claims a failure that is not there"""
        admin("reset"); K = ("ar:c31:k0020", "طفل C3.1 ملحوظة التذكير (وهمي)"); A = dev("c31-A"); pa = A.pg; imp(pa, plan_file(K)); e0 = len(ERRS)
        go(pa, "#/settings", 900); clear_modals(pa); note_a = ev(pa, NOTE_JS)
        pair(pa, new_code()); wait_sync(pa); hook(pa); session(pa, K[0], day(pa, 3), "G20 جلسة (وهمي)"); wait_sync(pa)
        healthy0 = all_ok(truth(pa)); A.close()
        A2, fr = reopen("c31-A", "#/settings"); pa = A2.pg; clear_modals(pa)
        sett = [x for x in fr if x["h"] == "#/settings" and not x["boot"] and x["n"]]; claims = [x for x in sett if any(w in x["n"] for w in FAIL_NOTE)]
        note_c = ev(pa, NOTE_JS); loaded = next((x["t"] for x in fr if x["r"]), None)
        err = ev(pa, "async()=>{try{await ARST.Sync.unpair();return ''}catch(e){return String(e&&e.message||e)}}"); W(pa, 600); note_b2 = ev(pa, NOTE_JS)
        pair(pa, new_code()); wait_sync(pa); hook(pa); go(pa, "#/settings", 900); clear_modals(pa)
        pa.click("#syncCard [data-a=syncUnpair]"); W(pa, 500); btn_with(pa, "إلغاء الربط"); W(pa, 1200)
        note_b = ev(pa, NOTE_JS); form_b = ev(pa, "()=>!!document.querySelector('#syncCard #syncCode')"); A2.close()
        c = {"a_no_note": not note_a, "healthy_before_reopen": healthy0, "c_sampled": bool(sett), "c_no_failure_claim": not claims,
             "b2_no_note_direct": not note_b2, "b_no_note_flow": not note_b, "b_pairing_form": form_b, "no_page_error": len(ERRS) == e0}
        res("G20", all(c.values()), checks=c, note_a=note_a, note_c_end=note_c, claim_frames=len(claims), sampled_frames=len(sett), receipts_loaded_ms=loaded,
            frames=[(x["t"], x["n"][:70]) for x in sett][:40], note_direct=note_b2, note_flow=note_b, error_direct=err[:200])
    guard("G20", g20)

    def g21():
        """the home banner from page load, every animation frame for 3.5 s: (h) everything delivered, no external backup — no 🛡️ frame, ☁️ at the end;
        (u) the sheet unreachable and a session not sent, reopened still unreachable — no ☁️ frame, 🛡️ at the end"""
        admin("reset"); K = ("ar:c31:k0021", "طفل C3.1 البانر من أول الفتح (وهمي)"); A = paired("c31-A", K); pa = A.pg; e0 = len(ERRS)
        session(pa, K[0], day(pa, 3), "G21 جلسة (وهمي)"); wait_sync(pa)
        ext = ev(pa, "()=>(ARST.Meta.get('backup',{})||{}).lastExternalAt||''"); healthy0 = all_ok(truth(pa)); A.close()
        A2, fr = reopen("c31-A", "#/"); pa = A2.pg; clear_modals(pa)
        home = [x for x in fr if x["h"] in ("", "#/") and x["b"] is not None]; warn = [x for x in home if "لسه ما اتعملتش" in x["b"]]
        ban_h = ev(pa, BANNER_JS); loaded_h = next((x["t"] for x in fr if x["r"]), None); first_h = next((x["t"] for x in home if x["b"]), None)
        A2.offline["on"] = True; session(pa, K[0], day(pa, 1), "G21 جلسة والشيت مش متاح (وهمي)"); kick(pa); W(pa, 1500)
        errk = ev(pa, "()=>ARST.Sync.st().errKind||''"); A2.close()
        A3, fr2 = reopen("c31-A", "#/", offline=True); pa = A3.pg; clear_modals(pa)
        home2 = [x for x in fr2 if x["h"] in ("", "#/") and x["b"] is not None]; cloud2 = [x for x in home2 if "بتتحفظ عند المشرف" in x["b"]]
        ban_u = ev(pa, BANNER_JS); A3.close()
        c = {"no_external_backup": not ext, "healthy_before_reopen": healthy0, "h_sampled": bool(home), "h_no_warning_frame": not warn,
             "h_cloud_at_end": any("بتتحفظ عند المشرف" in b for b in ban_h), "u_send_failed": bool(errk), "u_sampled": bool(home2),
             "u_no_cloud_frame": not cloud2, "u_warning_at_end": any("لسه ما اتعملتش" in b for b in ban_u), "no_page_error": len(ERRS) == e0}
        res("G21", all(c.values()), checks=c, h_warning_frames=len(warn), h_frames=len(home), h_receipts_loaded_ms=loaded_h, h_first_banner_ms=first_h,
            u_cloud_frames=len(cloud2), u_frames=len(home2), err_kind=errk, banner_h=ban_h, banner_u=ban_u,
            frames_h=[(x["t"], x["b"][:60]) for x in home][:40], frames_u=[(x["t"], x["b"][:60]) for x in home2][:20])
    guard("G21", g21)

    gas_stop()
R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S"); R["errors"] = ERRS[:30]
save_json("results-c31.json", R)
rows = {k: v for k, v in R.items() if re.match(r"^G\d", k)}
log("SUMMARY", json.dumps({k: ("skip" if "skipped" in v else "error" if "error" in v else ("ok" if v["ok"] else "NOT OK")) for k, v in rows.items()}, ensure_ascii=False))
log("page errors", len(ERRS))

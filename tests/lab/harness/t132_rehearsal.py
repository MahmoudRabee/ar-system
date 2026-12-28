"""1.3.2 (نسخة من بروفة الخطوة 7، أسماء ملفات الحزمة بس اتغيّرت) — بروفة دليل التجربة خطوة بخطوة، على ملفات حزمة التجربة نفسها ومفتوحة كملفات (file://) في متصفح واحد
   مع «تطبيق حقيقي» محاكي (نسخة 1.2.0 المسلّمة، مفتوحة كملف في نفس المتصفح) — دي أسوأ حالة للعزل لأن كل ملفات file:// بتشارك نفس التخزين.
   حفظ Excel متمثّل هنا بتحويل LibreOffice (مش Excel) — Excel الحقيقي خطوة الأخصائي في الدليل.
   بيانات وهمية بس. أي طلب لبرّه الملفات (http/https) بيتسجّل ويتقفل. من غير أي فلاج بيغيّر سلوك المتصفح مع الملفات."""
import json, time, os, shutil, urllib.parse, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import W, ev, CHROME, ERRS, record, fingerprint, counts, clear_modals
from playwright.sync_api import sync_playwright

KIT = "/home/claude/dev132/trial/kit"; LO = "/home/claude/dev132/trial/lo"
SIM = "/home/claude/dev132/trial/realsim"; OUT = "/home/claude/dev132/trial/rehearsal"; PROF = "/home/claude/dev132/trial/profile"
shutil.rmtree(OUT, ignore_errors=True); shutil.rmtree(PROF, ignore_errors=True); shutil.rmtree(SIM, ignore_errors=True)
for d in (OUT, SIM): os.makedirs(d, exist_ok=True)
shutil.copy("/home/claude/dev132/App2-AR-Session-Tracker/source/dist-delivered-1.2.0/AR-Session-Tracker.html", SIM + "/AR-Session-Tracker.html")
open(SIM + "/real-sim.csv", "w", encoding="utf-8-sig", newline="").write(
    "child_id,child_name,dob,sex,type,term,text,phase,tags\r\nar:sim:a1,طفل حقيقي محاكاة أ,2018-01-01,m,activity,,نشاط محاكاة,,\r\nar:sim:a2,طفل حقيقي محاكاة ب,2019-02-02,f,,,,,\r\n")
U = lambda p: "file://" + urllib.parse.quote(p)
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S %z"), "kit_sha256": {}, "steps": {}}
import hashlib
for f in sorted(os.listdir(KIT)):
    if f.endswith(".html"): R["kit_sha256"][f] = hashlib.sha256(open(KIT + "/" + f, "rb").read()).hexdigest()
NETLOG, DL = [], []

def step(k, fn):
    try: R["steps"][k] = fn()
    except Exception as e: R["steps"][k] = {"error": repr(e)[:300], "trace": traceback.format_exc()[-1800:]}
    print(k, json.dumps(R["steps"][k], ensure_ascii=False)[:900], flush=True)
    json.dump(R, open(OUT + "/results-t132-rehearsal.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def boot(pg, url):
    pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 700)
def go(pg, h, ms=600): ev(pg, "h=>ARST.UI.go(h)", h); W(pg, ms)
def modal_open(pg): return ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')")
def modal_text(pg): return pg.inner_text("#modal") if modal_open(pg) else ""
def modal_buttons(pg): return ev(pg, "()=>[...document.querySelectorAll('#modal:not([hidden]) [data-mv]')].map(b=>b.textContent.trim())")
def modal_click(pg, t):
    i = ev(pg, "t=>[...document.querySelectorAll('#modal:not([hidden]) [data-mv]')].findIndex(b=>b.textContent.includes(t))", t)
    if i < 0: raise RuntimeError("button not found: " + t + " in " + json.dumps(modal_buttons(pg), ensure_ascii=False))
    pg.click(f'#modal [data-mv="{i}"]'); W(pg, 450)
def close_modal(pg):
    for _ in range(3):
        if not modal_open(pg): return
        pg.click('#modal [data-mv="0"]'); W(pg, 300)
def toasts(pg): return ev(pg, "()=>[...document.querySelectorAll('#toasts .toast')].map(t=>t.textContent.trim())")
def kids(pg): return ev(pg, "()=>ARST.Repo.childList().map(c=>c.name)")
def shot(pg, name): pg.screenshot(path=f"{OUT}/{name}.png", full_page=False)
def hero(pg): return ev(pg, "()=>{const p=document.querySelector('.hero p');return p?p.textContent.trim():''}")
def review(pg):
    return ev(pg, """()=>{const st=ARST.UI.imp,cards=[...document.querySelectorAll('.card.imp')],t=e=>e?e.textContent.replace(/\\s+/g,' ').trim():'';
      return {needs:t(document.querySelector('.imp-needs')),count:t(document.querySelector('.imp-count')),apply_btn:t(document.querySelector('[data-a=impApply]')),
        rows:st.rows.map((r,i)=>({name:(r.it.child||{}).name,tag:t(cards[i]&&cards[i].querySelector('.tag')),child:r.childAction,
        childOpts:[...(cards[i]?cards[i].querySelectorAll('.imp-child option'):[])].map(o=>o.textContent),plan:r.planState,planAction:r.planAction,
        planOpts:[...(cards[i]?cards[i].querySelectorAll('.imp-plan option'):[])].map(o=>o.textContent),
        warns:cards[i]?[...cards[i].querySelectorAll('.bn.warn,.bn,p.muted.small')].map(t).filter(Boolean):[]}))}}""")
def pick(pg, path, pw=None):
    """«استيراد الخطط» ← «اختر ملف» زي الأخصائي؛ بيرجّع شاشة المراجعة أو رسالة الرفض (والرسالة بتفضل مفتوحة للصورة)"""
    go(pg, "#/import", 700)
    if ev(pg, "!!document.querySelector('[data-a=impReset]')"): pg.click("[data-a=impReset]"); W(pg, 400)
    pg.set_input_files("#impFile", path); W(pg, 600)
    if pw is not None:
        pg.wait_for_selector("#pwIn", timeout=15000); pg.fill("#pwIn", pw); pg.click("#pwOk"); W(pg, 900)
    for _ in range(80):
        if ev(pg, "!!document.querySelector('[data-a=impApply]')"): W(pg, 300); return {"review": review(pg)}
        if modal_open(pg): W(pg, 200); return {"error": modal_text(pg)}
        W(pg, 250)
    return {"timeout": True}
def set_child(pg, i, v): pg.select_option(f'.imp-child[data-i="{i}"]', v); W(pg, 500)
def apply(pg):
    pg.click("[data-a=impApply]"); W(pg, 500)
    if modal_open(pg): return {"modal": modal_text(pg), "buttons": modal_buttons(pg)}
    pg.wait_for_selector(".ok-card", timeout=30000); W(pg, 400)
    return {"card": pg.inner_text(".ok-card"), "summary": ev(pg, "()=>ARST.UI.imp&&ARST.UI.imp.summary")}
def cancel(pg):
    if ev(pg, "!!document.querySelector('[data-a=impReset]')"): pg.click("[data-a=impReset]"); W(pg, 400)
def add_child(pg, name, dob=""):
    go(pg, "#/childform/new", 700); pg.fill("#cfName", name)
    if dob: pg.fill("#cfDob", dob)
    pg.click('[data-a="saveChild"]'); W(pg, 900)
    w = modal_open(pg)
    return {"warning": w, "text": modal_text(pg)[:600] if w else "", "buttons": modal_buttons(pg) if w else [], "hash_after": ev(pg, "location.hash")}
def home_list(pg, q=""):
    go(pg, "#/", 600)
    if q: pg.fill("#homeQ", q); pg.dispatch_event("#homeQ", "input"); W(pg, 500)
    out = ev(pg, "()=>[...document.querySelectorAll('#kids .kid')].map(k=>k.innerText.replace(/\\s+/g,' ').trim())")
    if q: pg.fill("#homeQ", ""); pg.dispatch_event("#homeQ", "input"); W(pg, 300)
    return out
def child_id(pg, name): return ev(pg, "n=>(ARST.Repo.childList().find(c=>c.name===n)||{}).id", name)
def plan_info(pg, cid): return ev(pg, """async id=>{const ap=ARST.Repo.activePlan.get(id);const vs=await ARST.Repo.planVersions(id);
    return {active:ap?{goals:ap.plan.goals.length,acts:ap.plan.activities.length,recs:(ap.plan.recommendations||[]).length,hash:ap.plan.contentHash,v:ap.rec.localRev}:null,
      versions:vs.map(v=>[v.rec.localRev,v.rec.status,v.plan.goals.length,v.plan.activities.length,(v.plan.recommendations||[]).map(r=>r.text)])}}""", cid)
def sess(pg, cid): return ev(pg, "async id=>(await ARST.Repo.sessions({childId:id})).map(s=>s.id+'@'+s._rev+'/'+(s.activities||[]).map(a=>a.response).join(''))", cid)
def view_text(pg): return pg.inner_text("#view")

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(PROF, executable_path=CHROME, args=["--no-sandbox", "--disable-background-networking"],
                                               locale="ar-EG", timezone_id="Africa/Cairo", accept_downloads=True, viewport={"width": 1366, "height": 768})
    def guard(route):
        u = route.request.url
        if u.startswith(("file:", "data:", "blob:")): route.continue_(); return
        NETLOG.append({"page": (route.request.frame.url if route.request.frame else "")[-60:], "url": u[:140]}); route.abort()
    ctx.route("**/*", guard)
    pg = ctx.pages[0] if ctx.pages else ctx.new_page(); pg.set_default_timeout(30000)
    pg.on("pageerror", lambda e: ERRS.append(("rehearsal", "pageerror", str(e)[:200])))
    pg.on("dialog", lambda d: (ERRS.append(("rehearsal", "dialog", d.message[:200])), d.accept()))
    pg.on("console", lambda m: ERRS.append(("rehearsal", "console-" + m.type, m.text[:200])) if m.type in ("error",) else None)

    # ---------- قبل: «التطبيق الحقيقي» (1.2.0 كملف في نفس المتصفح) وعليه طفلين وجلسة
    def real_before():
        boot(pg, U(SIM + "/AR-Session-Tracker.html")); v = ev(pg, "ARST.APP.version")
        r = pick(pg, SIM + "/real-sim.csv"); a = apply(pg)
        rec = record(pg, "ar:sim:a1", resp=3)
        go(pg, "#/backup", 800); seen = hero(pg); shot(pg, "F0-real-app-backup-numbers")
        R["_real"] = {"fp": fingerprint(pg), "counts": counts(pg), "hero": seen}
        return {"version": v, "children": kids(pg), "session": rec, "what_he_writes_down": seen, "fp": R["_real"]["fp"][0][:16]}
    step("F0_real_app_before", real_before)

    # ---------- فتح جهاز 1
    def open_d1():
        boot(pg, U(KIT + "/AR-TRIAL-1.3.2-Device1.html")); shot(pg, "S1-device1-first-open")
        go(pg, "#/backup", 800); bk = view_text(pg); shot(pg, "S1-device1-backup-page")
        go(pg, "#/settings", 700); pair_txt = view_text(pg)[:300]
        go(pg, "#/pair", 600); pair_view = view_text(pg)[:200]
        return {"version": ev(pg, "ARST.APP.version"), "build": ev(pg, "ARST.APP.build"), "db": ev(pg, "ARST.DB.name"), "title": pg.title(),
                "bar": pg.inner_text("#trialBar"), "children_seen": kids(pg), "sync_on": ev(pg, "ARST.Sync.on()"),
                "folder_backup_section_shown": "النسخ التلقائي في مجلد" in bk, "pair_view": pair_view,
                "crypto_subtle": ev(pg, "!!(window.crypto&&crypto.subtle)"), "secure_context": ev(pg, "window.isSecureContext"), "locks": ev(pg, "!!(navigator.locks)")}
    step("S1_open_device1", open_d1)

    # ---------- أ: Excel
    def a1():
        r = pick(pg, LO + "/utf8/2-children-list-FAKE.csv"); shot(pg, "A1-review"); rv = r.get("review")
        if not rv: return r
        a = apply(pg); shot(pg, "A1-result")
        return {"count_line": rv["count"], "needs": rv["needs"], "apply_btn": rv["apply_btn"], "rows": [(x["name"], x["tag"], x["child"], x["plan"], x["planAction"]) for x in rv["rows"]],
                "result_card": a.get("card", a.get("modal", ""))[:500], "children": kids(pg), "home_hero": (go(pg, "#/", 500), hero(pg))[1]}
    step("A1_excel_csv_utf8", a1)

    def a1b():
        t = open(LO + "/utf8/2-children-list-FAKE.csv", encoding="utf-8").read()
        import csv, io
        rows = list(csv.reader(io.StringIO(t)))
        out_t = "\r\n".join("؛".join(c for c in r) for r in rows) + "\r\n"
        fpath = LO + "/utf8/2-children-list-FAKE-arabic-semicolon.csv"; open(fpath, "w", encoding="utf-8-sig", newline="").write(out_t)
        f0 = fingerprint(pg)[0]; r = pick(pg, fpath); rv = r.get("review")
        if not rv: close_modal(pg); return r
        a = apply(pg)
        return {"count_line": rv["count"], "tags": sorted(set(x["tag"] for x in rv["rows"])), "unchanged": fingerprint(pg)[0] == f0}
    step("A1b_same_list_arabic_semicolon", a1b)

    def a2():
        out = {}
        for k, f in (("english_windows_cp1252", LO + "/ansi1252/2-children-list-FAKE.csv"), ("arabic_windows_cp1256", LO + "/ansi1256/2-children-list-FAKE.csv")):
            f0 = fingerprint(pg)[0]; r = pick(pg, f); shot(pg, "A2-plain-csv-" + k); close_modal(pg)
            out[k] = {"rejected": "error" in r, "message": r.get("error", "")[:600], "unchanged": fingerprint(pg)[0] == f0}
        return out
    step("A2_excel_plain_csv_rejected", a2)

    def a3():
        f0 = fingerprint(pg)[0]; r = pick(pg, LO + "/utf8/3-children-list-Excel-dates-FAKE.csv"); shot(pg, "A3-dates-rejected"); close_modal(pg)
        out = {"rejected": "error" in r, "message": r.get("error", "")[:900], "unchanged": fingerprint(pg)[0] == f0}
        r2 = pick(pg, LO + "/utf8/3-fixed-in-Excel-style.csv"); rv = r2.get("review")
        if not rv: out["after_fix"] = r2; return out
        a = apply(pg)
        out.update({"after_fix_count": rv["count"], "after_fix_tags": sorted(set(x["tag"] for x in rv["rows"])), "after_fix_card": a.get("card", "")[:400],
                    "after_fix_unchanged": fingerprint(pg)[0] == f0})
        return out
    step("A3_excel_dates_then_fix", a3)

    # ---------- ب: إضافة طفل والبحث والتكرار
    def b1():
        n0 = len(kids(pg)); w = add_child(pg, "يوسف عبدالله (وهمي)"); shot(pg, "B1-similar-warning")
        if w["warning"]: modal_click(pg, "افتح ملف"); W(pg, 700)
        return {**w, "opened": ev(pg, "location.hash"), "children_before": n0, "children_after": len(kids(pg))}
    step("B1_add_similar_then_open_existing", b1)

    def b2():
        w = add_child(pg, "ريم إبراهيم (وهمي)"); close_modal(pg)
        return {**w, "children": len(kids(pg)), "reem": child_id(pg, "ريم إبراهيم (وهمي)")}
    step("B2_add_new_child", b2)

    def b3():
        out = {q: home_list(pg, q) for q in ("عبدالله", "مريم أحمد", "سلمي")}
        go(pg, "#/", 500); pg.fill("#homeQ", "عبدالله"); pg.dispatch_event("#homeQ", "input"); W(pg, 500); shot(pg, "B3-search"); pg.fill("#homeQ", ""); pg.dispatch_event("#homeQ", "input"); W(pg, 300)
        return out
    step("B3_search_spellings", b3)

    def b4():
        w = add_child(pg, "سلمي محمود (وهمي)"); shot(pg, "B4-similar-warning")
        modal_click(pg, "إضافة طفل جديد برضه"); W(pg, 900)
        lst = home_list(pg); shot(pg, "B4-home-with-codes")
        go(pg, "#/more", 700); more = view_text(pg)[:900]
        go(pg, "#/dups", 800); dups = view_text(pg)[:700]; shot(pg, "B4-dups")
        cid = child_id(pg, "سلمي محمود (وهمي)")
        go(pg, "#/child/" + urllib.parse.quote(cid, safe=""), 700); child_btns = ev(pg, "()=>[...document.querySelectorAll('#view a.btn,#view button')].map(b=>b.textContent.trim()).slice(0,12)")
        go(pg, "#/childform/edit/" + urllib.parse.quote(cid, safe=""), 700); pg.click('[data-a="delChild"]'); W(pg, 500)
        mt, mb = modal_text(pg)[:300], modal_buttons(pg)
        if modal_open(pg): pg.click('#modal [data-mv="0"]'); W(pg, 800)
        go(pg, "#/dups", 700); dups_after = view_text(pg)[:200]
        go(pg, "#/trash", 700); trash = view_text(pg)[:300]
        return {"warning_text": w["text"], "warning_buttons": w["buttons"], "home": [x for x in lst if "سلم" in x], "more_menu": more, "dups": dups,
                "child_page_buttons": child_btns, "delete_modal": mt, "delete_buttons": mb, "dups_after_trash": dups_after, "trash": trash, "children": kids(pg)}
    step("B4_deliberate_duplicate_codes_dups_trash", b4)

    # ---------- ج: الخطط
    def c0():
        y = child_id(pg, "يوسف عبد الله (وهمي)"); r = record(pg, y, resp=3)
        R["_sess"] = sess(pg, y)
        return {"record": r, "sessions": R["_sess"], "plan_when_recorded": plan_info(pg, y)["active"]}
    step("C0_record_session_yusuf_before_app1", c0)

    def c1():
        r = pick(pg, KIT + "/data/1-App1-export-FAKE.arplan", "Test-Pass-2026"); rv = r.get("review"); shot(pg, "C1-review-needs-decision")
        if not rv: return r
        before = [(x["name"], x["tag"], x["child"], x["childOpts"], x["plan"], x["planAction"]) for x in rv["rows"]]
        for i, x in enumerate(rv["rows"]):
            if x["child"] == "skip" and x["name"] in ("عمر خالد (وهمي)", "مريم أحمد (وهمي)", "يوسف عبد الله (وهمي)"): set_child(pg, i, "link")
        after = review(pg); shot(pg, "C1-after-decisions"); a = apply(pg)
        y = child_id(pg, "يوسف عبد الله (وهمي)")
        return {"needs": rv["needs"], "count": rv["count"], "default_rows": before, "after_rows": [(x["name"], x["child"], x["plan"], x["planAction"]) for x in after["rows"]],
                "needs_after": after["needs"], "result_card": a.get("card", a.get("modal", ""))[:600], "yusuf": plan_info(pg, y), "children": kids(pg),
                "yusuf_session_kept_after_plan_activation": sess(pg, y) == R["_sess"]}
    step("C1_app1_file_explicit_links", c1)

    def c2():
        y = child_id(pg, "يوسف عبد الله (وهمي)"); r = record(pg, y, resp=2)
        R["_sess"] = sess(pg, y); go(pg, "#/child/" + urllib.parse.quote(y, safe=""), 700); shot(pg, "C2-yusuf-after-2-sessions")
        return {"record": r, "sessions": R["_sess"]}
    step("C2_second_session_on_new_plan", c2)

    def c3():
        y = child_id(pg, "يوسف عبد الله (وهمي)"); b = plan_info(pg, y)
        r = pick(pg, KIT + "/data/4-Yusuf-smaller-plan-FAKE.csv"); rv = r.get("review"); shot(pg, "C3-smaller-plan-review")
        if not rv: return r
        a = apply(pg); go(pg, "#/child/" + urllib.parse.quote(y, safe=""), 800); shot(pg, "C3-yusuf-page-inbox")
        banner = ev(pg, "()=>[...document.querySelectorAll('#view .bn')].map(b=>b.textContent.replace(/\\s+/g,' ').trim())")
        aft = plan_info(pg, y)
        return {"review": [(x["name"], x["plan"], x["planAction"], x["planOpts"], x["warns"][:2]) for x in rv["rows"]], "result_card": a.get("card", "")[:500],
                "active_unchanged": b["active"] == aft["active"], "versions_before": b["versions"], "versions_after": aft["versions"], "child_page_banners": banner,
                "sessions_kept": sess(pg, y) == R["_sess"]}
    step("C3_smaller_plan_kept_as_inbox", c3)

    def moraga(name, shotname, texts):
        def f():
            cid = child_id(pg, name); go(pg, "#/child/" + urllib.parse.quote(cid, safe="") + "/plan", 800); h0 = ev(pg, "location.hash")
            pg.click("[data-a=showVersions]"); W(pg, 1200); shot(pg, shotname)
            box = ev(pg, "()=>{const d=document.getElementById('versions');return d?{open:d.open,inboxOpen:[...d.querySelectorAll('details.ver-c.inbox')].map(x=>x.open),text:d.innerText}:null}")
            return {"stays_on_child_page": ev(pg, "location.hash") == h0, "versions_open": box and box["open"], "inbox_content_open": box and box["inboxOpen"],
                    "texts_visible": {t: t in (box or {}).get("text", "") for t in texts}}
        return f
    step("C3b_moraga_yusuf", moraga("يوسف عبد الله (وهمي)", "C3b-yusuf-moraga", ["هدف واحد بس", "نشاط واحد بس"]))

    def c4():
        y = child_id(pg, "يوسف عبد الله (وهمي)"); b = plan_info(pg, y)
        r = pick(pg, KIT + "/data/4-Yusuf-smaller-plan-FAKE.csv"); a = apply(pg)
        return {"result_card": a.get("card", "")[:500], "versions_same": plan_info(pg, y)["versions"] == b["versions"], "sessions_kept": sess(pg, y) == R["_sess"]}
    step("C4_same_file_again_no_duplicate", c4)

    def c5():
        n = child_id(pg, "نور حسن (وهمي)"); b = plan_info(pg, n)
        r = pick(pg, KIT + "/data/5-Noor-recommendations-only-FAKE.csv"); rv = r.get("review"); shot(pg, "C5-recs-only-review")
        if not rv: return r
        a = apply(pg); aft = plan_info(pg, n)
        go(pg, "#/child/" + urllib.parse.quote(n, safe=""), 800); shot(pg, "C5-noor-page-inbox")
        banner = ev(pg, "()=>[...document.querySelectorAll('#view .bn')].map(b=>b.textContent.replace(/\\s+/g,' ').trim())")
        return {"review": [(x["name"], x["plan"], x["planAction"], x["planOpts"], x["warns"][:2]) for x in rv["rows"]], "result_card": a.get("card", "")[:500],
                "active_unchanged": b["active"] == aft["active"], "versions_after": aft["versions"], "child_page_banners": banner}
    step("C5_recommendations_only_kept_as_inbox", c5)
    step("C5b_moraga_noor", moraga("نور حسن (وهمي)", "C5b-noor-moraga", ["تمارين توازن في البيت 10 دقايق يوميًا", "تقليل الشاشات قبل النوم"]))

    def c5c():
        n = child_id(pg, "نور حسن (وهمي)"); b = plan_info(pg, n)
        go(pg, "#/child/" + urllib.parse.quote(n, safe="") + "/plan", 800); pg.click("[data-a=showVersions]"); W(pg, 600)
        pg.locator("#versions [data-a=activatePlan]").first.click(); W(pg, 700); shot(pg, "C5c-activate-warning")
        t = modal_text(pg); modal_click(pg, "إلغاء"); W(pg, 400)
        return {"confirm": t, "active_unchanged": plan_info(pg, n) == b}
    step("C5c_activate_recs_only_warns_cancel", c5c)

    # ---------- حماية نسخة التجربة نفسها
    def g1():
        f0 = fingerprint(pg)[0]; r = pick(pg, SIM + "/real-sim.csv"); a = apply(pg) if r.get("review") else r
        shot(pg, "G1-fake-only-guard"); close_modal(pg); cancel(pg)
        return {"guard": a, "unchanged": fingerprint(pg)[0] == f0}
    step("G1_non_fake_names_refused", g1)

    def g2():
        go(pg, "#/backup", 700)
        with pg.expect_download() as dl: pg.click("[data-a=downloadBackup]")
        name = dl.value.suggested_filename; path = OUT + "/" + name; dl.value.save_as(path); W(pg, 500)
        f0 = fingerprint(pg)[0]; go(pg, "#/backup", 700); pg.set_input_files("#rstFile", path); W(pg, 900)
        m = modal_text(pg)[:300]; close_modal(pg)
        return {"backup_download_name": name, "restore": m, "unchanged": fingerprint(pg)[0] == f0}
    step("G2_backup_name_and_restore_locked", g2)

    # ---------- د: الملف الرئيسي
    def d1():
        go(pg, "#/master", 800); txt = view_text(pg)[:600]; rid = child_id(pg, "ريم إبراهيم (وهمي)")
        pg.locator(f'.mf-k[value="{rid}"]').uncheck(); pg.fill("#mfPw", "Trial-2026"); pg.fill("#mfPw2", "Trial-2026"); shot(pg, "D1-master-export")
        with pg.expect_download() as dl: pg.click("[data-a=masterExport]")
        R["_mf"] = OUT + "/" + dl.value.suggested_filename; dl.value.save_as(R["_mf"]); W(pg, 600)
        R["_d1"] = sorted(c for c in kids(pg) if c != "ريم إبراهيم (وهمي)")
        raw = open(R["_mf"], encoding="utf-8").read()
        return {"screen": txt, "file": os.path.basename(R["_mf"]), "bytes": os.path.getsize(R["_mf"]), "toast": toasts(pg)[-1:],
                "names_visible_in_file": [n for n in kids(pg) if n in raw]}
    step("D1_export_master_without_reem", d1)

    def d2():
        boot(pg, U(KIT + "/AR-TRIAL-1.3.2-Device2.html")); shot(pg, "D2-device2-first-open")
        seen = kids(pg); w = add_child(pg, "طفل يدوي (وهمي)"); close_modal(pg)
        return {"db": ev(pg, "ARST.DB.name"), "bar": pg.inner_text("#trialBar"), "children_seen_at_open": seen, "after_manual": kids(pg), "warning": w["warning"]}
    step("D2_open_device2_add_manual_child", d2)

    def d3():
        f0 = fingerprint(pg)[0]; go(pg, "#/import", 600)
        if ev(pg, "!!document.querySelector('[data-a=impReset]')"): pg.click("[data-a=impReset]"); W(pg, 400)
        pg.set_input_files("#impFile", R["_mf"]); prompts = []
        for i in range(3):
            pg.wait_for_selector("#pwIn", timeout=15000); prompts.append(pg.inner_text("#modal")[:160]); pg.fill("#pwIn", "123456"); pg.click("#pwOk"); W(pg, 1800)
        W(pg, 700); msg = modal_text(pg); shot(pg, "D3-wrong-password"); close_modal(pg); wrong_unchanged = fingerprint(pg)[0] == f0
        r = pick(pg, R["_mf"], "Trial-2026"); rv = r.get("review"); shot(pg, "D3-master-review")
        if not rv: return {"prompts": prompts, "wrong_message": msg, "r": r}
        rows0 = [(x["name"], x["tag"], x["child"], x["plan"], x["planAction"]) for x in rv["rows"]]
        i = [k for k, x in enumerate(rv["rows"]) if x["name"] == "طفل يدوي (وهمي)"]
        manual = rv["rows"][i[0]] if i else None
        if i: set_child(pg, i[0], "link")
        after = review(pg); shot(pg, "D3-after-link")
        a = apply(pg); ks = sorted(kids(pg)); y = child_id(pg, "يوسف عبد الله (وهمي)")
        return {"prompts": prompts[:1], "wrong_message": msg[:300], "wrong_unchanged": wrong_unchanged, "needs": rv["needs"], "rows_default": rows0,
                "manual_row": manual and {k: manual[k] for k in ("tag", "child", "childOpts", "warns")}, "needs_after": after["needs"],
                "result_card": a.get("card", "")[:600], "children": ks, "same_as_device1_minus_reem": ks == R["_d1"],
                "yusuf_plan": plan_info(pg, y)["active"], "sessions_on_device2": counts(pg)["sessions"]}
    step("D3_master_into_device2", d3)

    def d4():
        f0 = fingerprint(pg)[0]; r = pick(pg, R["_mf"], "Trial-2026"); rv = r.get("review")
        if not rv: return r
        a = apply(pg)
        return {"tags": sorted(set(x["tag"] for x in rv["rows"])), "result_card": a.get("card", "")[:400], "unchanged": fingerprint(pg)[0] == f0}
    step("D4_master_again_no_change", d4)

    # ---------- تنضيف: مسح بيانات التجربة من جوه التجربة (والتطبيق الحقيقي ما يتأثرش)
    def x1():
        out = {}
        for dev in (2, 1):
            boot(pg, U(KIT + f"/AR-TRIAL-1.3.2-Device{dev}.html")); n0 = len(kids(pg))
            go(pg, "#/settings", 700); pg.click("[data-a=wipeAll]"); W(pg, 500); pg.fill("#mIn", "مسح نهائي")
            with pg.expect_download() as dl: pg.click('#modal [data-mv="0"]')
            nm = dl.value.suggested_filename; W(pg, 2500)
            try: pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=20000); W(pg, 600); after = len(kids(pg))
            except Exception as e: after = "reload? " + repr(e)[:80]
            out[f"device{dev}"] = {"children_before": n0, "backup_name": nm, "children_after": after}
            if dev == 2:   # جهاز 1 لسه زي ما هو بعد مسح جهاز 2
                boot(pg, U(KIT + "/AR-TRIAL-1.3.2-Device1.html")); out["device1_untouched_by_device2_wipe"] = len(kids(pg))
        return out
    step("X1_wipe_trial_devices", x1)

    # ---------- بعد: التطبيق الحقيقي
    def real_after():
        boot(pg, U(SIM + "/AR-Session-Tracker.html")); go(pg, "#/backup", 800); seen = hero(pg); shot(pg, "F1-real-app-backup-numbers-after")
        fp = fingerprint(pg)
        return {"version": ev(pg, "ARST.APP.version"), "what_he_sees": seen, "same_numbers": seen == R["_real"]["hero"], "same_fingerprint": fp == R["_real"]["fp"],
                "same_counts": counts(pg) == R["_real"]["counts"], "fake_children_in_real": [k for k in kids(pg) if "(وهمي)" in k], "children": kids(pg)}
    step("F1_real_app_after", real_after)
    ctx.close()

R["net_outside_files"] = NETLOG; R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["dialogs"] = [e for e in ERRS if e[1] == "dialog"]
R["console_errors"] = [e for e in ERRS if e[1] == "console-error"]
for k in ("_real", "_sess", "_mf", "_d1"): R.pop(k, None)
R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S %z")
json.dump(R, open(OUT + "/results-t132-rehearsal.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("NET", NETLOG[:10]); print("ERRS", R["page_errors"][:5], R["console_errors"][:5])

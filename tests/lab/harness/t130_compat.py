"""1.3.0 — التوافق في الاتجاهين (اختبار 13 + N24)، وباقي التطبيق (14)، والسرعة (15)، وsync.js وreports.js زي ما هم (N26).
   نفس ملف المتصفح بيفتح 1.3.0 وبعدين 1.2.0 على نفس الرابط الأساسي (نفس التخزين) — زي ما يحصل لو اتنشر 1.3.0 واترجع لـ 1.2.0. بيانات وهمية بس."""
import json, time, traceback, urllib.parse, hashlib, os
from lab130x import *
from playwright.sync_api import sync_playwright

R = {"started": time.strftime("%Y-%m-%d %H:%M:%S")}
G1 = LAB + "/data/gen130"; PW1 = "Test-Pass-2026"
BK130, BK120 = G1 + "/compat-from-130.arbak", G1 + "/compat-from-120.arbak"
def step(key, fn):
    log(f"\n[{key}]")
    try:
        R[key] = fn(); log(json.dumps(R[key], ensure_ascii=False)[:1400])
    except Exception as e:
        R[key] = {"error": repr(e)[:400], "trace": traceback.format_exc()[-1800:]}; log("ERROR", R[key]["error"]); log(R[key]["trace"])
    save_json("results-130-compat.json", R)
def boot_at(pg, url):
    pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 600)
    return ev(pg, "ARST.APP.version")
def snapshot_view(pg):
    """اللي الأخصائي شايفه: الأطفال بمعرّفاتهم والمرتبطة، والخطة الفعّالة، وعدد الجلسات — من غير مقارنة سجلات خام"""
    return ev(pg, """async()=>{const A=ARST,o={};for(const c of A.Repo.childList()){const ap=A.Repo.activePlan.get(c.id);const ss=await A.Repo.sessions({childId:c.id});
      o[c.id]={name:c.name,dob:c.dob||'',aliases:(c.aliases||[]).slice().sort(),notes:c.notes||'',plan:ap?{hash:ap.plan.contentHash,goals:ap.plan.goals.length,acts:ap.plan.activities.length,v:ap.rec.localRev}:null,
        sessions:ss.map(s=>s.id+'@'+s._rev).sort()}}return o}""")
def open_everything(pg):
    """يفتح كل صفحة طفل وكل جلسة والتقرير الشهري — ويرجّع أي خطأ ظهر"""
    errs0 = len(ERRS); bad = []
    for c in children(pg):
        for tab in ("plan", "sessions", "progress"):
            go(pg, "#/child/" + urllib.parse.quote(c["id"], safe="") + "/" + tab, 450)
            if "حصل خطأ" in pg.inner_text("#view"): bad.append(("child", c["id"], tab))
        for s in sessions_of(pg, c["id"]):
            go(pg, "#/session/view/" + s["id"], 400)
            if "حصل خطأ" in pg.inner_text("#view"): bad.append(("session", s["id"]))
    rep = {}
    for c in children(pg)[:3]:
        html = ev(pg, "async([k,y])=>{try{return await ARST.Reports.monthly(k,y)}catch(e){return 'ERR '+e.message}}", [c["id"], "2026-12"])
        rep[c["name"]] = (html[:4] if html.startswith("ERR") else len(html))
    for h in ("#/", "#/records", "#/backup", "#/trash", "#/settings", "#/import", "#/more"):
        go(pg, h, 450)
        if "حصل خطأ" in pg.inner_text("#view"): bad.append(("page", h))
    return {"bad_views": bad, "reports": rep, "page_errors": [e for e in ERRS[errs0:] if e[1] == "pageerror"]}

serve()
with sync_playwright() as p:
    C = Device(p, "c-compat"); pc = C.pg

    def c1():
        """بيانات مكتوبة بـ 1.3.0 بكل الحالات الجديدة: ربط بمعرّفات مرتبطة، خطط محمية، ملاحظات، جلسات اتسجلت واتعدلت واتحذفت واترجعت"""
        v = boot_at(pc, BASE2)
        r = try_import(pc, GEN + "/app1-plans-nolegacy.arplan", PW1); rows = r["review"]["rows"]
        for i, x in enumerate(rows):
            if x["dupOf"] is not None and x["childAction"] == "skip": set_row(pc, i, child="row:%d" % x["dupOf"])
        apply_import(pc)
        r = try_import(pc, GEN + "/roster-main.csv"); rows = r["review"]["rows"]
        for i, x in enumerate(rows):
            if x["match"] == "similar" and x["childAction"] == "skip": set_row(pc, i, child="link")
        apply_import(pc); try_import(pc, G1 + "/roster130-notes.csv"); apply_import(pc)
        y = [c for c in children(pc) if c["name"] == "يوسف عبد الله (وهمي)"][0]["id"]
        taps = [record(pc, y, resp=[3, 2, 3, 2, 3], note="جلسة وهمية 1.3.0 رقم %d" % (i + 1), date="2026-11-%02d" % (25 + i))["taps"] for i in range(3)]
        sid = sessions_of(pc, y)[0]["id"]; edit_session(pc, sid, "جلسة وهمية 1.3.0 — اتعدّلت")
        sdel = sessions_of(pc, y)[1]["id"]; go(pc, "#/session/view/" + sdel, 600); pc.click("#view [data-a=delSession]"); W(pc, 500)
        if modal_open(pc): modal_btn(pc, 0)
        W(pc, 600); trashed = ev(pc, "async id=>(await ARST.DB.get('sessions',id)).del===1", sdel)
        go(pc, "#/trash", 700); pc.click(f'[data-a=restoreSession][data-id="{sdel}"]'); W(pc, 700)
        restored = ev(pc, "async id=>(await ARST.DB.get('sessions',id)).del===0", sdel)
        hist = ev(pc, "async id=>(await ARST.Repo.history(id)).map(h=>h.action)", sdel)
        with pc.expect_download() as d: ev(pc, "ARST.Backup.exportFile()")
        d.value.save_as(BK130)
        rep = ev(pc, "async k=>{const h=await ARST.Reports.monthly(k,'2026-12');return {len:h.length,sessions:(h.match(/جلسة/g)||[]).length}}", y)
        R["_view130"] = snapshot_view(pc)
        return {"version": v, "db_version": ev(pc, "ARST.DB.version"), "taps_3_acts_or_more": taps, "activities_in_form": None, "trash_and_restore": [trashed, restored, hist], "monthly_report": rep,
                "counts": counts(pc), "children": len(R["_view130"])}
    step("C1_write_with_130", c1)

    def c2():
        """نفس التخزين بـ 1.2.0 (زي الرجوع للإصدار القديم بعد النشر)"""
        v = boot_at(pc, BASE2OLD); view = snapshot_view(pc)
        same = view == R["_view130"]
        diffs = {k: [R["_view130"].get(k), view.get(k)] for k in set(R["_view130"]) | set(view) if R["_view130"].get(k) != view.get(k)}
        oe = open_everything(pc)
        y = [c for c in children(pc) if c["name"] == "يوسف عبد الله (وهمي)"][0]["id"]
        rec = record(pc, y, resp=2, note="جلسة وهمية مكتوبة بـ 1.2.0")
        return {"version": v, "db_version": ev(pc, "ARST.DB.version"), "same_view_as_130": same, "diffs": diffs, "open_everything": oe, "record_in_120": rec["taps"], "counts": counts(pc)}
    step("C2_open_130_data_in_120", c2)

    def c3():
        """ورجوع تاني لـ 1.3.0 بعد ما 1.2.0 كتب جلسة"""
        v = boot_at(pc, BASE2); oe = open_everything(pc)
        return {"version": v, "counts": counts(pc), "open_everything": oe}
    step("C3_back_to_130", c3)
    C.close()

    def c4():
        """نسخة .arbak من 1.3.0 بتتسترجع في 1.2.0 على جهاز فاضي"""
        F = Device(p, "c-old-empty"); pf = F.pg; v = boot_at(pf, BASE2OLD)
        go(pf, "#/import", 500); pf.set_input_files("#impFile", BK130)
        pf.wait_for_selector('#modal:not([hidden]) [data-mv]', timeout=20000); dlg = modal_text(pf)[:300]; modal_btn(pf, 0); W(pf, 2000)
        done = modal_text(pf)[:250]
        if modal_open(pf): modal_btn(pf, 0)
        view = snapshot_view(pf); oe = open_everything(pf)
        # ونسخة من 1.2.0 للاتجاه التاني
        with pf.expect_download() as d: ev(pf, "ARST.Backup.exportFile()")
        d.value.save_as(BK120)
        out = {"version": v, "dialog": dlg, "result": done, "same_view_as_130_backup": view == R["_view130"],
               "diffs": {k: [R["_view130"].get(k), view.get(k)] for k in set(R["_view130"]) | set(view) if R["_view130"].get(k) != view.get(k)}, "open_everything": oe, "counts": counts(pf)}
        R["_view120"] = view; F.close(); return out
    step("C4_restore_130_backup_in_120", c4)

    def c5():
        """نسخة .arbak من 1.2.0 بتتسترجع في 1.3.0 على جهاز فاضي"""
        G = Device(p, "c-new-empty"); pg_ = G.pg; v = boot_at(pg_, BASE2)
        go(pg_, "#/import", 500); pg_.set_input_files("#impFile", BK120)
        pg_.wait_for_selector('#modal:not([hidden]) [data-mv]', timeout=20000); dlg = modal_text(pg_)[:300]; modal_btn(pg_, 0); W(pg_, 2000)
        done = modal_text(pg_)[:250]
        if modal_open(pg_): modal_btn(pg_, 0)
        view = snapshot_view(pg_); oe = open_everything(pg_)
        out = {"version": v, "dialog": dlg, "result": done, "same_view_as_120_backup": view == R["_view120"], "open_everything": oe, "counts": counts(pg_)}
        G.close(); return out
    step("C5_restore_120_backup_in_130", c5)

    def i14_i15():
        """باقي التطبيق على 1.3.0 + السرعة (نفس طريقة ط0: لمسة فتح من الرئيسية + لمسة لكل نشاط + الحفظ)"""
        T = Device(p, "c-rest"); pt = T.pg; boot_at(pt, BASE2)
        import_file(pt, GEN + "/roster-main.csv"); apply_import(pt)
        go(pt, "#/", 500); link = ev(pt, "k=>!!document.querySelector('a[href=\"#/session/new/'+encodeURIComponent(k)+'\"]')", "ar:test:r0001")
        r1 = record(pt, "ar:test:r0001", resp=[3, 2, 3], note="جلسة وهمية — سرعة 1.3.0")
        sid = sessions_of(pt, "ar:test:r0001")[0]["id"]; edit_session(pt, sid, "جلسة وهمية — اتعدّلت")
        go(pt, "#/session/view/" + sid, 600); pt.click("#view [data-a=delSession]"); W(pt, 500)
        if modal_open(pt): modal_btn(pt, 0)
        W(pt, 600); deleted = ev(pt, "async id=>(await ARST.DB.get('sessions',id)).del===1", sid)
        go(pt, "#/trash", 700); pt.click(f'[data-a=restoreSession][data-id="{sid}"]'); W(pt, 700)
        restored = ev(pt, "async id=>(await ARST.DB.get('sessions',id)).del===0", sid)
        rep = ev(pt, "async()=>{const h=await ARST.Reports.monthly('ar:test:r0001','2026-12');return h.length}")
        with pt.expect_download() as d: ev(pt, "ARST.Backup.exportFile()")
        bk = G1 + "/rest-130.arbak"; d.value.save_as(bk)
        go(pt, "#/import", 500); cancel_import(pt); pt.set_input_files("#impFile", bk); pt.wait_for_selector('#modal:not([hidden]) [data-mv]', timeout=20000); modal_btn(pt, 0); W(pt, 1800)
        merge = modal_text(pt)[:200]
        if modal_open(pt): modal_btn(pt, 0)
        go(pt, "#/records", 600); pt.fill("#rQ", "اتعدّلت"); pt.dispatch_event("#rQ", "input"); W(pt, 500); recs = pt.inner_text("#rCount")
        go(pt, "#/", 500); pt.fill("#homeQ", "يوسف عبدالله"); pt.dispatch_event("#homeQ", "input"); W(pt, 350)
        found = ev(pt, "()=>[...document.querySelectorAll('#kids .kid .kid-t b')].map(b=>b.childNodes[0].textContent.trim())")
        out = {"taps_open_from_home": 1 if link else None, "record": r1, "edit_ok": "اتعدّلت" in sessions_of(pt, "ar:test:r0001")[0]["notes"], "delete_to_trash": deleted, "restored": restored,
               "monthly_report_len": rep, "backup_merge_again": merge, "records_search_count": recs, "home_search": found,
               "page_errors": [e for e in ERRS if e[0] == "c-rest" and e[1] == "pageerror"]}
        T.close(); return out
    step("I14_I15_rest_and_speed", i14_i15)

R["N26_untouched_sources"] = {}
for f in ("sync.js", "reports.js"):
    a = open(os.environ["AR_SRC_OLD"] + "/" + f, "rb").read(); b = open(os.environ["AR_SRC_NEW"] + "/" + f, "rb").read()
    R["N26_untouched_sources"][f] = {"identical": a == b, "sha256_120": hashlib.sha256(a).hexdigest()[:16], "sha256_130": hashlib.sha256(b).hexdigest()[:16]}
R.pop("_view130", None); R.pop("_view120", None)
R["net"] = {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}; R["blocked"] = NET["blocked"][:20]
R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["dialogs"] = [e for e in ERRS if e[1] == "dialog"]
R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S"); save_json("results-130-compat.json", R)
log("\nDONE", R["net"], len(R["page_errors"]))

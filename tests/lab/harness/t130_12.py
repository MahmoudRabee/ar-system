"""1.3.0 — نفس اختبارات ط0 الـ12 + الإضافيين وبنفس البيانات، على 1.3.0 (النسخة المنفصلة). التعديلات على سكربت ط0: أسماء ملفات النتايج، والدوس على «رجوع» بالنص بدل الترتيب، وملف النسخة في gen130، وخطوة زيادة لعلامة الجلسات القديمة متعلّمة عمدًا.
   الأصل: ط0 — الاختبارات الـ12 + الإضافيين كخط أساس على 1.2.0 (نسخة)، جهازين وهميين + شيت محاكي بنسخة Code.gs.
   السكربت بيسجّل اللي حصل بس — مفيش ولا معيار نجاح متكتب جوه الكود."""
import json, time, traceback, urllib.parse
from lab130x import *
from playwright.sync_api import sync_playwright

R = {"started": time.strftime("%Y-%m-%d %H:%M:%S")}
S = {}
KID, NOOR = "ar:test:r0001", "ar:test:r0008"
SP1, SP2 = "أخصائي تجريبي 1", "أخصائي تجريبي 2"
def step(key, fn):
    log(f"\n[{key}]")
    try:
        R[key] = fn(); log(json.dumps(R[key], ensure_ascii=False)[:1500])
    except Exception as e:
        R[key] = {"error": repr(e)[:400], "trace": traceback.format_exc()[-1800:]}; log("ERROR", R[key]["error"]); log(R[key]["trace"])
    save_json("results-130-12.json", R)
def srow(sid):
    r = [x for x in sheet("الجلسات") if x["معرف الجلسة"] == sid]
    return r[0] if r else None
def parse(pg, html, js):
    return ev(pg, "([h,js])=>{const d=new DOMParser().parseFromString(h,'text/html');return (new Function('d',js))(d)}", [html, js])
def report(pg, kid, ym, tag):
    html = ev(pg, "async([k,y])=>await ARST.Reports.monthly(k,y)", [kid, ym])
    open(f"{OUT}/report-{tag}-{ym}.html", "w", encoding="utf-8").write(html)
    txt = parse(pg, html, "return d.body.innerText")
    kpis = parse(pg, html, "return [...d.querySelectorAll('.kpi')].map(k=>k.innerText.replace(/\\s+/g,' ').trim())")
    cmp_ = parse(pg, html, "const h=[...d.querySelectorAll('h2')].find(x=>x.textContent.includes('المقارنة'));const t=h&&h.nextElementSibling;return t?[...t.querySelectorAll('tbody tr')].map(r=>[...r.children].map(c=>c.innerText.trim())):[]")
    srows = parse(pg, html, "const h=[...d.querySelectorAll('h2')].find(x=>x.textContent.includes('جلسات الشهر'));const t=h&&h.nextElementSibling;return t&&t.querySelectorAll?t.querySelectorAll('tbody tr').length:0")
    head = parse(pg, html, "const t=d.querySelector('table.info');return t?t.innerText.replace(/\\s+/g,' '):''")
    return {"kpis": kpis, "compare_prev_month": cmp_, "session_rows": srows, "info_header": head[:300], "mentions_sp1": SP1 in txt, "mentions_sp2": SP2 in txt,
            "has_contribution_table": "مساهمة" in txt, "has_trend_arrow": ("▲" in txt or "▼" in txt), "legacy_word": ("قديمة" in txt or "سابقة" in txt)}

serve(); gas_start(); admin("reset")
code1 = admin("pair", form={"specialist": SP1, "centerId": "nextstep"})["code"]
code2 = admin("pair", form={"specialist": SP2, "centerId": "nextstep"})["code"]
VK = admin("state")["viewKey"]

with sync_playwright() as p:
    D1, D2 = Device(p, "dev1"), Device(p, "dev2"); p1, p2 = D1.pg, D2.pg
    boot2(p1); boot2(p2)
    R["versions"] = {"dev1": ev(p1, "ARST.APP.version"), "dev2": ev(p2, "ARST.APP.version")}
    R["pairing"] = {"dev1": pair(p1, code1)[:200], "dev2": pair(p2, code2)[:200],
                    "specialist_names": [ev(p1, "ARST.Meta.settings().specialist"), ev(p2, "ARST.Meta.settings().specialist")]}
    save_json("results-130-12.json", R)

    def t1():
        before = counts(p1)
        rv = import_file(p1, GEN + "/roster-main.csv"); row = [r for r in rv["rows"] if r["id"] == KID][0]
        s = apply_import(p1); after = counts(p1)
        ev(p1, "ARST.Sync.run(true)"); W(p1, 1500)
        return {"review_row": row, "rows_in_file": len(rv["rows"]), "summary": s["summary"], "before": before, "after": after,
                "yusuf_files": [c for c in children(p1) if "يوسف" in c["name"]], "plan": plan_of(p1, KID),
                "empty_plans": [c["name"] for c in children(p1) if (plan_of(p1, c["id"]) or {}).get("acts") == 0],
                "snapshot_reasons": ev(p1, "async()=>(await ARST.DB.getAll('snapshots')).map(s=>s.reason)"),
                "audit_for_child": ev(p1, "async id=>(await ARST.DB.getAll('audit')).filter(a=>a.entityId===id).map(a=>a.entity+':'+a.action)", KID),
                "sheet_session_rows_after_import": len(sheet("الجلسات")),
                "sheet_devices": [(d.get("الأخصائي"), d.get("عدد الأطفال"), d.get("تنتظر الإرسال")) for d in sheet("الأجهزة")]}
    step("T1", t1)

    def t2():
        rv = import_file(p2, GEN + "/roster-main.csv"); s = apply_import(p2)
        i1, i2 = sorted(c["id"] for c in children(p1)), sorted(c["id"] for c in children(p2))
        return {"summary": s["summary"], "same_ids_both_devices": i1 == i2, "dev2_r0001": [c for c in children(p2) if c["id"] == KID], "n_dev1": len(i1), "n_dev2": len(i2)}
    step("T2", t2)

    VARIANTS = ["يوسف عبدالله (وهمي)", "يوسف عبد اللة (وهمي)", "يوسف  عبد الله (وهمي)", "يوسف عبد الله محمد (وهمي)"]
    def t3():
        n0 = counts(p2)["children"]
        rv = import_file(p2, GEN + "/roster-main.csv"); row = [r for r in rv["rows"] if r["id"] == KID][0]
        s = apply_import(p2); n1 = counts(p2)["children"]
        res = []
        for nm in VARIANTS:
            go(p2, "#/childform/new", 700); p2.fill("#cfName", nm); p2.click('[data-a="saveChild"]'); W(p2, 800)
            warned = modal_open(p2); txt = modal_text(p2)[:600]; btns = modal_buttons(p2) if warned else []; created = []
            if warned: modal_click(p2, "رجوع")
            else: created = ev(p2, "n=>ARST.Repo.childList().filter(c=>c.name===n).map(c=>c.id)", nm)
            res.append({"name": nm, "warning": warned, "warning_text": txt, "buttons": btns, "created": created, "children_now": counts(p2)["children"]})
        yus = [c["name"] + " | " + c["id"] for c in children(p2) if "يوسف" in c["name"]]
        for r_ in res:
            for cid in r_["created"]:
                ev(p2, "async id=>{await ARST.Repo.setDeleted('children',id,true,'child');await ARST.Repo.reload()}", cid)
        return {"reimport_tag": row["tag"], "reimport_plan_state": row["planState"], "reimport_summary": s["summary"], "children_before": n0, "children_after_reimport": n1,
                "manual": res, "yusuf_files_before_cleanup": yus, "cleanup_moved_to_trash": sum(len(r_["created"]) for r_ in res)}
    step("T3", t3)

    def t4():
        r = record(p1, KID, resp=[3, 2, 3], note="جلسة وهمية — أخصائي 1", date="2026-11-28"); wait_sync(p1)
        S["S1"] = [s for s in sessions_of(p1, KID) if "أخصائي 1" in s["notes"]][0]["id"]
        row = srow(S["S1"]); go(p1, "#/session/view/" + S["S1"], 700); view = p1.inner_text("#view")
        p1.screenshot(path=OUT + "/T4-dev1-session-view.png", full_page=True)
        return {"sid": S["S1"], "record": r, "sheet_rows_for_session": 1 if row else 0, "sheet_specialist": row and row["الأخصائي"], "sheet_child_name": row and row["اسم الطفل"],
                "app_has_author_label": "سجّلها" in view, "app_mentions_sp1": SP1 in view}
    step("T4", t4)

    def t5():
        r = record(p2, KID, resp=[2, 2, 3], note="جلسة وهمية — أخصائي 2", date="2026-11-29"); wait_sync(p2)
        S["S2"] = [s for s in sessions_of(p2, KID) if "أخصائي 2" in s["notes"]][0]["id"]
        row = srow(S["S2"]); go(p2, "#/session/view/" + S["S2"], 700); view = p2.inner_text("#view")
        return {"sid": S["S2"], "record": r, "sheet_rows_for_session": 1 if row else 0, "sheet_specialist": row and row["الأخصائي"],
                "app_has_author_label": "سجّلها" in view, "app_mentions_sp2": SP2 in view}
    step("T5", t5)

    def t6():
        cd = admin("call", fn="childData", args=[VK, KID])["result"]
        return {"dashboard_sessions": [[s["date"], s["specialist"], s["id"]] for s in cd["sessions"]],
                "dashboard_child_row": {k: (cd.get("child") or {}).get(k) for k in ("childName", "specialist", "total", "trend")},
                "kids_rows_for_child": len([x for x in sheet("الأطفال") if x["معرف الطفل"] == KID]),
                "dev1_sessions": [[s["date"], s["id"]] for s in sessions_of(p1, KID)], "dev2_sessions": [[s["date"], s["id"]] for s in sessions_of(p2, KID)]}
    step("T6", t6)

    def t7():
        go(p1, "#/settings", 600); p1.fill("#sSpec", SP1 + " — اسم جديد"); p1.click('[data-a="saveSettings"]'); W(p1, 700)
        before = srow(S["S1"])["الأخصائي"]
        edit_session(p1, S["S1"], "جلسة وهمية — أخصائي 1 (اتعدّلت بعد تغيير اسم الجهاز)"); wait_sync(p1)
        row = srow(S["S1"]); go(p1, "#/session/view/" + S["S1"], 600); view = p1.inner_text("#view")
        go(p1, "#/settings", 600); p1.fill("#sSpec", SP1); p1.click('[data-a="saveSettings"]'); W(p1, 700)
        return {"sheet_specialist_before_edit": before, "sheet_specialist_after_edit": row["الأخصائي"], "sheet_rev": row["الإصدار"],
                "app_mentions_any_name": (SP1 in view), "restored_device_name": ev(p1, "ARST.Meta.settings().specialist")}
    step("T7", t7)

    def t8():
        go(p1, "#/child/" + urllib.parse.quote(KID, safe="") + "/sessions", 700); listing = p1.inner_text("#view")
        cd = admin("call", fn="childData", args=[VK, KID])["result"]; s2 = [s for s in cd["sessions"] if s["id"] == S["S2"]]
        return {"dev1_has_S2": any(s["id"] == S["S2"] for s in sessions_of(p1, KID)), "dev1_listing_mentions_sp2": SP2 in listing,
                "dashboard_S2": ({k: s2[0].get(k) for k in ("specialist", "notes", "r3", "r2", "r1", "avg")} | {"acts": len(s2[0].get("acts") or [])}) if s2 else None}
    step("T8", t8)

    step("T12a", lambda: {"dev1_nov": report(p1, KID, "2026-11", "dev1-before-merge")})

    def t10():
        D2.set_offline(True); W(p2, 400); rows0 = len(sheet("الجلسات"))
        recs = [record(p2, KID, resp=[2, 3, 3], note=f"جلسة وهمية أثناء انقطاع النت {i + 1} — أخصائي 2") for i in range(2)]
        W(p2, 2500); pend = pending(p2); go(p2, "#/", 500)
        line = p2.inner_text("#syncLine") if ev(p2, "!!document.getElementById('syncLine')") else ""
        rows_off = len(sheet("الجلسات"))
        t0 = time.time(); D2.set_offline(False); okd = True
        try: wait_sync(p2, timeout=330000)
        except Exception as e: okd = repr(e)[:200]
        return {"records": [r["modals"] for r in recs], "pending_offline": pend, "home_line_offline": line[:180], "sheet_rows_before": rows0, "sheet_rows_offline": rows_off,
                "sheet_rows_after": len(sheet("الجلسات")), "seconds_after_reconnect": round(time.time() - t0, 1), "delivered": okd, "pending_after": pending(p2)}
    step("T10", t10)

    def t9():
        with p2.expect_download() as d: ev(p2, "ARST.Backup.exportFile()")
        bk = LAB + "/data/gen130/dev2-backup-130.arbak"; d.value.save_as(bk)
        n0 = counts(p1); go(p1, "#/import", 500); cancel_import(p1); p1.set_input_files("#impFile", bk)
        p1.wait_for_selector('#modal:not([hidden]) [data-mv]', timeout=20000); choose = modal_text(p1)[:260]; modal_btn(p1, 0); W(p1, 1800)
        done = modal_text(p1)[:220]
        if modal_open(p1): modal_btn(p1, 0)
        n1 = counts(p1)
        go(p1, "#/session/view/" + S["S2"], 800)
        btns = ev(p1, "()=>({edit:!!document.querySelector('#view a[href^=\"#/session/edit/\"]'),del:!!document.querySelector('#view [data-a=delSession]'),readonly:document.body.innerText.includes('للقراءة فقط')})")
        p1.screenshot(path=OUT + "/T9-dev1-colleague-session.png", full_page=True)
        go(p1, "#/session/edit/" + S["S2"], 800); clear_modals(p1)
        editable = ev(p1, "()=>!!document.querySelector('#saveBtn')&&!document.querySelector('#saveBtn').disabled&&!document.body.innerText.includes('للقراءة فقط')")
        wait_sync(p1)
        before_edit = srow(S["S2"])
        edit_session(p1, S["S2"], "جلسة وهمية — أخصائي 2 (اتعدّلت من جهاز 1)"); wait_sync(p1)
        r1 = srow(S["S2"])
        edit_session(p2, S["S2"], "جلسة وهمية — أخصائي 2 (تعديل صاحب الجلسة بعدها)"); wait_sync(p2)
        r2 = srow(S["S2"]); lastlog = [[x.get("الأخصائي"), x.get("النوع"), x.get("العدد"), x.get("النتيجة")] for x in sheet("السجل")[-4:]]
        go(p2, "#/session/view/" + S["S2"], 700); d2sync = p2.inner_text(".syncs") if ev(p2, "!!document.querySelector('.syncs')") else ""
        # جلستك: حذف ← السلة ← استرجاع
        go(p1, "#/session/view/" + S["S1"], 700); p1.click("#view [data-a=delSession]"); W(p1, 500)
        if modal_open(p1): modal_btn(p1, 0)
        W(p1, 700); trashed = ev(p1, "async id=>(await ARST.DB.get('sessions',id)).del===1", S["S1"])
        wait_sync(p1); st_del = srow(S["S1"])["الحالة"]
        go(p1, "#/trash", 800); p1.click(f'[data-a=restoreSession][data-id="{S["S1"]}"]'); W(p1, 800)
        restored = ev(p1, "async id=>(await ARST.DB.get('sessions',id)).del===0", S["S1"])
        hist = ev(p1, "async id=>(await ARST.Repo.history(id)).map(h=>h.action)", S["S1"]); wait_sync(p1)
        return {"restore_dialog": choose, "restore_result": done, "dev1_before": n0, "dev1_after": n1, "dev1_has_S2_now": any(s["id"] == S["S2"] for s in sessions_of(p1, KID)),
                "S2_view_on_dev1": btns, "S2_edit_link_editable_on_dev1": editable,
                "sheet_S2_before_any_edit": {k: before_edit[k] for k in ("الأخصائي", "الإصدار", "الجهاز")},
                "sheet_S2_after_dev1_edit": {k: r1[k] for k in ("الأخصائي", "الإصدار", "ملاحظة الجلسة", "الجهاز")},
                "sheet_S2_after_owner_edit": {k: r2[k] for k in ("الأخصائي", "الإصدار", "ملاحظة الجلسة", "الجهاز")}, "sheet_log_last": lastlog,
                "dev2_S2_local": [s for s in sessions_of(p2, KID) if s["id"] == S["S2"]][0], "dev2_S2_sync_label": d2sync[:120],
                "own_delete_to_trash": trashed, "sheet_status_after_delete": st_del, "restored": restored, "history": hist, "sheet_status_after_restore": srow(S["S1"])["الحالة"]}
    step("T9", t9)

    step("T12b", lambda: {"dev1_nov": report(p1, KID, "2026-11", "dev1-after-merge"), "dev1_dec": report(p1, KID, "2026-12", "dev1-after-merge"),
                          "dev2_dec": report(p2, KID, "2026-12", "dev2")})

    def t11():
        base1, base2 = len(sessions_of(p1, KID)), len(sessions_of(p2, KID))
        edit_session(p1, S["S1"], "جلسة وهمية — أخصائي 1 (اختبار الإرسال المتكرر)")
        ev(p1, "()=>Promise.all([ARST.Sync.run(true),ARST.Sync.run(true),ARST.Sync.run(true)])"); W(p1, 800)
        clicks = 0
        for _ in range(3):
            if ev(p1, "!!document.querySelector('[data-a=syncNow]')"): p1.click("[data-a=syncNow]"); clicks += 1; W(p1, 150)
        wait_sync(p1)
        edit_session(p1, S["S1"], "جلسة وهمية — أخصائي 1 (اختبار ضياع الرد)")
        D1.offline["drop_reply"] = 1; ev(p1, "()=>ARST.Sync.run(true).catch(()=>0)"); W(p1, 1500)
        pend_drop = pending(p1)
        p1.reload(); p1.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')"); W(p1, 800)
        pend_reload = pending(p1); wait_sync(p1, timeout=120000)
        rv = import_file(p1, GEN + "/roster-main.csv"); sre = apply_import(p1)
        go(p1, "#/import", 500); cancel_import(p1); p1.set_input_files("#impFile", LAB + "/data/gen130/dev2-backup-130.arbak")
        p1.wait_for_selector('#modal:not([hidden]) [data-mv]', timeout=20000); modal_btn(p1, 0); W(p1, 1800); rmsg = modal_text(p1)[:200]
        if modal_open(p1): modal_btn(p1, 0)
        ev(p1, "ARST.Sync.run(true)"); ev(p2, "ARST.Sync.run(true)"); wait_sync(p1); wait_sync(p2)
        rows = sheet("الجلسات"); sids = [x["معرف الجلسة"] for x in rows]
        allids = sorted(set(s["id"] for s in sessions_of(p1, KID)) | set(s["id"] for s in sessions_of(p2, KID)))
        noor = set(s["id"] for s in sessions_of(p1, NOOR))
        LG = [[x.get("الأخصائي"), x.get("النوع"), x.get("العدد"), x.get("النتيجة")] for x in sheet("السجل")[-8:]]
        return {"server_log_last": LG, "syncnow_buttons_clicked": clicks, "dropped_replies": D1.offline.get("dropped", []), "pending_after_drop": pend_drop, "pending_after_reload": pend_reload,
                "reimport_summary": sre["summary"], "restore_again": rmsg, "sheet_rows": len(rows), "sheet_unique_ids": len(set(sids)),
                "sheet_duplicate_ids": len(sids) - len(set(sids)), "unique_sessions_on_devices_r0001": len(allids),
                "sheet_rows_r0001": len([x for x in rows if x["معرف الطفل"] == KID]),
                "dev1_count_before_after": [base1, len(sessions_of(p1, KID))], "dev2_count_before_after": [base2, len(sessions_of(p2, KID))]}
    step("T11", t11)

    def tB():
        recs = [record(p1, NOOR, resp=3, note=f"جلسة جديدة وهمية {i + 1}") for i in range(3)]; wait_sync(p1)
        prog = lambda: ev(p1, """async id=>{const ss=await ARST.Repo.sessions({childId:id});const ap=ARST.Repo.activePlan.get(id);const P=ARST.Progress.summary(ss,ap&&ap.plan);
              return {total:P.total,recentAvg:P.recentAvg,prevAvg:P.prevAvg,trend:P.trend}}""", NOOR)
        childcard = lambda: (go(p1, "#/child/" + urllib.parse.quote(NOOR, safe=""), 700), p1.inner_text("#view")[:400])[1]
        kid = lambda: [{k: x.get(k) for k in ("عدد الجلسات", "متوسط آخر 5 ٪", "الاتجاه")} for x in sheet("الأطفال") if x["معرف الطفل"] == NOOR]
        b = {"progress": prog(), "report_dec": report(p1, NOOR, "2026-12", "noor-before-legacy"), "child_page": childcard(), "sheet_kids": kid(),
             "sheet_rows": len([x for x in sheet("الجلسات") if x["معرف الطفل"] == NOOR])}
        rv = import_file(p1, GEN + "/legacy-r0008.json"); row = rv["rows"][0]; s = apply_import(p1); wait_sync(p1)
        rows = [x for x in sheet("الجلسات") if x["معرف الطفل"] == NOOR]
        a = {"progress": prog(), "report_dec": report(p1, NOOR, "2026-12", "noor-after-legacy"), "child_page": childcard(), "sheet_kids": kid(), "sheet_rows": len(rows),
             "sheet_legacy_rows": len([x for x in rows if "قديمة" in str(x["المصدر"])]), "sheet_legacy_names": sorted(set(x["اسم الطفل"] for x in rows if "قديمة" in str(x["المصدر"])))}
        return {"taps_per_session": [r["taps"] for r in recs], "review_row": row, "summary": s["summary"], "before": b, "after": a}
    step("TB", tB)

    def tB_ticked():
        """1.3.0: نفس «ب» بس بتعليم علامة الجلسات القديمة عمدًا (خارج النطاق — ت5/ت8): بنسجّل اللي بيحصل"""
        prog = lambda: ev(p1, """async id=>{const ss=await ARST.Repo.sessions({childId:id});const ap=ARST.Repo.activePlan.get(id);const P=ARST.Progress.summary(ss,ap&&ap.plan);
              return {total:P.total,recentAvg:P.recentAvg,prevAvg:P.prevAvg,trend:P.trend}}""", NOOR)
        b = {"progress": prog(), "sheet_rows": len([x for x in sheet("الجلسات") if x["معرف الطفل"] == NOOR])}
        rv = import_file(p1, GEN + "/legacy-r0008.json"); note = ev(p1, "()=>{const n=document.querySelector('.imp-leg-note');return n?n.textContent:''}")
        set_row(p1, 0, legacy=True); a_ = apply_legacy_confirmed(p1); wait_sync(p1)
        rows = [x for x in sheet("الجلسات") if x["معرف الطفل"] == NOOR]
        return {"note_under_box": note, "confirm_text": a_["confirm_text"], "summary": a_["summary"], "before": b,
                "after": {"progress": prog(), "report_dec": report(p1, NOOR, "2026-12", "noor-after-legacy-ticked"), "sheet_rows": len(rows),
                          "sheet_legacy_rows": len([x for x in rows if "قديمة" in str(x["المصدر"])])}}
    step("TB_ticked", tB_ticked)

    def tA():
        go(p1, "#/", 600)
        link = ev(p1, "k=>!!document.querySelector('a[href=\"#/session/new/'+encodeURIComponent(k)+'\"]')", KID)
        return {"taps_open_to_form_when_child_on_home": 1 if link else None, "taps_record": {"T4": (R.get("T4") or {}).get("record"), "T5": (R.get("T5") or {}).get("record")},
                "note": "عدد اللمسات = لمسة فتح الجلسة من الرئيسية + لمسة لكل نشاط + الحفظ. الوقت الآلي مش وقت إنسان."}
    step("TA", tA)

    sup = Device(p, "supervisor", mobile=False)
    try:
        sup.pg.goto(GAS + "/dash?k=" + VK); W(sup.pg, 2500); sup.pg.screenshot(path=OUT + "/dashboard.png", full_page=False)
    except Exception as e: R["dash_error"] = repr(e)[:200]
    R["sheet_final"] = {"sessions": len(sheet("الجلسات")), "kids": [[x["معرف الطفل"], x["اسم الطفل"], x["الأخصائي"], x["عدد الجلسات"]] for x in sheet("الأطفال")],
                        "devices": [[d.get("الأخصائي"), d.get("عدد الأطفال")] for d in sheet("الأجهزة")]}
    R["net"] = {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}; R["blocked"] = NET["blocked"][:20]
    R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["dialogs"] = [e for e in ERRS if e[1] == "dialog"]
    R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S"); save_json("results-130-12.json", R)
    sup.close(); D1.close(); D2.close()
gas_stop()
log("\nDONE", R["net"], len(R["page_errors"]))

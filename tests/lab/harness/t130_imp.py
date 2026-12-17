"""1.3.0 — نفس اختبارات ط0 لملفات الأطفال وبنفس البيانات، على 1.3.0. التعديلات على سكربت ط0: أسماء ملفات النتايج، والملفات المرفوضة بتتسجّل رسالتها بدل شاشة المراجعة، والدوس على «رجوع» بالنص، وقرار صريح «نفس الطفل» لـ«مريم» لأن تشابهها بقى ضعيف (الافتراضي تخطي).
   الأصل: ط0 — اختبارات الملفات التجريبية (تجهيز الأطفال) على 1.2.0 (نسخة). الجهازين اتمسحوا وابتدوا من الصفر.
   جهاز 1 = جهازك (المصدر)، جهاز 2 = جهاز أخصائية عليه طفل متضاف بالإيد قبل أي استيراد. بيانات وهمية بس."""
import json, time, traceback, urllib.parse
from lab130x import *
from playwright.sync_api import sync_playwright

R = {"started": time.strftime("%Y-%m-%d %H:%M:%S")}
PW1 = "Test-Pass-2026"
A1 = json.load(open(OUT + "/results-app1-t0.json", encoding="utf-8"))  # نفس ملفات ط0 (بصمتها في proof/data-hashes.txt)
IDS = A1["ids"]
SP1, SP2 = "أخصائي تجريبي 1", "أخصائي تجريبي 2"
def step(key, fn):
    log(f"\n[{key}]")
    try:
        R[key] = fn(); log(json.dumps(R[key], ensure_ascii=False)[:1800])
    except Exception as e:
        R[key] = {"error": repr(e)[:400], "trace": traceback.format_exc()[-1800:]}; log("ERROR", R[key]["error"]); log(R[key]["trace"])
    save_json("results-130-imp.json", R)
def brief(rows):
    return [{k: r[k] for k in ("name", "id", "dob", "tag", "childAction", "planState", "planAction", "legacy", "legacyNew", "legacyBoxChecked", "goals", "acts", "phases")} | {"cand": (r["cand"] or {}).get("id")} for r in rows]
def snap_rollback(pg):
    """يرجّع الجهاز لآخر لقطة «قبل الاستيراد» باستبدال كامل — نفس اللي الأخصائي بيعمله من «النسخ الاحتياطي»"""
    sid = ev(pg, "async()=>(await ARST.DB.getAll('snapshots')).filter(s=>s.reason==='قبل الاستيراد').sort((a,b)=>String(b.at).localeCompare(a.at))[0].id")
    go(pg, "#/backup", 700)
    ev(pg, "id=>{ARST.Act.snapRestore({dataset:{id}});return 1}", sid); pg.wait_for_selector('#modal:not([hidden]) [data-mv]', timeout=15000); W(pg, 300)
    modal_btn(pg, 1)  # استبدال كامل
    W(pg, 600)
    if ev(pg, "!!document.querySelector('#modal:not([hidden]) input')"):
        pg.fill('#modal:not([hidden]) input', "استبدال"); modal_btn(pg, 0)
    W(pg, 1800); msg = modal_text(pg)[:200]
    if modal_open(pg): modal_btn(pg, 0)
    return sid, msg

serve(); gas_start(); admin("reset")
code1 = admin("pair", form={"specialist": SP1, "centerId": "nextstep"})["code"]
code2 = admin("pair", form={"specialist": SP2, "centerId": "nextstep"})["code"]

with sync_playwright() as p:
    D1, D2 = Device(p, "dev1"), Device(p, "dev2"); p1, p2 = D1.pg, D2.pg     # fresh=True → اتمسحوا
    boot2(p1); boot2(p2)
    R["fresh"] = {"dev1_children": len(children(p1, True)), "dev2_children": len(children(p2, True))}

    def p0():
        go(p2, "#/childform/new", 700); p2.fill("#cfName", "طفل يدوي (وهمي)"); p2.fill("#cfDob", "2020-06-01"); p2.click('[data-a="saveChild"]'); W(p2, 900)
        man = [c for c in children(p2) if c["name"] == "طفل يدوي (وهمي)"][0]
        pair(p2, code2); pair(p1, code1)
        go(p2, "#/child/" + urllib.parse.quote(man["id"], safe=""), 600)
        return {"dev2_manual_child": man, "note": "الطفل اليدوي من غير خطة — جلسته بتتسجّل بعد الاستيراد"}
    step("P0_device_with_history", p0)

    def p1_():
        rv = import_file(p1, GEN + "/roster-main.csv"); s = apply_import(p1)
        return {"rows": brief(rv["rows"]), "summary": s["summary"], "children": [[c["name"], c["id"]] for c in children(p1)],
                "plans": {c["name"]: plan_of(p1, c["id"]) and plan_of(p1, c["id"])["acts"] for c in children(p1)}}
    step("P1_csv_roster", p1_)

    def p2_():
        rv = import_file(p1, GEN + "/app1-plans-nolegacy.arplan", pw=PW1); rows_default = review130(p1)["rows"]; decided = []
        for i, r_ in enumerate(rows_default):
            if r_["childAction"] == "skip" and r_["match"] == "similar":   # تشابه ضعيف: القرار للأخصائي — هنا هو نفس الطفل فعلًا
                set_row(p1, i, child="link"); decided.append(r_["name"])
        rows_final = review130(p1)["rows"]; s = apply_import(p1)
        out = {"integrity": rv["integrity"], "rows": brief(rv["rows"]), "rows_default_130": [{k: r_[k] for k in ("name", "match", "tier", "why", "tag", "childAction", "planState", "planAction", "dupOf", "warns")} for r_ in rows_default],
               "explicit_link_decisions": decided, "rows_after_decision": [{k: r_[k] for k in ("name", "childAction", "planState", "planAction")} for r_ in rows_final],
               "summary": s["summary"], "children": [[c["name"], c["id"], c["aliases"]] for c in children(p1)]}
        out["plans_vs_file"] = []
        for it in A1["nolegacy"]["items"]:
            c = ev(p1, "id=>{const c=ARST.Repo.findChild(id);return c?{id:c.id,name:c.name}:null}", it["id"])
            pl = plan_of(p1, c["id"]) if c else None
            out["plans_vs_file"].append({"file": it, "app2_child": c, "app2_plan": pl})
        go(p1, "#/child/" + urllib.parse.quote(IDS["omar"] and [c for c in children(p1) if "عمر" in c["name"]][0]["id"], safe=""), 700)
        out["omar_child_page"] = p1.inner_text("#view")[:500]; p1.screenshot(path=OUT + "/P2-child-page-assessment.png", full_page=True)
        return out
    step("P2_app1_export", p2_)

    def p3_():
        c0, pl0 = counts(p1), counts(p1)["plans"]
        rv = import_file(p1, GEN + "/app1-plans-nolegacy.arplan", pw=PW1); s = apply_import(p1)
        return {"rows": brief(rv["rows"]), "summary": s["summary"], "children_before_after": [c0["children"], counts(p1)["children"]], "plan_versions_before_after": [pl0, counts(p1)["plans"]]}
    step("P3_reimport_same_app1_file", p3_)

    def p4_():
        fp0 = fingerprint(p1); omar = [c for c in children(p1) if "عمر" in c["name"]][0]
        before = {c["name"]: (plan_of(p1, c["id"]) or {}).get("acts") for c in children(p1)}
        rv = import_file(p1, GEN + "/roster-main.csv"); rows = brief(rv["rows"]); s = apply_import(p1)
        after = {c["name"]: (plan_of(p1, c["id"]) or {}).get("acts") for c in children(p1)}
        sid, msg = snap_rollback(p1); fp1 = fingerprint(p1)
        restored = {c["name"]: (plan_of(p1, c["id"]) or {}).get("acts") for c in children(p1)}
        return {"rows": rows, "summary": s["summary"], "activities_in_active_plan_before": before, "after_default_apply": after,
                "rollback_snapshot": sid, "rollback_msg": msg, "fingerprint_equal_after_rollback": fp0[0] == fp1[0], "fp_counts": [fp0[1], fp1[1]], "after_rollback": restored}
    step("P4_csv_again_over_app1_plans", p4_)

    def p5_():
        out = {}
        for k, f in (("same_id_two_names", GEN + "/roster-conflict.csv"), ("infile_no_ids", GEN + "/roster-infile.csv"), ("infile_with_ids_130", LAB + "/data/gen130/roster130-infile-ids.csv")):
            s0 = state(p1); r_ = try_import(p1, f); s1 = state(p1)
            out[k] = {"rejected": "error" in r_, "message": r_.get("error", "")[:900], **unchanged(s0, s1),
                      "review": [{x: y[x] for x in ("name", "id", "match", "tier", "why", "tag", "dupOf", "childAction", "childOptions")} for y in r_["review"]["rows"]] if "review" in r_ else None}
            cancel_import(p1)
        return out
    step("P5_conflict_and_infile", p5_)

    def p6_():
        out = {}
        for f in ("roster-excel-ansi-semicolon.csv", "roster-excel-ansi.csv", "roster-excel-utf8-dmy.csv"):
            s0 = state(p1); i0 = ids_state(p1); rv0 = try_import(p1, GEN + "/" + f); s1 = state(p1)
            out[f] = {"rejected": "error" in rv0, "message": rv0.get("error", "")[:700], **unchanged(s0, s1), "ids": ids_ok(i0, ids_state(p1))}
            if "error" in rv0: continue
            fp0 = fingerprint(p1)
            rv = import_file(p1, GEN + "/" + f)
            rows = brief(rv["rows"]); s = apply_import(p1)
            kids = [[c["name"], c["id"], c["dob"]] for c in children(p1) if c["id"].startswith("ar:test:")]
            sid, msg = snap_rollback(p1); fp1 = fingerprint(p1)
            out[f] = {"review": rows[:3], "replacement_chars_in_names": sum("�" in r["name"] for r in rows), "summary": s["summary"],
                      "children_after_apply": kids[:8], "rolled_back_equal": fp0[0] == fp1[0]}
        return out
    step("P6_excel_style_csv", p6_)

    def p7_():
        res = {}
        for q in ["يوسف عبدالله", "يوسف عبد الله", "مريم احمد", "مريم أحمد", "عمر خالد", "عبد اللة"]:
            go(p1, "#/", 500); p1.fill("#homeQ", q); p1.dispatch_event("#homeQ", "input"); W(p1, 400)
            res[q] = ev(p1, "()=>[...document.querySelectorAll('#kids .kid')].map(k=>(k.querySelector('.kid-main')||k).innerText.split('\\n')[0])")
            p1.fill("#homeQ", ""); p1.dispatch_event("#homeQ", "input")
        man = []
        for nm in ["مريم أحمد (وهمي)", "مريم احمد (وهمي)", "عمر خالد (وهمي)"]:
            go(p1, "#/childform/new", 700); p1.fill("#cfName", nm); p1.click('[data-a="saveChild"]'); W(p1, 800)
            w = modal_open(p1); t = modal_text(p1)[:600]; btns = modal_buttons(p1) if w else []
            if w: modal_click(p1, "رجوع")
            else:
                for cid in ev(p1, "n=>ARST.Repo.childList().filter(c=>c.name===n).map(c=>c.id)", nm): ev(p1, "async id=>{await ARST.Repo.setDeleted('children',id,true,'child');await ARST.Repo.reload()}", cid)
            man.append({"name": nm, "warning": w, "text": t, "buttons": btns, "has_open_existing_button": any("افتح" in b for b in btns)})
        return {"search": res, "manual_add": man}
    step("P7_search_and_manual_add", p7_)

    def p8_():
        omar = [c for c in children(p1) if "عمر" in c["name"]][0]
        go(p1, "#/childform/edit/" + urllib.parse.quote(omar["id"], safe=""), 700); p1.fill("#cfName", "عمر خالد السيد (وهمي)"); p1.click('[data-a="saveChild"]'); W(p1, 800)
        after = [c for c in children(p1) if "عمر" in c["name"]]
        rv = import_file(p1, GEN + "/app1-plans-after-rename.arplan", pw=PW1); rows = brief(rv["rows"]); cancel_import(p1)
        return {"before": omar, "after_rename_in_app2": after, "app1_ids_after_rename_in_app1": A1["after_rename"], "reimport_after_app1_rename": [r for r in rows if "عمر" in r["name"]]}
    step("P8_id_stability", p8_)

    def p9_():
        rv = import_file(p2, GEN + "/roster-main.csv"); rows = brief(rv["rows"])
        card = [r for r in rows if "طفل يدوي" in r["name"]][0]
        decided = []
        for i, r_ in enumerate(rv["rows"]):   # 1.3.0 بعد قرار 9: الربط بقرار صريح (الافتراضي بقى «تخطي»)
            if r_["match"] == "similar" and r_["childAction"] == "skip": set_row(p2, i, child="link"); decided.append(r_["name"])
        txt = ev(p2, "()=>{const c=[...document.querySelectorAll('.card.imp')].find(x=>x.innerText.includes('طفل يدوي'));return c?c.innerText:''}")
        s = apply_import(p2)
        man = [c for c in children(p2) if "طفل يدوي" in c["name"]]
        k1 = [c for c in children(p1) if "طفل يدوي" in c["name"]][0]["id"]
        record(p1, k1, resp=3, note="جلسة وهمية للطفل اليدوي — جهاز 1"); wait_sync(p1)
        record(p2, man[0]["id"], resp=3, note="جلسة وهمية للطفل اليدوي — جهاز 2"); wait_sync(p2)
        kids = [[x["معرف الطفل"], x["اسم الطفل"], x["عدد الجلسات"]] for x in sheet("الأطفال") if "طفل يدوي" in str(x["اسم الطفل"])]
        return {"review_row": card, "explicit_link_decisions": decided, "review_card_text": txt[:400], "summary": s["summary"], "dev2_files": man, "dev1_id": k1, "sheet_kids_rows_for_child": kids}
    step("P9_device_with_history", p9_)

    def p10_():
        rows0 = len(sheet("الجلسات"))
        rv = import_file(p1, GEN + "/app1-plans-legacy.arplan", pw=PW1); rows = brief(rv["rows"]); s = apply_import(p1); wait_sync(p1)
        sh = sheet("الجلسات"); leg = [x for x in sh if "قديمة" in str(x["المصدر"])]
        return {"rows": rows, "summary": s["summary"], "sheet_rows_before_after": [rows0, len(sh)], "legacy_rows_in_sheet": len(leg),
                "legacy_child_names_in_sheet": sorted(set(x["اسم الطفل"] for x in leg)), "legacy_specialist_in_sheet": sorted(set(x["الأخصائي"] for x in leg)),
                "kids_trend": [[x["اسم الطفل"], x["عدد الجلسات"], x["الاتجاه"]] for x in sheet("الأطفال") if "يوسف" in str(x["اسم الطفل"])]}
    step("P10_legacy_on_paired_device", p10_)

    def p11_():
        k1 = [c for c in children(p1) if "طفل يدوي" in c["name"]][0]["id"]
        sid = [s for s in sessions_of(p1, k1) if "جهاز 1" in s["notes"]][0]["id"]
        n0 = len(sheet("السجل")); rows0 = len(sheet("الجلسات"))
        edit_session(p1, sid, "جلسة وهمية للطفل اليدوي — اختبار ضياع الرد")
        D1.offline["drop_reply"] = 1; ev(p1, "()=>{ARST.Sync.run(true).catch(()=>0);return 1}"); W(p1, 2500)
        pend = pending(p1); dropped = D1.offline.get("dropped", [])
        p1.reload(); p1.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')"); W(p1, 800)
        wait_sync(p1, timeout=120000)
        LG = [[x.get("النوع"), x.get("العدد"), x.get("النتيجة")] for x in sheet("السجل")[n0:]]
        rows = sheet("الجلسات"); sids = [x["معرف الجلسة"] for x in rows]
        return {"dropped_session_replies": len(dropped), "pending_right_after_drop": pend, "server_log_after": LG, "sheet_rows_before_after": [rows0, len(rows)],
                "duplicate_ids": len(sids) - len(set(sids)), "row_rev_now": [x["الإصدار"] for x in rows if x["معرف الجلسة"] == sid]}
    step("P11_lost_reply", p11_)

    R["net"] = {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}; R["blocked"] = NET["blocked"][:20]
    R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["dialogs"] = [e for e in ERRS if e[1] == "dialog"]
    R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S"); save_json("results-130-imp.json", R)
    D1.close(); D2.close()
gas_stop()
log("\nDONE", R["net"], len(R["page_errors"]))

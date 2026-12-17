"""نقطة تفتيش بعد ت-ب وت-ج (قبل ت-أ وت-د): اختبارات حماية الاستيراد وعلامة الجلسات القديمة على 1.3.0.
   بيانات وهمية بس، وأجهزة وهمية (ملفات متصفح منفصلة)، والشيت محاكي محلي."""
import sys, json
from lab130x import *
from playwright.sync_api import sync_playwright

G0, G1 = GEN, LAB + "/data/gen130"
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "app": None}

def rejected(dev, name, path, pw=None):
    pg = dev.pg; s0 = state(pg); i0 = ids_state(pg)
    r = try_import(pg, path, pw)
    s1 = state(pg)
    return {"file": name, "rejected": "error" in r, "message": r.get("error", "")[:1500], "review": None if "error" in r else r.get("review"),
            **unchanged(s0, s1), "ids": ids_ok(i0, ids_state(pg))}

def rows_by_id(rv): return {x["id"]: x for x in rv["rows"]}

serve(); gas_start(); admin("reset")
with sync_playwright() as p:
    # ---------------------------------------------------------------- G1: رفض ملفات Excel الغلط — جهاز فاضي
    d = Device(p, "g-empty"); pg = d.pg; boot2(pg); R["app"] = ev(pg, "ARST.APP.version")
    bad = [("ansi-comma (N1)", G0 + "/roster-excel-ansi.csv"), ("ansi-semicolon (N2)", G0 + "/roster-excel-ansi-semicolon.csv"),
           ("utf8-dmy (N3)", G0 + "/roster-excel-utf8-dmy.csv"), ("utf16 no BOM (N5b)", G1 + "/roster130-utf16-nobom.csv"), ("mdy (N7)", G1 + "/roster130-mdy.csv"),
           ("ansi-cp1252-qmarks (N1b)", G1 + "/roster130-ansi-cp1252-qmarks.csv"),
           ("conflict same id two names (N15/I8)", G0 + "/roster-conflict.csv"), ("no ids (ط0 infile)", G0 + "/roster-infile.csv"),
           ("bad fields", G1 + "/roster130-bad-fields.csv")]   # «توصيات بس» بقى بيتقبل (قرار 7) — اختباره في G10
    R["G1_empty"] = [rejected(d, n, f) for n, f in bad]
    R["G1_empty_children_after"] = len(children(pg, True))
    # ---------------------------------------------------------------- G2: القبول الصح — كل ملف على جهاز فاضي لوحده
    src = {}
    for line in open(G0 + "/roster-main.csv", encoding="utf-8-sig").read().splitlines()[1:]:
        c = line.split(","); src[c[0]] = {"name": c[1], "dob": c[2], "sex": c[3]}
    R["G2"] = []
    for n, f in [("correct utf8-bom iso (N8)", G0 + "/roster-main.csv"), ("utf8 no bom (N4)", G1 + "/roster130-utf8-nobom-iso.csv"),
                 ("excel padded (N6)", G1 + "/roster130-excel-padded.csv"), ("utf8 semicolon iso", G1 + "/roster130-utf8-semicolon-iso.csv"),
                 ("utf16 with BOM (N5) — Chrome بيقراه", G1 + "/roster130-utf16.csv")]:
        dx = Device(p, "g-ok"); boot2(dx.pg)
        r = try_import(dx.pg, f)
        out = {"file": n, "accepted": "review" in r, "error": r.get("error", "")[:400]}
        if "review" in r:
            out["review_rows"] = [(x["id"], x["childAction"], x["planState"]) for x in r["review"]["rows"]]
            out["summary"] = apply_import(dx.pg)["summary"]
            got = {c["id"]: c for c in children(dx.pg)}
            st = ids_state(dx.pg)
            out["exact"] = all(cid in got and got[cid]["name"] == v["name"] and got[cid]["dob"] == v["dob"] and st[cid]["sex"] == v["sex"] for cid, v in src.items()) and len(got) == len(src)
            out["mismatch"] = [cid for cid, v in src.items() if not (cid in got and got[cid]["name"] == v["name"] and got[cid]["dob"] == v["dob"] and st[cid]["sex"] == v["sex"])]
            out["unreadable_names"] = [c["name"] for c in got.values() if "�" in c["name"]]
            out["plans"] = {cid: plan_of(dx.pg, cid) for cid in got}
            out["counts"] = counts(dx.pg)
        R["G2"].append(out); dx.close()
    # ---------------------------------------------------------------- G1 تاني على جهاز عليه الأطفال (زي ط0)
    import_file(pg, G0 + "/roster-main.csv"); apply_import(pg)
    R["G1_populated"] = [rejected(d, n, f) for n, f in bad[:6]] + [rejected(d, "utf16 with BOM (N5) على جهاز عليه الأطفال", G1 + "/roster130-utf16.csv")]
    # ---------------------------------------------------------------- G3: حماية الخطة (N9, N10) + اختيار صريح
    y = "ar:test:r0001"; P0 = plan_of(pg, y); s0 = state(pg); i0 = ids_state(pg)
    vers = lambda: ev(pg, "async id=>(await ARST.Repo.planVersions(id)).map(v=>[v.rec.localRev,v.rec.status,v.plan.contentHash,v.plan.goals.length,v.plan.activities.length,(v.plan.recommendations||[]).map(x=>x.text)])", y)
    R["G3_versions_before"] = vers()
    r = try_import(pg, G1 + "/roster130-yusuf-smaller.csv"); rv = r["review"]; R["G3_smaller_review"] = rv["rows"]
    R["G3_smaller_apply"] = apply_import(pg)["summary"]; P1 = plan_of(pg, y)
    R["G3_smaller"] = {"before": P0, "after": P1, "unchanged": P0 == P1, "ids": ids_ok(i0, ids_state(pg)), "versions_after": vers()}
    r = try_import(pg, G1 + "/roster130-yusuf-zero.csv"); R["G3_zero_review"] = r["review"]["rows"]
    R["G3_zero_apply"] = apply_import(pg)["summary"]; P2 = plan_of(pg, y)
    R["G3_zero"] = {"after": P2, "unchanged": P0 == P2, "versions_after": vers()}
    # نفس الملف تاني: ما يتكررش كإصدار وارد
    r = try_import(pg, G1 + "/roster130-yusuf-smaller.csv"); R["G3_again_review"] = [(x["planState"], x["planAction"]) for x in r["review"]["rows"]]
    R["G3_again_apply"] = apply_import(pg)["summary"]; R["G3_again"] = {"active_unchanged": plan_of(pg, y) == P0, "versions_after": vers()}
    # قرار 7: توصيات بس لطفل عنده خطة
    r = try_import(pg, G1 + "/roster130-yusuf-recs-only.csv"); R["G10_recs_existing_review"] = [(x["planState"], x["planAction"], x["planOptions"], x["warns"]) for x in r["review"]["rows"]] if "review" in r else r
    R["G10_recs_existing_apply"] = apply_import(pg)["summary"]; R["G10_recs_existing"] = {"active_unchanged": plan_of(pg, y) == P0, "versions_after": vers()}
    r = try_import(pg, G1 + "/roster130-yusuf-recs-only.csv"); R["G10_recs_again_apply"] = apply_import(pg)["summary"]; R["G10_recs_again_versions"] = vers()
    # الاختيار الصريح بيشتغل
    r = try_import(pg, G1 + "/roster130-yusuf-smaller.csv"); set_row(pg, 0, plan="activate")
    R["G3_explicit_apply"] = apply_import(pg)["summary"]; R["G3_explicit_after"] = plan_of(pg, y)
    # نرجّع خطة يوسف الأصلية كإصدار (من سجل الإصدارات) — مش محتاجينها، الجهاز ده للتجربة بس
    # ---------------------------------------------------------------- G4: الاسم والميلاد ما يتغيّروش من غير علامة (N12)
    m = "ar:test:r0002"; c0 = ids_state(pg)[m]
    r = try_import(pg, G1 + "/roster130-rename.csv"); R["G4_review"] = r["review"]["rows"]
    R["G4_apply_default"] = apply_import(pg); c1 = ids_state(pg)[m]
    R["G4_default"] = {"before": c0, "after": c1, "unchanged": (c0["name"], c0["dob"]) == (c1["name"], c1["dob"])}
    r = try_import(pg, G1 + "/roster130-rename.csv"); set_upd(pg, 0, "name", True); set_upd(pg, 0, "dob", True)
    R["G4_apply_ticked"] = apply_import(pg)["summary"]; c2 = ids_state(pg)[m]
    R["G4_ticked"] = {"after": c2, "changed": (c2["name"], c2["dob"]) == ("مريم أحمد (وهمي)", "2020-02-02")}
    # ---------------------------------------------------------------- G5: نفس المعرّف باسم مش مرتبط
    s0 = state(pg); r = try_import(pg, G1 + "/roster130-idname.csv"); R["G5_review"] = r["review"]["rows"]
    R["G5_apply"] = apply_import(pg)["summary"]; R["G5"] = unchanged(s0, state(pg))
    # ---------------------------------------------------------------- G8: الصفوف المتخطّاة ظاهرة (N27) + N28 (معرّف موجود لطفل «جديد»)
    R["G8_card"] = result_card(pg)
    # قرار 9: «نفس الطفل غالبًا» بمعرّف مختلف — الافتراضي تخطي، والربط بقرار
    s0 = state(pg); i0 = ids_state(pg)
    r = try_import(pg, G1 + "/roster130-strong-other-id.csv"); rv = r["review"]
    R["G11_review"] = {"rows": [(x["name"], x["match"], x["tier"], x["tag"], x["childAction"], x["childOptions"]) for x in rv["rows"]],
                       "needs_banner": ev(pg, "()=>{const b=document.querySelector('.imp-needs');return b?b.textContent:''}")}
    R["G11_default_apply"] = apply_import(pg)["summary"]; R["G11_default"] = {**unchanged(s0, state(pg)), "ids": ids_ok(i0, ids_state(pg))}
    r = try_import(pg, G1 + "/roster130-strong-other-id.csv"); set_row(pg, 0, child="link")
    R["G11_explicit_apply"] = apply_import(pg)["summary"]; R["G11_explicit"] = {"noor": ids_state(pg)["ar:test:r0008"], "children": counts(pg)["children"]}
    R["G9_N28"] = ev(pg, """async()=>{const A=ARST,c=A.Repo.childList()[0];const before=(await A.DB.getAll('children')).length;
        const res={kind:'plans',source:{type:'external',file:'crafted'},items:[{child:{id:c.id,name:'طفل تاني (وهمي)'},plan:null,legacy:[]}]};
        const rows=await A.ImportApply.analyze(res);rows[0].childAction='new';const s=await A.ImportApply.apply(rows,res);
        return {match:rows[0].match,refused:s.refused,childrenNew:s.childrenNew,before,after:(await A.DB.getAll('children')).length,nameAfter:A.Repo.children.get(c.id).name,nameBefore:c.name}}""")
    d.close()
    # قرار 7: توصيات بس لطفل جديد
    dn = Device(p, "g-recs-new"); boot2(dn.pg)
    r = try_import(dn.pg, G1 + "/roster130-recs-new-child.csv"); R["G10_recs_new_review"] = [(x["name"], x["childAction"], x["planState"], x["planAction"]) for x in r["review"]["rows"]]
    R["G10_recs_new_apply"] = apply_import(dn.pg)["summary"]
    R["G10_recs_new"] = {"children": [c["name"] for c in children(dn.pg)], "active_plan": plan_of(dn.pg, "ar:test:r0051"),
                         "versions": ev(dn.pg, "async id=>(await ARST.Repo.planVersions(id)).map(v=>[v.rec.status,v.plan.goals.length,v.plan.activities.length,(v.plan.recommendations||[]).map(x=>x.text)])", "ar:test:r0051")}
    dn.close()
    # ---------------------------------------------------------------- G6: التطبيق الأول ثم القائمة (X1 + N11) + إعادة الاستيراد (I4)
    d = Device(p, "g-app1"); pg = d.pg; boot2(pg)
    import_file(pg, G0 + "/app1-plans-nolegacy.arplan", pw="Test-Pass-2026"); R["G6_app1_apply"] = apply_import(pg)["summary"]
    kids = {c["name"]: c for c in children(pg)}; omar = kids["عمر خالد (وهمي)"]["id"]; yus = kids["يوسف عبد الله (وهمي)"]["id"]
    P_o, P_y = plan_of(pg, omar), plan_of(pg, yus); i0 = ids_state(pg)
    r = try_import(pg, G0 + "/roster-main.csv"); R["G6_csv_review"] = r["review"]["rows"]
    R["G6_explicit_links"] = []
    for i, x in enumerate(r["review"]["rows"]):   # قرار 9: الربط بقرار صريح
        if x["match"] == "similar" and x["childAction"] == "skip": set_row(pg, i, child="link"); R["G6_explicit_links"].append(x["name"])
    R["G6_csv_after_decision"] = [(x["name"], x["childAction"], x["planState"], x["planAction"]) for x in review130(pg)["rows"]]
    R["G6_csv_apply"] = apply_import(pg)["summary"]
    R["G6_yusuf_versions"] = ev(pg, "async id=>(await ARST.Repo.planVersions(id)).map(v=>[v.rec.localRev,v.rec.status,v.plan.goals.length,v.plan.activities.length])", yus)
    R["G6_X1"] = {"omar_before": P_o, "omar_after": plan_of(pg, omar), "omar_unchanged": P_o == plan_of(pg, omar),
                  "yusuf_before": P_y, "yusuf_after": plan_of(pg, yus), "yusuf_unchanged": P_y == plan_of(pg, yus), "ids": ids_ok(i0, ids_state(pg)),
                  "empty_active_plans": ev(pg, "()=>[...ARST.Repo.activePlan.values()].filter(a=>!a.plan.activities.length&&!a.plan.goals.length).length")}
    n0 = {c["id"]: c["name"] for c in children(pg)}; c0 = counts(pg)
    r = try_import(pg, G0 + "/app1-plans-nolegacy.arplan", pw="Test-Pass-2026"); R["G6_reimport_review"] = r["review"]["rows"]
    R["G6_reimport_apply"] = apply_import(pg)["summary"]; c1 = counts(pg)
    R["G6_I4"] = {"plans_before": c0["plans"], "plans_after": c1["plans"], "children_before": c0["children"], "children_after": c1["children"],
                  "names_changed": [k for k, v in {c["id"]: c["name"] for c in children(pg)}.items() if n0.get(k) != v]}
    d.close()
    # ---------------------------------------------------------------- G7: الجلسات القديمة (N17 + X2) على جهاز مربوط بالمحاكي
    admin("reset"); code = admin("pair", form={"specialist": "أخصائي تجريبي 1", "centerId": "nextstep"})["code"]
    d = Device(p, "g-legacy"); pg = d.pg; boot2(pg)
    import_file(pg, G0 + "/roster-main.csv"); apply_import(pg); R["G7_pair"] = pair(pg, code)[:120]
    noor = "ar:test:r0008"; ss0 = len(sessions_of(pg, noor))
    r = try_import(pg, G0 + "/legacy-r0008.json"); R["G7_review_default"] = r["review"]
    R["G7_apply_default"] = apply_import(pg)["summary"]; W(pg, 2500)
    R["G7_default"] = {"legacy_sessions_added": len(sessions_of(pg, noor)) - ss0, "sheet_rows": len(sheet("الجلسات")), "pending": pending(pg)}
    # تعليم العلامة عمدًا: لازم يطلع سؤال تأكيد فيه أثرها
    try_import(pg, G0 + "/legacy-r0008.json"); set_row(pg, 0, legacy=True)
    pg.click("[data-a=impApply]"); W(pg, 500)
    R["G7_confirm_text"] = modal_text(pg); modal_btn(pg, 1)  # «رجوع» أول مرة
    R["G7_after_back"] = {"legacy_sessions": len(sessions_of(pg, noor)) - ss0, "still_review": ev(pg, "!!document.querySelector('[data-a=impApply]')")}
    pg.click("[data-a=impApply]"); W(pg, 500); modal_btn(pg, 0); pg.wait_for_selector(".ok-card", timeout=30000); W(pg, 400)
    R["G7_ticked_apply"] = ev(pg, "()=>ARST.UI.imp.summary")
    wait_sync(pg); R["G7_ticked"] = {"legacy_sessions_added": len(sessions_of(pg, noor)) - ss0, "sheet_rows": len(sheet("الجلسات")),
                                      "note": "إرسال القديم بعد اختيار صريح = سلوك 1.2.0 (ت8 خارج النطاق)"}
    d.close()
    # App1 ملف فيه جلسات قديمة: العلامة مش متعلّمة
    d = Device(p, "g-legacy2"); pg = d.pg; boot2(pg)
    r = try_import(pg, G0 + "/app1-plans-legacy.arplan", pw="Test-Pass-2026"); R["G7_app1_legacy_review"] = [(x["name"], x["legacy"], x["legacyBoxChecked"], x["legacyNote"]) for x in r["review"]["rows"]]
    R["G7_app1_legacy_apply"] = apply_import(pg)["summary"]; R["G7_app1_legacy_sessions"] = counts(pg)["sessions"]
    d.close()
R["net"] = {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}; R["blocked"] = NET["blocked"][:10]; R["page_errors"] = ERRS[:20]
R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
save_json("results-130-gate.json", R)
gas_stop()
print(json.dumps({k: R[k] for k in ["app", "G1_empty_children_after", "G9_N28", "G7_default", "G7_ticked", "net", "page_errors"]}, ensure_ascii=False, indent=1)[:3000])

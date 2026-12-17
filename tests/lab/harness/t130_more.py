"""1.3.0 — فحوصات إضافية بعد مراجعة: ملفات العينة والقالب القديم وUTP، والطفل اللي في سلة المحذوفات، وجهاز عليه كلمة سر،
   وملف رئيسي لجزء من الأطفال، وتوافق 1.2.0 مع أطفال جايين من الملف الرئيسي. بيانات وهمية بس."""
import json, time, traceback, urllib.parse, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "devtools"))
import arcrypt
from lab130x import *
from playwright.sync_api import sync_playwright

R = {"started": time.strftime("%Y-%m-%d %H:%M:%S")}
G1, S0, S1 = LAB + "/data/gen130", LAB + "/data/samples", LAB + "/data/samples130"
PW1, MPW, DPW = "Test-Pass-2026", "Master-Pass-2026", "Device-Pass-2026"
SUB = G1 + "/AR-children-master-subset.arplan"; SUB2 = G1 + "/AR-children-master-from-locked-device.arplan"
def step(key, fn):
    log(f"\n[{key}]")
    try:
        R[key] = fn(); log(json.dumps(R[key], ensure_ascii=False)[:1400])
    except Exception as e:
        R[key] = {"error": repr(e)[:400], "trace": traceback.format_exc()[-1800:]}; log("ERROR", R[key]["error"]); log(R[key]["trace"])
    save_json("results-130-more.json", R)
def boot_at(pg, url):
    pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 600); return ev(pg, "ARST.APP.version")
def view(pg):
    return ev(pg, """async()=>{const A=ARST,o={};for(const c of A.Repo.childList()){const ap=A.Repo.activePlan.get(c.id);
      o[c.id]={name:c.name,dob:c.dob||'',sex:c.sex||'',aliases:(c.aliases||[]).slice().sort(),notes:c.notes||'',label:c.label||'',plan:ap?ap.plan.contentHash:null}}return o}""")
def build_master_device(pg):
    r = try_import(pg, GEN + "/app1-plans-nolegacy.arplan", PW1); rows = r["review"]["rows"]
    for i, x in enumerate(rows):
        if x["dupOf"] is not None and x["childAction"] == "skip": set_row(pg, i, child="row:%d" % x["dupOf"])
    apply_import(pg)
    r = try_import(pg, GEN + "/roster-main.csv"); rows = r["review"]["rows"]
    for i, x in enumerate(rows):
        if x["match"] == "similar" and x["childAction"] == "skip": set_row(pg, i, child="link"); set_upd(pg, i, "dob", True)
    apply_import(pg)

serve()
with sync_playwright() as p:
    def s1():
        out = {}
        for k, f, pw in (("sample_template_130", S1 + "/AR-plan-template-130.csv", None), ("inapp_template_120_empty_ids", S1 + "/AR-plan-template-120-inapp.csv", None),
                         ("shipped_sample_120_C-001", S0 + "/AR-plan-template.csv", None), ("utp_example", S0 + "/example-plan.utp.json", None),
                         ("arplan_sample_with_legacy", S0 + "/sample-from-AR-Assessment.arplan", None)):
            d = Device(p, "s-sample"); q = d.pg; boot2(q); s0 = state(q)
            r = try_import(q, f, pw); o = {"rejected": "error" in r, "message": r.get("error", "")[:600]}
            if "review" in r:
                o["review"] = [{x: y[x] for x in ("name", "id", "tag", "childAction", "planState", "planAction", "legacy", "legacyBoxChecked", "goals", "acts")} for y in r["review"]["rows"]]
                o["summary"] = apply_import(q)["summary"]; o["counts"] = counts(q)
                o["children"] = [(c["id"], c["name"], c["dob"]) for c in children(q)]
            else: o.update(unchanged(s0, state(q)))
            out[k] = o; d.close()
        return out
    step("S1_samples_and_old_template", s1)

    def s2():
        d = Device(p, "s-trash"); q = d.pg; boot2(q); import_file(q, GEN + "/roster-main.csv"); apply_import(q)
        cid = "ar:test:r0003"; ev(q, "async id=>{await ARST.Repo.setDeleted('children',id,true,'child');await ARST.Repo.reload()}", cid)
        b = ids_state(q)[cid]
        r = try_import(q, GEN + "/roster-main.csv"); row = [x for x in r["review"]["rows"] if x["id"] == cid][0]
        a1 = apply_import(q)["summary"]; c1 = ids_state(q)[cid]
        r = try_import(q, GEN + "/roster-main.csv"); i = [k for k, x in enumerate(r["review"]["rows"]) if x["id"] == cid][0]
        set_row(q, i, child="existing"); a2 = apply_import(q)["summary"]; c2 = ids_state(q)[cid]
        out = {"before": b, "review_row": {k: row[k] for k in ("match", "tag", "childAction", "childOptions")}, "default_apply": a1, "after_default": c1,
               "default_left_deleted_unchanged": c1 == b, "explicit_apply": a2, "after_explicit": c2, "restored": c2["del"] == 0 and c2["name"] == b["name"]}
        d.close(); return out
    step("S2_trash_path", s2)

    def s4():
        d = Device(p, "s-master"); q = d.pg; boot2(q); build_master_device(q)
        allk = view(q); drop = [cid for cid, v in allk.items() if v["name"] in ("سارة محمود (وهمي)", "سلمى محمود (وهمي)")]
        go(q, "#/master", 700)
        for cid in drop: q.locator(f'.mf-k[value="{cid}"]').uncheck()
        q.fill("#mfPw", MPW); q.fill("#mfPw2", MPW)
        with q.expect_download() as dl: q.click("[data-a=masterExport]")
        dl.value.save_as(SUB); W(q, 500)
        env = arcrypt.dec(json.load(open(SUB, encoding="utf-8"))["payload"], MPW)
        ids = [it["child"]["id"] for it in env["items"]]
        R["_sub_view"] = {cid: v for cid, v in allk.items() if cid not in drop}
        out = {"device_children": len(allk), "unticked": drop, "file_children": len(ids), "counts": env["counts"], "unticked_absent": not any(c in ids for c in drop),
               "file_ids_equal_rest": sorted(ids) == sorted(set(allk) - set(drop))}
        d.close(); return out
    step("S4_master_subset", s4)

    def s3():
        """جهاز عليه كلمة سر (البيانات مشفّرة): استيراد الملف الرئيسي، وإعادة استيراده، وتصديره"""
        d = Device(p, "s-locked"); q = d.pg; boot2(q)
        with q.expect_download() as dl: ev(q, "()=>{ARST.Act.cryptoRun({enabled:true,pass:'" + DPW + "',kind:'pass'},'ok');return 1}")
        dl.value.save_as(G1 + "/locked-device-pre-encryption.arbak")
        q.wait_for_function("()=>ARST.Codec.enabled===true", timeout=30000); W(q, 1500)
        if modal_open(q): modal_btn(q, 0)
        enc = ev(q, "async()=>({enabled:ARST.Codec.enabled,raw:(await ARST.DB.getAll('children')).length})")
        r = try_import(q, SUB, MPW); rev = [(x["name"], x["tag"], x["childAction"], x["planState"]) for x in r["review"]["rows"]]
        a = apply_import(q)["summary"]; v1 = view(q)
        raw_encrypted = ev(q, "async()=>(await ARST.DB.getAll('children')).every(r=>typeof r.p==='string'&&r.p.startsWith('enc2.'))")
        fp0 = fingerprint(q)[0]; r = try_import(q, SUB, MPW); rev2 = [(x["tag"], x["planState"]) for x in r["review"]["rows"]]; a2 = apply_import(q)["summary"]; fp1 = fingerprint(q)[0]
        go(q, "#/master", 700); q.fill("#mfPw", MPW); q.fill("#mfPw2", MPW)
        with q.expect_download() as dl: q.click("[data-a=masterExport]")
        dl.value.save_as(SUB2); W(q, 500)
        env = arcrypt.dec(json.load(open(SUB2, encoding="utf-8"))["payload"], MPW)
        exp = {it["child"]["id"]: sorted(it["child"]["aliases"]) for it in env["items"]}
        out = {"encryption": enc, "records_encrypted_on_disk": raw_encrypted, "review": rev, "apply": a, "same_as_source_subset": v1 == R["_sub_view"],
               "reimport_review": rev2, "reimport_apply": a2, "reimport_fingerprint_same": fp0 == fp1,
               "export_from_locked_device_ok": sorted(exp) == sorted(R["_sub_view"]) and all(exp[k] == R["_sub_view"][k]["aliases"] for k in exp)}
        d.close(); return out
    step("S3_password_device", s3)

    def s5():
        """توافق: أطفال جايين من الملف الرئيسي (بمعرّفات مرتبطة ومركز ولافتة) بيتفتحوا في 1.2.0 من نفس التخزين"""
        d = Device(p, "s-compat-master"); q = d.pg; boot_at(q, BASE2)
        r = try_import(q, SUB, MPW); apply_import(q); v13 = view(q)
        boot_at(q, BASE2OLD); v12 = view(q); errs0 = len(ERRS); bad = []
        for c in children(q):
            for tab in ("plan", "sessions", "progress"):
                go(q, "#/child/" + urllib.parse.quote(c["id"], safe="") + "/" + tab, 400)
                if "حصل خطأ" in q.inner_text("#view"): bad.append((c["id"], tab))
        rec = record(q, [c for c in children(q) if "يوسف" in c["name"]][0]["id"], resp=2, note="جلسة وهمية بـ 1.2.0 على طفل من الملف الرئيسي")
        boot_at(q, BASE2); v13b = view(q)
        out = {"same_view_in_120": v12 == v13, "bad_views_120": bad, "record_in_120_taps": rec["taps"], "back_to_130_same_children": sorted(v13b) == sorted(v13),
               "page_errors": [e for e in ERRS[errs0:] if e[1] == "pageerror"]}
        d.close(); return out
    step("S5_compat_master_children", s5)

    R.pop("_sub_view", None)
    R["net"] = {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}; R["blocked"] = NET["blocked"][:20]
    R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["dialogs"] = [e for e in ERRS if e[1] == "dialog"]
    R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S"); save_json("results-130-more.json", R)
log("\nDONE", R["net"], len(R["page_errors"]))

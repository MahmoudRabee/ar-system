"""1.3.0 — ملف الأطفال الرئيسي (ت-د) على 3 أجهزة وهمية + جهاز 1.2.0 (اختبار 10 و11 وN18).
   جهاز M = جهازك (المصدر)، جهاز E = جهاز أخصائي فاضي، جهاز H = جهاز أخصائي عليه طفل متضاف بالإيد وجلسة قبل أي استيراد.
   بيانات وهمية بس، ومفيش ربط بالشيت في الاختبار ده."""
import json, time, traceback, urllib.parse, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "devtools"))
import arcrypt
from lab130x import *
from playwright.sync_api import sync_playwright

R = {"started": time.strftime("%Y-%m-%d %H:%M:%S")}
PW1, MPW = "Test-Pass-2026", "Master-Pass-2026"
G1 = LAB + "/data/gen130"
MF = G1 + "/AR-children-master-test.arplan"
def step(key, fn):
    log(f"\n[{key}]")
    try:
        R[key] = fn(); log(json.dumps(R[key], ensure_ascii=False)[:1600])
    except Exception as e:
        R[key] = {"error": repr(e)[:400], "trace": traceback.format_exc()[-1800:]}; log("ERROR", R[key]["error"]); log(R[key]["trace"])
    save_json("results-130-master.json", R)
def kids_full(pg):
    return ev(pg, """async()=>{const o={};for(const r of await ARST.DB.getAll('children')){if(r.del)continue;const c=await ARST.Codec.dec(r.p);const ap=ARST.Repo.activePlan.get(r.id);
      o[r.id]={name:c.name,dob:c.dob||'',sex:c.sex||'',notes:c.notes||'',aliases:(c.aliases||[]).slice().sort(),label:c.label||'',planHash:ap?ap.plan.contentHash:null,
        goals:ap?ap.plan.goals.length:null,acts:ap?ap.plan.activities.length:null,assessment:ap?!!ap.plan.assessment:null}}return o}""")

serve()
with sync_playwright() as p:
    M, E_, H = Device(p, "m-master"), Device(p, "m-empty"), Device(p, "m-history")
    pm, pe, ph = M.pg, E_.pg, H.pg
    for pg in (pm, pe, ph): boot2(pg)

    def m1():
        """جهازك: التطبيق الأول الأول (زي خطوة 9 في الخطة)، وبعدين القائمة، بقرارات صريحة للصفوف المتعلّمة"""
        out = {}
        r = try_import(pm, GEN + "/app1-plans-nolegacy.arplan", PW1); rows = r["review"]["rows"]
        out["app1_default"] = [(x["name"], x["tag"], x["childAction"], x["planAction"]) for x in rows]
        for i, x in enumerate(rows):
            if x["dupOf"] is not None and x["childAction"] == "skip": set_row(pm, i, child="row:%d" % x["dupOf"])   # «يوسف عبدالله» = نفس طفل السطر 3
        out["app1_after_decision"] = [(x["name"], x["childAction"], x["planState"], x["planAction"]) for x in review130(pm)["rows"]]
        out["app1_apply"] = apply_import(pm)["summary"]
        r = try_import(pm, GEN + "/roster-main.csv"); rows = r["review"]["rows"]
        out["csv_default"] = [(x["name"], x["tag"], x["childAction"], x["planState"], x["planAction"], [d["label"] for d in x["diffs"]]) for x in rows]
        for i, x in enumerate(rows):
            if x["match"] == "similar" and x["childAction"] == "skip":       # «مريم احمد» بميلاد في القائمة و«مريم أحمد» من غير ميلاد في التطبيق الأول: نفس الطفلة
                set_row(pm, i, child="link"); set_upd(pm, i, "dob", True)
        out["csv_after_decision"] = [(x["name"], x["childAction"], x["planAction"], [(d["k"], d["checked"]) for d in x["diffs"]]) for x in review130(pm)["rows"]]
        out["csv_apply"] = apply_import(pm)["summary"]
        r = try_import(pm, G1 + "/roster130-notes.csv"); out["notes_apply"] = apply_import(pm)["summary"]
        out["kids"] = kids_full(pm); out["counts"] = counts(pm)
        return out
    step("M1_build_master_device", m1)

    def m2():
        out = {}
        out["empty_password_build"] = ev(pm, "async()=>{try{await ARST.MasterFile.build(null,'');return 'built'}catch(e){return e.message}}")
        out["short_password_build"] = ev(pm, "async()=>{try{await ARST.MasterFile.build(null,'12345');return 'built'}catch(e){return e.message}}")
        go(pm, "#/master", 700)
        pm.fill("#mfPw", MPW); pm.fill("#mfPw2", MPW + "x"); pm.click("[data-a=masterExport]"); W(pm, 500)
        out["mismatch_toast"] = ev(pm, "()=>[...document.querySelectorAll('#toasts .toast')].map(t=>t.textContent).slice(-1)[0]||''")
        pm.fill("#mfPw2", MPW)
        with pm.expect_download() as d: pm.click("[data-a=masterExport]")
        d.value.save_as(MF); W(pm, 600)
        raw_text = open(MF, encoding="utf-8").read(); raw = json.loads(raw_text)
        names = [v["name"] for v in R["M1_build_master_device"]["kids"].values()]
        env = arcrypt.dec(raw["payload"], MPW)
        out["outer_keys"] = sorted(raw.keys()); out["outer"] = {k: raw[k] for k in raw if k != "payload"}
        out["names_in_outer_file"] = [n for n in names if n in raw_text]
        out["arabic_letters_in_outer_file"] = sum(1 for ch in raw_text if "؀" <= ch <= "ۿ")
        try: arcrypt.dec(raw["payload"], "Wrong-Pass-2026"); out["wrong_password_decrypts"] = True
        except Exception: out["wrong_password_decrypts"] = False
        out["inner_format"] = env["format"]; out["inner_counts"] = env["counts"]
        out["inner_keys_per_item"] = sorted(set(k for it in env["items"] for k in it)); out["child_keys"] = sorted(set(k for it in env["items"] for k in it["child"]))
        out["session_keys_in_items"] = sorted(set(k for it in env["items"] for part in (it, it["child"], it["plan"] or {}) for k in part if "ession" in k))
        out["counts_sessions"] = env["counts"].get("sessions")
        out["has_photo"] = any("photo" in it["child"] for it in env["items"])
        out["plan_local_fields_left"] = sorted(set(k for it in env["items"] if it["plan"] for k in it["plan"] if k in ("localRev", "appliedAt", "receivedAt", "importedFrom")))
        out["items"] = [{"id": it["child"]["id"], "name": it["child"]["name"], "aliases": it["child"]["aliases"], "notes": it["child"]["notes"][:40], "plan": bool(it["plan"])} for it in env["items"]]
        return out
    step("M2_export_and_inspect", m2)

    def e1():
        """جهاز فاضي: كلمة سر غلط ← رفض من غير تغيير؛ وبعدين الصح"""
        s0 = state(pe)
        go(pe, "#/import", 500); pe.set_input_files("#impFile", MF)
        tries = []
        for i in range(3):
            pe.wait_for_selector("#pwIn", timeout=10000); tries.append(ev(pe, "()=>document.querySelector('#modal').innerText.slice(0,160)")); pe.fill("#pwIn", "Wrong-Pass-%d" % i); pe.click("#pwOk"); W(pe, 1500)
        W(pe, 800); msg = modal_text(pe)
        if modal_open(pe): modal_btn(pe, 0)
        out = {"prompts": tries, "final_message": msg, **unchanged(s0, state(pe))}
        r = try_import(pe, MF, MPW); rows = r["review"]["rows"]
        out["review"] = [(x["name"], x["tag"], x["childAction"], x["planState"], x["planAction"]) for x in rows]; out["integrity"] = r["review"]["integrity"]
        out["source_line"] = ev(pe, "()=>document.querySelector('.card p').innerText")
        out["apply"] = apply_import(pe)["summary"]
        km, ke = R["M1_build_master_device"]["kids"], kids_full(pe)
        out["same_ids"] = sorted(km) == sorted(ke)
        out["same_aliases"] = all(km[i]["aliases"] == ke.get(i, {}).get("aliases") for i in km)
        out["same_plan_hashes"] = all(km[i]["planHash"] == ke.get(i, {}).get("planHash") for i in km)
        out["same_name_dob_sex_notes"] = all((km[i]["name"], km[i]["dob"], km[i]["sex"], km[i]["notes"]) == (ke[i]["name"], ke[i]["dob"], ke[i]["sex"], ke[i]["notes"]) for i in km if i in ke)
        out["diff"] = {i: [km[i], ke.get(i)] for i in km if km[i] != ke.get(i)}
        out["sessions_on_device"] = counts(pe)["sessions"]
        fp0 = fingerprint(pe); i0 = ids_state(pe)
        r = try_import(pe, MF, MPW); out["reimport_review"] = [(x["name"], x["tag"], x["childAction"], x["planState"]) for x in r["review"]["rows"]]
        out["reimport_apply"] = apply_import(pe)["summary"]; fp1 = fingerprint(pe)
        out["reimport_fingerprint_same"] = fp0[0] == fp1[0]; out["reimport_ids"] = ids_ok(i0, ids_state(pe))
        return out
    step("E1_empty_device", e1)

    def h1():
        """جهاز ليه تاريخ: طفل متضاف بالإيد بنفس الاسم والميلاد + جلسة"""
        go(ph, "#/childform/new", 700); ph.fill("#cfName", "طفل يدوي (وهمي)"); ph.fill("#cfDob", "2020-06-01"); ph.click('[data-a="saveChild"]'); W(ph, 900)
        man = [c for c in children(ph) if c["name"] == "طفل يدوي (وهمي)"][0]
        rec = record(ph, man["id"], resp=3, note="جلسة وهمية قبل الملف الرئيسي")
        before = {"children": counts(ph)["children"], "sessions": sessions_of(ph, man["id"])}
        r = try_import(ph, MF, MPW); rows = r["review"]["rows"]
        row = [x for x in rows if "طفل يدوي" in x["name"]][0]
        i_man = [i for i, x in enumerate(rows) if "طفل يدوي" in x["name"]][0]
        default_action = rows[i_man]["childAction"]
        set_row(ph, i_man, child="link")   # 1.3.0 بعد قرار 9: الربط بقرار صريح
        card = ev(ph, "()=>{const c=[...document.querySelectorAll('.card.imp')].find(x=>x.innerText.includes('طفل يدوي'));return c?c.innerText:''}")
        s = apply_import(ph)
        after = [c for c in children(ph) if "طفل يدوي" in c["name"]]
        return {"manual_child": man, "default_action_before_decision": default_action, "record": rec["taps"], "before": before, "review_row": {k: row[k] for k in ("match", "tier", "why", "tag", "childAction", "cand", "planState", "planAction", "warns")},
                "card_text": card[:700], "summary": s["summary"], "files_after": after, "children_after": counts(ph)["children"],
                "sessions_kept": sessions_of(ph, man["id"]) == before["sessions"], "master_id_for_child": [i for i, v in R["M1_build_master_device"]["kids"].items() if "طفل يدوي" in v["name"]]}
    step("H1_device_with_history", h1)

    def o1():
        """1.2.0 بيرفض الملف الرئيسي من غير ما يغيّر حاجة"""
        O = Device(p, "m-old120"); po = O.pg
        po.goto(BASE2OLD); po.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(po, 500)
        v = ev(po, "ARST.APP.version"); import_file(po, GEN + "/roster-main.csv"); apply_import(po)
        s0 = state(po); r = try_import(po, MF); s1 = state(po)   # 1.2.0 بيرفض قبل ما يسأل عن كلمة السر
        out = {"version": v, "rejected": "error" in r, "message": r.get("error", "")[:300], "review": r.get("review") and [(x["name"], x["childAction"]) for x in r["review"]["rows"]], **unchanged(s0, s1)}
        O.close(); return out
    step("O1_old_120_refuses", o1)

    R["net"] = {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}; R["blocked"] = NET["blocked"][:20]
    R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["dialogs"] = [e for e in ERRS if e[1] == "dialog"]
    R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S"); save_json("results-130-master.json", R)
    M.close(); E_.close(); H.close()
log("\nDONE", R["net"], len(R["page_errors"]))

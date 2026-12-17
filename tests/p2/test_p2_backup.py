"""Phase 2 — backup, restore and plan-file integrity (expectations: tests/expectations/p2-backup.md).
Fake data only: every child name ends in «(وهمي)». Runs on the lab helpers (tests/lab/harness/lab.py) inside a run folder
made by tests/run_all.sh (AR_LAB). Writes OUT/results-p2-backup.json with one entry per test id.
Usage: AR_LAB=<run folder> python3 -B test_p2_backup.py [B1 B3 ...]"""
import os, sys, json, copy, time, hashlib, traceback, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lab", "harness")); sys.path.insert(0, os.path.join(HERE, "..", "lab", "devtools"))
from lab import *          # Device, boot2, go, W, ev, modal_*, import_file, set_row, counts, fingerprint, record, save_json, OUT, BASE2, BASE2OLD
import arcrypt
from playwright.sync_api import sync_playwright

ONLY = set(a for a in sys.argv[1:] if a[:1] in "BIV")
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "build": BASE2}
G = OUT + "/p2"; os.makedirs(G, exist_ok=True)
PW_APP1 = "Test-Pass-2026"

def want(k): return not ONLY or k in ONLY
def res(k, passed, **info):
    R[k] = dict(passed=bool(passed), **info); log(("  ✓ " if passed else "  ✗ ") + k, json.dumps(info, ensure_ascii=False)[:400])

def canon(v):
    """Python twin of U.canon: keys sorted, undefined dropped, no spaces."""
    if isinstance(v, list): return "[" + ",".join(canon(x) for x in v) + "]"
    if isinstance(v, dict): return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + canon(v[k]) for k in sorted(v)) + "}"
    return json.dumps(v, ensure_ascii=False)

def boot(pg, url):
    pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 500); clear_modals(pg)

def utp_file(name, kids):
    plans = []
    for i, (cid, nm) in enumerate(kids):
        plans.append({"schema": "ar.utp", "schemaVersion": 1, "id": "p2-plan-" + cid.split(":")[-1], "version": 1, "domain": "generic",
                      "title": "خطة اختبار (وهمي) " + str(i + 1), "child": {"id": cid, "name": nm, "dob": "2020-0%d-10" % (i + 1), "sex": "m" if i % 2 else "f"},
                      "goals": [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": "هدف قصير (وهمي)"}],
                      "activities": [{"id": "a1", "title": "نشاط أول (وهمي)"}, {"id": "a2", "title": "نشاط تاني (وهمي)"}]})
    p = G + "/" + name; json.dump(plans, open(p, "w", encoding="utf-8"), ensure_ascii=False); return p

KIDS = [("ar:p2:r0001", "سلمى اختبار (وهمي)"), ("ar:p2:r0002", "كريم اختبار (وهمي)"), ("ar:p2:r0003", "ليلى اختبار (وهمي)")]

def seed(pg):
    """3 fake children with plans, 2 sessions each, recorded through the UI."""
    rows = import_file(pg, utp_file("p2-seed.utp.json", KIDS)); apply_import(pg)
    for i, (cid, _) in enumerate(KIDS):
        record(pg, cid, resp=3, note="جلسة أولى (وهمي)", date="2026-12-0%d" % (i + 1), from_home=False)
        record(pg, cid, resp=2, note="جلسة تانية (وهمي)", date="2026-12-1%d" % (i + 1), from_home=False)
    return rows

def download_backup(pg, name):
    go(pg, "#/backup", 600)
    with pg.expect_download() as d: pg.click('[data-a="downloadBackup"]')
    p = G + "/" + name; d.value.save_as(p); W(pg, 300); clear_modals(pg); return p

def write(name, body):
    p = G + "/" + name; open(p, "w", encoding="utf-8").write(body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)); return p

def rehash(b):
    b = copy.deepcopy(b); b["integrity"] = {"alg": "SHA-256", "of": "data", "hash": hashlib.sha256(canon(b["data"]).encode("utf-8")).hexdigest()}; return b

def restore(pg, path, mode="merge", pw=None, pw_tries=None):
    """Upload a file in «الاستعادة من ملف». Returns {'choice': bool, 'refused': text|None, 'done': text|None, 'integrity_row': text}."""
    go(pg, "#/backup", 600); clear_modals(pg)
    pg.set_input_files("#rstFile", path); W(pg, 900)
    if pw_tries:
        for p in pw_tries:
            pg.wait_for_selector("#pwIn", timeout=15000); pg.fill("#pwIn", p); pg.click("#pwOk"); W(pg, 1500)
    if pw:
        pg.wait_for_selector("#pwIn", timeout=15000); pg.fill("#pwIn", pw); pg.click("#pwOk"); W(pg, 1500)
    for _ in range(40):
        if modal_open(pg): break
        W(pg, 250)
    txt = modal_text(pg); out = {"choice": False, "refused": None, "done": None, "integrity_row": ""}
    if "دمج (موصى به)" in txt and "استبدال كامل" in txt:
        out["choice"] = True
        out["integrity_row"] = ev(pg, "()=>{const r=[...document.querySelectorAll('#modal table tr')].find(t=>t.innerText.includes('السلامة'));return r?r.innerText:''}")
        if mode == "merge": modal_btn(pg, 0)
        elif mode == "replace":
            modal_btn(pg, 1); pg.wait_for_selector("#mIn", timeout=10000); pg.fill("#mIn", "استبدال"); W(pg, 100); pg.click('#modal [data-mv="0"]')
        else: modal_btn(pg, 2); return out
        for _ in range(80):
            t = modal_text(pg)
            if "تمت الاستعادة" in t or "فشل" in t: break
            W(pg, 250)
        out["done"] = modal_text(pg); clear_modals(pg)
    else:
        out["refused"] = txt; clear_modals(pg)
    return out

def snapshot_list(pg):
    return ev(pg, "async()=>(await ARST.DB.getAll('snapshots')).map(s=>({id:s.id,at:s.at,reason:s.reason})).sort((a,b)=>String(b.at).localeCompare(a.at))")

with sync_playwright() as pw:
    serve()
    A = Device(pw, "p2-A", mobile=False); boot(A.pg, BASE2)
    if want("V0"):
        v = ev(A.pg, "ARST.APP&&ARST.APP.version||''"); exp = os.environ.get("P2_EXPECT_VERSION", "")
        res("V0", bool(v) and (not exp or v == exp), version=v, expected=exp or "(not given)")
    seed(A.pg)
    fpA = fingerprint(A.pg); R["source"] = {"counts": counts(A.pg), "fp": fpA}
    bak = download_backup(A.pg, "p2-A.arbak"); body = json.load(open(bak, encoding="utf-8"))

    if want("B1"):
        h = hashlib.sha256(canon(body["data"]).encode("utf-8")).hexdigest()
        res("B1", body.get("format") == "ar.session-tracker.backup" and body.get("formatVersion") == 1 and body["integrity"]["hash"] == h,
            format=body.get("format"), formatVersion=body.get("formatVersion"), app=body.get("app"), hash_matches_python=body["integrity"]["hash"] == h)

    B = Device(pw, "p2-B", mobile=False); boot(B.pg, BASE2)
    if want("B2"):
        r = restore(B.pg, bak, "merge"); fpB = fingerprint(B.pg)
        auA = ev(A.pg, "async()=>(await ARST.DB.getAll('audit')).map(a=>a.uid).filter(Boolean).sort()")
        auB = ev(B.pg, "async()=>(await ARST.DB.getAll('audit')).map(a=>a.uid).filter(Boolean)")
        res("B2", r["choice"] and fpB[0] == fpA[0] and set(auA) <= set(auB), counts=counts(B.pg), integrity_row=r["integrity_row"], same_fingerprint=fpB[0] == fpA[0],
            audit_uids_from_source_present=set(auA) <= set(auB))

    # ---------- untrusted files: each must leave the device unchanged ----------
    def refused_case(k, name, b, needle):
        fp0 = fingerprint(B.pg)[0]; r = restore(B.pg, write(name, b), "merge"); fp1 = fingerprint(B.pg)[0]
        res(k, r["refused"] is not None and needle in (r["refused"] or "") and fp0 == fp1, refused=(r["refused"] or "")[:220], accepted=r["choice"],
            integrity_row=r["integrity_row"], unchanged=fp0 == fp1)
    bodyX = copy.deepcopy(body)  # a version with one changed note so an accepted restore would be visible
    for s in bodyX["data"]["sessions"]:
        if isinstance(s["p"], dict): s["p"]["notes"] = "اتغيّرت في الملف (وهمي)"; s["rev"] = s["rev"] + 5; s["p"]["rev"] = s["rev"]; break
    if want("B3"): b = copy.deepcopy(bodyX); b.pop("integrity", None); refused_case("B3", "p2-B3-missing.arbak", b, "مالوش بصمة")
    if want("B4"): b = copy.deepcopy(bodyX); b["integrity"]["hash"] = ""; refused_case("B4", "p2-B4-empty.arbak", b, "فاضية")
    if want("B5"):
        b = copy.deepcopy(bodyX); b["integrity"]["hash"] = "not-a-hash"; refused_case("B5a", "p2-B5a-nonhex.arbak", b, "صيغة الملف مش سليمة")
        b = rehash(bodyX); b["integrity"]["alg"] = "MD5"; refused_case("B5b", "p2-B5b-alg.arbak", b, "صيغة الملف مش سليمة")
    if want("B6"): b = copy.deepcopy(bodyX); refused_case("B6", "p2-B6-mismatch.arbak", b, "مش مطابقة")
    if want("B8"):
        raw = json.dumps(body, ensure_ascii=False); refused_case("B8", "p2-B8-truncated.arbak", raw[: len(raw) // 2], "الملف تالف")
    if want("B9"): refused_case("B9", "p2-B9-utp.arbak", json.load(open(G + "/p2-seed.utp.json", encoding="utf-8")), "مش ملف نسخة احتياطية")
    if want("B10"): b = rehash(bodyX); b["formatVersion"] = 2; refused_case("B10", "p2-B10-future.arbak", b, "إصدار أحدث")
    if want("B11"):
        b = copy.deepcopy(bodyX); ss = b["data"]["sessions"]; dup = copy.deepcopy(ss[0]); ss.append(dup); nochild = copy.deepcopy(ss[1]); nochild["id"] = "s-p2-nochild"; nochild.pop("childId", None); ss.append(nochild)
        refused_case("B11", "p2-B11-structure.arbak", rehash(b), "ناقصة أو مكررة")
    if want("B7"):
        fp0 = fingerprint(B.pg)[0]; r = restore(B.pg, write("p2-B7-rehashed.arbak", rehash(bodyX)), "merge"); fp1 = fingerprint(B.pg)[0]
        note = ev(B.pg, "async()=>(await ARST.Repo.sessions()).some(s=>s.notes==='اتغيّرت في الملف (وهمي)')")
        res("B7", r["choice"] and note, accepted=r["choice"], edited_note_arrived=note, changed=fp0 != fp1, known_limit="SHA-256 detects corruption and plain edits, not an edit with a recomputed hash")

    # ---------- merge semantics ----------
    if want("B13"):
        C = Device(pw, "p2-C", mobile=False); boot(C.pg, BASE2)
        r1 = restore(C.pg, bak, "merge"); r2 = restore(C.pg, bak, "merge"); c = counts(C.pg)
        res("B13", r1["choice"] and r2["choice"] and "اتضاف 0" in (r2["done"] or "") and "اتحدّث 0" in (r2["done"] or "") and c["sessions"] == R["source"]["counts"]["sessions"],
            second=(r2["done"] or "")[:200], counts=c)
        if want("B14"):
            sid = ev(C.pg, "async()=>(await ARST.Repo.sessions({childId:'ar:p2:r0002'}))[0].id")
            edit_session(C.pg, sid, "تعديل أول على C (وهمي)"); edit_session(C.pg, sid, "تعديل تاني على C (وهمي)")
            restore(C.pg, bak, "merge")
            s = ev(C.pg, "async(id)=>{const s=await ARST.Repo.session(id);return {rev:s._rev,notes:s.notes}}", sid)
            res("B14", s["notes"] == "تعديل تاني على C (وهمي)" and s["rev"] >= 3, kept=s)
        C.close()
    if want("B15"):
        D = Device(pw, "p2-D", mobile=False); boot(D.pg, BASE2); restore(D.pg, bak, "merge")
        sid = ev(A.pg, "async()=>(await ARST.Repo.sessions({childId:'ar:p2:r0003'}))[0].id")
        edit_session(A.pg, sid, "تعديل من جهاز A (وهمي)"); edit_session(D.pg, sid, "تعديل من جهاز D (وهمي)")
        bakA2 = download_backup(A.pg, "p2-A-after-edit.arbak"); r = restore(D.pg, bakA2, "merge")
        notes = ev(D.pg, "async()=>(await ARST.Repo.sessions({childId:'ar:p2:r0003'})).map(s=>s.notes)")
        res("B15", "تعديل من جهاز A (وهمي)" in notes and "تعديل من جهاز D (وهمي)" in notes, notes=notes, summary=(r["done"] or "")[:200])
        D.close()
        fpA = fingerprint(A.pg); bak = bakA2; body = json.load(open(bak, encoding="utf-8"))   # A changed; later cases use the new backup

    # ---------- replace + safety snapshot ----------
    if want("B16"):
        E = Device(pw, "p2-E", mobile=False); boot(E.pg, BASE2); restore(E.pg, bak, "merge")
        import_file(E.pg, utp_file("p2-extra.utp.json", [("ar:p2:r0099", "طفل زيادة على E (وهمي)")])); apply_import(E.pg)
        fp_before = fingerprint(E.pg); r = restore(E.pg, bak, "replace"); fp_after = fingerprint(E.pg)
        snaps = snapshot_list(E.pg); safety = next((s for s in snaps if "استبدال" in (s["reason"] or "")), None)
        r2 = {}
        if safety:
            go(E.pg, "#/backup", 600); E.pg.click(f'[data-a="snapRestore"][data-id="{safety["id"]}"]'); W(E.pg, 900)
            if "استبدال كامل" in modal_text(E.pg):
                modal_btn(E.pg, 1); E.pg.wait_for_selector("#mIn", timeout=10000); E.pg.fill("#mIn", "استبدال"); E.pg.click('#modal [data-mv="0"]'); W(E.pg, 2500)
                r2 = {"done": modal_text(E.pg)}; clear_modals(E.pg)
        fp_back = fingerprint(E.pg)
        res("B16", r["choice"] and fp_after[0] == fpA[0] and safety is not None and fp_back[0] == fp_before[0],
            replace_equals_source=fp_after[0] == fpA[0], safety_snapshot=safety, back_to_pre_replace=fp_back[0] == fp_before[0], counts_back=fp_back[1])
        E.close()

    # ---------- versions: rollback into 1.2.0, and 1.2.0 backups into this build ----------
    if want("B17"):
        O = Device(pw, "p2-O", mobile=False); boot(O.pg, BASE2OLD)
        r = restore(O.pg, bak, "merge"); fpO = fingerprint(O.pg)
        names = sorted(c["name"] for c in children(O.pg)); namesA = sorted(c["name"] for c in children(A.pg))
        res("B17", r["choice"] and fpO[1] == fpA[1] and names == namesA, counts_120=fpO[1], counts_source=fpA[1], names_equal=names == namesA,
            version_shown=ev(O.pg, "ARST.APP&&ARST.APP.version||''"))
        if want("B18"):
            import_file(O.pg, utp_file("p2-old.utp.json", [("ar:p2:r0201", "طفل من 1.2.0 (وهمي)")])); apply_import(O.pg)
            record(O.pg, "ar:p2:r0201", resp=1, note="جلسة على 1.2.0 (وهمي)", date="2026-12-14", from_home=False)
            bakO = download_backup(O.pg, "p2-made-by-120.arbak"); fpO2 = fingerprint(O.pg)
            F = Device(pw, "p2-F", mobile=False); boot(F.pg, BASE2); r = restore(F.pg, bakO, "merge"); fpF = fingerprint(F.pg)
            res("B18", r["choice"] and fpF[0] == fpO2[0], made_by=json.load(open(bakO, encoding="utf-8")).get("app"), same_fingerprint=fpF[0] == fpO2[0], counts=fpF[1])
            F.close()
        O.close()

    # ---------- encrypted backup, wrong password 3 times ----------
    if want("B12"):
        H = Device(pw, "p2-H", mobile=False); boot(H.pg, BASE2); restore(H.pg, bak, "merge")
        go(H.pg, "#/settings", 600)
        with H.pg.expect_download() as d:
            H.pg.click('[data-a="pwEnable"]'); H.pg.wait_for_selector('[data-k="p1"]'); H.pg.fill('[data-k="p1"]', "P2-Backup-Pass"); H.pg.fill('[data-k="p2"]', "P2-Backup-Pass"); H.pg.click("#f2ok")
        H.pg.wait_for_function("()=>ARST.Codec.enabled===true", timeout=90000); W(H.pg, 800); clear_modals(H.pg)
        ebak = download_backup(H.pg, "p2-encrypted.arbak"); H.close()
        J = Device(pw, "p2-J", mobile=False); boot(J.pg, BASE2); fp0 = fingerprint(J.pg)[0]
        r = restore(J.pg, ebak, "merge", pw_tries=["wrong-1", "wrong-2", "wrong-3"]); fp1 = fingerprint(J.pg)[0]
        res("B12", r["refused"] is not None and "غير صحيحة" in r["refused"] and fp0 == fp1, refused=(r["refused"] or "")[:200], unchanged=fp0 == fp1,
            encrypted_file=json.load(open(ebak, encoding="utf-8")).get("encrypted"))
        J.close()

    # ---------- real-world record kinds, in-place upgrade, upgrade chain (addendum) ----------
    def kinds_in(b):
        d = b["data"]; ss = [x for x in d.get("sessions", []) if isinstance(x.get("p"), dict)]
        return {"trashed_children": sum(1 for c in d.get("children", []) if c.get("del")),
                "legacy_sessions": sum(1 for x in ss if (x["p"].get("source") or {}).get("type") == "ar-assessment-legacy"),
                "conflict_copies": sum(1 for x in ss if x["p"].get("conflictOf")),
                "planless_sessions": sum(1 for x in ss if not x["p"].get("planRef")), "sessions": len(d.get("sessions", []))}
    def confirm_modal_with(pg, word):
        for _ in range(20):
            if modal_open(pg):
                btns = ev(pg, "()=>[...document.querySelectorAll('#modal [data-mv]')].map(b=>b.innerText)")
                i = next((j for j, t in enumerate(btns) if word in t), None)
                if i is None: return btns
                modal_btn(pg, i); return btns
            W(pg, 250)
        return None
    if want("B19"):
        S = Device(pw, "p2-S", mobile=False); boot(S.pg, BASE2)
        k19 = [("ar:p2:r0301", "هالة اختبار (وهمي)"), ("ar:p2:r0302", "حسن اختبار (وهمي)")]
        import_file(S.pg, utp_file("p2-b19.utp.json", k19)); apply_import(S.pg)
        for cid, _ in k19: record(S.pg, cid, resp=2, note="جلسة B19 (وهمي)", date="2026-12-05", from_home=False)
        # sessions imported from App1 as legacy (box ticked per child, then the explicit confirmation)
        rows = import_file(S.pg, DATA + "/gen/app1-plans-legacy.arplan", PW_APP1)
        for i, r_ in enumerate((rows or {}).get("rows") or []):
            if r_.get("legacy"): set_row(S.pg, i, legacy=True)
        S.pg.click("[data-a=impApply]"); W(S.pg, 800); confirm_modal_with(S.pg, "استيراد")
        S.pg.wait_for_selector(".ok-card", timeout=30000); W(S.pg, 400)
        # a child with no plan, and its session
        go(S.pg, "#/childform/new", 600); S.pg.fill("#cfName", "طفل من غير خطة B19 (وهمي)"); S.pg.click('[data-a="saveChild"]'); W(S.pg, 900); clear_modals(S.pg)
        np_id = next((c["id"] for c in children(S.pg) if c["name"] == "طفل من غير خطة B19 (وهمي)"), None)
        if np_id: record(S.pg, np_id, note="جلسة طفل من غير خطة (وهمي)", date="2026-12-06", from_home=False)
        # a conflict copy: same session edited on S and on T, then T's backup merged into S
        T = Device(pw, "p2-T", mobile=False); boot(T.pg, BASE2); restore(T.pg, download_backup(S.pg, "p2-b19-base.arbak"), "merge")
        sid = ev(S.pg, "async()=>(await ARST.Repo.sessions({childId:'ar:p2:r0301'}))[0].id")
        edit_session(S.pg, sid, "تعديل B19 على S (وهمي)"); edit_session(T.pg, sid, "تعديل B19 على T (وهمي)")
        restore(S.pg, download_backup(T.pg, "p2-b19-T.arbak"), "merge"); T.close()
        # a child moved to the trash (its plan and sessions stay)
        ev(S.pg, "id=>{ARST.Act.delChild({dataset:{id}});return 1}", "ar:p2:r0302"); W(S.pg, 500); confirm_modal_with(S.pg, "نقل"); W(S.pg, 800); clear_modals(S.pg)
        fpS = fingerprint(S.pg); b19 = download_backup(S.pg, "p2-b19-final.arbak"); K19 = kinds_in(json.load(open(b19, encoding="utf-8")))
        V = Device(pw, "p2-V", mobile=False); boot(V.pg, BASE2); r = restore(V.pg, b19, "merge"); fpV = fingerprint(V.pg)
        trashed_on_V = any(c["id"] == "ar:p2:r0302" and c["del"] for c in children(V.pg, True))
        all_kinds = all(K19[x] > 0 for x in ("trashed_children", "legacy_sessions", "conflict_copies", "planless_sessions"))
        res("B19", all_kinds and r["choice"] and fpV[0] == fpS[0] and trashed_on_V, kinds_in_file=K19, accepted=r["choice"],
            refused=(r["refused"] or "")[:300], same_fingerprint=fpV[0] == fpS[0], counts=fpV[1], trashed_child_still_in_trash=trashed_on_V, planless_child=np_id)
        V.close(); S.close()
    if want("B20"):
        U_ = Device(pw, "p2-U", mobile=False); boot(U_.pg, BASE2OLD); v_old = ev(U_.pg, "ARST.APP.version")
        import_file(U_.pg, utp_file("p2-b20a.utp.json", [("ar:p2:r0401", "منى اختبار (وهمي)")])); apply_import(U_.pg)
        record(U_.pg, "ar:p2:r0401", resp=3, note="جلسة على 1.2.0 قبل اللقطة (وهمي)", date="2026-12-07", from_home=False)
        fp_at_snap = fingerprint(U_.pg)
        import_file(U_.pg, utp_file("p2-b20b.utp.json", [("ar:p2:r0402", "يوسف اختبار (وهمي)")])); apply_import(U_.pg)
        snaps = ev(U_.pg, "async()=>(await ARST.DB.getAll('snapshots')).map(s=>({id:s.id,at:s.at,reason:s.reason,ver:s.p&&s.p.app&&s.p.app.version}))")
        snap = sorted([x for x in snaps if x["reason"] == "قبل الاستيراد"], key=lambda x: x["at"])[-1:] or [None]; snap = snap[0]
        boot(U_.pg, BASE2); v_new = ev(U_.pg, "ARST.APP.version"); fp_upgraded = fingerprint(U_.pg)
        done = ""
        if snap:
            go(U_.pg, "#/backup", 700); U_.pg.click(f'[data-a="snapRestore"][data-id="{snap["id"]}"]'); W(U_.pg, 900)
            if "استبدال كامل" in modal_text(U_.pg):
                modal_btn(U_.pg, 1); U_.pg.wait_for_selector("#mIn", timeout=10000); U_.pg.fill("#mIn", "استبدال"); U_.pg.click('#modal [data-mv="0"]'); W(U_.pg, 2500)
            done = modal_text(U_.pg)[:200]; clear_modals(U_.pg)
        fp_after = fingerprint(U_.pg)
        res("B20", bool(snap) and snap["ver"] == "1.2.0" and fp_after[0] == fp_at_snap[0], snapshot=snap, versions=[v_old, v_new], restore_result=done,
            data_equals_snapshot_state=fp_after[0] == fp_at_snap[0], counts_at_snapshot=fp_at_snap[1], counts_after=fp_after[1], counts_upgraded_before_restore=fp_upgraded[1])
        U_.close()
    if want("B21"):
        mid = os.environ.get("AR_MID", "")
        if not mid or not os.path.exists(mid + "/index.html"):
            R["B21"] = {"passed": False, "not_run": "AR_MID (1.3.2 build) not given"}; log("  - B21 not run: AR_MID missing")
        else:
            import shutil
            if not os.path.exists(SITE + "/app2mid"): shutil.copytree(mid, SITE + "/app2mid")
            BASE2MID = BASE2.replace("/app2/", "/app2mid/")
            ids = lambda pg: ev(pg, "async()=>({kids:ARST.Repo.childList(true).map(c=>c.name).sort(),sess:(await ARST.Repo.sessions({includeDeleted:true})).map(s=>s.id).sort()})")
            Q = Device(pw, "p2-Q", mobile=False); boot(Q.pg, BASE2OLD); steps = {"1.2.0": ev(Q.pg, "ARST.APP.version")}
            import_file(Q.pg, utp_file("p2-b21.utp.json", [("ar:p2:r0501", "نور اختبار (وهمي)")])); apply_import(Q.pg)
            record(Q.pg, "ar:p2:r0501", resp=2, note="جلسة على 1.2.0 (وهمي)", date="2026-12-08", from_home=False); n1 = ids(Q.pg)
            boot(Q.pg, BASE2MID); steps["mid"] = ev(Q.pg, "ARST.APP.version"); n1b = ids(Q.pg)
            record(Q.pg, "ar:p2:r0501", resp=3, note="جلسة على 1.3.2 (وهمي)", date="2026-12-09", from_home=False); n2 = ids(Q.pg)
            bak_mid = download_backup(Q.pg, "p2-b21-made-by-mid.arbak")
            boot(Q.pg, BASE2); steps["new"] = ev(Q.pg, "ARST.APP.version"); n3 = ids(Q.pg)
            bak_new = download_backup(Q.pg, "p2-b21-after-chain.arbak"); fpQ = fingerprint(Q.pg)
            Q2 = Device(pw, "p2-Q2", mobile=False); boot(Q2.pg, BASE2); r1 = restore(Q2.pg, bak_mid, "merge"); n4 = ids(Q2.pg); Q2.close()
            Q3 = Device(pw, "p2-Q3", mobile=False); boot(Q3.pg, BASE2); r2 = restore(Q3.pg, bak_new, "merge"); fpQ3 = fingerprint(Q3.pg); Q3.close()
            sub = lambda a, b: set(a["kids"]) <= set(b["kids"]) and set(a["sess"]) <= set(b["sess"])
            res("B21", sub(n1, n1b) and sub(n2, n3) and len(n2["sess"]) > len(n1["sess"]) and r1["choice"] and n4 == n2 and r2["choice"] and fpQ3[0] == fpQ[0],
                versions=steps, survived_120_to_mid=sub(n1, n1b), survived_mid_to_new=sub(n2, n3), mid_backup_restored_equal=n4 == n2,
                after_chain_same_fingerprint=fpQ3[0] == fpQ[0], sessions=[len(n1["sess"]), len(n2["sess"]), len(n3["sess"])], refused=[(r1["refused"] or "")[:150], (r2["refused"] or "")[:150]])
            Q.close()

    # ---------- App1 plan files (.arplan) with missing / empty hash ----------
    src = json.load(open(DATA + "/gen/app1-plans-nolegacy.arplan", encoding="utf-8")); inner = arcrypt.dec(src["payload"], PW_APP1)
    def arplan(name, mutate):
        x = copy.deepcopy(inner); mutate(x); out = dict(src); out["payload"] = arcrypt.enc(x, PW_APP1); return write(name, out)
    def plan_case(k, path, needle_warn, gated):
        K = Device(pw, "p2-" + k, mobile=False); boot(K.pg, BASE2)
        rows = import_file(K.pg, path, PW_APP1); txt = ev(K.pg, "()=>document.querySelector('#view').innerText")
        warn = needle_warn in txt; box = ev(K.pg, "!!document.querySelector('#impForce')")
        blocked = None
        if box:
            K.pg.click("[data-a=impApply]"); W(K.pg, 800); blocked = not ev(K.pg, "!!document.querySelector('.ok-card')")
        res(k, warn and (box == gated) and (blocked if gated else True), warning_shown=warn, checkbox=box, apply_blocked_without_tick=blocked,
            integrity_state=ev(K.pg, "ARST.UI.imp&&ARST.UI.imp.res.integrity"))
        K.close()
    if want("I1"): plan_case("I1", arplan("p2-I1-nohash.arplan", lambda x: x.pop("integrity", None)), "مالوش بصمة سلامة", True)
    if want("I2"): plan_case("I2", arplan("p2-I2-emptyhash.arplan", lambda x: x["integrity"].update(hash="")), "فاضية", True)
    if want("I3"): plan_case("I3", DATA + "/gen/app1-plans-nolegacy.arplan", "سلامة الملف مؤكدة", False)

    A.close(); B.close()

R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
keys = [k for k in R if k[:1] in "BIV" and isinstance(R[k], dict) and "passed" in R[k] and "not_run" not in R[k]]
R["summary"] = {"passed": sum(R[k]["passed"] for k in keys), "total": len(keys), "failed": [k for k in keys if not R[k]["passed"]],
                "not_run": [k for k in R if isinstance(R[k], dict) and "not_run" in R[k]]}
save_json("results-p2-backup.json", R); log("\nRESULT", R["summary"], "page errors:", len(R["page_errors"]))

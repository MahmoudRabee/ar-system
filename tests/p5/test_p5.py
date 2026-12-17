"""Phase 5 — several specialists and Live Sync (expectations: tests/expectations/p5.md, frozen before this file ran).
The sheet is the archived Code.gs (unmodified) in the local Apps Script emulator. Fake data only.
Writes OUT/results-p5.json. Usage: AR_LAB=<run> python3 -B test_p5.py [S1 S2 ...]"""
import os, sys, json, time, traceback, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lab", "harness"))
from lab import *
from playwright.sync_api import sync_playwright

ONLY = set(a for a in sys.argv[1:] if a[:1] == "S")
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "build": BASE2}
G = OUT + "/p5"; os.makedirs(G, exist_ok=True)
def want(k): return not ONLY or k in ONLY
def res(k, passed, **info):
    R[k] = dict(passed=bool(passed), **info); log(("  ✓ " if passed else "  ✗ ") + k, json.dumps(info, ensure_ascii=False)[:500]); save_json("results-p5.json", R)
def guard(k, fn):
    if not want(k): return
    try: fn()
    except Exception as e:
        R[k] = {"passed": False, "error": repr(e)[:400], "trace": traceback.format_exc()[-1500:]}; log("  ✗ " + k, "ERROR", repr(e)[:300]); save_json("results-p5.json", R)
def boot(pg, url):
    pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 500); clear_modals(pg)
def btn_with(pg, word):
    btns = ev(pg, "()=>[...document.querySelectorAll('#modal:not([hidden]) [data-mv]')].map(b=>b.innerText)")
    i = next((j for j, t in enumerate(btns) if word in t), None)
    if i is None: raise AssertionError("no button «%s» in %s" % (word, btns))
    modal_btn(pg, i); return btns
def utp(name, kids):
    p = G + "/" + name
    json.dump([{"schema": "ar.utp", "schemaVersion": 1, "id": "p5-plan-" + k.split(":")[-1], "version": 1, "domain": "generic", "title": "خطة المرحلة 5 (وهمي)",
                "child": {"id": k, "name": n, "dob": "2019-04-04", "sex": "m"}, "goals": [{"id": "g1", "term": "long", "text": "هدف (وهمي)"}],
                "activities": [{"id": "a1", "title": "نشاط (وهمي)", "goalIds": ["g1"]}]} for k, n in kids], open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return p
def set_name(pg, name):
    go(pg, "#/settings", 700); pg.fill("#sSpec", name); pg.click('[data-a="saveSettings"]'); W(pg, 700)
def add_staff(pg, name, role="specialist"):
    go(pg, "#/settings", 700); pg.fill("#stName", name); pg.select_option("#stRole", role); pg.click('[data-a="staffAdd"]'); W(pg, 700)
def use_staff(pg, name):
    # window.ARST does not export Staff: read the same meta record Staff uses, with Staff.live()'s filter (not switched off)
    sid = ev(pg, "n=>{const v=ARST.Meta.get('staff',{});const x=(v.list||[]).find(s=>!s.off&&s.name===n);return x&&x.id}", name)
    cur = lambda: ev(pg, "()=>ARST.Meta.get('staff',{}).cur||''")
    if not sid: raise RuntimeError("use_staff: no active specialist named " + name)
    if cur() != sid:   # the staff card shows «اختيار» only for specialists who are not already the current one
        go(pg, "#/settings", 700); pg.click(f'[data-a="staffCur"][data-id="{sid}"]'); W(pg, 600)
    if cur() != sid: raise RuntimeError("use_staff: current specialist did not switch to " + name)
    return sid
def sess(pg, cid, note, date=None): return record(pg, cid, resp=2, note=note, date=date, from_home=False)
def sid_by_note(pg, note): return ev(pg, "async n=>{const s=(await ARST.Repo.sessions({includeDeleted:true})).find(x=>x.notes===n);return s&&s.id}", note)
def get(pg, sid): return ev(pg, "async id=>{const s=await ARST.Repo.session(id);return {by:s.by||null,editedBy:s.editedBy||null,reviewedBy:s.reviewedBy||null,rev:s._rev,notes:s.notes}}", sid)
def srow(sid):
    r = [x for x in sheet("الجلسات") if x["معرف الجلسة"] == sid]; return r[0] if r else None
def backup(pg, name):
    go(pg, "#/backup", 600)
    with pg.expect_download() as d: pg.click('[data-a="downloadBackup"]')
    p = G + "/" + name; d.value.save_as(p); W(pg, 300); clear_modals(pg); return p
def restore_merge(pg, path):
    go(pg, "#/backup", 600); pg.set_input_files("#rstFile", path); W(pg, 900)
    for _ in range(40):
        if modal_open(pg): break
        W(pg, 250)
    modal_btn(pg, 0); W(pg, 2500); clear_modals(pg)
def sync_label(pg, sid):
    go(pg, "#/session/view/" + sid, 900); return pg.inner_text(".syncs") if ev(pg, "!!document.querySelector('.syncs')") else ""

SP1, SP2, SUP = "أخصائية أولى (وهمي)", "أخصائي تاني (وهمي)", "مشرفة (وهمي)"
K1 = ("ar:p5:s0001", "ياسين المرحلة 5 (وهمي)"); K2 = ("ar:p5:s0002", "سلمى المرحلة 5 (وهمي)")

with sync_playwright() as pw:
    serve(); gas_start(); admin("reset")
    code1 = admin("pair", form={"specialist": SP1, "centerId": "nextstep"})["code"]
    code2 = admin("pair", form={"specialist": SP2, "centerId": "nextstep"})["code"]
    A = Device(pw, "p5-A", mobile=False); pa = A.pg; boot(pa, BASE2)
    R["version"] = ev(pa, "ARST.APP.version")
    import_file(pa, utp("p5.utp.json", [K1, K2])); apply_import(pa)

    def s1():
        set_name(pa, SP1); add_staff(pa, SUP, "supervisor"); use_staff(pa, SP1)
        sess(pa, K1[0], "S1 من الأولى (وهمي)", "2026-12-01")
        add_staff(pa, SP2, "specialist")                    # adding makes the new one current
        sess(pa, K1[0], "S1 من التاني (وهمي)", "2026-12-02")
        a = get(pa, sid_by_note(pa, "S1 من الأولى (وهمي)")); b = get(pa, sid_by_note(pa, "S1 من التاني (وهمي)"))
        au = ev(pa, "async()=>(await ARST.DB.getAll('audit')).filter(x=>x.entity==='session'&&x.action==='create').map(x=>x.by&&x.by.name)")
        res("S1", a["by"]["name"] == SP1 and b["by"]["name"] == SP2 and SP1 in au and SP2 in au, first=a, second=b, audit_create_by=au)
    guard("S1", s1)

    def s2():
        use_staff(pa, SP2); sid = sid_by_note(pa, "S1 من الأولى (وهمي)")
        go(pa, "#/session/edit/" + sid, 800); clear_modals(pa); banner = ev(pa, "()=>(document.querySelector('.bn.warn')||{}).innerText||''")
        pa.fill('[data-f="notes"]:not([data-alt])', "S1 من الأولى (وهمي) — عدّلها التاني"); pa.click("#saveBtn"); W(pa, 600); clear_modals(pa); pa.wait_for_function("()=>!ARST.UI.form", timeout=15000)
        x = get(pa, sid); go(pa, "#/session/view/" + sid, 800); hist = ev(pa, "()=>[...document.querySelectorAll('.hist')].map(h=>h.innerText)")
        res("S2", SP1 in banner and x["by"]["name"] == SP1 and x["editedBy"] and x["editedBy"]["name"] == SP2 and x["editedBy"].get("at") and any(SP1 in h for h in hist) and any(SP2 in h for h in hist),
            banner=banner[:200], session=x, history=hist)
    guard("S2", s2)

    def s3():
        sid = sid_by_note(pa, "S1 من الأولى (وهمي) — عدّلها التاني")
        use_staff(pa, SP1); go(pa, "#/session/view/" + sid, 800); spec_sees = ev(pa, "!!document.querySelector('[data-a=reviewSession]')")
        use_staff(pa, SUP); go(pa, "#/session/view/" + sid, 800); sup_sees = ev(pa, "!!document.querySelector('[data-a=reviewSession]')")
        pa.click('[data-a="reviewSession"]'); W(pa, 900); x = get(pa, sid)
        who = pa.inner_text(".card.who") if ev(pa, "!!document.querySelector('.card.who')") else ""
        go(pa, "#/child/" + urllib.parse.quote(K1[0], safe="") + "/sessions", 800); card = ev(pa, "id=>{const a=document.querySelector('a.sess[href*=\"'+encodeURIComponent(id)+'\"]');return a?a.innerText:''}", sid)
        res("S3", not spec_sees and sup_sees and x["reviewedBy"] and x["reviewedBy"]["name"] == SUP and "راجعها" in who and "اتراجعت" in card,
            specialist_sees_button=spec_sees, supervisor_sees_button=sup_sees, reviewed=x["reviewedBy"], card=card[:200])
    guard("S3", s3)

    def s4():
        O = Device(pw, "p5-O", mobile=False); q = O.pg; boot(q, BASE2OLD)
        set_name(q, "اسم جهاز قديم (وهمي)")
        import_file(q, utp("p5-old.utp.json", [("ar:p5:o0001", "قديم المرحلة 5 (وهمي)")])); apply_import(q)
        for i in range(2): sess(q, "ar:p5:o0001", "جلسة 1.2.0 رقم %d (وهمي)" % (i + 1), "2026-11-0%d" % (i + 1))
        import_file(q, DATA + "/gen/app1-plans-legacy.arplan", "Test-Pass-2026")
        if ev(q, "!!document.querySelector('.imp-leg')"):   # 1.2.0 imports legacy sessions without a box; later versions ask
            for el in q.locator(".imp-leg").all():
                if not el.is_checked(): el.click(); W(q, 100)
        apply_import(q)
        boot(q, BASE2)   # in-place upgrade on the same profile
        before = ev(q, "async()=>(await ARST.Repo.sessions()).map(s=>({id:s.id,by:s.by||null,legacy:!!(s.source&&s.source.type==='ar-assessment-legacy')}))")
        sid = sid_by_note(q, "جلسة 1.2.0 رقم 1 (وهمي)"); edit_session(q, sid, "جلسة 1.2.0 رقم 1 (وهمي) — اتعدّلت بعد التحديث"); after_edit = get(q, sid)
        go(q, "#/settings", 800); card = q.inner_text("#staffCard"); q.click('[data-a="claimOld"]'); W(q, 600); dlg = modal_text(q); btn_with(q, "رجوع"); W(q, 400)
        still = ev(q, "async()=>(await ARST.Repo.sessions()).filter(s=>s.by).length")
        go(q, "#/settings", 800); q.click('[data-a="claimOld"]'); W(q, 600); btn_with(q, "دي كلها جلساتي"); W(q, 1500)
        after = ev(q, "async()=>(await ARST.Repo.sessions()).map(s=>({id:s.id,by:s.by||null,legacy:!!(s.source&&s.source.type==='ar-assessment-legacy')}))")
        notes = ev(q, "async()=>(await ARST.DB.getAll('audit')).filter(a=>a.p&&String(a.p.note).includes('نسب الجلسة دي لنفسه')).length")
        snaps = ev(q, "async()=>(await ARST.DB.getAll('snapshots')).map(s=>s.reason)")
        O.close()
        nonleg = [x for x in after if not x["legacy"]]; leg = [x for x in after if x["legacy"]]
        res("S4", all(x["by"] is None for x in before) and after_edit["by"] is None and after_edit["editedBy"] and still == 0 and "من غير اسم أخصائي" in card
            and all(x["by"] and x["by"].get("claimedAt") for x in nonleg) and all(x["by"] is None for x in leg) and leg and notes == len(nonleg)
            and "قبل نسب جلسات قديمة لأخصائي" in snaps,
            sessions_before=len(before), legacy=len(leg), claimed=len(nonleg), after_edit=after_edit, dialog=dlg[:300], audit_notes=notes)
    guard("S4", s4)

    def s5():
        use_staff(pa, SP1); pair(pa, code1); wait_sync(pa, 60000)
        sid1 = sid_by_note(pa, "S1 من الأولى (وهمي) — عدّلها التاني"); sid2 = sid_by_note(pa, "S1 من التاني (وهمي)")
        r1, r2 = srow(sid1), srow(sid2)
        use_staff(pa, SP2); edit_session(pa, sid1, "S5 تعديل والحالي التاني (وهمي)"); wait_sync(pa, 60000); r1b = srow(sid1)
        use_staff(pa, SP1); set_name(pa, SP1 + " — اسم جديد")       # renames the current specialist (same id); sessions keep the name they were recorded with
        renamed = ev(pa, "()=>{const v=ARST.Meta.get('staff',{});const c=(v.list||[]).find(s=>s.id===v.cur&&!s.off);return c?c.name:null}")   # same rule as Staff.current()
        edit_session(pa, sid1, "S5 بعد تغيير اسم الجهاز (وهمي)"); wait_sync(pa, 60000); r1c = srow(sid1)
        set_name(pa, SP1); use_staff(pa, SP1)
        res("S5", r1 and r1["الأخصائي"] == SP1 and r2 and r2["الأخصائي"] == SP2 and r1b["الأخصائي"] == SP1 and r1c["الأخصائي"] == SP1 and int(r1c["الإصدار"]) > int(r1["الإصدار"]),
            sheet_s1=[r1 and r1["الأخصائي"], r1b and r1b["الأخصائي"], r1c and r1c["الأخصائي"]], sheet_s2=r2 and r2["الأخصائي"], revs=[r1 and r1["الإصدار"], r1c and r1c["الإصدار"]], current_after_rename=renamed)
    guard("S5", s5)

    def s6():
        B = Device(pw, "p5-B", mobile=False); pb = B.pg; boot(pb, BASE2); set_name(pb, SP2); pair(pb, code2)
        sess(pa, K2[0], "S6 أصل الجلسة على A (وهمي)", "2026-12-05"); wait_sync(pa, 60000); sid = sid_by_note(pa, "S6 أصل الجلسة على A (وهمي)")
        restore_merge(pb, backup(pa, "p5-A.arbak")); wait_sync(pb, 60000)
        flagged_after_merge = [a["id"] for a in ev(pb, "()=>ARST.Sync.diverged()")]
        edit_session(pb, sid, "S6 تعديل B (وهمي)"); wait_sync(pb, 60000); rB = srow(sid)
        edit_session(pa, sid, "S6 تعديل A (وهمي)"); wait_sync(pa, 60000); rA = srow(sid)
        label = sync_label(pa, sid)
        has_btn = ev(pa, "!!document.querySelector('[data-a=syncForce]')")
        pa.click('[data-a="syncForce"]'); W(pa, 500); btn_with(pa, "ابعت نسختي"); W(pa, 800); wait_sync(pa, 60000)
        rF = srow(sid); xa = get(pa, sid); label2 = sync_label(pa, sid)
        note = ev(pa, "async id=>(await ARST.DB.getAll('audit')).filter(a=>a.entityId===id&&a.p&&String(a.p.note).includes('كأحدث')).length", sid)
        B.close()
        res("S6", sid not in flagged_after_merge and rB["الإصدار"] in (2, "2") and rB["ملاحظة الجلسة"] == "S6 تعديل B (وهمي)" and rB["الأخصائي"] == SP1
            and rA["ملاحظة الجلسة"] == "S6 تعديل B (وهمي)" and "نسخة تانية" in label and has_btn and int(rF["الإصدار"]) == 3 and rF["ملاحظة الجلسة"] == "S6 تعديل A (وهمي)"
            and rF["الأخصائي"] == SP1 and "وصلت للمشرف" in label2 and note == 1,
            flagged_after_merge=flagged_after_merge, sheet_after_B=[rB["الإصدار"], rB["ملاحظة الجلسة"], rB["الأخصائي"]], sheet_after_A=[rA["الإصدار"], rA["ملاحظة الجلسة"]],
            label_after_A=label[:200], sheet_after_force=[rF["الإصدار"], rF["ملاحظة الجلسة"], rF["الأخصائي"]], label_after_force=label2[:120], audit_note=note, author_local=xa["by"])
    guard("S6", s6)

    def s7():
        n0 = len(sheet("الجلسات")); A.set_offline(True); W(pa, 300)
        for i in range(2): sess(pa, K2[0], "S7 من غير نت %d (وهمي)" % (i + 1), "2026-12-1%d" % i)
        A.set_offline(False); wait_sync(pa, 120000)
        ev(pa, "()=>Promise.all([ARST.Sync.run(true),ARST.Sync.run(true)])"); W(pa, 1500); wait_sync(pa, 60000)
        rows = sheet("الجلسات"); ids = [x["معرف الجلسة"] for x in rows]
        mine = [x for x in rows if str(x.get("ملاحظة الجلسة", "")).startswith("S7 من غير نت")]
        res("S7", len(mine) == 2 and len(ids) == len(set(ids)), new_rows=len(rows) - n0, s7_rows=len(mine), duplicates=len(ids) - len(set(ids)))
    guard("S7", s7)

    def s8():
        bak = backup(pa, "p5-for-120.arbak")
        O = Device(pw, "p5-O2", mobile=False); q = O.pg; boot(q, BASE2OLD); restore_merge(q, bak)
        sid = sid_by_note(q, "S5 بعد تغيير اسم الجهاز (وهمي)") or sid_by_note(pa, "S5 بعد تغيير اسم الجهاز (وهمي)")
        edit_session(q, sid, "S8 اتعدّلت على 1.2.0 (وهمي)"); bak2 = backup(q, "p5-from-120.arbak"); O.close()
        N = Device(pw, "p5-N", mobile=False); q = N.pg; boot(q, BASE2); restore_merge(q, bak2)
        x = get(q, sid); auditby = ev(q, "async()=>(await ARST.DB.getAll('audit')).filter(a=>a.by).length"); N.close()
        res("S8", x["notes"] == "S8 اتعدّلت على 1.2.0 (وهمي)" and x["by"] and x["by"]["name"] == SP1 and x["reviewedBy"] and x["reviewedBy"]["name"] == SUP and auditby > 0,
            session=x, audit_with_actor=auditby)
    guard("S8", s8)

    A.close()
gas_stop()
R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
keys = [k for k in R if k[:1] == "S" and isinstance(R[k], dict) and "passed" in R[k]]
R["summary"] = {"passed": sum(R[k]["passed"] for k in keys), "total": len(keys), "failed": [k for k in keys if not R[k]["passed"]]}
save_json("results-p5.json", R); log("\nRESULT", R["summary"], "page errors:", len(R["page_errors"]))

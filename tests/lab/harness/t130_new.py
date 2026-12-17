"""1.3.0 — اختبارات الحالات الجديدة (ت-أ وت-هـ وحماية العرض): التشابه الضعيف، التكرار جوه الملف، التوأم، رقم الملف المختصر،
   الإضافة باليد مع «افتح ملف …»، البحث بأي كتابة، قائمة مراجعة التكرار، والأسماء اللي فيها رموز HTML. بيانات وهمية بس."""
import json, time, traceback, urllib.parse
from lab130x import *
from playwright.sync_api import sync_playwright

R = {"started": time.strftime("%Y-%m-%d %H:%M:%S")}
G1 = LAB + "/data/gen130"; PW1 = "Test-Pass-2026"
def step(key, fn):
    log(f"\n[{key}]")
    try:
        R[key] = fn(); log(json.dumps(R[key], ensure_ascii=False)[:1400])
    except Exception as e:
        R[key] = {"error": repr(e)[:400], "trace": traceback.format_exc()[-1800:]}; log("ERROR", R[key]["error"]); log(R[key]["trace"])
    save_json("results-130-new.json", R)
def rows_short(rv, keys=("name", "id", "match", "tier", "why", "tag", "dupOf", "childAction", "planState", "planAction")):
    return [{k: x[k] for k in keys} for x in rv["rows"]]
def home_cards(pg, q=""):
    go(pg, "#/", 500); pg.fill("#homeQ", q); pg.dispatch_event("#homeQ", "input"); W(pg, 350)
    out = ev(pg, "()=>[...document.querySelectorAll('#kids .kid')].map(k=>{const b=k.querySelector('.kid-t b');const c=b&&b.querySelector('.kcode');return {name:b?b.childNodes[0].textContent.trim():'',code:c?c.textContent:''}})")
    pg.fill("#homeQ", ""); pg.dispatch_event("#homeQ", "input"); W(pg, 150); return out

serve()
with sync_playwright() as p:
    D = Device(p, "n-dev"); pg = D.pg; boot2(pg)
    import_file(pg, GEN + "/roster-main.csv"); apply_import(pg)

    def n13():
        s0 = state(pg); i0 = ids_state(pg)
        r = try_import(pg, G1 + "/roster130-weak.csv"); rv = r["review"]
        a = apply_import(pg)
        return {"rows": rows_short(rv), "header": rv["count"], "skipped_line": rv["skippedLine"], "summary": a["summary"], "card_has_skipped": "اتخطّى: 3" in a["text"],
                **{k: v for k, v in unchanged(s0, state(pg)).items() if k == "fingerprint_same"}, "ids": ids_ok(i0, ids_state(pg))}
    step("N13_weak_default_skip", n13)

    def i7():
        rv = None
        d2 = Device(p, "n-twins"); boot2(d2.pg); r = try_import(d2.pg, GEN + "/roster-main.csv"); rv = r["review"]
        twins = [x for x in rv["rows"] if "محمود" in x["name"]]
        apply_import(d2.pg); go(d2.pg, "#/dups", 600); dl = d2.pg.inner_text("#view")
        d2.close()
        return {"twins_rows": [{k: x[k] for k in ("name", "match", "dupOf", "tag", "childAction")} for x in twins], "twins_in_dups_list": ("سارة" in dl or "سلمى" in dl), "dups_header": dl[:120]}
    step("I7_twins", i7)

    def n14():
        d2 = Device(p, "n-infile"); boot2(d2.pg)
        r = try_import(d2.pg, G1 + "/roster130-infile-ids.csv"); rv = r["review"]; a = apply_import(d2.pg)
        out = {"rows": rows_short(rv), "header": rv["count"], "summary": a["summary"], "children": [c["name"] for c in children(d2.pg)]}
        d2.close(); return out
    step("N14_infile_ids", n14)

    def i5():
        """التكرار جوه ملف التطبيق الأول على جهاز فاضي: الافتراضي، وبعدين القرار الصريح «نفس الطفل»"""
        d2 = Device(p, "n-i5"); boot2(d2.pg)
        r = try_import(d2.pg, GEN + "/app1-plans-nolegacy.arplan", PW1); rv = r["review"]
        a = apply_import(d2.pg); kids_default = [(c["name"], c["id"], c["aliases"]) for c in children(d2.pg)]
        d2.close()
        d3 = Device(p, "n-i5b"); boot2(d3.pg)
        r = try_import(d3.pg, GEN + "/app1-plans-nolegacy.arplan", PW1); rv3 = r["review"]
        j = [i for i, x in enumerate(rv3["rows"]) if x["dupOf"] is not None][0]; set_row(d3.pg, j, child="row:%d" % rv3["rows"][j]["dupOf"])
        after = review130(d3.pg)["rows"][j]; a3 = apply_import(d3.pg)
        kids3 = [(c["name"], c["id"], c["aliases"]) for c in children(d3.pg)]
        y = [c for c in children(d3.pg) if "يوسف" in c["name"]][0]; py = plan_of(d3.pg, y["id"])
        d3.close()
        return {"default_rows": rows_short(rv), "default_summary": a["summary"], "children_default": kids_default,
                "explicit_row": {k: after[k] for k in ("childAction", "planState", "planAction")}, "explicit_summary": a3["summary"], "children_explicit": kids3,
                "yusuf_plan_after_explicit": py}
    step("I5_infile_app1", i5)

    def n20_n19_n22():
        """الإضافة باليد لاسم شبه موجود: «افتح ملف» بتفتح الموجود ومش بتعمل طفل؛ و«إضافة طفل جديد برضه» بتعمل طفل، وبعدها رقم الملف بيظهر جنب الاسمين بس"""
        out = {}; n0 = counts(pg)["children"]
        go(pg, "#/childform/new", 700); pg.fill("#cfName", "يوسف عبدالله (وهمي)"); pg.fill("#cfDob", "2019-05-10"); pg.click('[data-a="saveChild"]'); W(pg, 700)
        out["modal_text"] = modal_text(pg)[:700]; out["buttons"] = modal_buttons(pg)
        modal_click(pg, "افتح ملف"); W(pg, 700)
        out["after_open"] = {"hash": ev(pg, "location.hash"), "children": counts(pg)["children"], "children_before": n0}
        cases = {}
        for nm, dob in (("مريم أحمد (وهمي)", ""), ("مريم احمد (وهمي)", "2020-01-01"), ("عمر خالد (وهمي)", "2018-03-15"), ("يوسف عبد اللة (وهمي)", ""), ("يوسف  عبد الله (وهمي)", ""),
                        ("يوسف عبد الله محمد (وهمي)", "2019-05-10"), ("سلمى محمود (وهمي)", "2019-09-01"), ("سلمي محمود (وهمي)", "2019-09-01"), ("ريم ابراهيم (وهمي)", "2019-02-02")):
            go(pg, "#/childform/new", 700); pg.fill("#cfName", nm)
            if dob: pg.fill("#cfDob", dob)
            pg.click('[data-a="saveChild"]'); W(pg, 700)
            w = modal_open(pg); cases[nm] = {"warning": w, "buttons": modal_buttons(pg) if w else [], "text": modal_text(pg)[:300] if w else ""}
            if w: modal_click(pg, "رجوع"); W(pg, 300)
            else:
                cid = ev(pg, "n=>ARST.Repo.childList().filter(c=>c.name===n).map(c=>c.id)", nm); cases[nm]["created"] = cid
                for c_ in cid: ev(pg, "async id=>{await ARST.Repo.setDeleted('children',id,true,'child');await ARST.Repo.reload()}", c_)
        out["manual_cases"] = cases
        out["children_after_cases"] = counts(pg)["children"]
        # «إضافة طفل جديد برضه» = قرار صريح
        go(pg, "#/childform/new", 700); pg.fill("#cfName", "يوسف عبدالله (وهمي)"); pg.fill("#cfDob", "2019-05-10"); pg.click('[data-a="saveChild"]'); W(pg, 700)
        modal_click(pg, "إضافة طفل جديد برضه"); W(pg, 900)
        dup = [c for c in children(pg) if c["name"] == "يوسف عبدالله (وهمي)"]
        out["explicit_add"] = {"created": [c["id"] for c in dup], "children": counts(pg)["children"]}
        # N19: رقم الملف المختصر جنب الاسمين المتشابهين بس، وبنفس شكل الشيت (Sync.code)
        cards = home_cards(pg)
        out["home_cards"] = cards
        out["codes_shown_for"] = [c["name"] for c in cards if c["code"]]
        out["codes_match_sync"] = ev(pg, "()=>ARST.Repo.childList().every(c=>ARST.U.shortCode(c.id)===ARST.Sync.code(c.id))")
        out["code_equality_extra"] = ev(pg, "()=>['ar:nextstep:r0001','ar:mustafa:e8a28ec2b59c9acd','ch-1a2b3c4d','ar:Test-X:abc_def-12','weird id','','ar:x:'].map(i=>[i,ARST.U.shortCode(i),ARST.Sync.code(i)])")
        # N22: قائمة مراجعة التكرار
        fp0 = fingerprint(pg)[0]
        go(pg, "#/dups", 700); out["dups_text"] = pg.inner_text("#view")[:900]; out["dups_pairs"] = ev(pg, "()=>ARST.Dups.pairs().map(p=>[p.a.name,p.b.name,p.tier])")
        go(pg, "#/more", 500); out["more_has_dups"] = "مراجعة احتمالات التكرار" in pg.inner_text("#view")
        out["dups_view_changed_nothing"] = fingerprint(pg)[0] == fp0
        y = [c for c in children(pg) if c["name"] == "يوسف عبد الله (وهمي)"][0]
        go(pg, "#/child/" + urllib.parse.quote(y["id"], safe=""), 600); out["child_page_head"] = pg.inner_text(".ch-t h1")
        return out
    step("N20_N19_N22_manual_code_dups", n20_n19_n22)

    def n21():
        res = {}
        for q in ["يوسف عبدالله", "يوسف عبد الله", "عبد اللة", "مريم احمد", "مريم أحمد", "عمر خالد", "ساره", "سلمي", "نور حسن", "R0001", "te-r0008", "عبد"]:
            res[q] = [c["name"] for c in home_cards(pg, q)]
        return res
    step("N21_search_any_spelling", n21)

    def n23():
        d2 = Device(p, "n-xss"); q = d2.pg; boot2(q)
        r = try_import(q, G1 + "/roster130-xss.csv"); rv = r["review"]
        rev = {"names": [x["name"] for x in rv["rows"]], "rows": rows_short(rv), "imgs_in_view": ev(q, "()=>document.querySelectorAll('#view img[onerror], #view b[onclick]').length")}
        for i, x in enumerate(rv["rows"]):
            if x["childAction"] == "skip": set_row(q, i, child="new")
        a = apply_import(q); out = {"review": rev, "summary": a["summary"]}
        pages = {}
        for h in ["#/", "#/dups", "#/master", "#/more", "#/records"] + ["#/child/" + urllib.parse.quote(c["id"], safe="") for c in children(q)]:
            go(q, h, 600); pages[h] = ev(q, "()=>({img:document.querySelectorAll('#view img[onerror],#view [onclick]').length,txt:document.querySelector('#view').innerText.includes('<img')})")
        go(q, "#/childform/new", 600); q.fill("#cfName", '<img src=x onerror="window.__xss=1">طفل (وهمي)'); q.fill("#cfDob", "2020-03-03"); q.click('[data-a="saveChild"]'); W(q, 700)
        pages["manual_add_modal"] = ev(q, "()=>({img:document.querySelectorAll('#modal img[onerror]').length,txt:document.querySelector('#modal').innerText.includes('<img')})")
        if modal_open(q): modal_click(q, "رجوع")
        y = children(q)[0]["id"]; go(q, "#/child/" + urllib.parse.quote(y, safe=""), 600)
        out.update({"pages": pages, "xss_flag": ev(q, "()=>window.__xss===undefined?null:window.__xss"), "page_errors": [e for e in ERRS if e[0] == "n-xss"]})
        d2.close(); return out
    step("N23_markup_in_names", n23)

    def notes():
        s = try_import(pg, G1 + "/roster130-notes.csv"); a = apply_import(pg)
        c = ev(pg, "async()=>{const c=ARST.Repo.children.get('ar:test:r0009');return c?{name:c.name,notes:c.notes}:null}")
        p_ = plan_of(pg, "ar:test:r0009")
        return {"summary": a["summary"], "child": c, "plan": p_}
    step("NOTES_column", notes)

    R["net"] = {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}; R["blocked"] = NET["blocked"][:20]
    R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["dialogs"] = [e for e in ERRS if e[1] == "dialog"]
    R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S"); save_json("results-130-new.json", R)
    D.close()
log("\nDONE", R["net"], len(R["page_errors"]))

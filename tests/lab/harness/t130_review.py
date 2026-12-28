"""1.3.0 — مراجعة الإصدارات الواردة من صفحة الطفل (القرار 6 و7) + فاصل القوائم العربي «؛» في CSV.
   المتوقع متجمّد في out/predictions-130-t7d.json قبل التعديل. بيانات وهمية بس، ومن غير ربط بالشيت."""
import json, time, os, urllib.parse
from lab130x import *
from mkdata import csv_text, rows_main, HEAD
from playwright.sync_api import sync_playwright
KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kitdata"); G7 = LAB + "/data/gen130"
X = '<img src=x onerror="window.__xss=1">'
yid = "ar:test:r0001"; nid = "ar:test:r0008"
def w(name, text):
    p = G7 + "/" + name; open(p, "w", encoding="utf-8-sig", newline="").write(text); return p
f_xss = w("roster130-xss-inbox.csv", csv_text([(yid, "يوسف عبد الله (وهمي)", "2019-05-10", "m", "goal", "short", "هدف " + X, "", ""),
                                              (yid, "يوسف عبد الله (وهمي)", "2019-05-10", "m", "activity", "", "نشاط " + X, "", ""),
                                              (yid, "يوسف عبد الله (وهمي)", "2019-05-10", "m", "recommendation", "", "توصية " + X, "", "")]))
f_asemi = w("roster130-arabic-semicolon.csv", csv_text(rows_main(), sep="؛"))
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "files": {"xss": f_xss, "arabic_semicolon": f_asemi}}

def S(k, fn):
    try: R[k] = fn()
    except Exception as e:
        import traceback; R[k] = {"error": repr(e)[:300], "trace": traceback.format_exc()[-1500:]}
    log(k, json.dumps(R[k], ensure_ascii=False)[:900])

def child_page(pg, cid): go(pg, "#/child/" + urllib.parse.quote(cid, safe="") + "/plan", 900)
def versions_box(pg): return ev(pg, """()=>{const d=document.getElementById('versions');if(!d)return null;
    return {open:d.open,inboxOpen:[...d.querySelectorAll('details.ver-c.inbox')].map(x=>x.open),summaries:[...d.querySelectorAll('details.ver-c > summary')].map(s=>s.textContent.trim()),
      text:d.innerText,top:Math.round(d.getBoundingClientRect().top)}}""")

serve()
with sync_playwright() as p:
    d = Device(p, "rv-1", mobile=False); pg = d.pg; boot2(pg); R["version"] = ev(pg, "ARST.APP.version")
    import_file(pg, GEN + "/roster-main.csv"); apply_import(pg)
    try_import(pg, KIT + "/4-Yusuf-smaller-plan-FAKE.csv"); apply_import(pg)
    try_import(pg, KIT + "/5-Noor-recommendations-only-FAKE.csv"); apply_import(pg)

    def moraga(cid):
        def f():
            child_page(pg, cid); h0 = ev(pg, "location.hash"); ev(pg, "window.scrollTo(0,0)")
            pg.click("[data-a=showVersions]"); W(pg, 1200)
            vb = versions_box(pg)
            return {"hash_before": h0, "hash_after": ev(pg, "location.hash"), "route": ev(pg, "ARST.UI.route"), "versions_open": vb and vb["open"],
                    "inbox_open": vb and vb["inboxOpen"], "summaries": vb and vb["summaries"], "versions_top_px": vb and vb["top"],
                    "button_label": ev(pg, "(()=>{const b=document.querySelector('[data-a=showVersions]');return b?b.textContent.trim():''})()"),
                    "visible": {t: (t in (vb or {}).get("text", "")) for t in ("هدف واحد بس", "نشاط واحد بس", "تمارين توازن في البيت 10 دقايق يوميًا", "تقليل الشاشات قبل النوم", "تنظيم حسي يسمح بالمشاركة في الأنشطة")}}
        return f
    S("V1_moraga_yusuf", moraga(yid))
    pg.screenshot(path=OUT + "/t130-review-yusuf.png")
    S("V2_moraga_noor", moraga(nid))
    pg.screenshot(path=OUT + "/t130-review-noor.png")

    def v3():
        """تأكيد تفعيل إصدار نور الوارد (توصيات بس): فيه التحذير؛ «إلغاء» = مفيش تغيير"""
        child_page(pg, nid); pg.click("[data-a=showVersions]"); W(pg, 600)
        b0 = plan_of(pg, nid); s0 = state(pg)
        btn = pg.locator("#versions [data-a=activatePlan]").first; btn.click(); W(pg, 700)
        txt = modal_text(pg); bts = modal_buttons(pg); modal_click(pg, "إلغاء"); W(pg, 500)
        return {"confirm": txt, "buttons": bts, "active_unchanged": plan_of(pg, nid) == b0, **unchanged(s0, state(pg))}
    S("V3_activate_recs_only_warns_then_cancel", v3)

    def v4():
        """تأكيد تفعيل إصدار يوسف السابق (فيه أنشطة): من غير سطر التحذير — ومن غير تفعيل برضه"""
        child_page(pg, yid); pg.click("[data-a=showVersions]"); W(pg, 600)
        vs = ev(pg, "()=>[...document.querySelectorAll('#versions .ver')].map(v=>v.innerText.replace(/\\s+/g,' ').trim())")
        ids = ev(pg, "async id=>(await ARST.Repo.planVersions(id)).map(v=>[v.rec.id,v.rec.status,v.plan.activities.length])", yid)
        target = [i for i, st, n in ids if st == "inbox" and n > 0][0]
        pg.click(f'#versions [data-a=activatePlan][data-id="{target}"]'); W(pg, 700)
        txt = modal_text(pg); modal_click(pg, "إلغاء"); W(pg, 400)
        return {"versions_rows": vs, "confirm": txt, "has_warning": "مفيهوش أنشطة" in txt}
    S("V4_activate_with_activities_no_warning", v4)

    def v5():
        s0 = state(pg); r = try_import(pg, f_xss); rv = r.get("review")
        rows = [(x["name"], x["planState"], x["planAction"]) for x in rv["rows"]] if rv else r
        a = apply_import(pg)["summary"] if rv else None
        child_page(pg, yid); pg.click("[data-a=showVersions]"); W(pg, 800)
        vb = versions_box(pg)
        return {"rows": rows, "summary": a, "xss_fired": ev(pg, "window.__xss===1"),
                "img_tags_in_versions": ev(pg, "document.querySelectorAll('#versions img').length"),
                "text_shown_literally": X in (vb or {}).get("text", "")}
    S("V5_xss_in_version_content", v5)
    R["page_errors_1"] = [e for e in ERRS if e[1] == "pageerror"]
    d.close()

    d2 = Device(p, "rv-asemi", mobile=False); q = d2.pg; boot2(q)
    def v6():
        r = try_import(q, f_asemi); rv = r.get("review")
        if not rv: return r
        rows = [(x["name"], x["tag"], x["childAction"], x["goals"], x["acts"]) for x in rv["rows"]]
        a = apply_import(q)["summary"]
        return {"rows": rows, "children": counts(q)["children"], "yusuf_plan": plan_of(q, yid), "noor_plan": plan_of(q, nid),
                "summary": a}
    S("V6_arabic_semicolon_csv", v6)
    d2.close()
    d3 = Device(p, "rv-comma", mobile=False); q3 = d3.pg; boot2(q3)
    def v7():
        import_file(q3, GEN + "/roster-main.csv"); apply_import(q3)
        return {"children": counts(q3)["children"], "yusuf_plan": plan_of(q3, yid), "noor_plan": plan_of(q3, nid)}
    S("V7_same_file_with_commas", v7)
    d3.close()
    d4 = Device(p, "rv-recsnew", mobile=False); q4 = d4.pg; boot2(q4)
    def v8():
        """طفل جديد جاي بتوصيات بس: صفحته من غير خطة فعّالة لازم تعرض التوصيات من غير ضغطات"""
        r = try_import(q4, G7 + "/roster130-recs-new-child.csv"); a = apply_import(q4)["summary"]
        cid = ev(q4, "ARST.Repo.childList()[0].id"); child_page(q4, cid)
        txt = q4.inner_text("#view"); recs = ["توصية للأسرة رقم 1", "توصية للأسرة رقم 2"]
        q4.screenshot(path=OUT + "/t130-review-new-child-recs.png", full_page=True)
        return {"summary": a, "active_plan": plan_of(q4, cid), "recs_visible_without_clicks": [x for x in recs if x in txt],
                "versions_open": ev(q4, "(()=>{const d=document.getElementById('versions');return d?d.open:null})()"),
                "inbox_content_open": ev(q4, "[...document.querySelectorAll('#versions details.ver-c.inbox')].map(x=>x.open)"),
                "hint": ev(q4, "(()=>{const p=[...document.querySelectorAll('#view p.muted')].find(x=>x.textContent.includes('خطة واردة'));return p?p.textContent.trim():''})()")}
    S("V8_new_child_recs_only_visible", v8)
    d4.close()
v6, v7 = R.get("V6_arabic_semicolon_csv", {}), R.get("V7_same_file_with_commas", {})
R["V6_equals_V7"] = {k: v6.get(k) == v7.get(k) for k in ("children", "yusuf_plan", "noor_plan")}
R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]
save_json("results-130-review.json", R); print(json.dumps(R, ensure_ascii=False, indent=1)[:3000])

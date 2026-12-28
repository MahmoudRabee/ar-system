"""1.3.2 — اختبارات القبول الجديدة: ق3 ق4 ق5 ق6 ق7 ق8 ق14 ق22 ق23 ق28 ق29 ق38.
   بيانات وهمية بس. المزامنة على المحاكي بس (نسخة المعمل من Code.gs). السكربت بيسجّل اللي حصل بس؛ الحكم من ملف التوقعات المقفول."""
import json, time, os, sys, urllib.parse, hashlib
from lab130x import *
from playwright.sync_api import sync_playwright
G = LAB + "/data/gen132"; os.makedirs(G, exist_ok=True)
KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kitdata"); G7 = LAB + "/data/gen130"
ONLY = set(a for a in sys.argv[1:] if a.startswith("Q"))
yid, nid, rid = "ar:test:r0001", "ar:test:r0008", "ar:test:r0051"
YNAME = "يوسف عبد الله (وهمي)"
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S %z"),
     "app_under_test_sha256": hashlib.sha256(open(SITE + "/app2/index.html", "rb").read()).hexdigest()}

def S(k, fn):
    if ONLY and k.split("_")[0] not in ONLY: return
    try: R[k] = fn()
    except Exception as e:
        import traceback; R[k] = {"error": repr(e)[:300], "trace": traceback.format_exc()[-1500:]}
    log(k, json.dumps(R[k], ensure_ascii=False)[:700])
    save_json("results-132-accept.json", R)

def wjson(name, obj):
    p = G + "/" + name; json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); return p
def wcsv(name, text):
    p = G + "/" + name; open(p, "w", encoding="utf-8-sig", newline="").write(text); return p

def rows(pg):
    return ev(pg, """()=>{const st=ARST.UI.imp;if(!st||!st.rows)return null;const cards=[...document.querySelectorAll('.card.imp')];const t=s=>s?s.textContent.replace(/\\s+/g,' ').trim():'';
      return st.rows.map((r,i)=>{const c=cards[i]||null;return {id:(r.it.child||{}).id||'',name:(r.it.child||{}).name||'',match:r.match,childAction:r.childAction,planState:r.planState,planAction:r.planAction,
        title:r.it.plan?r.it.plan.title:null,recs:r.it.plan?(r.it.plan.recommendations||[]).length:null,goals:r.it.plan?r.it.plan.goals.length:null,acts:r.it.plan?r.it.plan.activities.length:null,
        optVals:c?[...c.querySelectorAll('.imp-plan option')].map(o=>o.value):[],optLabels:c?[...c.querySelectorAll('.imp-plan option')].map(o=>o.textContent):[],
        warns:c?[...c.querySelectorAll('.bn.warn')].map(t):[]}})}""")
def versions(pg, cid):
    return ev(pg, """async id=>(await ARST.Repo.planVersions(id)).map(v=>({status:v.rec.status,title:v.plan.title,hash:v.plan.contentHash,goals:v.plan.goals.length,acts:v.plan.activities.length,
      recs:(v.plan.recommendations||[]).length,localRev:v.rec.localRev}))""", cid)
def summ(a): return {k: v for k, v in (a.get("summary") or {}).items() if k.startswith("plans") or k.startswith("children") or k in ("linked",)}
def fresh(p, name, mobile=False):
    d = Device(p, name, mobile=mobile); boot2(d.pg); return d
def child_page(pg, cid): go(pg, "#/child/" + urllib.parse.quote(cid, safe="") + "/plan", 900)
def activate_first_inbox(pg, cid):
    child_page(pg, cid)
    if ev(pg, "!!document.querySelector('[data-a=showVersions]')"): pg.click("[data-a=showVersions]"); W(pg, 600)
    pg.locator("#versions [data-a=activatePlan]").first.click(); W(pg, 700)
    txt = modal_text(pg); modal_click(pg, "نعم"); W(pg, 900)
    return txt
def force_row(pg, i, action):
    ev(pg, "([i,a])=>{const r=ARST.UI.imp.rows[i];r.planAction=a;r.planTouched=true}", [i, action])

serve()
with sync_playwright() as p:
    # ---------------------------------------------------------------- ق3: نفس الطفل مرتين في ملف UTP، والتانية أقل من الأولى ومش أقل من خطة الجهاز
    def q3():
        d = fresh(p, "a-q3"); pg = d.pg
        import_file(pg, GEN + "/roster-main.csv"); apply_import(pg)
        cur = plan_of(pg, yid)
        base = {"schema": "ar.utp", "schemaVersion": 1, "domain": "generic", "child": {"id": yid, "name": YNAME, "dob": "2019-05-10", "sex": "m"},
                "goals": [{"id": f"g{i}", "term": "short", "text": f"هدف وهمي {i}"} for i in range(1, cur["goals"] + 1)]}
        p1 = dict(base, id="q3-plan-1", title="خطة ق3 الأولى (وهمي)", activities=[{"id": f"a{i}", "title": f"نشاط وهمي {i}"} for i in range(1, cur["acts"] + 3)])
        p2 = dict(base, id="q3-plan-2", title="خطة ق3 التانية (وهمي)", activities=[{"id": f"b{i}", "title": f"نشاط وهمي تاني {i}"} for i in range(1, cur["acts"] + 2)])
        f = wjson("q3-same-child-twice.utp.json", [p1, p2])
        r = try_import(pg, f); rv = rows(pg); a = apply_import(pg)
        vs = versions(pg, yid); ap = plan_of(pg, yid)
        d.close()
        return {"device_plan_before": {"goals": cur["goals"], "acts": cur["acts"]}, "rows": [{k: x[k] for k in ("match", "childAction", "planState", "planAction", "acts")} for x in rv],
                "summary": summ(a), "active_after": {"title": ap["title"], "acts": ap["acts"]},
                "newest_two": [{k: v[k] for k in ("status", "title", "acts")} for v in vs[:2]], "versions_total": len(vs)}
    S("Q3_same_child_twice_utp", q3)

    # ---------------------------------------------------------------- ق4 (+ق6 الأساسي): CSV توصيات بس لطفل عنده خطة
    def q4():
        d = fresh(p, "a-q4"); pg = d.pg
        import_file(pg, GEN + "/roster-main.csv"); apply_import(pg)
        h0 = plan_of(pg, yid)["hash"]; n0 = len(versions(pg, yid))
        try_import(pg, G7 + "/roster130-yusuf-recs-only.csv"); rv = rows(pg)
        pg.screenshot(path=OUT + "/q4-recs-only-review.png", full_page=True)
        a = apply_import(pg); vs = versions(pg, yid)
        try_import(pg, G7 + "/roster130-yusuf-recs-only.csv"); a2 = apply_import(pg); n2 = len(versions(pg, yid))
        d.close()
        return {"row": {k: rv[0][k] for k in ("childAction", "planState", "planAction", "title", "optVals", "optLabels", "warns")}, "summary": summ(a),
                "active_unchanged": plan_of_hash_same(h0, vs), "new_version": {k: vs[0][k] for k in ("status", "title", "recs")}, "versions_added": len(vs) - n0,
                "again_summary": summ(a2), "again_versions_added": n2 - len(vs)}
    def plan_of_hash_same(h0, vs):
        act = [v for v in vs if v["status"] == "active"]
        return len(act) == 1 and act[0]["hash"] == h0
    S("Q4_csv_recs_only_existing_child", q4)

    # ---------------------------------------------------------------- ق5: CSV توصيات بس لطفل جديد
    def q5():
        d = fresh(p, "a-q5"); pg = d.pg
        try_import(pg, G7 + "/roster130-recs-new-child.csv"); rv = rows(pg); a = apply_import(pg)
        out = {"row": {k: rv[0][k] for k in ("childAction", "planState", "planAction", "title", "optVals", "optLabels")}, "summary": summ(a),
               "children": [c["name"] for c in children(pg)], "active_plan": plan_of(pg, rid), "versions": [{k: v[k] for k in ("status", "title", "recs")} for v in versions(pg, rid)]}
        d.close(); return out
    S("Q5_csv_recs_only_new_child", q5)

    # ---------------------------------------------------------------- ق6: «تفعيل» مفروض على صف توصيات بس (زي اختيار قديم)
    def q6():
        out = {}
        d = fresh(p, "a-q6"); pg = d.pg
        import_file(pg, GEN + "/roster-main.csv"); apply_import(pg)
        h0 = plan_of(pg, yid)["hash"]
        try_import(pg, G7 + "/roster130-yusuf-recs-only.csv"); force_row(pg, 0, "activate")
        out["existing_forced_row"] = {k: rows(pg)[0][k] for k in ("planState", "planAction")}
        a = apply_import(pg); vs = versions(pg, yid)
        out["existing"] = {"summary": summ(a), "active_unchanged": plan_of_hash_same(h0, vs), "newest": {k: vs[0][k] for k in ("status", "title")}}
        d.close()
        d = fresh(p, "a-q6b"); pg = d.pg
        try_import(pg, G7 + "/roster130-recs-new-child.csv"); force_row(pg, 0, "activate"); a = apply_import(pg)
        out["new_child"] = {"summary": summ(a), "active_plan": plan_of(pg, rid), "versions": [v["status"] for v in versions(pg, rid)]}
        d.close()
        # الحالة المتبقية: الخطة «مطابقة» للفعّالة (التوصيات اتفعّلت من صفحة الطفل) و«تفعيل» اتفرض — على جهاز لوحده
        d = fresh(p, "a-q6c"); pg = d.pg
        try_import(pg, G7 + "/roster130-recs-new-child.csv"); apply_import(pg)
        out["same_case_activation_confirm"] = activate_first_inbox(pg, rid)[:160]
        h1 = plan_of(pg, rid)["hash"]; n1 = len(versions(pg, rid))
        try_import(pg, G7 + "/roster130-recs-new-child.csv"); r0 = rows(pg)[0]
        force_row(pg, 0, "activate"); a = apply_import(pg); vs = versions(pg, rid)
        out["same_case"] = {"row_before_force": {k: r0[k] for k in ("planState", "planAction", "optVals")}, "summary": summ(a), "versions_added": len(vs) - n1,
                            "statuses": [v["status"] for v in vs], "active_hash_unchanged": plan_of(pg, rid)["hash"] == h1}
        d.close(); return out
    S("Q6_forced_activate_recs_only", q6)

    # ---------------------------------------------------------------- ق7: توصيات بس من ملف UTP
    def q7():
        d = fresh(p, "a-q7"); pg = d.pg
        import_file(pg, GEN + "/roster-main.csv"); apply_import(pg)
        h0 = plan_of(pg, yid)["hash"]
        f = wjson("q7-recs-only.utp.json", {"schema": "ar.utp", "schemaVersion": 1, "id": "q7-recs", "domain": "generic", "title": "توصيات من خطة موحدة (وهمي)",
                                            "child": {"id": yid, "name": YNAME, "dob": "2019-05-10", "sex": "m"},
                                            "recommendations": [{"id": "r1", "type": "home", "text": "توصية وهمية من ملف موحد 1"}, {"id": "r2", "type": "general", "text": "توصية وهمية من ملف موحد 2"}]})
        try_import(pg, f); rv = rows(pg); a = apply_import(pg); vs = versions(pg, yid)
        d.close()
        return {"row": {k: rv[0][k] for k in ("planState", "planAction", "title", "optVals", "optLabels")}, "summary": summ(a),
                "active_unchanged": plan_of_hash_same(h0, vs), "newest": {k: vs[0][k] for k in ("status", "title", "recs")}}
    S("Q7_utp_recs_only", q7)

    # ---------------------------------------------------------------- ق8: CSV فيه أهداف أو أنشطة
    def q8():
        d = fresh(p, "a-q8"); pg = d.pg
        import_file(pg, GEN + "/roster-main.csv"); rv = rows(pg); a = apply_import(pg)
        withplan = [x for x in rv if x["title"] is not None]
        out = {"rows_with_plan": [{k: x[k] for k in ("id", "planState", "title", "optVals", "goals", "acts", "recs")} for x in withplan],
               "summary": summ(a), "active_titles": {c["id"]: (plan_of(pg, c["id"]) or {}).get("title") for c in children(pg)}}
        d.close(); return out
    S("Q8_csv_with_goals_or_activities", q8)

    # ---------------------------------------------------------------- ق14: تغيير عنوان خطة من محرر الخطة
    def q14():
        d = fresh(p, "a-q14"); pg = d.pg
        import_file(pg, GEN + "/roster-main.csv"); apply_import(pg)
        record(pg, yid, resp=3, note="جلسة وهمية ق14")
        v0 = versions(pg, yid); s0 = len(sessions_of(pg, yid))
        go(pg, "#/plan/" + urllib.parse.quote(yid, safe=""), 900)
        pg.fill("#peTitle", "خطة يوسف بعنوان معدّل (وهمي)"); pg.dispatch_event("#peTitle", "input"); W(pg, 300)
        pg.click("[data-a=peSave]"); W(pg, 1500); clear_modals(pg)
        v1 = versions(pg, yid); s1 = len(sessions_of(pg, yid)); route = ev(pg, "location.hash")
        d.close()
        return {"versions_added": len(v1) - len(v0), "newest": {k: v1[0][k] for k in ("status", "title")},
                "previous_active_now": [{k: v[k] for k in ("status", "title")} for v in v1 if v["localRev"] == v0[0]["localRev"]],
                "hash_same_as_before": v1[0]["hash"] == v0[0]["hash"], "sessions_unchanged": s1 == s0, "route_after_save": route}
    S("Q14_rename_title_in_plan_editor", q14)

    # ---------------------------------------------------------------- بيانات مشتركة لـ ق22 وق23: إصدارات واردة من القرارين 6 و7 + جلسات
    def build_source(pg):
        import_file(pg, GEN + "/roster-main.csv"); apply_import(pg)
        try_import(pg, KIT + "/4-Yusuf-smaller-plan-FAKE.csv"); apply_import(pg)
        try_import(pg, KIT + "/5-Noor-recommendations-only-FAKE.csv"); apply_import(pg)
        try_import(pg, G7 + "/roster130-recs-new-child.csv"); apply_import(pg)
        record(pg, yid, resp=3, note="جلسة وهمية 1"); record(pg, yid, resp=2, note="جلسة وهمية 2")
    def view_of(pg):
        out = {}
        for c in children(pg):
            out[c["id"]] = {"name": c["name"], "versions": sorted([[v["status"], v["title"], v["hash"]] for v in versions(pg, c["id"])]),
                            "sessions": len(sessions_of(pg, c["id"]))}
        return out
    BK = G + "/q22-source.arbak"
    def q22():
        d = fresh(p, "a-q22-src"); pg = d.pg; build_source(pg); src = view_of(pg)
        with pg.expect_download() as dl: ev(pg, "ARST.Backup.exportFile()")
        dl.value.save_as(BK); d.close()
        e = fresh(p, "a-q22-dst"); pe = e.pg
        go(pe, "#/import", 500); pe.set_input_files("#impFile", BK)
        pe.wait_for_selector('#modal:not([hidden]) [data-mv]', timeout=20000); dlg = modal_text(pe)[:200]; modal_btn(pe, 0); W(pe, 2000)
        done = modal_text(pe)[:200]
        if modal_open(pe): modal_btn(pe, 0)
        dst = view_of(pe); e.close()
        return {"restore_dialog": dlg, "restore_done": done, "same_children_versions_sessions": src == dst,
                "inbox_versions": sum(1 for c in src.values() for v in c["versions"] if v[0] == "inbox"),
                "titles": sorted(set(v[1] for c in src.values() for v in c["versions"])),
                "diff": {k: [src.get(k), dst.get(k)] for k in set(src) | set(dst) if src.get(k) != dst.get(k)}}
    S("Q22_backup_restore_132", q22)

    def q23():
        def boot_at(pg, url):
            pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 600)
            return ev(pg, "ARST.APP.version")
        d = fresh(p, "a-q23"); pg = d.pg; build_source(pg); v132 = ev(pg, "ARST.APP.version"); before = view_of(pg)
        act132 = {c: (plan_of(pg, c) or {}).get("hash") for c in before}
        v120 = boot_at(pg, BASE2OLD)
        act120 = {c: (plan_of(pg, c) or {}).get("hash") for c in before}
        pages = {}
        for cid in (yid, nid, rid):
            child_page(pg, cid); ev(pg, "document.querySelectorAll('#view details').forEach(x=>x.open=true)"); W(pg, 300); txt = pg.inner_text("#view")
            pages[cid] = {"inbox_label": "واردة — لم تُفعّل" in txt, "error": "حصل خطأ" in txt}
        kids120 = sorted(c["id"] for c in children(pg))
        d.close()
        e = Device(p, "a-q23-old-empty", mobile=False); pe = e.pg; boot_at(pe, BASE2OLD)
        go(pe, "#/import", 500); pe.set_input_files("#impFile", BK)
        pe.wait_for_selector('#modal:not([hidden]) [data-mv]', timeout=20000); dlg = modal_text(pe)[:200]; modal_btn(pe, 0); W(pe, 2000)
        if modal_open(pe): modal_btn(pe, 0)
        rest = {"children": sorted(c["id"] for c in children(pe)), "sessions": sum(len(sessions_of(pe, c["id"])) for c in children(pe)),
                "inbox": ev(pe, "async()=>(await ARST.DB.getAll('plans')).filter(r=>r.status==='inbox').length")}
        e.close()
        return {"v132": v132, "v120": v120, "same_children": kids120 == sorted(before), "active_plans_same": act132 == act120, "pages": pages,
                "restore_in_120": {"dialog": dlg, "children_same": rest["children"] == sorted(before),
                                   "sessions_same": rest["sessions"] == sum(c["sessions"] for c in before.values()),
                                   "inbox_same": rest["inbox"] == sum(1 for c in before.values() for v in c["versions"] if v[0] == "inbox")}}
    S("Q23_rollback_to_120", q23)

    # ---------------------------------------------------------------- ق28 وق29: محتوى رسالة المزامنة، وجلسة على خطة توصيات بس (المحاكي)
    def q28():
        gas_start(); admin("reset")
        code = admin("pair", form={"specialist": "أخصائي وهمي ق28", "centerId": "nextstep"})["code"]
        d = fresh(p, "a-q28"); pg = d.pg; bodies = []
        pg.on("request", lambda rq: bodies.append(rq.post_data) if rq.method == "POST" and "script.google.com" in rq.url else None)
        pair(pg, code)
        import_file(pg, GEN + "/roster-main.csv"); apply_import(pg)
        try_import(pg, KIT + "/5-Noor-recommendations-only-FAKE.csv"); apply_import(pg)
        conf = activate_first_inbox(pg, nid)
        r1 = record(pg, yid, resp=3, note="جلسة وهمية ق28"); r2 = record(pg, nid, resp=3, note="جلسة وهمية ق29 — من غير أنشطة")
        wait_sync(pg); W(pg, 800)
        parsed = []
        for b in bodies:
            try: parsed.append(json.loads(b))
            except Exception: parsed.append({"_unparsed": (b or "")[:80]})
        def deep_keys(o, acc):
            if isinstance(o, dict):
                for k, v in o.items(): acc.add(k); deep_keys(v, acc)
            elif isinstance(o, list):
                for v in o: deep_keys(v, acc)
            return acc
        keys = set(); [deep_keys(x, keys) for x in parsed]
        sess = [s for x in parsed for s in (x.get("sessions") or [])]
        noor_sid = sessions_of(pg, nid)[0]["id"]
        noor_sent = [s for s in sess if s.get("id") == noor_sid]
        rows_ = sheet("الجلسات")
        st = ev(pg, "ARST.Sync.st()")
        d.close()
        return {"posts": len(parsed), "kinds": sorted(set(x.get("kind") for x in parsed)), "top_keys": sorted(set(k for x in parsed for k in x)),
                "app_versions": sorted(set((x.get("app") or {}).get("version") for x in parsed)),
                "forbidden_keys_found": sorted(keys & {"plans", "planVersions", "versions", "goals", "recommendations", "phases", "inbox", "contentHash"}),
                "all_deep_keys": sorted(keys), "q29": {"activation_confirm_has_warning": "مفيهوش أنشطة" in conf, "noor_activities_on_device": r2["activities"],
                "noor_sent": len(noor_sent), "noor_sent_activities": [len(s.get("activities") or []) for s in noor_sent],
                "sheet_rows_for_noor": sum(1 for r in rows_ if noor_sid in json.dumps(r, ensure_ascii=False)),
                "sync_err": st.get("errKind", ""), "last_error": st.get("lastError", "")}}
    S("Q28_sync_payload_and_Q29_empty_session", q28)

    # ---------------------------------------------------------------- ق38: أحجام كبيرة (العتبات متجمّدة في expect/q38-thresholds.json قبل أي تشغيل)
    def q38():
        TH = json.load(open(LAB + "/expect/q38-thresholds.json", encoding="utf-8"))
        n = 200
        rows38 = [("child_id,child_name,dob,sex,type,term,text,phase,tags")]
        for i in range(1, n + 1):
            cid = f"ar:test:b{i:04d}"; nm = f"طفل أحجام {i} (وهمي)"; dob = f"2019-{(i % 12) + 1:02d}-{(i % 27) + 1:02d}"; sx = "m" if i % 2 else "f"
            rows38 += [f"{cid},{nm},{dob},{sx},goal,short,هدف وهمي للطفل {i},,", f"{cid},{nm},{dob},{sx},activity,,نشاط أول {i},,", f"{cid},{nm},{dob},{sx},activity,,نشاط تاني {i},,"]
        f = wcsv("q38-200-children.csv", "\n".join(rows38) + "\n")
        d = fresh(p, "a-q38"); pg = d.pg; errs0 = len(ERRS)
        go(pg, "#/import", 500); t0 = time.time(); pg.set_input_files("#impFile", f)
        pg.wait_for_selector("[data-a=impApply]", timeout=120000); t_an = (time.time() - t0) * 1000
        t0 = time.time(); pg.click("[data-a=impApply]"); pg.wait_for_selector(".ok-card", timeout=300000); t_ap = (time.time() - t0) * 1000
        record(pg, "ar:test:b0001", resp=3, note="جلسة وهمية نموذج")
        t0 = time.time()
        made = ev(pg, """async()=>{const A=ARST,tpl=(await A.Repo.sessions({childId:'ar:test:b0001'}))[0];const kids=A.Repo.childList();let k=0;
          for(const c of kids){const ap=A.Repo.activePlan.get(c.id);const acts=ap?ap.plan.activities:[];
            for(let j=0;j<25;j++){if(c.id==='ar:test:b0001'&&j===0)continue;const d=new Date(Date.UTC(2026,0,1)+((j*11+k)%330)*864e5).toISOString().slice(0,10);
              const s=Object.assign({},tpl,{id:'q38-'+c.id.slice(-5)+'-'+j,childId:c.id,date:d,notes:'جلسة وهمية أحجام',activities:acts.map((a,ix)=>Object.assign({},(tpl.activities||[])[0]||{},{activityId:a.id,response:1+((j+ix)%4)}))});
              delete s._rev;delete s._del;delete s._upd;await A.Repo.saveSession(s,{isNew:true});k++}}return k}""")
        t_inj = (time.time() - t0) * 1000
        t0 = time.time(); pg.goto(BASE2); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=60000); t_boot = (time.time() - t0) * 1000
        W(pg, 500); go(pg, "#/more", 600)
        t0 = time.time(); go(pg, "#/", 0); pg.wait_for_function("()=>document.querySelectorAll('#kids .kid').length>=200", timeout=60000); t_home = (time.time() - t0) * 1000
        t0 = time.time(); pg.fill("#homeQ", "طفل أحجام 137"); pg.dispatch_event("#homeQ", "input")
        pg.wait_for_function("()=>{const k=[...document.querySelectorAll('#kids .kid')];return k.length>=1&&k.length<20&&k.some(e=>e.textContent.includes('طفل أحجام 137'))}", timeout=30000); t_search = (time.time() - t0) * 1000
        pg.fill("#homeQ", ""); pg.dispatch_event("#homeQ", "input"); W(pg, 300)
        t0 = time.time(); go(pg, "#/child/" + urllib.parse.quote("ar:test:b0100", safe="") + "/plan", 0)
        pg.wait_for_function("()=>ARST.UI.route==='child'&&!document.querySelector('#kids')&&document.querySelector('#view').innerText.includes('طفل أحجام 100')", timeout=60000); t_child = (time.time() - t0) * 1000
        child_text = pg.inner_text("#view")
        c = counts(pg); perr = [e for e in ERRS[errs0:] if e[1] == "pageerror"]
        shows_25 = "25 جلسة" in child_text
        d.close()
        ms = {"import_analyze_200": round(t_an), "import_apply_200": round(t_ap), "boot_with_200_children_5000_sessions": round(t_boot),
              "home_list_render": round(t_home), "home_search_one_name": round(t_search), "child_page_with_25_sessions": round(t_child)}
        return {"thresholds_sha256": hashlib.sha256(open(LAB + "/expect/q38-thresholds.json", "rb").read()).hexdigest(), "ms": ms, "inject_ms": round(t_inj), "injected": made,
                "counts": {"children": c["children"], "active_plans": c["activePlans"], "sessions": c["live"]}, "page_errors": perr, "child_page_shows_25": shows_25,
                "within": {k: ms[k] <= TH["thresholds_ms"][k] for k in ms}}
    S("Q38_large_data", q38)

R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["dialogs"] = [e for e in ERRS if e[1] == "dialog"]; R["net_blocked"] = NET["blocked"][:20]
R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S %z")
save_json("results-132-accept.json", R)
gas_stop()

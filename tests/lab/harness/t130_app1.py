"""ط0 — التطبيق الأول v9.1.0 (نسخة) في متصفح منفصل: أرشيف تجريبي وهمي → تصدير الخطط مع/من غير الجلسات القديمة،
   ومقارنة الأرشيف قبل وبعد التصدير. كل الأسماء وهمية."""
import json, sys, os
from lab import *
GEN = LAB + "/data/gen-app1-rerun"; os.makedirs(GEN, exist_ok=True)  # 1.3.0: إعادة التشغيل في فولدر لوحده — ملفات ط0 اللي بتستخدمها اختبارات التطبيق 2 ما تتغيّرش
from playwright.sync_api import sync_playwright

PW = "Test-Pass-2026"
S = " (وهمي)"
R = {}
def answers(lens):
    seq = [-3, -2, -1, 0, 0, 0, 1, 2, 3]; st = {}
    for si, n in enumerate(lens):
        for ii in range(n):
            v = seq[(si * 7 + ii * 3) % 9]
            if v: st[f"q|{si}|{ii}"] = str(v)
    return st
def info(name, dob, sex):
    return {"i|n": name, "i|sex": sex, "i|b": dob, "i|e": "أخصائي تجريبي 1", "i|d": "2026-11-10", "i|r": "2026-11-12",
            "i|ref": "إحالة وهمية للاختبار.", "i|note": "ملاحظة وهمية", "i|goals": "يتحمل صوت الخلاط 10 ثوانٍ | خط الأساس 0 | 4 من 5 | 6 أسابيع\nيلمس الصلصال دقيقة",
            "i|home": "تدليك عميق قبل النوم\nأرجحة 10 دقائق يومياً", "i|sup": "مشرف تجريبي"}
THER = """async(o)=>{const c=ARCH.cases[o.cid];const th=ensureTher(c);th.spec='أخصائي تجريبي 1';th.goals='تحسين تقبل اللمس\\nزيادة مدة الانتباه';
  th.lgoals='تنظيم حسي يسمح بالمشاركة';th.plan[1]=[1,2,3];th.plan[2]=[8,9];th.stage=2;th.perWeek=3;th.upd=nowIso();
  for(let k=0;k<o.n;k++)th.sess.push({id:uid(),d:'2026-10-'+String(k+1).padStart(2,'0'),stage:1,items:[1,2,3].map((e,j)=>({e,r:(k+j)%3,n:''})),note:'جلسة ورقية قديمة (وهمية)',saved:'2026-10-'+String(k+1).padStart(2,'0')+'T10:00:00Z',abs:false});
  return await persistArch()}"""
DEC = "async(t)=>JSON.parse(await decWith(t,'" + PW + "'))"

def save_dl(pg, js, name):
    with pg.expect_download() as d: pg.evaluate(js)
    p = GEN + "/" + name; d.value.save_as(p); return p
def click_dl(pg, sel, name):
    with pg.expect_download() as d: pg.click(sel)
    p = GEN + "/" + name; d.value.save_as(p); return p
def arplan_env(pg, path):
    raw = json.load(open(path, encoding="utf-8"))
    env = ev(pg, "async(p)=>JSON.parse(await decWith(p,'" + PW + "'))", raw["payload"]) if raw.get("encrypted") else raw
    integ = ev(pg, "async(items)=>await pxHash(items)", env["items"])
    return raw, env, integ == env["integrity"]["hash"]
def diff(a, b, path="", out=None):
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)): diff(a.get(k, "<missing>"), b.get(k, "<missing>"), path + "/" + k, out)
    elif a != b: out.append(path)
    return out

with sync_playwright() as p:
    serve()
    d = Device(p, "app1-lab", mobile=False); pg = d.pg
    d.ctx.add_init_script("try{localStorage.setItem('nsx_consent_v2','1');sessionStorage.setItem('ar_splash','1')}catch(e){}")
    pg.goto(BASE1, wait_until="load"); W(pg, 500)
    if not ev(pg, "!!document.querySelector('#lock:not([hidden])')"): pg.reload(); W(pg, 800)
    pg.wait_for_selector("#lock:not([hidden])"); pg.fill("#passIn", PW); pg.fill("#passIn2", PW); pg.click("#passOk")
    pg.wait_for_function("()=>!document.body.classList.contains('booting')"); W(pg, 500)
    R["app1_version"] = ev(pg, "APP_INFO.version"); R["brand"] = ev(pg, "BRAND.id")
    lens = ev(pg, "SECS.map(s=>s.items.length)")
    def new_case(name, dob, sex):
        st = info(name, dob, sex); st.update(answers(lens))
        n0 = len(ERRS)
        ev(pg, "async(s)=>{st=s;renderAll();await archiveSave()}", st); W(pg, 300)
        return ev(pg, "st['m|cid']"), [e[2] for e in ERRS[n0:] if e[1] == "dialog"]
    c1, dl1 = new_case("يوسف عبد الله" + S, "2019-05-10", "m"); ev(pg, THER, {"cid": c1, "n": 10})
    c2, dl2 = new_case("يوسف عبدالله" + S, "2019-05-10", "m")
    c3, dl3 = new_case("مريم أحمد" + S, "", "f")                       # تقييم بس، من غير خطة
    c4, dl4 = new_case("عمر خالد" + S, "2018-03-15", "m"); ev(pg, THER, {"cid": c4, "n": 0})
    R["cases"] = ev(pg, "()=>Object.entries(ARCH.cases).map(([id,c])=>({id,name:c.name,dob:c.dob,asm:Object.keys(c.asm).length,legacy:(c.ther&&c.ther.sess||[]).length,stages:c.ther?Object.values(c.ther.plan).flat().length:0}))")
    R["dup_save_dialogs"] = {"يوسف عبدالله": dl2, "مريم": dl3}
    R["yusuf_two_cases"] = c1 != c2
    # ---- الأرشيف قبل التصدير
    a0 = save_dl(pg, "exportArchive()", "app1-archive-before.json"); A0 = ev(pg, DEC, open(a0, encoding="utf-8").read().strip())
    # ---- تصدير الخطط: كل الأطفال، من غير الجلسات القديمة
    ev(pg, "()=>{go('spec');spView='export';spRenderAll()}"); W(pg, 500)
    pg.check("input[name=pxScope][value=all]"); W(pg, 300)
    R["legacy_box_default_checked"] = ev(pg, "(document.getElementById('pxLegacy')||{}).checked")
    R["legacy_box_label"] = ev(pg, "(document.getElementById('pxLegacy')||{parentElement:{textContent:''}}).parentElement.textContent.trim()")
    if R["legacy_box_default_checked"]: pg.click("#pxLegacy"); W(pg, 200)
    f1 = click_dl(pg, "[data-act=pxRun]", "app1-plans-nolegacy.arplan"); R["msg_nolegacy"] = ev(pg, "(document.getElementById('spMsg')||{}).textContent")
    raw1, env1, ok1 = arplan_env(pg, f1)
    R["nolegacy"] = {"encrypted": bool(raw1.get("encrypted")), "counts": env1["counts"], "integrity_ok": ok1,
                     "items": [{"id": it["child"]["id"], "name": it["child"]["name"], "goals": len(it["plan"]["goals"]), "acts": len(it["plan"]["activities"]),
                                "phases": len(it["plan"]["phases"]), "assessment": bool(it["plan"]["assessment"]), "version": it["plan"]["version"],
                                "legacy": len(it.get("legacySessions", []))} for it in env1["items"]]}
    # ---- الأرشيف بعد التصدير
    a1 = save_dl(pg, "exportArchive()", "app1-archive-after.json"); A1 = ev(pg, DEC, open(a1, encoding="utf-8").read().strip())
    R["archive_diff_paths"] = diff(A0.get("archive", {}), A1.get("archive", {}))
    # ---- تصدير تاني بالجلسات القديمة (الافتراضي)
    pg.click("#pxLegacy"); W(pg, 200)
    f2 = click_dl(pg, "[data-act=pxRun]", "app1-plans-legacy.arplan"); raw2, env2, ok2 = arplan_env(pg, f2)
    R["withlegacy"] = {"counts": env2["counts"], "integrity_ok": ok2, "versions": {it["child"]["id"]: it["plan"]["version"] for it in env2["items"]}}
    # ---- ثبات المعرّف بعد تغيير الاسم في التطبيق الأول
    aid4 = ev(pg, "id=>Object.keys(ARCH.cases[id].asm)[0]", c4)
    n0 = len(ERRS)
    ev(pg, "async(o)=>{st=Object.assign({},ARCH.cases[o.c].asm[o.a].data,{'m|cid':o.c,'m|aid':o.a,'i|n':o.n});renderAll();await archiveSave()}", {"c": c4, "a": aid4, "n": "عمر خالد السيد" + S}); W(pg, 300)
    R["rename_dialogs"] = [e[2] for e in ERRS[n0:] if e[1] == "dialog"]
    ev(pg, "()=>{go('spec');spView='export';spRenderAll()}"); W(pg, 400); pg.check("input[name=pxScope][value=all]"); W(pg, 200)
    if ev(pg, "(document.getElementById('pxLegacy')||{}).checked"): pg.click("#pxLegacy"); W(pg, 200)
    f3 = click_dl(pg, "[data-act=pxRun]", "app1-plans-after-rename.arplan"); raw3, env3, ok3 = arplan_env(pg, f3)
    R["after_rename"] = [{"id": it["child"]["id"], "name": it["child"]["name"], "version": it["plan"]["version"]} for it in env3["items"]]
    R["ids"] = {"yusuf": "ar:nextstep:" + c1, "yusuf2": "ar:nextstep:" + c2, "mariam": "ar:nextstep:" + c3, "omar": "ar:nextstep:" + c4}
    R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]
    pg.screenshot(path=OUT + "/A-app1-export-130rerun.png", full_page=False)
    d.close()
save_json("results-130-app1.json", R)
log(json.dumps(R, ensure_ascii=False, indent=1)[:6000])
log("NET", {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}, NET["blocked"][:6])

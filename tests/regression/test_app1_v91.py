"""البروفايل الحسي v9.1.0 — تقرير التطور (سابقاً مقابل الآن) + تقرير الطبيب، للمركزين، Word و PDF،
   + اختبار انحدار: كل مخرجات التقارير الموجودة مطابقة لـ v9.0.0 (بعد توحيد رقم الإصدار والتوقيت).
   Usage: python3 test_app1_v91.py"""
import sys, os, json, re, subprocess, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serve import start
from fonts import install_routes
from sample import SAMPLE_INFO, answers
from playwright.sync_api import sync_playwright
ROOT = "/home/claude/work"; OLD = "sys/app1/app1_v9.html"; NEW = os.environ.get("AR_APP1_NEW", "sys/app1/app1_v91.html")
OUT = os.environ.get("AR_OUT1", "/home/claude/work/out/app1v91"); os.makedirs(OUT, exist_ok=True)
PORT = 8802; PW = "Test-Pass-2026"; R = {}; ERR = []
def ok(k, c, info=None):
    R[k] = {"pass": bool(c), "info": info}; print(("  ✓ " if c else "  ✗ ") + k + ("" if info is None else "  → " + json.dumps(info, ensure_ascii=False)[:260])); return c
httpd = start(ROOT, PORT); base = f"http://127.0.0.1:{PORT}/"
def boot(page, url, create=False):
    page.goto(base + url, wait_until="load"); page.wait_for_selector("#lock:not([hidden])")
    page.fill("#passIn", PW)
    if create: page.fill("#passIn2", PW)
    page.click("#passOk"); page.wait_for_function("() => !document.body.classList.contains('booting')"); page.wait_for_timeout(300)
def ctxp(b):
    c = b.new_context(locale="ar-EG", timezone_id="Africa/Cairo", accept_downloads=True, viewport={"width": 1280, "height": 900}); install_routes(c)
    c.add_init_script("try{localStorage.setItem('nsx_consent_v2','1');sessionStorage.setItem('ar_splash','1')}catch(e){}")
    p = c.new_page(); p.set_default_timeout(40000); p.on("pageerror", lambda e: ERR.append(str(e)[:200])); p.on("dialog", lambda d: d.accept()); return c, p
def to_pdf(b, html, path):
    c = b.new_context(locale="ar-EG"); install_routes(c); p = c.new_page(); p.set_content(html, wait_until="networkidle"); p.wait_for_timeout(600)
    p.pdf(path=path, format="A4", print_background=True, prefer_css_page_size=True); c.close()
def print_html(page, js):
    """يشغّل printRep(…) ويرجّع HTML صفحة الطباعة (اللي بيتحفظ PDF)"""
    page.evaluate("()=>{window.__pr=null}"); page.evaluate(js); page.wait_for_timeout(900)
    return page.evaluate("()=>{const f=document.getElementById('pfr');return f?f.contentDocument.documentElement.outerHTML:''}")
def validate(path):
    r = subprocess.run(["python3", "/mnt/skills/public/docx/scripts/office/validate.py", path], capture_output=True, text=True, timeout=300)
    out = (r.stdout + r.stderr); return ("PASS" in out or "passed" in out.lower()) and "FAIL" not in out, out[-300:]
def docx_text(path):
    import zipfile; z = zipfile.ZipFile(path); x = z.read("word/document.xml").decode("utf-8"); import html as H; return H.unescape(re.sub(r"<[^>]+>", "", x)), z.namelist(), z.read("word/charts/chart1.xml").decode("utf-8")

THER = """(o)=>{const c=ARCH.cases[o.cid];const th=ensureTher(c);th.spec='أ/ سارة محمد';th.goals='تحسين تقبل اللمس\\nزيادة مدة الانتباه';th.plan[1]=[1,2,3,4,5];th.plan[2]=[8,9,10];th.plan[3]=[11,12];th.stage=3;th.perWeek=3;th.upd=nowIso();
 th.log.push({id:uid(),d:'2026-07-01',from:1,to:2,note:'استجابة جيدة في المعالجة العامة'});th.log.push({id:uid(),d:'2026-09-15',from:2,to:3,note:'تحسن تقبل الأصوات'});
 th.swaps.push({id:uid(),d:'2026-08-05',stage:2,out:6,in:9,note:'رفض الطفل الملمس الخشن'});th.log.push({id:uid(),d:'2026-01-01',from:1,to:1,note:'قبل الفترة'});
 return persistArch()}"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for brand in ("nextstep", "mustafa"):
        print(f"\n[{brand}] تقرير التطور + تقرير الطبيب")
        c, pg = ctxp(b); boot(pg, NEW, create=True)
        if brand == "mustafa": pg.evaluate("()=>switchBrand('mustafa')"); pg.wait_for_function("()=>BRAND.id==='mustafa'"); pg.wait_for_timeout(500)
        lens = pg.evaluate("SECS.map(s=>s.items.length)")
        A = dict(SAMPLE_INFO); A.update(answers(lens)); A["i|d"] = "2026-05-10"; A["i|r"] = "2026-05-12"; A["i|e"] = "أ/ منى علي"
        A["i|goals"] = "يتحمل صوت الخلاط لمدة 10 ثوانٍ | خط الأساس 0 | 4 من 5 محاولات | 6 أسابيع\nيلمس الصلصال لمدة دقيقة\nيجلس على الطاولة 5 دقائق"
        pg.evaluate("async(s)=>{st=s;renderAll();await archiveSave()}", A); cid = pg.evaluate("st['m|cid']")
        pg.evaluate(THER, {"cid": cid})
        # التقييم الحالي: بعض الأعراض اختفت أو قلّ تكرارها، وبعضها جديد
        Bst = {k: v for k, v in A.items() if not k.startswith("q|")}; Bst.update({"m|cid": cid, "i|d": "2026-11-10", "i|r": "2026-11-12", "i|e": "أ/ سارة محمد", "i|goals": "يشارك في نشاط جماعي 10 دقائق\nيتحمل الملابس ذات الملمس الخشن", "i|home": "تدليك عميق قبل النوم\nأرجحة 10 دقائق يومياً"})
        for k, v in answers(lens).items():
            iv = int(v); si, ii = map(int, k.split("|")[1:])
            nv = 0 if (si + ii) % 3 == 0 else (iv // abs(iv)) * max(1, abs(iv) - 1) if (si + ii) % 3 == 1 else iv
            if nv: Bst[k] = str(nv)
        Bst["q|0|1"] = "3"; Bst["q|4|2"] = "-3"
        pg.evaluate("async(s)=>{st=s;renderAll();await archiveSave()}", Bst)
        pg.evaluate("go('res')"); pg.wait_for_timeout(600)
        vis = pg.evaluate("!document.getElementById('prgCard').hidden&&!!document.getElementById('prgBase')")
        opts = pg.evaluate("[...document.querySelectorAll('#prgBase option')].map(o=>o.textContent)")
        ok(f"{brand}.1 progress card on results screen with baseline selector", vis and len(opts) == 1 and "خط الأساس" in opts[0], opts)
        sels = pg.locator(".prg-g select"); ok(f"{brand}.2 previous goals listed for status", sels.count() == 3, sels.count())
        sels.nth(0).select_option("تحقق"); sels.nth(1).select_option("تحقق جزئياً"); sels.nth(2).select_option("لم يتحقق")
        pg.fill('textarea[data-k="i|pnote"]', "تحسن واضح في تقبل الأصوات، ولسه محتاج شغل على التوازن.")
        pg.fill('textarea[data-k="i|pnext"]', "الاستمرار في المرحلة 3\nإضافة تمارين توازن")
        pg.fill('textarea[data-k="i|pdoc"]', "نقترح فحص سمع للتأكد")
        pg.wait_for_timeout(400)
        kept = pg.evaluate("Object.keys(st).filter(k=>k.startsWith('i|pg|')||['i|pnote','i|pnext','i|pdoc'].includes(k)).length")
        ok(f"{brand}.3 specialist inputs saved with the current assessment", kept == 6, kept)
        summ = pg.inner_text("#prgCard"); ok(f"{brand}.4 on-screen summary (total change, symptoms, plan changes)", "مجموع الدرجات" in summ and "انتقال مرحلة" in summ, summ[:200])
        pg.screenshot(path=f"{OUT}/{brand}-results-progress-card.png", full_page=False, clip={"x": 0, "y": 0, "width": 1280, "height": 900}) if False else None
        pg.evaluate("document.getElementById('prgCard').scrollIntoView()"); pg.wait_for_timeout(200); pg.screenshot(path=f"{OUT}/{brand}-progress-card.png")
        m = pg.evaluate("()=>{const m=prgModel(st['i|pbase']);return {T0:m.T0,T1:m.T1,gone:m.gone.length,less:m.less.length,neu:m.neu.length,more:m.more.length,log:m.log.length,swaps:m.swaps.length,stage0:m.stage0,stage1:m.stage1,goals0:m.goals0.map(g=>g.status)}}")
        ok(f"{brand}.5 model: period-only plan changes, stage replay, goal statuses", m["log"] == 2 and m["swaps"] == 1 and m["stage0"] == 1 and m["stage1"] == 3 and m["goals0"] == ["تحقق", "تحقق جزئياً", "لم يتحقق"] and m["gone"] > 0 and m["neu"] > 0, m)
        # ---- Word: تقرير التطور
        with pg.expect_download() as d: pg.click("#prw")
        fw = f"{OUT}/{brand}-progress.docx"; d.value.save_as(fw)
        txt, names, chart = docx_text(fw); v, vout = validate(fw)
        ok(f"{brand}.6 progress Word: valid docx", v, vout[-160:])
        need = ["تقرير متابعة التطور", "أولاً: مقارنة نتائج الحواس", "الرسم البياني للمقارنة", "أعراض اختفت", "التمارين التي استُبدلت", "أهداف الفترة السابقة", "تحقق جزئياً", "التعديلات على الخطة", "إضافة تمارين توازن", "رأي الأخصائي", "خطة المتابعة وإعادة التقييم", "Designed & Developed by Ahmed Rabie", "v9.1.0"]
        ok(f"{brand}.7 progress Word: all sections present", all(x in txt for x in need), [x for x in need if x not in txt])
        ok(f"{brand}.8 progress Word: comparison chart (2 series, 10 senses)", chart.count("<c:ser>") == 2 and "سابقاً (2026-05-10)" in chart.replace("\u200e", "") and chart.count('<c:pt idx="9">') >= 3, chart.count("<c:ser>"))
        ok(f"{brand}.9 out-of-period log entries excluded", "قبل الفترة" not in txt)
        # ---- PDF: تقرير التطور
        h = print_html(pg, "()=>{const b=document.getElementById('prp');b.click()}")
        fp = f"{OUT}/{brand}-progress.pdf"; to_pdf(b, h, fp)
        pages = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", fp], capture_output=True, text=True).stdout).group(1))
        ok(f"{brand}.10 progress PDF renders (svg chart + brand header + footer)", pages >= 2 and "<svg" in h and "مقارنة مجموع درجات كل حاسة" in h, {"pages": pages})
        subprocess.run(["pdftoppm", "-r", "60", "-png", fp, f"{OUT}/{brand}-progress-p"], check=False)
        # ---- تقرير الطبيب
        with pg.expect_download() as d: pg.click("#mdw")
        fd = f"{OUT}/{brand}-doctor.docx"; d.value.save_as(fd)
        txt2, _, _ = docx_text(fd); v2, vout2 = validate(fd)
        ok(f"{brand}.11 doctor Word: valid + content", v2 and all(x in txt2 for x in ["تقرير موجز للطبيب المعالج", "نتيجة التقييم الحسي", "الاتجاه", "التدخل الحالي والمتابعة", "نقترح فحص سمع", "ليس تشخيصاً طبياً"]), vout2[-120:])
        h2 = print_html(pg, "()=>document.getElementById('mdp').click()")
        fd2 = f"{OUT}/{brand}-doctor.pdf"; to_pdf(b, h2, fd2)
        pages2 = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", fd2], capture_output=True, text=True).stdout).group(1))
        ok(f"{brand}.12 doctor PDF is a single page", pages2 == 1, pages2)
        subprocess.run(["pdftoppm", "-r", "60", "-png", fd2, f"{OUT}/{brand}-doctor-p"], check=False)
        # ---- طفل بتقييم واحد: الكارت بيشرح، وتقرير الطبيب من غير قسم التغيّر
        one = dict(SAMPLE_INFO); one.update(answers(lens)); one["i|n"] = "طفل بتقييم واحد"
        pg.evaluate("async(s)=>{st=s;renderAll();await archiveSave()}", one); pg.evaluate("go('res')"); pg.wait_for_timeout(400)
        ok(f"{brand}.13 single assessment → explanatory hint, doctor report without change section",
           "بيقارن تقييمين" in pg.inner_text("#prgCard") and not pg.evaluate("JSON.stringify(mdBlocks()).includes('الاتجاه')"))
        c.close()

    # ---------------------------------------------------------------- انحدار: v9.0.0 ↔ v9.1.0
    print("\n[regression] كل مخرجات التقارير الموجودة مطابقة لـ v9.0.0")
    DUMP = """async(o)=>{st=o.st;ARCH.cases={};const cid='case-reg';ARCH.cases[cid]={name:o.st['i|n'],dob:o.st['i|b'],created:'2026-01-01T00:00:00Z',brand:BRAND.id,asm:{a1:{created:'2026-01-01T00:00:00Z',saved:'x',brand:BRAND.id,data:Object.assign({},o.st)}}};
      st['m|cid']=cid;st['m|aid']='a1';const th=ensureTher(ARCH.cases[cid]);th.spec='أ/ سارة';th.goals='هدف 1\\nهدف 2';th.plan[1]=[1,2,3];th.plan[2]=[8,9];th.stage=2;
      arTs='2026-11-17 10:00';renderAll();go('res');
      const N=v=>JSON.stringify(v).replace(/9\\.[01]\\.0/g,'9.x').replace(/AAR-SP-2026-v9\\.[01]/g,'AAR-SP-2026-v9.x').replace(/(<c:min val=\\\\"[^"\\\\]*\\\\"\\/>)(<c:max val=\\\\"[^"\\\\]*\\\\"\\/>)/g,'$2$1').replace(/<w:pPr><w:bidi\\/><w:pBdr>(<w:bottom[^>]*>)<\\/w:pBdr><\\/w:pPr>/g,'<w:pPr><w:pBdr>$1</w:pBdr><w:bidi/></w:pPr>');
      const R=calc(),c=ARCH.cases[cid];
      return {calc:N(R),blocks:N(blocks()),full:N(fullBlocks()),plan:N(planBlocks(c)),exec:N(execBlocks(R)),docXml:N(docXml(blocks())),docXmlFull:N(docXml(fullBlocks())),docPlan:N(docXml(planBlocks(c))),
        htmlRep:N(htmlRep(blocks())),htmlFull:N(htmlRep(fullBlocks())),chartXml:N(chartXml(chartCols(R))),chartSVG:N(chartSVG(chartCols(R))),
        tiles:N(document.getElementById('tiles').innerHTML),sumtab:N(document.getElementById('sumtab').innerHTML),planBox:N(document.getElementById('plan').innerHTML),
        utp:N((pxAssessment(o.st)))}}"""
    res = {}
    for ver, url in (("old", OLD), ("new", NEW)):
        for brand in ("nextstep", "mustafa"):
            c, pg = ctxp(b); boot(pg, url, create=True)
            if brand == "mustafa": pg.evaluate("()=>switchBrand('mustafa')"); pg.wait_for_function("()=>BRAND.id==='mustafa'"); pg.wait_for_timeout(400)
            lens = pg.evaluate("SECS.map(s=>s.items.length)"); S = dict(SAMPLE_INFO); S.update(answers(lens))
            res[(ver, brand)] = pg.evaluate(DUMP, {"st": S}); c.close()
    for brand in ("nextstep", "mustafa"):
        o, n = res[("old", brand)], res[("new", brand)]
        for k in o: ok(f"reg.{brand}.{k}", o[k] == n[k])
    b.close()
ok("Z no page errors", not ERR, ERR[:3])
n = sum(1 for v in R.values() if v["pass"]); print(f"\nRESULT: {n}/{len(R)} passed")
json.dump(R, open(f"{OUT}/test-results-app1v91.json", "w"), ensure_ascii=False, indent=1)

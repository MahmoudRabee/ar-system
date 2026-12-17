"""Capture deterministic outputs of the app (calc, report blocks, rendered HTML/XML) for regression comparison."""
import sys, json, os, asyncio, re, time
sys.path.insert(0, os.path.dirname(__file__))
from serve import start
from sample import SAMPLE_INFO, answers
from playwright.sync_api import sync_playwright
from fonts import install_routes

def run(html_rel, outdir, port=8765, root="/home/claude/work"):
    os.makedirs(outdir, exist_ok=True)
    httpd = start(root, port)
    url = f"http://127.0.0.1:{port}/{html_rel}"
    res = {}
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = br.new_context(viewport={"width":1280,"height":900}, locale="ar-EG", timezone_id="Africa/Cairo")
        install_routes(ctx)
        ctx.add_init_script("try{localStorage.setItem('nsx_consent_v2','1');localStorage.setItem('nsx_nopass','1')}catch(e){}")
        page = ctx.new_page()
        errors=[]
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append("console."+m.type+": "+m.text) if m.type in ("error",) else None)
        page.set_default_timeout(30000)
        page.goto(url, wait_until="load")
        page.wait_for_function("() => !document.body.classList.contains('booting')", timeout=20000)
        lens = page.evaluate("SECS.map(s=>s.items.length)")
        st = dict(SAMPLE_INFO); st.update(answers(lens))
        for brand in ["nextstep","mustafa"]:
            if brand=="mustafa":
                page.evaluate("()=>{st={};}")
                ok=page.evaluate("async()=>await switchBrand('mustafa')")
                assert ok, "brand switch failed"
                page.wait_for_timeout(300)
            page.evaluate("(s)=>{st=s;renderAll();}", st)
            # freeze Date for deterministic output of date-based helpers
            out = page.evaluate("""()=>{
              const strip=o=>JSON.parse(JSON.stringify(o));
              const R=calc().map(r=>({k:r.s.k,hyp:r.hyp,def:r.def,total:r.total,mx:r.mx,cnt:r.cnt,hc:r.hc,dc:r.dc,marked:r.marked}));
              const B=blocks(), F=fullBlocks();
              go('res');
              return {calc:R, blocks:strip(B), full:strip(F), chartSVG:chartSVG(chartCols(calc())), chartXml:chartXml(chartCols(calc())),
                htmlRep:htmlRep(B), htmlFull:htmlRep(F), docXml:docXml(B), docXmlFull:docXml(F),
                tiles:document.getElementById('tiles').innerHTML, sumtab:document.getElementById('sumtab').innerHTML,
                chart:document.getElementById('chart').innerHTML, plan:document.getElementById('plan').innerHTML,
                exec:strip(execBlocks(calc())), age:ageStr(), brandAttr:document.documentElement.getAttribute('data-brand')}
            }""")
            res[brand]=out
        res["errors"]=errors
        br.close()
    httpd.shutdown()
    json.dump(res, open(os.path.join(outdir,"capture.json"),"w"), ensure_ascii=False, indent=1)
    return res

if __name__=="__main__":
    r=run(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv)>3 else 8765)
    print("errors:", r["errors"])
    for b in ["nextstep","mustafa"]:
        print(b, "calc totals", [x["total"] for x in r[b]["calc"]], "blocks", len(r[b]["blocks"]), "brand", r[b]["brandAttr"])

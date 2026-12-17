import sys, os, json, re, base64
sys.path.insert(0, os.path.dirname(__file__))
from serve import start
from fonts import install_routes
from sample import SAMPLE_INFO, answers
from playwright.sync_api import sync_playwright
OLD="src/app_ar.html"; NEW="sys/app1/app1_v9.html"; PORT=8801; OUT="/home/claude/work/out/app1v9"; os.makedirs(OUT,exist_ok=True)
httpd=start("/home/claude/work",PORT); base=f"http://127.0.0.1:{PORT}/"
PW="Test-Pass-2026"; R={}
def boot(page,url,create=False):
    page.goto(base+url,wait_until="load"); page.wait_for_selector("#lock:not([hidden])")
    page.fill("#passIn",PW)
    if create: page.fill("#passIn2",PW)
    page.click("#passOk"); page.wait_for_function("() => !document.body.classList.contains('booting')")
THER="""(o)=>{const c=ARCH.cases[o.cid];const th=ensureTher(c);th.spec='أخصائي تجريبي';th.goals='تحسين تقبل اللمس\\nزيادة مدة الانتباه';th.plan[1]=[1,2,3,4,5];th.plan[2]=[8,9];th.stage=2;th.perWeek=3;th.upd=nowIso();
 th.log.push({id:uid(),d:'2026-10-01',from:1,to:2,note:'استجابة جيدة'});th.swaps.push({id:uid(),d:'2026-10-05',stage:1,out:6,in:5,note:'رفض الطفل'});
 for(let k=0;k<o.n;k++)th.sess.push({id:uid(),d:'2026-10-'+String(k+1).padStart(2,'0'),stage:1,items:[1,2,3].map((e,j)=>({e,r:(k+j)%3,n:j==0?'ملاحظة '+k:''})),note:k%3?'':'جلسة جيدة',saved:'2026-10-'+String(k+1).padStart(2,'0')+'T10:00:00Z',abs:k===4});
 return persistArch()}"""
with sync_playwright() as p:
    br=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    ctx=br.new_context(locale="ar-EG",timezone_id="Africa/Cairo",accept_downloads=True); install_routes(ctx)
    ctx.add_init_script("try{localStorage.setItem('nsx_consent_v2','1');sessionStorage.setItem('ar_splash','1')}catch(e){}")
    page=ctx.new_page(); page.set_default_timeout(30000); errs=[]; page.on("pageerror",lambda e: errs.append(str(e)))
    # ---- 1) old version (v8.1 with session tracking): 2 children with plans + 7 and 3 sessions, encrypted
    boot(page,OLD,create=True)
    lens=page.evaluate("SECS.map(s=>s.items.length)"); st=dict(SAMPLE_INFO); st.update(answers(lens))
    page.evaluate("async(s)=>{st=s;renderAll();await archiveSave()}",st); c1=page.evaluate("st['m|cid']")
    st2=dict(st); st2["i|n"]="طفلة تجريبية ٢"; st2["i|sex"]="f"; st2["i|b"]="2020-02-02"
    page.evaluate("async(s)=>{st=s;renderAll();await archiveSave()}",st2); c2=page.evaluate("st['m|cid']")
    page.evaluate(THER,{"cid":c1,"n":7}); page.evaluate(THER,{"cid":c2,"n":3})
    before=page.evaluate("()=>Object.fromEntries(Object.entries(ARCH.cases).map(([k,c])=>[k,JSON.stringify(c.ther.sess)]))")
    R["old_sessions"]={k:len(json.loads(v)) for k,v in before.items()}
    # ---- 2) open v9 on the same device storage
    boot(page,NEW)
    after=page.evaluate("()=>Object.fromEntries(Object.entries(ARCH.cases).map(([k,c])=>[k,JSON.stringify(ensureTher(c).sess)]))")
    R["sessions_preserved_byte_identical"]=all(before[k]==after[k] for k in before)
    page.evaluate("go('spec')"); page.wait_for_timeout(400)
    R["tabs"]=page.evaluate("[...document.querySelectorAll('#p-spec .sp-seg button')].map(b=>b.textContent)")
    R["no_today_view"]=page.evaluate("!document.getElementById('spV-today') && !document.getElementById('spToday')")
    R["legacy_card"]=page.evaluate("(document.getElementById('spHist')||{}).innerText||''")[:90]
    page.screenshot(path=f"{OUT}/plan-tab.png",full_page=True)
    # plan editing still works: add exercise, long-term goals, stage change
    page.evaluate("()=>{spSelect(Object.keys(ARCH.cases)[0]);spRenderAll()}")
    page.fill("#spLGoals","تنظيم حسي يسمح بالمشاركة في أنشطة الفصل\nاستقلالية في الروتين اليومي"); page.dispatch_event("#spLGoals","change"); page.wait_for_timeout(800)
    R["lgoals_saved"]=page.evaluate("ensureTher(curCase()).lgoals")
    R["planBlocks_has_long_goals"]=page.evaluate("planBlocks(curCase()).some(b=>b.t==='الأهداف طويلة المدى')")
    # ---- 3) export view + Export Treatment Plans (all children, with legacy)
    page.evaluate("()=>{spView='export';spRenderAll()}"); page.wait_for_timeout(200)
    page.screenshot(path=f"{OUT}/export-view.png",full_page=True)
    page.check("input[name=pxScope][value=all]"); page.wait_for_timeout(200)
    with page.expect_download() as d: page.click("[data-act=pxRun]")
    fpath=f"{OUT}/plans1.arplan"; d.value.save_as(fpath)
    raw=json.load(open(fpath,encoding='utf-8'))
    R["file_encrypted"]=raw.get("encrypted"); R["file_counts"]=raw.get("counts")
    env=page.evaluate("async(p)=>JSON.parse(await decWith(p,'"+PW+"'))",raw["payload"])
    json.dump(env,open(f"{OUT}/plans1.decrypted.json","w"),ensure_ascii=False,indent=1)
    integ=page.evaluate("async(items)=>await pxHash(items)",env["items"])
    R["integrity_ok"]=integ==env["integrity"]["hash"]
    it=env["items"][0]; pl=it["plan"]
    R["item0"]={"childId":it["child"]["id"],"planId":pl["id"],"version":pl["version"],"goals":[(g["term"],g["text"][:25]) for g in pl["goals"]],"activities":len(pl["activities"]),
                "phases":[(ph["id"],ph["current"],len(ph["activityIds"])) for ph in pl["phases"]],"results":len(pl["assessment"]["results"]),"needs":pl["assessment"]["needs"][:2],"legacy":len(it.get("legacySessions",[]))}
    # version stability: export again without changes -> same version; change plan -> version+1
    with page.expect_download() as d: page.click("[data-act=pxRun]")
    d.value.save_as(f"{OUT}/plans2.arplan"); env2=page.evaluate("async(p)=>JSON.parse(await decWith(p,'"+PW+"'))",json.load(open(f"{OUT}/plans2.arplan"))["payload"])
    page.evaluate("async()=>{const c=curCase();ensureTher(c).plan[2].push(10);await spPlanSave('x')}")
    with page.expect_download() as d: page.click("[data-act=pxRun]")
    d.value.save_as(f"{OUT}/plans3.arplan"); env3=page.evaluate("async(p)=>JSON.parse(await decWith(p,'"+PW+"'))",json.load(open(f"{OUT}/plans3.arplan"))["payload"])
    vid=lambda e:{x["child"]["id"]:x["plan"]["version"] for x in e["items"]}
    R["versions"]={"first":vid(env),"unchanged_reexport":vid(env2),"after_plan_change":vid(env3)}
    # ---- 4) legacy exports
    with page.expect_download() as d: page.click("[data-act=lgCsv]")
    d.value.save_as(f"{OUT}/legacy.csv"); csv=open(f"{OUT}/legacy.csv",encoding="utf-8-sig").read().splitlines()
    R["legacy_csv_rows"]=len(csv)-1; R["legacy_csv_header"]=csv[0]
    with page.expect_download() as d: page.click("[data-act=lgJson]")
    d.value.save_as(f"{OUT}/legacy.json")
    # ---- 5) plan Word/PDF still work
    with page.expect_download() as d: page.click("[data-act=planW]")
    d.value.save_as(f"{OUT}/plan.docx"); R["plan_docx_bytes"]=os.path.getsize(f"{OUT}/plan.docx")
    # ---- 6) archive still holds every legacy session after all of the above
    final=page.evaluate("()=>Object.fromEntries(Object.entries(ARCH.cases).map(([k,c])=>[k,JSON.stringify(ensureTher(c).sess)]))")
    R["sessions_still_identical_after_v9_use"]=all(before[k]==final[k] for k in before)
    R["errors"]=errs
    br.close()
httpd.shutdown()
print(json.dumps(R,ensure_ascii=False,indent=1))
json.dump(R,open(OUT+"/test-results-app1v9.json","w"),ensure_ascii=False,indent=1)

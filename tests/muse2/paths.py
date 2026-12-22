"""Current release contracts, no live endpoints. Run from repository root."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import traceback

from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path("tests").resolve()))
from observe_sync import observe

HTML = Path("App2/source/dist/AR-Session-Tracker.html").read_bytes()
URL = "http://127.0.0.1:8897/"
SID = "m2-session"
failures = []


def check(label, value):
    passed = value is True
    print("PASS" if passed else "FAIL", label, flush=True)
    if not passed:
        failures.append(label)


def fresh(browser):
    p = browser.new_page(service_workers="block")
    p.set_default_timeout(6500)
    p.route("**/*", lambda r: r.fulfill(body=HTML, content_type="text/html; charset=utf-8")
            if r.request.url == URL else r.abort())
    p.goto(URL)
    p.locator("#view").get_by_text("طفل جديد", exact=False).first.wait_for()
    p.evaluate("ARST.Sync.kick=()=>{}")
    return p


def seed(p):
    p.evaluate("""async()=>{
      const {Repo:R,U}=ARST
      await R.saveChild({id:'m2',name:'Synthetic M2'},{isNew:true})
      await R.saveSession({id:'m2-session',childId:'m2',date:U.today(),
        nonce:'m2-nonce',source:{type:'app'},attendance:'present',
        notes:'base',activities:[]},{isNew:true})
    }""")


def edit(p, note):
    p.evaluate("""async note=>{
      const R=ARST.Repo,s=await R.session('m2-session')
      s.notes=note
      await R.saveSession(s,{isNew:false,expectRev:s._rev})
    }""", note)


def go(p, path, selector):
    p.evaluate("x=>ARST.UI.go('#/'+x)", path)
    p.locator(selector).first.wait_for(state="attached")


def backup(p):
    go(p, "backup", "#rstFile")


def body(p):
    return p.evaluate("ARST.Backup.fileBody()")


def live(p):
    return p.evaluate("ARST.DB.getAll('sessions')")


def state(p):
    return p.evaluate("""async()=>ARST.U.canon(await ARST.Backup.stateForRestore())""")


def holds(p):
    return p.evaluate("ARST.Backup.quarantine()")


def button(p, i):
    p.locator(f'#modal:not([hidden]) [data-mv="{i}"]').click()


def title(p, text):
    expect(p.locator("#mTitle")).to_contain_text(text)


def upload(p, payload):
    p.locator("#rstFile").set_input_files(dict(
        name="synthetic.arbak", mimeType="application/json",
        buffer=json.dumps(payload, ensure_ascii=False).encode()))


def merge(p, payload):
    upload(p, payload)
    title(p, "معاينة الاستعادة")
    before = p.locator("#modal").inner_text()
    button(p, 0)
    title(p, "تمت الاستعادة")
    after = p.locator("#modal").inner_text()
    button(p, 0)
    return before, after


def count(p, n):
    expect(p.locator("#view h2").filter(has_text="تعارضات غير محسومة")).to_have_text(
        f"تعارضات غير محسومة ({n})")


def divergent(browser):
    a, b = fresh(browser), fresh(browser)
    seed(a)
    backup(b)
    merge(b, body(a))
    count(b, 0)
    edit(a, "incoming-synthetic")
    edit(b, "local-synthetic")
    await_file = body(a)
    inc, local = await_file["data"]["sessions"][0], live(b)[0]
    check("E5.equal-revisions", inc["id"] == local["id"] == SID and
          inc["rev"] == local["rev"] == 2 and inc["p"]["notes"] != local["p"]["notes"])
    before, after = merge(b, await_file)
    legacy = b.evaluate("""async()=> (await ARST.Repo.sessions())
        .some(x=>x.conflictOf==='m2-session')""")
    print("OBSERVED old E5 live conflictOf match", legacy, flush=True)
    q = holds(b)
    check("E5.exact-incoming", len(q)==1 and q[0]["store"]=="sessions" and q[0]["record"]==inc)
    check("E5.only-local-live", not legacy and live(b)==[local])
    check("E5.first-counts", "للمراجعة 1" in before and "جديدة معزولة 1" in after)
    count(b, 1)
    check("E5.visible-one", b.locator("#view details bdi").all_text_contents().count(SID)==1)
    before, after = merge(b, await_file)
    print("OBSERVED repeat preview includes one divergence", "للمراجعة 1" in before, flush=True)
    check("E5.repeat-zero-new", "جديدة معزولة 0" in after and holds(b)==q and live(b)==[local])
    count(b, 1)
    b.reload()
    count(b, 1)
    check("E5.reload", holds(b)==q and live(b)==[local])
    with b.expect_download() as download:
        b.locator('[data-a="downloadBackup"]').first.click()
    exported = json.loads(download.value.path().read_bytes())
    c = fresh(browser)
    backup(c)
    merge(c, exported)
    count(c, 1)
    recovered = holds(c)
    check("E5.fresh-profile-recovery", recovered==q and len(q)==1 and
          recovered[0]["record"]==inc and live(c)==[local])
    return c, recovered


def replace(p, cancel=False):
    title(p, "معاينة الاستعادة")
    button(p, 1)
    title(p, "معاينة الاستبدال الكامل")
    button(p, 1)
    title(p, "تأكيد الاستبدال الكامل")
    if cancel:
        button(p, 1)
        return
    p.fill("#mIn", "استبدال")
    button(p, 0)
    title(p, "تمت الاستعادة")
    button(p, 0)


def recovery(browser):
    p, q = divergent(browser)
    target = body(p)
    p.evaluate("""async()=>ARST.Repo.saveChild({id:'extra',name:'Synthetic extra'},{isNew:true})""")
    pre = state(p)
    upload(p, target)
    replace(p, True)
    check("E6.cancel", state(p)==pre)
    old = p.evaluate("async()=> (await ARST.Backup.snapshots()).map(x=>x.id)")
    upload(p, target)
    replace(p)
    check("E6.replace-removes-extra", not p.evaluate("ARST.Repo.childList().some(c=>c.id==='extra')"))
    snap = p.evaluate("""async ids=>(await ARST.Backup.snapshots()).find(
        x=>!ids.includes(x.id)&&x.reason==='قبل الاستعادة replace')?.id""", old)
    check("E6.new-safety-copy", bool(snap))
    p.locator(f'[data-a="snapRestore"][data-id="{snap}"]').click()
    replace(p)
    restored = body(p)
    original = json.loads(pre)
    check("E6.recover-before-image", all(restored["data"][k]==original[k]
          for k in ("children","sessions","plans")) and len(original["children"])==2)
    check("E6.held-retained", len(q)==1 and holds(p)==q)
    count(p, 1)


def integrity(browser):
    p = fresh(browser)
    seed(p)
    backup(p)
    f = body(p)
    canonical = json.dumps(f["data"],sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
    digest = hashlib.sha256(canonical.encode("utf8")).hexdigest()
    check("E8.python-hash", f["integrity"]["alg"]=="SHA-256" and
          f["integrity"]["of"]=="data" and digest==f["integrity"]["hash"])
    bad = copy.deepcopy(f)
    bad["data"]["children"][0]["p"]["name"] = "Altered synthetic"
    before = state(p)
    upload(p,bad)
    expect(p.locator("#modal:not([hidden])")).to_contain_text("مش مطابقة")
    check("E7.rejected-no-change", state(p)==before and
          p.locator("#modal .mbtns button").count()==1)


def child(browser):
    p = fresh(browser)
    seed(p)
    initial = live(p)
    def visible():
        return p.evaluate("ARST.Repo.childList().some(x=>x.id==='m2')")
    def records(expected):
        go(p,"records","#view")
        p.wait_for_function("""v=>location.hash==='#/records' && Array.isArray(ARST.UI.recList)
          && ARST.UI.recList.some(s=>s.id==='m2-session')===v""",arg=expected,timeout=6000)
    records(True)
    go(p,"childform/edit/m2",'[data-a="delChild"]')
    p.click('[data-a="delChild"]')
    button(p,0)
    p.wait_for_function("()=>!ARST.Repo.childList().some(c=>c.id==='m2')",timeout=6000)
    records(False)
    check("D7.hidden-not-lost", not visible() and live(p)==initial and len(initial)==1)
    go(p,"trash",'[data-a="restoreChild"]')
    p.click('[data-a="restoreChild"][data-id="m2"]')
    p.wait_for_function("()=>ARST.Repo.childList().some(c=>c.id==='m2')",timeout=6000)
    records(True)
    check("D7.visible-restored", visible() and live(p)==initial)


DELETE = """async ([code,mode])=>{
 const {Repo:R,Sync:S,DB,U,Backup:B}=ARST;
 S.kick=()=>{};
 if(mode!=='offline')await S.pair(S.decode(code));
 S.transport={post:(_,body)=>window.mockPost(body)};
 const id='s-m2',childId='m2';
 await R.saveChild({id:childId,name:'Synthetic M2'},{isNew:true});
 await R.saveSession({id,childId,nonce:'del',date:U.today(),activities:[]},{isNew:true});
 if(mode!=='offline'){
   await S.run(true);
   if((await window.mockPost(null)).active!==1)throw Error('setup')
 }
 let active=false;
 try{await R.purge('sessions',id,'session')}catch(e){active=e.message==='NOT_IN_TRASH'}
 await R.setDeleted('sessions',id,true,'session');
 if(mode==='confirmed'){
   await S.run(true);
   if((await window.mockPost(null)).active!==0)throw Error('ack')
 }
 const row=await DB.get('sessions',id),old=(await B.snapshots()).map(x=>x.id);
 let result='';
 try{await R.purge('sessions',id,'session')}catch(e){result=e.code||e.message}
 const kept=!!(await DB.get('sessions',id));
 const copies=(await DB.getAll('snapshots')).filter(x=>!old.includes(x.id));
 const valid=copies.some(x=>x.p.data.sessions.some(y=>U.canon(y)===U.canon(row)));
 return {active,kept,valid,blocked:result==='DELETE_NOT_CONFIRMED',ok:!result}
}"""


def deletion(browser):
    for mode in ("offline","pending","confirmed"):
        r = observe(browser, HTML, mode, DELETE)
        check("D6."+mode,r["active"] and (r["ok"] and not r["kept"] and r["valid"]
              if mode=="confirmed" else r["kept"] and r["blocked"]))


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome",args=["--disable-background-networking"])
    for test in (recovery,integrity,child,deletion):
        try:
            test(browser)
            print("COMPLETE",test.__name__,flush=True)
        except Exception as exc:
            failures.append(test.__name__)
            print("INCOMPLETE",test.__name__,type(exc).__name__,
                  [x.lineno for x in traceback.extract_tb(exc.__traceback__) if x.filename==__file__],flush=True)
        finally:
            for context in list(browser.contexts):
                context.close()
    browser.close()
sys.exit(bool(failures))

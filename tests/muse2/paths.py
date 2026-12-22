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
        if label.startswith("D6."): raise AssertionError(label)


def fresh(browser,events=None):
    p = browser.new_page(service_workers="block")
    p.set_default_timeout(6500)
    p.route("**/*", lambda r: r.fulfill(body=HTML, content_type="text/html; charset=utf-8")
            if r.request.url == URL else r.abort())
    if events is not None:
        def category(m):
            if m.type not in ("warning","error"): return
            if m.type=="error" and ("ERR_INTERNET_DISCONNECTED" in m.text or "Failed to load resource" in m.text):
                events.append("resource")
            elif m.type=="warning" and "font" in m.text.lower(): events.append("font-warning")
            else: events.append(m.type)
        p.on("pageerror",lambda e:events.append("exception"))
        p.on("console",category)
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
    b.evaluate("""async()=>ARST.Repo.saveChild({id:'sentinel',name:'Synthetic sentinel'},{isNew:true})""")
    incoming_file = body(a)
    inc, local = incoming_file["data"]["sessions"][0], live(b)[0]
    check("E5.equal-revisions", inc["id"] == local["id"] == SID and
          inc["rev"] == local["rev"] == 2 and inc["p"]["notes"] != local["p"]["notes"])
    before, after = merge(b, incoming_file)
    check("E5.total-label", "إجمالي الاختلافات للمراجعة 1" in before and "منها تعارضات جديدة معزولة 1" in after)
    legacy = b.evaluate("""async()=> (await ARST.Repo.sessions())
        .some(x=>x.conflictOf==='m2-session')""")
    print("OBSERVED old E5 live conflictOf match", legacy, flush=True)
    q = holds(b)
    check("E5.exact-incoming", len(q)==1 and q[0]["store"]=="sessions" and q[0]["record"]==inc)
    check("E5.only-local-live", not legacy and live(b)==[local])
    check("E5.local-only-child-kept", b.evaluate("ARST.Repo.childList().some(c=>c.id==='sentinel')"))
    check("E5.first-counts", "للمراجعة 1" in before and "جديدة معزولة 1" in after)
    count(b, 1)
    check("E5.visible-one", b.locator("#view details bdi").all_text_contents().count(SID)==1)
    before, after = merge(b, incoming_file)
    print("OBSERVED repeat preview includes one divergence", "للمراجعة 1" in before, flush=True)
    check("E5.repeat-label", "إجمالي الاختلافات للمراجعة 1" in before and "منها تعارضات جديدة معزولة 0" in after)
    check("E5.repeat-zero-new", "جديدة معزولة 0" in after and holds(b)==q and live(b)==[local])
    count(b, 1)
    # The preview counts input conflicts; the result counts new holds only.
    check("E5.repeat-preview-divergence", "للمراجعة 1" in before)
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
    p.evaluate("""async()=>ARST.Repo.saveSession({id:'extra-s',childId:'extra',
        nonce:'m2-extra',date:ARST.U.today(),activities:[],notes:'local only'},{isNew:true})""")
    pre = state(p)
    upload(p, target)
    replace(p, True)
    check("E6.cancel", state(p)==pre)
    old = p.evaluate("async()=> (await ARST.Backup.snapshots()).map(x=>x.id)")
    upload(p, target)
    replace(p)
    check("E6.replace-removes-extra", len(live(p))==1 and not p.evaluate("ARST.Repo.childList().some(c=>c.id==='extra')"))
    snap = p.evaluate("""async ids=>(await ARST.Backup.snapshots()).find(
        x=>!ids.includes(x.id)&&x.reason==='قبل الاستعادة replace')?.id""", old)
    check("E6.new-safety-copy", bool(snap))
    p.locator(f'[data-a="snapRestore"][data-id="{snap}"]').click()
    replace(p)
    restored = body(p)
    original = json.loads(pre)
    check("E6.recover-before-image", all(restored["data"][k]==original[k]
          for k in ("children","sessions","plans")) and len(original["children"])==3 and len(original["sessions"])==2)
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



def linked_ui(browser):
    """One synthetic sheet, entirely in a local Node subprocess."""
    import subprocess
    from observe_sync import NODE
    with subprocess.Popen(["node","-e",NODE], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          encoding="utf8") as proc:
        try:
            def post(data):
                proc.stdin.write(json.dumps(data)+"\n")
                proc.stdin.flush()
                return json.loads(proc.stdout.readline())
            code=json.loads(proc.stdout.readline())
            p=fresh(browser)
            p.expose_function("mockPost",post)
            empty=body(p)
            p.evaluate("""async code=>{
              const S=ARST.Sync
              await S.pair(S.decode(code))
              S.transport={post:(_,data)=>window.mockPost(data)}
            }""",code)
            seed(p)
            p.evaluate("ARST.Sync.run(true)")
            check("D6.remote-baseline", post(None)["active"]==1)
            backup(p)
            initial=state(p)
            upload(p, empty)
            title(p,"معاينة الاستعادة")
            button(p,1)
            title(p,"معاينة الاستبدال الكامل")
            expect(p.locator("#modal")).to_contain_text("الاستبدال موقوف")
            check("E6.linked-ui-block",p.locator("#modal .mbtns button").count()==1 and
                  not p.locator("#mIn").count() and state(p)==initial and post(None)["active"]==1)
            button(p,0)
            p.evaluate("ARST.Repo.setDeleted('sessions','m2-session',true,'session')")
            p.evaluate("ARST.Sync.run(true)")
            check("D6.remote-confirmed",post(None)=={"rows":1,"active":0})
            selector='[data-a="purgeSession"][data-id="m2-session"]'
            go(p,"trash",selector)
            expect(p.locator(selector)).to_be_enabled()
            check("D6.pre-delete-single", len(live(p))==1 and bool(live(p)[0]["del"]))
            deleted=live(p)
            ids=p.evaluate("async()=> (await ARST.Backup.snapshots()).map(x=>x.id)")
            p.click(selector)
            button(p,1)
            check("D6.cancel",live(p)==deleted and len(deleted)==1)
            check("D6.no-snapshot-on-cancel",ids==p.evaluate("async()=> (await ARST.Backup.snapshots()).map(x=>x.id)"))
            # Pause after durable verification but before the purge transaction.
            p.evaluate("""()=>{
                const B=ARST.Backup, original=B.verifiedSnapshot.bind(B)
                B.verifiedSnapshot=async(...args)=>{
                    const witness=await original(...args)
                    await new Promise(resolve=>window.allowCommit=resolve)
                    return witness
                }
            }""")
            p.click(selector)
            button(p,0)
            p.wait_for_function("()=>typeof window.allowCommit==='function'")
            check("D6.snapshot-before-commit",live(p)==deleted and
                  p.evaluate("async ids=>(await ARST.Backup.snapshots()).filter(s=>!ids.includes(s.id)).length",ids)==1)
            p.evaluate("window.allowCommit()")
            p.wait_for_function("async()=>!(await ARST.DB.get('sessions','m2-session'))",timeout=8000)
            expect(p.locator(selector)).to_have_count(0)
            copies=p.evaluate("""async ids=>(await ARST.DB.getAll('snapshots'))
              .filter(x=>!ids.includes(x.id)).map(x=>x.p.data.sessions)""",ids)
            print("OBSERVED D6 snapshot delta",len(copies),flush=True)
            check("D6.single-slot",len(copies)==1)
            check("D6.confirmed-ui-safety",deleted in copies)
            check("D6.confirmed-ui-absent",live(p)==[])
            check("D6.confirmed-ui-remote",post(None)=={"rows":1,"active":0})
            evidence=p.evaluate("""async ids=>{
                const {DB}=ARST
                const events=(await DB.getAll('audit')).filter(e=>e.entityId==='m2-session'&&e.action==='purge')
                const event=events[0]
                if(events.length!==1||!event.confirmed||ids.includes(event.snapshot))return []
                return (await DB.get('snapshots',event.snapshot))?.p?.data.sessions
            }""",ids)
            check("D6.audit-points-to-exact-before-image",evidence==deleted)
        finally:
            proc.terminate()


def encrypted(browser):
    p=fresh(browser)
    seed(p)
    edit(p,"synthetic remote revision")
    inc=body(p)
    b=fresh(browser)
    b.evaluate("ARST.Sec.migrate({enabled:true,pass:crypto.randomUUID()})")
    seed(b)
    edit(b,"synthetic local revision")
    # Keep the child identical so only the session diverges.
    b.evaluate("""async f=>{
      f.data.children=[]; f.counts.children=0; f.data.audit=[]; f.counts.audit=0
      window.syntheticIncoming=await ARST.Backup.seal(f)
    }""",inc)
    f=b.evaluate("window.syntheticIncoming")
    backup(b)
    merge(b,f)
    count(b,1)
    held=holds(b)
    protected=b.evaluate("""async()=>{
      const rows=(await ARST.DB.getAll('audit')).filter(x=>x.entity==='quarantine')
      return rows.length===1 && ARST.Codec.isEnc(rows[0].p.after)
    }""")
    check("E5.encrypted-at-rest",protected and len(held)==1 and held[0]["record"]==inc["data"]["sessions"][0])
    check("E5.encrypted-local",b.evaluate("async()=> (await ARST.Repo.session('m2-session')).notes")== "synthetic local revision")


if __name__=="__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome",args=["--disable-background-networking"])
        for test in (recovery,integrity,child,deletion,*([linked_ui]*10),encrypted):
            try:
                test(browser)
                print("COMPLETE",test.__name__,flush=True)
            except Exception as exc:
                failures.append(test.__name__)
                print("INCOMPLETE",test.__name__,type(exc).__name__,
                      [x.lineno for x in traceback.extract_tb(exc.__traceback__) if x.filename==__file__],flush=True)
                if test in (deletion,linked_ui): break
            finally:
                for context in list(browser.contexts):
                    context.close()
        browser.close()
    sys.exit(bool(failures))

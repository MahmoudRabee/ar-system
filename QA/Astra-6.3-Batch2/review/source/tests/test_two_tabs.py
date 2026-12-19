"""Two real Chrome pages on one disposable origin. All network intercepted."""
from pathlib import Path
import hashlib
import json
import sys
from playwright.sync_api import sync_playwright

html = Path(sys.argv[1]).read_bytes()
url = 'http://127.0.0.1:8897/'
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    ctx = browser.new_context(service_workers="block")
    ctx.route("**/*", lambda r: r.fulfill(body=html,content_type="text/html; charset=utf-8")
              if r.request.url == url else r.abort())
    a,b = ctx.new_page(),ctx.new_page()
    for page in (a,b):
        page.goto(url)
        page.locator("#view").get_by_text("طفل جديد", exact=False).first.wait_for()
        page.evaluate("""()=>{ARST.Sync.kick=()=>{};window.calls=0;
            ARST.Sync.transport={post:async()=>{window.calls++;throw Error("network")}}}""")
    a.evaluate("""async()=>{
        const {Repo:R,Sync:S,U}=ARST;
        await S.pair({url:'https://a.invalid',token:'dummy',centerId:'lab'});
        await R.saveChild({id:'fixture',name:'وهمي'},{isNew:true});
        await R.saveSession({id:'tabs',childId:'fixture',nonce:'tabs',date:U.today(),activities:[]},{isNew:true});
        await R.setDeleted('sessions','tabs',true,'session')
    }""")
    b.evaluate("""async()=>{await ARST.Sync.pair({url:'https://b.invalid',token:'dummy2',centerId:'lab'})}""")
    checks = a.evaluate("""async()=>{
        const {Repo:R,Sync:S,DB}=ARST;
        const switched=(await DB.get('meta','sync')).v.url==='https://b.invalid';
        await S.run(true).catch(()=>{});
        let blocked=false;
        try{await R.purge('sessions','tabs','session')}catch(e){blocked=e.code==='DELETE_NOT_CONFIRMED'}
        return {switched,blocked,held:!!(await DB.get('sessions','tabs'))?.del,noSend:window.calls===0}
    }""")
    print(json.dumps(dict(sha256=hashlib.sha256(html).hexdigest(),checks=checks)))
    browser.close()
    sys.exit(int(not all(checks.values())))

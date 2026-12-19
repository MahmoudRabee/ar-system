"""Release-channel trash UI in an isolated, offline Chromium profile."""
import hashlib
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def inspect(html):
    checks = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(service_workers="block", viewport={"width":390,"height":844})
        page.set_default_timeout(5000)
        url = "http://127.0.0.1:8897/"
        page.route("**/*", lambda r: r.fulfill(body=html, content_type="text/html; charset=utf-8")
                   if r.request.url == url else r.abort())
        page.goto(url)
        page.locator("#view").get_by_text("طفل جديد", exact=False).first.wait_for()
        page.evaluate("""async()=>{
            const {Repo:R,Sync:S,U}=ARST;
            S.kick=()=>{};
            await R.saveChild({id:'lab-child',name:'وهمي'},{isNew:true});
            await R.saveSession({id:'lab-session',childId:'lab-child',nonce:'ui-test',date:U.today(),activities:[]},{isNew:true});
            await R.setDeleted('sessions','lab-session',true,'session');
            location.hash='#/trash';
        }""")
        def button(action):
            return page.locator('#view [data-a="'+action+'"][data-id="lab-session"]')
        button("restoreSession").wait_for()
        def row():
            return page.evaluate("""async()=>{
                const s=await ARST.DB.get('sessions','lab-session');
                return [!!s?.del,!!s?.deleteHold,!!s]
            }""")
        checks["unknownExplained"]="الأصل غير معروف" in page.locator("#view").inner_text()
        checks["purgeUnavailable"]=not button("purgeSession").count() or not button("purgeSession").is_enabled()
        checks["parkAvailable"]=button("holdDelete").is_visible()
        if checks["parkAvailable"]:
            button("holdDelete").click()
            button("resumeDelete").wait_for()
            checks["parked"]=row()==[True,True,True]
            page.reload()
            button("resumeDelete").wait_for()
            checks["persists"]=row()==[True,True,True] and "محفوظة محليًا" in page.locator("#view").inner_text()
            checks["resumeBlocked"]=not button("resumeDelete").is_enabled()
            button("restoreSession").click()
            button("restoreSession").wait_for(state="detached")
            checks["restored"]=row()==[False,False,True]
        browser.close()
    return checks


if __name__ == "__main__":
    html = Path(sys.argv[1]).read_bytes()
    checks = inspect(html)
    print(json.dumps(dict(sha256=hashlib.sha256(html).hexdigest(), checks=checks)))
    sys.exit(int(not all(checks.values())))

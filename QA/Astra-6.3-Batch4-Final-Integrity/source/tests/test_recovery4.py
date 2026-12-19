"""Offline synthetic release recovery. Run with APP.html OUTPUT.json."""
import hashlib
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def inspect(html):
    checks = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(service_workers="block", viewport={"width": 390, "height": 844})
        page.set_default_timeout(6000)
        url = "http://127.0.0.1:8899/"
        page.route("**/*", lambda r: r.fulfill(body=html, content_type="text/html; charset=utf-8")
                   if r.request.url == url else r.abort())
        page.goto(url)
        page.locator("#view").get_by_text("طفل جديد").first.wait_for()
        page.evaluate("""async()=>{
          const {Repo:R,Sync:S,U,DB}=ARST;
          S.kick=()=>{};
          await R.saveChild({id:"kid",name:"Synthetic"},{isNew:true});
          await R.saveSession({id:"rec",childId:"kid",nonce:"fixture",date:U.today(),
            activities:[],notes:"retained"},{isNew:true});
          await DB.tx(["meta"],"readwrite",s=>{
            s.meta.put({key:"route:rec",v:{u:"original",sheet:"test-sheet"}});
            s.meta.put({key:"late:other",v:{id:"other",at:U.now(),unresolved:true}})
          });
          await R.setDeleted("sessions","rec",true,"session");
          location.hash="#/trash"
        }""")

        def button(action):
            return page.locator(f'#view [data-a="{action}"][data-id="rec"]')

        def row():
            return page.evaluate('()=>ARST.DB.get("sessions","rec")')

        before = row()
        button("holdDelete").click()
        button("lostDelete").click()
        page.locator('#modal [data-mv="1"]').click()
        checks["cancel"] = row() == dict(before, deleteHold=True)
        button("lostDelete").click()
        page.locator('#modal [data-mv="0"]').click()
        button("reopenDelete").wait_for()
        page.reload()
        button("reopenDelete").wait_for()
        checks["offlineArchive"] = row() == dict(before, deleteHold=True, deleteLost=True)
        checks["disabled"] = (button("restoreSession").is_disabled() and
                              button("purgeSession").is_disabled() and not button("resumeDelete").count())
        checks["lateAlert"] = "other" in page.locator('#view [role="alert"]').inner_text()
        checks["blocked"] = page.evaluate("""async()=>{
          const {Repo:R}=ARST;
          const results=[];
          for(const fn of [()=>R.holdDelete("rec",false),
            ()=>R.setDeleted("sessions","rec",false,"session"),
            ()=>R.purge("sessions","rec","session")]){
            try{await fn();results.push("unexpected")}catch(e){results.push(e.code||e.message)}
          }
          return results
        }""") == ["DELETE_ARCHIVED", "DELETE_ARCHIVED", "DELETE_NOT_CONFIRMED"]
        button("reopenDelete").click()
        page.locator('#modal [data-mv="0"]').click()
        button("resumeDelete").wait_for()
        checks["stillHeld"] = button("resumeDelete").is_disabled() and row() == dict(before, deleteHold=True)
        button("restoreSession").click()
        button("restoreSession").wait_for(state="detached")
        restored = row()
        checks["content"] = not restored["del"] and restored["p"] == before["p"]
        checks["provenance"] = page.evaluate("""async()=>{
          const {DB}=ARST,route=(await DB.get("meta","route:rec")).v;
          const events=(await DB.getAll("audit")).filter(a=>a.entityId==="rec"&&a.scope==="original");
          return route.u==="original"&&route.sheet==="test-sheet"&&
            events.every(a=>a.action==="restore"||a.sheet===route.sheet)&&
            events.map(a=>a.action).join(",")==="delete,delete-hold,delete-lost,delete-reopen,restore"
        }""")
        browser.close()
    return checks


if __name__ == "__main__":
    html = Path(sys.argv[1]).read_bytes()
    checks = inspect(html)
    result = json.dumps(dict(sha256=hashlib.sha256(html).hexdigest(), checks=checks), indent=2)
    Path(sys.argv[2]).write_text(result + "\n", encoding="utf-8")
    print(result)
    sys.exit(int(not all(checks.values())))

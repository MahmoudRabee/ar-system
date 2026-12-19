"""Batch 2 local-only browser contracts. No real profiles, requests or credentials."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, hashlib, sys

def inspect(browser, html):
    page = browser.new_page(service_workers="block")
    origin = "http://127.0.0.1:8777/"
    external = []
    def guard(route):
        if route.request.url == origin:
            return route.fulfill(body=html, content_type="text/html; charset=utf-8")
        external.append(route.request.resource_type)
        route.abort()
    page.route("**/*", guard)
    page.goto(origin)
    page.locator("#view").get_by_text("طفل جديد",exact=False).first.wait_for()
    page.evaluate("""async()=>{await ARST.Meta.set("sync",{enabled:true,token:"fixture",url:"https://example.invalid/"})}""")
    page.reload()
    page.locator("#view").get_by_text("طفل جديد",exact=False).first.wait_for()
    result=page.evaluate("""async()=>{
      const {DB,Backup:B,Repo:R,Sync:S,Meta:M,U,Codec:C}=ARST;
      const res={oldTrialCredentialCleared:!(await DB.get('meta','sync'))?.v && !M.get('sync')};
      const body=await B.fileBody();
      res.validBackup=!!await B.validate(body);
      delete body.integrity.bind;
      try{await B.validate(body);res.missingBindBlocked=false}catch(e){res.missingBindBlocked=e.status==='channel'}
      const row={childId:'fixture',date:U.today(),notes:'synthetic',activities:[],conflictOf:'original',id:'legacy~copy'};
      await R.saveSession(row,{isNew:true});
      await R.loadStats();
      res.historyFiltered=!(await R.sessions()).length && !(await R.session(row.id));
      res.statsFiltered=!(R.stats.get(row.childId)?.count);
      res.storageRetained=!!await DB.get('sessions',row.id);
      res.uploadFiltered=!(await S.dirty(true)).includes(row.id) && !(await S.payload(row.id));
      await S.loadRevs();
      res.tallyFiltered=S.tally().total===0;
      const rec=await DB.get('sessions',row.id);
      rec.p=await C.encWith(rec.p,'synthetic',C.newSalt());
      C.pass='synthetic';
      await DB.tx(['sessions'],'readwrite',s=>{s.sessions.put(rec)});
      await R.loadStats();
      res.encryptedFiltered=!(await R.sessions()).length && !R.stats.get(row.childId)?.count && !(await S.dirty(true)).includes(row.id);
      const now=Date.now;S.on=()=>true;S.revs=new Map([['x',2]]);S.revsLoaded=true;
      res.transientAllowed=S.healthy();
      try{Date.now=()=>now()+660000;res.stuckNotHealthy=!S.healthy()}finally{Date.now=now}
      return res
    }""")
    result["noExternalRequests"]=not external
    page.context.close()
    return result

if __name__=="__main__":
    html=Path(sys.argv[1]).read_bytes()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome")
        checks=inspect(browser,html)
        browser.close()
    print(json.dumps(dict(sha256=hashlib.sha256(html).hexdigest(),checks=checks)))
    sys.exit(int(not all(checks.values())))

"""From repo root pass the locally built release-channel HTML. No backup is written."""
import sys, json, hashlib
from pathlib import Path
sys.path.insert(0,str(Path('tests').resolve()))
from test_batch3 import SCRIPT,run
from playwright.sync_api import sync_playwright

html=Path(sys.argv[1]).read_bytes()
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome')
    # Capture the snapshot inside the synthetic late-edit scenario. Keep it in memory.
    import test_batch3 as suite
    suite.SCRIPT=SCRIPT.replace('return {local,snap,attempts', '''
 const receipt=(await DB.getAll('audit')).find(a=>a.action==='purge'&&a.entityId===id);
 const safety=await DB.get('snapshots',receipt.snapshot);
 const file=await B.snapFile(safety);
 return {file,local,snap,attempts''')
    from test_integrity4 import LAB
    suite.NODE=LAB
    suite.SCRIPT=suite.SCRIPT.replace('const rejected=await window.mockPost(data);',
               "const rejected=await window.mockPost(data);await window.mockPost('manual');")
    late=run(browser,html,'late-edit')
    file=late.pop('file')
    ctx=browser.new_context(service_workers='block')
    page=ctx.new_page()
    url='http://127.0.0.1:8897/'
    page.route('**/*', lambda r:r.fulfill(body=html,content_type='text/html; charset=utf-8')
               if r.request.url==url else r.abort())
    page.goto(url)
    page.wait_for_function("()=>window.ARST && document.querySelector('#view')?.textContent.trim()")
    result=page.evaluate("""async file=>{
      const {DB,Backup:B,Repo:R,Sync:S,Codec}=ARST;
      const empty=(await DB.getAll('sessions')).length===0;
      const preview=await B.preview(file,'merge',null,'synthetic');
      await B.restore(file,'merge',null,null,{preview});
      const rows=await DB.getAll('sessions');
      const row=rows[0];
      await R.setDeleted('sessions',row.id,false,'session');
      const active=await R.session(row.id);
      return {empty,one:rows.length===1,inTrash:!!row.del,offline:!S.on(),
        recovered:active?.notes==='fixture'&&!active._del}
    }""",file)
    browser.close()
    print(json.dumps(dict(app=hashlib.sha256(html).hexdigest(),late=late,checks=result)))
    sys.exit(int(not all(result.values()) or late['remote']['active']!=1))

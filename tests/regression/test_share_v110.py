from playwright.sync_api import sync_playwright
import json,os
A2='file:///home/claude/ar2/AR-System/App2-AR-Session-Tracker/AR-Session-Tracker.html'
R={}
MOCK="""(()=>{window.__shares=[];window.__shareMode=window.__shareMode||'ok';
 Object.defineProperty(window,'isSecureContext',{value:true,configurable:true});
 navigator.canShare=(d)=>!!(d&&d.files&&d.files.length);
 navigator.share=async(d)=>{const f=d.files[0];window.__shares.push({name:f.name,type:f.type,size:f.size,text:await f.text()});
   if(window.__shareMode==='abort'){const e=new Error('x');e.name='AbortError';throw e}
   if(window.__shareMode==='deny'){const e=new Error('x');e.name='NotAllowedError';throw e}}})();"""
def mk(b,mock=True,standalone=False,ua=None):
    kw=dict(viewport={'width':390,'height':844},accept_downloads=True,locale='ar-EG',timezone_id='Africa/Cairo',has_touch=True,is_mobile=True)
    if ua: kw['user_agent']=ua
    c=b.new_context(**kw); c.add_init_script("try{sessionStorage.setItem('ar_splash','1')}catch(e){}")
    if mock: c.add_init_script(MOCK)
    if standalone: c.add_init_script("(()=>{const o=window.matchMedia.bind(window);window.matchMedia=q=>/display-mode/.test(q)?{matches:true,media:q,addListener(){},removeListener(){},addEventListener(){},removeEventListener(){}}:o(q)})()")
    return c
def op(c):
    pg=c.new_page(); pg._L=[]; pg.on('pageerror',lambda e:pg._L.append(str(e)[:150])); pg.on('dialog',lambda d:d.accept('x'))
    pg.goto(A2); pg.wait_for_function("()=>!document.body.classList.contains('booting')",timeout=20000); pg.wait_for_timeout(500); return pg
go=lambda pg,h,ms=500:(pg.evaluate("h=>ARST.UI.go(h)",h),pg.wait_for_timeout(ms))
def imp(pg,f='/home/claude/nine.csv'):
    go(pg,'#/import',400); pg.set_input_files('#impFile',f); pg.wait_for_selector('[data-a=impApply]',timeout=20000); pg.click('[data-a=impApply]'); pg.wait_for_selector('.ok-card',timeout=20000); pg.wait_for_timeout(400)
def banner(pg): return pg.evaluate("(document.getElementById('banner')||{}).className+'|'+(document.getElementById('banner')||{innerText:''}).innerText.slice(0,90).replace(/\\n/g,' ')")
def one_session(pg,idx):
    go(pg,'#/session/new/C-%03d'%idx,900)
    if pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-mv]')"): pg.click('#modal [data-mv="1"]'); pg.wait_for_timeout(300)
    for i in range(len(pg.query_selector_all('.act'))): pg.locator('.act').nth(i).locator('.rb.r3').click(); pg.wait_for_timeout(20)
    pg.click('#saveBtn'); pg.wait_for_timeout(700)
    for _ in range(3):
        if pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-mv]')"): pg.click('#modal [data-mv="0"]'); pg.wait_for_timeout(300)
with sync_playwright() as p:
    b=p.chromium.launch()
    c=mk(b); pg=op(c); imp(pg); go(pg,'#/',600)
    R['1_banner_before_any_backup']=banner(pg)
    R['1_install_card_visible_in_browser']=pg.evaluate("!!document.querySelector('.card.install')")
    # ---- share flow: cancel then success
    pg.evaluate("document.querySelector('#banner [data-a=backupNow]').click()"); pg.wait_for_selector('#shareGoBtn',timeout=8000)
    R['2_modal_text']=pg.inner_text('#modal')[:130].replace('\n',' | ')
    pg.evaluate("window.__shareMode='abort'"); pg.click('#shareGoBtn'); pg.wait_for_timeout(700)
    R['3_after_cancel']={'banner':banner(pg).split('|')[0],'modal_open':pg.evaluate("!!document.getElementById('shareGoBtn')"),'external_marked':pg.evaluate("!!ARST.Meta.get('backup',{}).lastExternalAt")}
    pg.evaluate("window.__shareMode='ok'"); pg.click('#shareGoBtn'); pg.wait_for_timeout(900)
    sh=pg.evaluate("window.__shares"); R['4_shared_file']={'count':len(sh),'name':sh[-1]['name'],'type':sh[-1]['type'],'size_kb':round(sh[-1]['size']/1024,1)}
    body=json.loads(sh[-1]['text']); R['4_shared_file'].update({'format':body.get('format'),'children':body.get('counts',{}).get('children'),'has_hash':bool(body.get('integrity') or body.get('sha256') or body.get('hash'))})
    open('/home/claude/shared_backup.txt','w',encoding='utf-8').write(sh[-1]['text'])
    go(pg,'#/',600); R['5_banner_after_share']=banner(pg)
    R['5_external_method']=pg.evaluate("ARST.Meta.get('backup',{}).lastExternalMethod")
    # ---- nudge after 3 sessions without external copy (reset the counter first)
    pg.evaluate("async()=>{const b=ARST.Meta.get('backup',{});b.changesSinceExternal=0;await ARST.Meta.set('backup',b)}")
    for k in (1,2,3): one_session(pg,k)
    pg.wait_for_timeout(1800)
    R['6_nudge_after_3']=pg.evaluate("!!document.querySelector('.toast.nudge')")
    if R['6_nudge_after_3']:
        pg.evaluate("document.querySelector('.toast.nudge [data-a=backupNow]').click()"); pg.wait_for_selector('#shareGoBtn',timeout=8000); R['6_nudge_opens_share']=True
        pg.click('#shareGoBtn'); pg.wait_for_timeout(800)
        sh2=pg.evaluate('window.__shares'); open('/home/claude/shared_backup.txt','w',encoding='utf-8').write(sh2[-1]['text']); R['6_shared_after_nudge_sessions']=json.loads(sh2[-1]['text']).get('counts',{}).get('sessions')
    # ---- deny -> fallback download
    pg.evaluate("window.__shareMode='deny'"); go(pg,'#/backup',700)
    pg.evaluate("document.querySelector('[data-a=shareBackup]').click()"); pg.wait_for_selector('#shareGoBtn',timeout=8000)
    with pg.expect_download(timeout=8000) as d: pg.click('#shareGoBtn')
    R['7_fallback_download_name']=d.value.suggested_filename
    # ---- protection checklist
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300); go(pg,'#/backup',700)
    R['8_checklist']=pg.evaluate("[...document.querySelectorAll('.chk li')].map(l=>l.className+':'+l.textContent.trim().slice(0,38))")
    R['errors_main']=pg._L[:3]; c.close()
    # ---- restore the shared .txt on a fresh device
    c2=mk(b,mock=False); pg2=op(c2); go(pg2,'#/backup',700)
    pg2.set_input_files('#rstFile','/home/claude/shared_backup.txt'); pg2.wait_for_selector('#modal [data-mv="0"]',timeout=15000); pg2.click('#modal [data-mv="0"]'); pg2.wait_for_timeout(1800)
    R['9_restore_from_txt']=pg2.evaluate("async()=>({children:(await ARST.DB.getAll('children')).length,sessions:(await ARST.Repo.sessions({})).length})"); R['9_errors']=pg2._L[:3]; c2.close()
    # ---- no share support -> download-only UI
    c3=mk(b,mock=False); pg3=op(c3); imp(pg3); go(pg3,'#/',500)
    R['10_no_share_banner']=banner(pg3); go(pg3,'#/backup',600); R['10_backup_buttons']=pg3.evaluate("[...document.querySelectorAll('#view [data-a=shareBackup], #view [data-a=downloadBackup]')].map(e=>e.dataset.a)"); c3.close()
    # ---- install card: standalone hides; iOS text; dismiss persists
    c4=mk(b,mock=False,standalone=True); pg4=op(c4); go(pg4,'#/',500); R['11_install_card_when_standalone']=pg4.evaluate("!!document.querySelector('.card.install')"); R['11_checklist_installed']=None; c4.close()
    c5=mk(b,mock=False,ua='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'); pg5=op(c5); go(pg5,'#/',500)
    R['12_ios_card_mentions_safari_7days']=pg5.evaluate("(document.querySelector('.card.install')||{innerText:''}).innerText.includes('7 أيام')")
    pg5.evaluate("document.querySelector('[data-a=dismissInstall]').click()"); pg5.wait_for_timeout(500); pg5.reload(); pg5.wait_for_function("()=>!document.body.classList.contains('booting')",timeout=20000); pg5.wait_for_timeout(500)
    R['12_card_hidden_after_dismiss_and_reload']=not pg5.evaluate("!!document.querySelector('.card.install')"); R['errors_ios']=pg5._L[:3]; c5.close()
    print(json.dumps(R,ensure_ascii=False,indent=1)); b.close()

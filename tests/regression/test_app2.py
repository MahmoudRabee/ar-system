"""AR Session Tracker — end-to-end tests (Playwright + real Chrome).
   Usage: python3 test_app2.py [sections...]   (default: all)
"""
import sys, json, time, os, re, traceback, copy, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serve import start
from fonts import install_routes
from playwright.sync_api import sync_playwright

OUT = os.environ.get('AR_OUT', '/home/claude/ar-dev/20-tests/baseline-1.2.0/out/app2'); os.makedirs(OUT, exist_ok=True)
FX = os.environ.get('AR_FX', '/home/claude/ar-dev/20-tests/baseline-1.2.0/fixtures')
DIST = os.environ.get('AR_DIST', '/home/claude/ar-dev/20-tests/baseline-1.2.0/dist')
PORT = 8780
BASE = f'http://127.0.0.1:{PORT}/AR-Session-Tracker.html'
PW1 = "Test-Pass-2026"          # كلمة سر التطبيق الأول (لفك ملفات .arplan)
R = {}; ERRS = []
SECTIONS = sys.argv[1:] or ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J']

def ok(key, cond, info=None):
    R[key] = {'pass': bool(cond), 'info': info}
    print(('  ✓ ' if cond else '  ✗ ') + key + ('' if info is None else '  → ' + json.dumps(info, ensure_ascii=False)[:300]))
    return cond

def new_ctx(b, **kw):
    o = dict(viewport={'width': 1280, 'height': 900}, locale='ar-EG', accept_downloads=True); o.update(kw)
    ctx = b.new_context(**o); install_routes(ctx); return ctx

def attach(pg, tag):
    pg.on('console', lambda m: ERRS.append((tag, 'console', m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: ERRS.append((tag, 'pageerror', str(e))))

def open_app(ctx, tag, url=BASE, wait_boot=True):
    pg = ctx.new_page(); attach(pg, tag); pg.goto(url)
    if wait_boot: pg.wait_for_function("() => !document.body.classList.contains('booting')", timeout=20000)
    pg.wait_for_timeout(300); return pg

def go(pg, h, ms=450):
    pg.evaluate("h=>window.ARST?ARST.UI.go(h):(location.hash=h)", h); pg.wait_for_timeout(ms)

def W(pg, ms=350): pg.wait_for_timeout(ms)

def ev(pg, js, arg=None): return pg.evaluate(js, arg)

DBSTAT = """async()=>{const A=window.ARST;const g=n=>A.DB.getAll(n);const ss=await A.Repo.sessions({includeDeleted:true});
  return {children:(await g('children')).length,plans:(await g('plans')).length,sessions:(await g('sessions')).length,live:ss.filter(s=>!s._del).length,
    drafts:(await g('drafts')).length,audit:(await g('audit')).length,snapshots:(await g('snapshots')).length}}"""

def modal_btn(pg, i): pg.click(f'#modal [data-mv="{i}"]'); W(pg, 300)

def clear_modals(*pages):
    for q in pages:
        for _ in range(3):
            if q.is_closed() or q.evaluate("document.querySelector('#modal').hidden&&document.querySelector('#rpv').hidden"): break
            q.keyboard.press('Escape'); q.wait_for_timeout(250)

def answer_password(pg, pw, timeout=8000):
    pg.wait_for_selector('#pwIn', timeout=timeout); pg.fill('#pwIn', pw); pg.click('#pwOk'); W(pg, 200)

def import_file(pg, path, pw=None, wrong_first=False):
    go(pg, '#/import')
    if ev(pg, "!!document.querySelector('[data-a=impReset]')"): pg.click('[data-a=impReset]'); W(pg)
    pg.set_input_files('#impFile', path)
    if pw:
        if wrong_first:
            answer_password(pg, 'wrong-pass'); pg.wait_for_selector('#modal .err', timeout=15000)
            R['_retry_msg'] = pg.inner_text('#modal .err')
        answer_password(pg, pw)
    pg.wait_for_selector('[data-a=impApply]', timeout=20000); W(pg, 300)

def apply_import(pg):
    # Adapted 2026-12-15 (tests/expectations/CHANGES.md #1): from 1.3.0 (approved ت-ج) old App1 sessions are imported only when
    # ticked per child, then confirmed. This 1.2.0 suite expects them imported, so it ticks them explicitly and confirms.
    ev(pg, "()=>document.querySelectorAll('.imp-leg').forEach(b=>{if(!b.checked&&!b.disabled)b.click()})"); W(pg, 200)
    pg.click('[data-a=impApply]'); W(pg, 500)
    if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')") and 'القديمة' in pg.inner_text('#modal'):
        pg.locator('#modal [data-mv]', has_text='استيراد').first.click(); W(pg, 300)
    pg.wait_for_selector('.ok-card', timeout=20000); W(pg, 300)
    return ev(pg, "ARST.UI.imp.summary")

def save_session_ui(pg, child_id, responses=(3, 2), note=None, extra=None):
    go(pg, '#/session/new/' + child_id, 700)
    if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')"): modal_btn(pg, 1)  # «بدء جلسة جديدة» لو فيه مسودة
    n = len(pg.query_selector_all('.act'))
    for i in range(n): pg.locator('.act').nth(i).locator(f'.rb.r{responses[i % len(responses)]}').click(); W(pg, 40)
    if note: pg.fill('[data-f="notes"]:not([data-alt])', note)
    if extra: extra(pg)
    W(pg, 300); pg.click('#saveBtn'); W(pg, 300)
    # تأكيدات محتملة (جلسة بنفس اليوم / نشاط بدون استجابة)
    for _ in range(3):
        if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')"):
            t = pg.inner_text('#modal')
            if 'جلسة مسجلة بالفعل' in t: pg.click('#modal [data-mv="1"]')
            else: pg.click('#modal [data-mv="0"]')
            W(pg, 400)
    # v1.2.0: بعد حفظ جلسة جديدة التطبيق بيرجع لقائمة الأطفال (والتعديل لعرض الجلسة) — المهم إن النموذج اتقفل بعد الحفظ
    pg.wait_for_function("()=>!ARST.UI.form&&!/#\\/session\\/(new|edit)\\//.test(location.hash)", timeout=15000); W(pg, 300)
    return n

def fill_next(pg, text):
    # v1.2.0: «المطلوب في الجلسة القادمة» بقى جوه «تفاصيل إضافية» المطوية
    pg.evaluate("()=>{const d=document.querySelector('details.more');if(d)d.open=true}"); pg.fill('[data-f="next"]', text)

def decrypt_env(pg, path):
    raw = json.load(open(path))
    return ev(pg, "async([p,pw])=>ARST.Codec.decWith(p,pw)", [raw['payload'], PW1]) if raw.get('encrypted') else raw

httpd = start(DIST, PORT)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--disable-sync'])
    S = {}  # حالة مشتركة بين الأقسام
    ctxM = new_ctx(b); pg = open_app(ctxM, 'main')

    # ======================================================================== A) الاستيراد من التطبيق الأول
    if 'A' in SECTIONS:
        print('\n[A] Import from AR Sensory Assessment (.arplan)')
        try:
            env1 = decrypt_env(pg, FX + '/plans1.arplan'); S['env1'] = env1
            import_file(pg, FX + '/plans1.arplan', PW1, wrong_first=True)
            ok('A1 wrong password → retry message', 'غير صحيحة' in R.get('_retry_msg', ''), R.get('_retry_msg'))
            txt = pg.inner_text('#view')
            ok('A2 integrity verified (SHA-256)', 'سلامة الملف مؤكدة' in txt)
            rows = ev(pg, "ARST.UI.imp.rows.map(r=>({match:r.match,plan:r.planState,legacy:r.it.legacy.length,name:r.it.child.name}))")
            ok('A3 review rows: 2 new children, new plans', len(rows) == 2 and all(r['match'] == 'new' and r['plan'] == 'new' for r in rows), rows)
            pg.screenshot(path=OUT + '/A-import-review.png', full_page=True)
            sm = apply_import(pg)
            ok('A4 apply summary', sm['childrenNew'] == 2 and sm['plansActivated'] == 2 and sm['legacy'] == 10, sm)
            st = ev(pg, DBSTAT); ok('A5 DB counts after import', st['children'] == 2 and st['plans'] == 2 and st['sessions'] == 10, st)
            chk = ev(pg, """async(env)=>{const A=ARST;const out=[];for(const it of env.items){const c=A.Repo.findChild(it.child.id);const ap=A.Repo.activePlan.get(c.id);
                const ss=await A.Repo.sessions({childId:c.id});const lg=it.legacySessions;let mapOk=true,n=0;
                for(const l of lg){const s=ss.find(x=>x.id==='lg:'+c.id+':'+l.id);if(!s){mapOk=false;continue}n++;
                  if(s.date!==l.date||s.attendance!==(l.absent?'absent':'present'))mapOk=false;
                  l.items.forEach((i,k)=>{const a=s.activities[k];if(!a||a.response!==i.response+1||a.title!==i.title||(a.notes||'')!==(i.note||''))mapOk=false})}
                out.push({id:c.id,sameId:c.id===it.child.id,name:c.name,planTitle:ap.plan.title,goals:ap.plan.goals.length,acts:ap.plan.activities.length,
                  cur:(A.UTP.currentPhase(ap.plan)||{}).id,assess:!!ap.plan.assessment&&ap.plan.assessment.results.length,legacy:n,mapOk,srcVer:ap.plan.version})}return out}""", env1)
            ok('A6 stable child IDs kept + plan content + legacy mapping (response r→r+1)', all(x['sameId'] and x['mapOk'] and x['goals'] > 0 for x in chk), chk)
            S['kids'] = [x['id'] for x in chk]
            go(pg, '#/'); pg.screenshot(path=OUT + '/A-home-after-import.png', full_page=True)
            go(pg, '#/child/' + S['kids'][0] + '/plan', 700); pg.screenshot(path=OUT + '/A-child-plan-imported.png', full_page=True)
        except Exception as e: traceback.print_exc(); ok('A_exception', False, str(e))

    # ======================================================================== B) إعادة الاستيراد وتحديث الخطط
    if 'B' in SECTIONS:
        clear_modals(pg)
        print('\n[B] Re-import, plan update options, sessions preserved')
        try:
            import_file(pg, FX + '/plans2.arplan', PW1)
            rows = ev(pg, "ARST.UI.imp.rows.map(r=>({match:r.match,plan:r.planState,legacyNew:r.legacyNew}))")
            ok('B1 unchanged re-export → same plan, matched by stable ID, 0 new legacy', all(r['match'] == 'id' and r['plan'] == 'same' and r['legacyNew'] == 0 for r in rows), rows)
            sm = apply_import(pg); st = ev(pg, DBSTAT)
            ok('B2 no duplicates after re-import', sm['plansSame'] == 2 and sm['legacy'] == 0 and st['sessions'] == 10 and st['plans'] == 2, {'sum': sm, 'db': st})
            # جلسة جديدة على الخطة الحالية لكل طفل
            n0 = save_session_ui(pg, S['kids'][0], (3, 2), 'جلسة بعد الاستيراد')
            n1 = save_session_ui(pg, S['kids'][1], (2, 1, 3), 'جلسة الطفل الثاني')
            curacts = ev(pg, "(id)=>{const p=ARST.Repo.activePlan.get(id).plan;return ARST.UTP.phaseActivities(p,ARST.UTP.currentPhase(p)).length}", S['kids'][0])
            ok('B3 session form prefilled with current-phase activities', n0 == curacts and n0 > 0, {'prefilled': n0, 'currentPhase': curacts})
            before = ev(pg, "async()=>{const ss=await ARST.Repo.sessions();return ss.map(s=>s.id+'|'+s.rev+'|'+(s.planRef||'')).sort()}")
            import_file(pg, FX + '/plans3.arplan', PW1)
            rows = ev(pg, "ARST.UI.imp.rows.map((r,i)=>({i,plan:r.planState,act:r.planAction}))")
            ch = [r for r in rows if r['plan'] == 'changed']
            ok('B4 changed plan detected for exactly one child', len(ch) == 1, rows)
            pg.screenshot(path=OUT + '/B-import-update-choice.png', full_page=True)
            pg.select_option(f'select.imp-plan[data-i="{ch[0]["i"]}"]', 'inbox')
            sm = apply_import(pg)
            st = ev(pg, DBSTAT)
            after = ev(pg, "async()=>{const ss=await ARST.Repo.sessions();return ss.map(s=>s.id+'|'+s.rev+'|'+(s.planRef||'')).sort()}")
            cid = ev(pg, "(i)=>ARST.UI.imp.rows[i].child.id", ch[0]['i'])
            vers = ev(pg, "async(id)=>(await ARST.Repo.planVersions(id)).map(v=>({rev:v.rec.localRev,status:v.rec.status,ver:v.plan.version}))", cid)
            ok('B5 «keep current»: active unchanged, new version stored in inbox, sessions untouched', sm['plansInbox'] == 1 and before == after and any(v['status'] == 'inbox' for v in vers) and any(v['status'] == 'active' and v['rev'] == 1 for v in vers), {'vers': vers, 'sessions': len(after)})
            go(pg, '#/child/' + cid + '/plan', 700); pg.click('summary:has-text("إصدارات الخطة")') if pg.query_selector('summary:has-text("إصدارات الخطة")') else None
            pg.click('[data-a="activatePlan"]'); W(pg, 300); modal_btn(pg, 0); W(pg, 800)
            vers2 = ev(pg, "async(id)=>(await ARST.Repo.planVersions(id)).map(v=>({rev:v.rec.localRev,status:v.rec.status,ver:v.plan.version}))", cid)
            after2 = ev(pg, "async()=>{const ss=await ARST.Repo.sessions();return ss.map(s=>s.id+'|'+s.rev+'|'+(s.planRef||'')).sort()}")
            ok('B6 activate updated plan later → sessions identical (history never deleted)', any(v['status'] == 'active' and v['rev'] == 2 for v in vers2) and after2 == before, vers2)
            pg.screenshot(path=OUT + '/B-plan-versions.png', full_page=True)
            import_file(pg, FX + '/plans3.arplan', PW1)
            rows = ev(pg, "ARST.UI.imp.rows.map(r=>r.planState)")
            ok('B7 re-import of the applied update → «same»', all(r == 'same' for r in rows), rows)
            pg.click('[data-a=impReset]'); W(pg)
            import_file(pg, FX + '/legacy.json', PW1)
            rows = ev(pg, "ARST.UI.imp.rows.map(r=>({match:r.match,legacyNew:r.legacyNew,plan:r.planState}))")
            sm = apply_import(pg); st = ev(pg, DBSTAT)
            ok('B8 legacy-sessions file → matched children, duplicates skipped', all(r['match'] == 'id' and r['legacyNew'] == 0 for r in rows) and sm['legacy'] == 0 and st['live'] == 12, {'rows': rows, 'db': st})
            # CSV + UTP من مصادر خارجية
            csvp = OUT + '/ext-plan.csv'
            open(csvp, 'w', encoding='utf-8-sig').write('child_id,child_name,dob,sex,type,term,text,phase,tags\r\nar:ext:77,طفلة من مصدر خارجي,2021-02-02,f,goal,long,تحسين التواصل البصري,,\r\nar:ext:77,طفلة من مصدر خارجي,2021-02-02,f,goal,short,تنفيذ أمر من خطوة واحدة,,\r\nar:ext:77,طفلة من مصدر خارجي,2021-02-02,f,activity,,لعبة تبادل الأدوار بالكرة,,اجتماعي;انتباه\r\nar:ext:77,طفلة من مصدر خارجي,2021-02-02,f,recommendation,,التكرار في المنزل يومياً,,\r\n')
            import_file(pg, csvp); sm = apply_import(pg)
            utp = {'schema': 'ar.utp', 'schemaVersion': 1, 'id': 'ext-utp-1', 'version': 3, 'domain': 'language', 'title': 'خطة تخاطب (مصدر خارجي)', 'child': {'id': 'ar:ext:88', 'name': 'طفل خطة موحدة', 'dob': '2020-06-06', 'sex': 'm'},
                   'goals': [{'id': 'g1', 'term': 'long', 'text': 'زيادة الحصيلة اللغوية'}, 'نطق 10 كلمات جديدة'], 'activities': ['بطاقات الصور', {'title': 'غناء أناشيد', 'tags': ['لغة']}], 'futureField': {'x': 1}}
            up = OUT + '/ext-plan.utp.json'; json.dump(utp, open(up, 'w'), ensure_ascii=False)
            import_file(pg, up); sm2 = apply_import(pg)
            ext = ev(pg, """()=>{const A=ARST;const a=A.Repo.findChild('ar:ext:77'),b=A.Repo.findChild('ar:ext:88');const pa=A.Repo.activePlan.get(a.id).plan,pb=A.Repo.activePlan.get(b.id).plan;
               return {csv:{goals:pa.goals.length,acts:pa.activities.length,recs:pa.recommendations.length,domain:pa.domain},utp:{goals:pb.goals.length,acts:pb.activities.length,domain:pb.domain,usedScale:A.Domains.of(pb).id,keptUnknown:!!(pb.ext&&pb.ext.raw&&pb.ext.raw.futureField),ver:pb.version}}}""")
            ok('B9 external CSV + UTP plans imported (unknown fields kept; planned domain → generic scale)', ext['csv']['goals'] == 2 and ext['csv']['acts'] == 1 and ext['utp']['goals'] == 2 and ext['utp']['keptUnknown'] and ext['utp']['usedScale'] == 'generic', ext)
        except Exception as e: traceback.print_exc(); ok('B_exception', False, str(e))

    # ======================================================================== C) متانة نموذج الجلسة
    if 'C' in SECTIONS:
        clear_modals(pg)
        print('\n[C] Session form durability (autosave, reload recovery, double save, verify-after-write)')
        try:
            kid = S['kids'][1]
            go(pg, '#/session/new/' + kid, 700)
            if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')"): modal_btn(pg, 1)
            pg.locator('.act').nth(0).locator('.rb.r3').click(); W(pg, 60)
            pg.fill('[data-f="notes"]:not([data-alt])', 'نص مهم لازم ما يضيعش ١٢٣')
            fill_next(pg, 'المطلوب للجلسة الجاية')
            W(pg, 1100); state = pg.inner_text('#saveState')
            ok('C1 autosave status shows «saved draft»', 'المسودة محفوظة' in state, state)
            pg.reload(); pg.wait_for_function("() => !document.body.classList.contains('booting')"); W(pg, 700)
            prompt = pg.inner_text('#modal') if not ev(pg, "document.querySelector('#modal').hidden") else ''
            ok('C2 reload on the form → offers to continue the unsaved session', 'جلسة لم تُحفظ' in prompt, prompt[:60])
            modal_btn(pg, 0); W(pg, 500)
            vals = ev(pg, "()=>({notes:document.querySelector('[data-f=notes]').value,next:document.querySelector('[data-f=next]').value,resp:ARST.UI.form.activities[0].response})")
            ok('C3 draft restored exactly (text + response)', vals == {'notes': 'نص مهم لازم ما يضيعش ١٢٣', 'next': 'المطلوب للجلسة الجاية', 'resp': 3}, vals)
            go(pg, '#/', 700); home = pg.inner_text('#view')
            ok('C3b unsaved session listed on home with «continue»', 'لم يُحفظ بعد' in home)
            pg.click('.drafts a.btn'); W(pg, 600); modal_btn(pg, 0); W(pg, 500)
            n_before = ev(pg, "async()=>(await ARST.Repo.sessions()).length")
            pg.dblclick('#saveBtn'); W(pg, 400)
            for _ in range(3):
                if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')"):
                    t = pg.inner_text('#modal'); pg.click('#modal [data-mv="1"]' if 'جلسة مسجلة بالفعل' in t else '#modal [data-mv="0"]'); W(pg, 500)
            W(pg, 900)
            n_after = ev(pg, "async()=>(await ARST.Repo.sessions()).length"); drafts = ev(pg, "async()=>(await ARST.Repo.drafts()).length")
            ok('C4 double-click save → exactly one record, draft removed', n_after == n_before + 1 and drafts == 0, {'before': n_before, 'after': n_after, 'drafts': drafts})
            idem = ev(pg, """async(kid)=>{const A=ARST;const s={id:'s-idem-'+Date.now(),nonce:'N1',childId:kid,date:A.U.today(),time:'09:00',attendance:'present',goals:[],activities:[],notes:'idem'};
               const r1=await A.Repo.saveSession(Object.assign({},s),{isNew:true});const r2=await A.Repo.saveSession(Object.assign({},s),{isNew:true});
               let ex=null;try{await A.Repo.saveSession(Object.assign({},s,{nonce:'OTHER',notes:'overwrite attempt'}),{isNew:true})}catch(e){ex=e.code}
               const back=await A.Repo.session(s.id);return {r1,r2,ex,notes:back.notes}}""", kid)
            ok('C5 same submission twice = no duplicate; new record can never overwrite existing', idem['r2'].get('already') and idem['ex'] == 'EXISTS' and idem['notes'] == 'idem', idem)
            # تحقق بعد الكتابة: محاكاة فشل التحقق → النموذج يفضل بالبيانات، وإعادة الحفظ ما تكررش
            go(pg, '#/session/new/' + kid, 700)
            if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')"): modal_btn(pg, 1)
            pg.locator('.act').nth(0).locator('.rb.r2').click(); pg.fill('[data-f="notes"]:not([data-alt])', 'اختبار فشل التحقق'); W(pg, 800)
            ev(pg, "()=>{window.__g=ARST.DB.get;ARST.DB.get=(s,k)=>s==='sessions'?Promise.resolve(null):window.__g.call(ARST.DB,s,k)}")
            nb = ev(pg, "async()=>(await ARST.DB.getAll('sessions')).length")
            pg.click('#saveBtn'); W(pg, 300)
            for _ in range(3):
                if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')") and 'فشل الحفظ' not in pg.inner_text('#modal'):
                    t = pg.inner_text('#modal'); pg.click('#modal [data-mv="1"]' if 'جلسة مسجلة بالفعل' in t else '#modal [data-mv="0"]'); W(pg, 500)
            W(pg, 600); failmsg = pg.inner_text('#modal') if not ev(pg, "document.querySelector('#modal').hidden") else ''
            still = ev(pg, "()=>!!ARST.UI.form&&document.querySelector('[data-f=notes]').value")
            ok('C6 verify-after-write failure → not reported as saved, form & data kept', 'فشل الحفظ' in failmsg and still == 'اختبار فشل التحقق' and ('فشل' in pg.inner_text('#saveState') or 'لم تُحفظ' in pg.inner_text('#saveState')), {'modal': failmsg[:80], 'form': still, 'pill': pg.inner_text('#saveState')})
            ev(pg, "()=>{ARST.DB.get=window.__g}")
            if not ev(pg, "document.querySelector('#modal').hidden"): modal_btn(pg, 0)
            pg.click('#saveBtn'); W(pg, 300)
            for _ in range(3):
                if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')"):
                    t = pg.inner_text('#modal'); pg.click('#modal [data-mv="1"]' if 'جلسة مسجلة بالفعل' in t else '#modal [data-mv="0"]'); W(pg, 500)
            W(pg, 900); na = ev(pg, "async()=>(await ARST.DB.getAll('sessions')).length")
            ok('C7 retry after failed verification → success without duplicate (idempotent nonce)', na == nb + 1 and not ev(pg, "!!ARST.UI.form"), {'before': nb, 'after': na})
            # مرآة localStorage: لو الصفحة اتقفلت قبل ما المسودة توصل لـ IndexedDB
            mirror = ev(pg, """async(kid)=>{const A=ARST;const rec={key:'new:'+kid,ws:'local',upd:A.U.now(),childId:kid,p:{mode:'new',id:'s-mirror',nonce:'m1',childId:kid,date:A.U.today(),time:'11:11',attendance:'present',goals:[],activities:[],notes:'من المرآة فقط'}};
               await A.Store.commit({deletes:[{store:'drafts',key:'new:'+kid}],verify:false});localStorage.setItem('arst_draft_mirror',JSON.stringify(rec));return true}""", kid)
            pg.reload(); pg.wait_for_function("() => !document.body.classList.contains('booting')"); W(pg, 600)
            rec = ev(pg, "async(kid)=>{const d=await ARST.Repo.getDraft('new:'+kid);return d&&d.notes}", kid)
            ok('C8 draft recovered from localStorage mirror after abrupt close', rec == 'من المرآة فقط', rec)
            ev(pg, "async(kid)=>ARST.Repo.dropDraft('new:'+kid)", kid)
        except Exception as e: traceback.print_exc(); ok('C_exception', False, str(e))

    # ======================================================================== D) التعديل، التعارض، الحذف والاسترجاع
    if 'D' in SECTIONS:
        clear_modals(pg)
        print('\n[D] Edit history, two-tab conflict, trash/restore/purge')
        try:
            kid = S['kids'][0]
            sid = ev(pg, "async(k)=>(await ARST.Repo.sessions({childId:k})).find(s=>s.source&&s.source.type==='app').id", kid)
            pg2 = open_app(ctxM, 'tab2')
            go(pg, '#/session/edit/' + sid, 700); go(pg2, '#/session/edit/' + sid, 700)
            fill_next(pg, 'تعديل من التبويب الأول'); W(pg, 700); pg.click('#saveBtn'); W(pg, 1000)
            fill_next(pg2, 'تعديل من التبويب الثاني'); W(pg2, 700); pg2.click('#saveBtn'); W(pg2, 900)
            conflict = pg2.inner_text('#modal') if not ev(pg2, "document.querySelector('#modal').hidden") else ''
            ok('D1 concurrent edit detected (rev check) — nothing overwritten silently', 'اتعدلت من مكان تاني' in conflict, conflict[:90])
            modal_btn(pg2, 0); W(pg2, 1200)
            for _ in range(2):
                if ev(pg2, "!!document.querySelector('#modal:not([hidden]) [data-mv]')"):
                    t = pg2.inner_text('#modal'); pg2.click('#modal [data-mv="1"]' if 'جلسة مسجلة بالفعل' in t else '#modal [data-mv="0"]'); W(pg2, 700)
            orig = ev(pg, "async(id)=>(await ARST.Repo.session(id)).next", sid)
            copies = ev(pg, "async(k)=>(await ARST.Repo.sessions({childId:k})).filter(s=>s.next==='تعديل من التبويب الثاني').length", kid)
            ok('D2 «save mine as new» → original keeps tab-1 edit, tab-2 edit saved separately', orig == 'تعديل من التبويب الأول' and copies == 1, {'orig': orig, 'copies': copies})
            hist = ev(pg, "async(id)=>(await ARST.Repo.history(id)).map(h=>h.action+':'+h.rev)", sid)
            ok('D3 edit history (audit) with before/after', hist[:2] == ['create:1', 'update:2'], hist)
            go(pg, '#/session/view/' + sid, 600); pg.screenshot(path=OUT + '/D-session-view-history.png', full_page=True)
            pg2.close()
            # الحذف → السلة → الاسترجاع
            go(pg, '#/session/view/' + sid, 500); pg.click('[data-a="delSession"]'); W(pg); modal_btn(pg, 0); W(pg, 800)
            vis = ev(pg, "async(id)=>!!(await ARST.Repo.sessions()).find(s=>s.id===id)", sid)
            raw = ev(pg, "async(id)=>{const r=await ARST.DB.get('sessions',id);return {exists:!!r,del:r&&r.del}}", sid)
            ok('D4 delete = soft delete (record still stored, hidden)', not vis and raw == {'exists': True, 'del': 1}, raw)
            go(pg, '#/trash', 600); pg.screenshot(path=OUT + '/D-trash.png', full_page=True)
            pg.click(f'[data-a="restoreSession"][data-id="{sid}"]'); W(pg, 700)
            vis2 = ev(pg, "async(id)=>!!(await ARST.Repo.sessions()).find(s=>s.id===id)", sid)
            ok('D5 restore from trash', vis2)
            # حذف نهائي (جلسة اختبار) — تسبقه لقطة أمان
            pid = ev(pg, "async()=>(await ARST.Repo.sessions()).find(s=>s.notes==='idem').id")
            snaps0 = ev(pg, "async()=>(await ARST.DB.getAll('snapshots')).length")
            ev(pg, "async(id)=>ARST.Repo.setDeleted('sessions',id,true,'session')", pid); go(pg, '#/trash', 600)
            pg.click(f'[data-a="purgeSession"][data-id="{pid}"]'); W(pg); modal_btn(pg, 0); W(pg, 900)
            gone = ev(pg, "async(id)=>!(await ARST.DB.get('sessions',id))", pid); snaps1 = ev(pg, "async()=>(await ARST.DB.getAll('snapshots')).length")
            ok('D6 permanent delete only from trash + safety snapshot first', gone and snaps1 >= min(snaps0 + 1, 15), {'snapshots': [snaps0, snaps1]})
            # حذف طفل → يختفي هو وجلساته من القوائم → استرجاع
            go(pg, '#/childform/edit/' + kid, 600); pg.click('[data-a="delChild"]'); W(pg); modal_btn(pg, 0); W(pg, 800)
            homeHas = ev(pg, "(k)=>ARST.Repo.childList().some(c=>c.id===k)", kid)
            go(pg, '#/records', 700); recHas = ev(pg, "(k)=>(ARST.UI.recList||[]).some(s=>s.childId===k)", kid)
            go(pg, '#/trash', 600); pg.click(f'[data-a="restoreChild"][data-id="{kid}"]'); W(pg, 800)
            back = ev(pg, "async(k)=>({inList:ARST.Repo.childList().some(c=>c.id===k),sessions:(await ARST.Repo.sessions({childId:k})).length})", kid)
            ok('D7 delete child → hidden with sessions; restore brings everything back', not homeHas and not recHas and back['inList'] and back['sessions'] >= 8, back)
        except Exception as e: traceback.print_exc(); ok('D_exception', False, str(e))

    # ======================================================================== E) النسخ الاحتياطي والاستعادة والنقل
    if 'E' in SECTIONS:
        clear_modals(pg)
        print('\n[E] Backup → transfer to new device → restore (merge / replace), integrity, snapshots')
        try:
            go(pg, '#/backup', 700); pg.screenshot(path=OUT + '/E-backup-center.png', full_page=True)
            with pg.expect_download() as d: pg.click('[data-a="downloadBackup"]')
            bak = OUT + '/E-backup.arbak'; d.value.save_as(bak); W(pg, 500)
            body = json.load(open(bak))
            src = ev(pg, DBSTAT); srcSess = ev(pg, "async()=>{const ss=await ARST.Repo.sessions({includeDeleted:true});return ss.map(s=>ARST.U.canon(Object.assign({},s,{_upd:0}))).sort()}")
            ok('E1 backup file format + counts', body['format'] == 'ar.session-tracker.backup' and body['counts']['sessions'] == src['sessions'] and body['integrity']['alg'] == 'SHA-256', {'counts': body['counts'], 'file': os.path.getsize(bak)})
            lastExt = ev(pg, "ARST.Meta.get('backup',{}).changesSinceExternal")
            ok('E2 external-backup reminder counter reset', lastExt == 0, lastExt)
            # جهاز جديد = سياق جديد فاضي
            ctxN = new_ctx(b); pn = open_app(ctxN, 'newdevice')
            ok('E3 new device starts empty', ev(pn, DBSTAT)['children'] == 0)
            go(pn, '#/backup', 600); pn.set_input_files('#rstFile', bak); pn.wait_for_selector('#modal [data-mv="0"]', timeout=15000)
            pn.screenshot(path=OUT + '/E-restore-dialog.png'); modal_btn(pn, 0); W(pn, 1500)
            dst = ev(pn, DBSTAT); dstSess = ev(pn, "async()=>{const ss=await ARST.Repo.sessions({includeDeleted:true});return ss.map(s=>ARST.U.canon(Object.assign({},s,{_upd:0}))).sort()}")
            ok('E4 transfer: new device has identical children/plans/sessions', dst['children'] == src['children'] and dst['plans'] == src['plans'] and dstSess == srcSess, {'src': src, 'dst': dst})
            modal_btn(pn, 0) if not ev(pn, "document.querySelector('#modal').hidden") else None
            # تعديل مختلف لنفس الجلسة على الجهازين (نفس rev) ثم دمج → نسخة تعارض بدل الفقد
            sid = ev(pg, "async()=>(await ARST.Repo.sessions()).find(s=>s.source&&s.source.type==='app').id")
            for P, txt in ((pg, 'تعديل على الجهاز القديم'), (pn, 'تعديل على الجهاز الجديد')):
                ev(P, "async([id,t])=>{const A=ARST;const s=await A.Repo.session(id);s.notes=t;await A.Repo.saveSession(s,{isNew:false,expectRev:s._rev})}", [sid, txt])
            with pg.expect_download() as d: go(pg, '#/backup', 600); pg.click('[data-a="downloadBackup"]')
            bak2 = OUT + '/E-backup2.arbak'; d.value.save_as(bak2)
            go(pn, '#/childform/new', 500); pn.fill('#cfName', 'طفل موجود على الجهاز الجديد فقط'); pn.click('[data-a="saveChild"]'); W(pn, 800)
            go(pn, '#/backup', 600); pn.set_input_files('#rstFile', bak2); pn.wait_for_selector('#modal [data-mv="0"]'); modal_btn(pn, 0); W(pn, 1500)
            res = ev(pn, """async(id)=>{const ss=await ARST.Repo.sessions();const a=ss.find(s=>s.id===id),c=ss.find(s=>s.conflictOf===id);
               return {mine:a&&a.notes,copy:c&&c.notes,onlyHere:ARST.Repo.childList().some(c=>c.name==='طفل موجود على الجهاز الجديد فقط')}}""", sid)
            ok('E5 merge: nothing deleted, same-rev divergent edits kept as conflict copy', res['mine'] == 'تعديل على الجهاز الجديد' and res['copy'] == 'تعديل على الجهاز القديم' and res['onlyHere'], res)
            if not ev(pn, "document.querySelector('#modal').hidden"): modal_btn(pn, 0)
            # استبدال كامل → يتطلب كتابة «استبدال» → وبعده لقطة الأمان ترجع اللي اتشال
            go(pn, '#/backup', 600); pn.set_input_files('#rstFile', bak); pn.wait_for_selector('#modal [data-mv="1"]'); modal_btn(pn, 1)
            pn.fill('#mIn', 'استبدال'); modal_btn(pn, 0); W(pn, 1500)
            rep = ev(pn, "()=>ARST.Repo.childList().some(c=>c.name==='طفل موجود على الجهاز الجديد فقط')")
            if not ev(pn, "document.querySelector('#modal').hidden"): modal_btn(pn, 0)
            snap = ev(pn, "async()=>(await ARST.Backup.snapshots()).find(s=>/قبل الاستعادة \\(استبدال\\)/.test(s.reason)).id")
            go(pn, '#/backup', 600); pn.click(f'[data-a="snapRestore"][data-id="{snap}"]'); pn.wait_for_selector('#modal [data-mv="0"]'); modal_btn(pn, 0); W(pn, 1500)
            back = ev(pn, "()=>ARST.Repo.childList().some(c=>c.name==='طفل موجود على الجهاز الجديد فقط')")
            ok('E6 replace removes local-only data; pre-restore safety snapshot brings it back', (not rep) and back, {'afterReplace': rep, 'afterSnapshot': back})
            if not ev(pn, "document.querySelector('#modal').hidden"): modal_btn(pn, 0)
            # ملف متلاعب به → مرفوض
            t = json.load(open(bak)); t['data']['children'][0]['p']['name'] = 'اسم متلاعب به'; tp = OUT + '/E-tampered.arbak'; json.dump(t, open(tp, 'w'), ensure_ascii=False)
            go(pn, '#/backup', 600); pn.set_input_files('#rstFile', tp); pn.wait_for_selector('#modal:not([hidden])'); msg = pn.inner_text('#modal')
            ok('E7 tampered/corrupted backup rejected (SHA-256 mismatch)', 'مش مطابقة' in msg, msg[:100])
            modal_btn(pn, 0)
            # Python cross-check للبصمة
            def canon(v):
                if isinstance(v, list): return '[' + ','.join(canon(x) for x in v) + ']'
                if isinstance(v, dict): return '{' + ','.join(json.dumps(k, ensure_ascii=False) + ':' + canon(v[k]) for k in sorted(v) if v[k] is not None or True) + '}'
                return json.dumps(v, ensure_ascii=False, separators=(',', ':'))
            ok('E8 integrity hash independently re-computed (Python)', hashlib.sha256(canon(body['data']).encode('utf-8')).hexdigest() == body['integrity']['hash'])
            S['bak'] = bak; ctxN.close()
        except Exception as e: traceback.print_exc(); ok('E_exception', False, str(e))

    # ======================================================================== F) بدون إنترنت
    if 'F' in SECTIONS:
        clear_modals(pg)
        print('\n[F] Offline (service worker when hosted) + file:// direct open')
        try:
            ctxO = new_ctx(b); po = open_app(ctxO, 'offline')
            po.wait_for_function("async()=>!!(await navigator.serviceWorker.ready)", timeout=15000); po.reload(); po.wait_for_function("() => !document.body.classList.contains('booting')"); W(po, 600)
            ctl = ev(po, "!!navigator.serviceWorker.controller")
            ctxO.set_offline(True)
            po.reload(); po.wait_for_function("() => !document.body.classList.contains('booting')", timeout=20000); W(po, 600)
            online = ev(po, "navigator.onLine")
            go(po, '#/childform/new', 500); po.fill('#cfName', 'طفل أوفلاين'); po.click('[data-a="saveChild"]'); W(po, 800)
            kid = ev(po, "decodeURIComponent(location.hash.split('/')[2])")
            go(po, '#/plan/' + kid, 700); po.click('[data-a="peAddGoal"][data-t="short"]'); W(po); po.fill('[data-pg="text"]', 'هدف أوفلاين'); po.fill('#peFree', 'نشاط أوفلاين'); po.click('[data-a="peAddFree"]'); W(po)
            po.click('[data-a="peSave"]'); W(po, 900)
            save_session_ui(po, kid, (3,), 'جلسة بدون إنترنت')
            n = ev(po, "async(k)=>(await ARST.Repo.sessions({childId:k})).length", kid)
            ok('F1 hosted app works fully offline (SW cache) — load, add child, plan, session', ctl and online is False and n == 1, {'controlled': ctl, 'navigatorOnline': online, 'sessions': n})
            ctxO.set_offline(False); ctxO.close()
            ctxF = new_ctx(b); pf = ctxF.new_page(); attach(pf, 'file')
            pf.goto('file://' + DIST + '/AR-Session-Tracker.html'); pf.wait_for_function("() => !document.body.classList.contains('booting')"); W(pf, 500)
            go(pf, '#/childform/new', 500); pf.fill('#cfName', 'طفل من ملف محلي'); pf.click('[data-a="saveChild"]'); W(pf, 800)
            pf.reload(); pf.wait_for_function("() => !document.body.classList.contains('booting')"); W(pf, 500)
            okf = ev(pf, "ARST.Repo.childList().some(c=>c.name==='طفل من ملف محلي')")
            ok('F2 opened directly as a file (file://) — IndexedDB persists across reload', okf)
            ctxF.close()
        except Exception as e: traceback.print_exc(); ok('F_exception', False, str(e))

    # ======================================================================== G) التشفير بكلمة سر
    if 'G' in SECTIONS:
        clear_modals(pg)
        print('\n[G] Optional encryption (atomic re-encode, lock screen, epoch guard, transfer)')
        try:
            ctxG = new_ctx(b); pa = open_app(ctxG, 'crypto')
            go(pa, '#/backup', 500); pa.set_input_files('#rstFile', S.get('bak') or OUT + '/E-backup.arbak'); pa.wait_for_selector('#modal [data-mv="0"]'); modal_btn(pa, 0); W(pa, 1500)
            if not ev(pa, "document.querySelector('#modal').hidden"): modal_btn(pa, 0)
            ev(pa, "async()=>{const A=ARST,k=A.Repo.childList()[0].id;await A.Repo.putDraft('new:'+k,{mode:'new',id:'s-g-draft',nonce:'g1',childId:k,date:A.U.today(),attendance:'present',goals:[],activities:[],notes:'مسودة قبل التشفير'})}")
            pb = open_app(ctxG, 'crypto-tab2'); W(pb, 300)
            plainBefore = ev(pa, "async()=>(await ARST.Repo.sessions()).map(s=>ARST.U.canon(Object.assign({},s,{_upd:0,_rev:0}))).sort()")
            go(pa, '#/settings', 500)
            with pa.expect_download() as d: pa.click('[data-a="pwEnable"]'); pa.wait_for_selector('[data-k="p1"]'); pa.fill('[data-k="p1"]', 'Sessions-Pass-1'); pa.fill('[data-k="p2"]', 'Sessions-Pass-1'); pa.click('#f2ok')
            d.value.save_as(OUT + '/G-pre-encryption-backup.arbak'); pa.wait_for_function("()=>ARST.Codec.enabled===true", timeout=60000); W(pa, 800)
            raw = ev(pa, """async()=>{const A=ARST,isE=v=>typeof v==='string'&&/^enc2\\./.test(v);const o={};
               for(const n of ['children','plans','sessions','drafts']){const rs=await A.DB.getAll(n);o[n]=[rs.length,rs.every(r=>isE(r.p))]}
               const au=await A.DB.getAll('audit');o.audit=[au.length,au.every(r=>!r.p||((!r.p.before||isE(r.p.before))&&(!r.p.after||isE(r.p.after))))];
               const sn=await A.DB.getAll('snapshots');o.snapshots=[sn.length,sn.every(s=>['children','plans','sessions'].every(n=>(s.p.data[n]||[]).every(r=>isE(r.p))))];
               const m=await A.DB.get('meta','crypto');o.meta={enabled:m.v.enabled,epoch:m.v.epoch,hasCheck:isE(m.v.check)};
               o.namesInRaw=JSON.stringify(await A.DB.getAll('children')).includes('طفل');return o}""")
            ok('G1 every stored record re-encrypted in one transaction (incl. audit, drafts, snapshots)', all(v[1] and v[0] >= 1 for k, v in raw.items() if isinstance(v, list)) and raw['meta']['enabled'] and not raw['namesInRaw'], raw)
            W(pb, 1500); locked2 = ev(pb, "!document.querySelector('#lock').hidden")
            stale = ev(pb, """async()=>{const A=ARST;const save={e:A.Codec.enabled,p:A.Codec.pass,s:A.Codec.salt,ep:A.Codec.epoch};A.Codec.enabled=false;A.Codec.epoch=0;
               let code=null;try{await A.Store.commit({puts:[{store:'children',rec:{id:'x-stale',ws:'local',del:0,rev:1,createdAt:'',upd:'',p:{name:'plain write'}}}]})}catch(e){code=e.code}
               Object.assign(A.Codec,{enabled:save.e,pass:save.p,salt:save.s,epoch:save.ep});return {code,exists:!!(await A.DB.get('children','x-stale'))}}""")
            ok('G2 other open tab locks itself; stale-key write rejected (EPOCH)', locked2 and stale['code'] == 'EPOCH' and not stale['exists'], {'tab2Locked': locked2, 'stale': stale})
            pb.fill('#lkIn', 'Sessions-Pass-1'); pb.click('#lkGo'); W(pb, 900)
            ok('G3 tab 2 unlocks with new password', ev(pb, "document.querySelector('#lock').hidden&&ARST.Repo.childList().length>0"))
            pa.reload(); W(pa, 800); lk = ev(pa, "!document.querySelector('#lock').hidden")
            pa.fill('#lkIn', 'wrong'); pa.click('#lkGo'); W(pa, 1500); err = pa.inner_text('#lkErr')
            pa.fill('#lkIn', 'Sessions-Pass-1'); pa.click('#lkGo'); pa.wait_for_function("()=>document.querySelector('#lock').hidden", timeout=20000); W(pa, 600)
            plainAfter = ev(pa, "async()=>(await ARST.Repo.sessions()).map(s=>ARST.U.canon(Object.assign({},s,{_upd:0,_rev:0}))).sort()")
            pa.screenshot(path=OUT + '/G-after-unlock.png')
            dr = ev(pa, "async()=>{const d=await ARST.Repo.getDraft('new:'+ARST.Repo.childList()[0].id);return d&&d.notes}")
            ok('G4 lock screen on open; wrong password refused; data + drafts identical after decrypt', lk and 'غير صحيحة' in err and plainAfter == plainBefore and dr == 'مسودة قبل التشفير', {'locked': lk, 'err': err, 'sessions': len(plainAfter), 'draft': dr})
            ev(pa, "async()=>ARST.Repo.dropDraft('new:'+ARST.Repo.childList()[0].id)")
            save_session_ui(pa, ev(pa, "ARST.Repo.childList()[0].id"), (3, 2), 'جلسة مشفّرة')
            enc_ok = ev(pa, "async()=>(await ARST.DB.getAll('sessions')).every(r=>/^enc2\\./.test(r.p))")
            ok('G5 new sessions stored encrypted', enc_ok)
            with pa.expect_download() as d: go(pa, '#/backup', 500); pa.click('[data-a="downloadBackup"]')
            ebak = OUT + '/G-encrypted.arbak'; d.value.save_as(ebak)
            ctxH = new_ctx(b); ph = open_app(ctxH, 'crypto-newdevice'); go(ph, '#/backup', 500)
            ph.set_input_files('#rstFile', ebak); answer_password(ph, 'bad'); ph.wait_for_selector('#modal .err', timeout=20000); answer_password(ph, 'Sessions-Pass-1')
            ph.wait_for_selector('#modal [data-mv="0"]', timeout=30000); modal_btn(ph, 0); W(ph, 2000)
            mv = ev(ph, "async()=>({n:(await ARST.Repo.sessions()).length,plain:(await ARST.DB.getAll('sessions')).every(r=>typeof r.p==='object'),enc:ARST.Codec.enabled})")
            ok('G6 encrypted backup → new device asks password → restored (stored per that device setting)', mv['n'] == len(plainAfter) + 1 and mv['plain'] and not mv['enc'], mv)
            ctxH.close()
            go(pa, '#/settings', 500)
            with pa.expect_download() as d: pa.click('[data-a="pwChange"]'); pa.wait_for_selector('[data-k="old"]'); pa.fill('[data-k="old"]', 'Sessions-Pass-1'); pa.fill('[data-k="p1"]', 'Sessions-Pass-2'); pa.fill('[data-k="p2"]', 'Sessions-Pass-2'); pa.click('#f2ok')
            d.value.save_as(OUT + '/G-before-change.arbak'); pa.wait_for_function("()=>ARST.Codec.pass==='Sessions-Pass-2'", timeout=60000); W(pa, 600)
            pa.reload(); W(pa, 700); pa.fill('#lkIn', 'Sessions-Pass-1'); pa.click('#lkGo'); W(pa, 1500); e1 = pa.inner_text('#lkErr')
            pa.fill('#lkIn', 'Sessions-Pass-2'); pa.click('#lkGo'); pa.wait_for_function("()=>document.querySelector('#lock').hidden", timeout=20000); W(pa, 500)
            ok('G7 change password: old refused, new opens', 'غير صحيحة' in e1)
            go(pa, '#/settings', 500)
            with pa.expect_download() as d: pa.click('[data-a="pwDisable"]'); pa.wait_for_selector('[data-k="old"]'); pa.fill('[data-k="old"]', 'Sessions-Pass-2'); pa.click('#f2ok')
            d.value.save_as(OUT + '/G-before-disable.arbak'); pa.wait_for_function("()=>ARST.Codec.enabled===false", timeout=60000); W(pa, 600)
            plain = ev(pa, "async()=>{const A=ARST;let ok=true;for(const n of ['children','plans','sessions'])for(const r of await A.DB.getAll(n))if(typeof r.p!=='object')ok=false;return ok}")
            pa.reload(); W(pa, 700)
            ok('G8 disable encryption: records plain again, no lock screen', plain and ev(pa, "document.querySelector('#lock').hidden"))
            ctxG.close()
        except Exception as e: traceback.print_exc(); ok('G_exception', False, str(e))

    # ======================================================================== H) التقارير والتصدير
    if 'H' in SECTIONS:
        clear_modals(pg)
        print('\n[H] Reports (PDF with AR footer on every page) + CSV/JSON exports')
        try:
            import pdfplumber
            kid = S['kids'][0]
            ss = ev(pg, "async(k)=>(await ARST.Repo.sessions({childId:k})).map(s=>({id:s.id,date:s.date}))", kid)
            dates = sorted(set(s['date'] for s in ss)); ym_legacy = dates[0][:7]; today = ev(pg, "ARST.U.today()")
            jobs = [('session', "async([k,s])=>ARST.Reports.session(s)", [kid, ss[0]['id']], False),
                    ('daily', "async([k,d])=>ARST.Reports.daily(d)", [kid, today], False),
                    ('monthly', "async([k,m])=>ARST.Reports.monthly(k,m)", [kid, ym_legacy], False),
                    ('period', "async([k])=>ARST.Reports.period(k,'','')", [kid], False),
                    ('goals', "async([k])=>ARST.Reports.goals(k,'','')", [kid], False),
                    ('compare', "async([k,a,b])=>ARST.Reports.compare(k,{from:a+'-01',to:a+'-31'},{from:b+'-01',to:b+'-31'})", [kid, ym_legacy, today[:7]], False),
                    ('sheet-filled', "async([k,m])=>ARST.Reports.sheet(k,m,true)", [kid, ym_legacy], True),
                    ('sheet-blank', "async([k,m])=>ARST.Reports.sheet(k,m,false)", [kid, today[:7]], True)]
            rp = ctxM.new_page(); attach(rp, 'pdf'); res = {}
            for name, js, arg, land in jobs:
                html = ev(pg, js, arg); open(f'{OUT}/H-report-{name}.html', 'w', encoding='utf-8').write(html)
                rp.set_content(html); rp.wait_for_timeout(500); rp.evaluate("document.fonts.ready")
                rp.pdf(path=f'{OUT}/H-report-{name}.pdf', print_background=True, prefer_css_page_size=True)
                with pdfplumber.open(f'{OUT}/H-report-{name}.pdf') as P:
                    texts = [pg_.extract_text() or '' for pg_ in P.pages]
                    foot = all('Designed & Developed by Ahmed Rabie' in t and 'Intellectual Property' in t and 'Generated' in t for t in texts)
                    imgs = sum(len(pg_.images) for pg_ in P.pages)
                res[name] = {'pages': len(texts), 'footerEveryPage': foot, 'images': imgs, 'land': land}
            ok('H1 all 8 report types render to PDF with AR ownership footer + timestamp on every page', all(v['footerEveryPage'] and v['images'] >= 1 for v in res.values()), res)
            for name in ('session', 'monthly', 'sheet-filled'):
                os.system(f"pdftoppm -r 60 -png -f 1 -l 1 {OUT}/H-report-{name}.pdf {OUT}/H-report-{name}-p")
            rp.close()
            # فتح المعاينة من الواجهة
            go(pg, '#/child/' + kid, 600); pg.click('[data-a="reportsMenu"]'); W(pg); pg.fill('#rM', ym_legacy); pg.click('[data-r="monthly"]'); W(pg, 1200)
            prev = ev(pg, "!document.querySelector('#rpv').hidden&&document.querySelector('#rpvf').srcdoc.length>1000")
            pg.screenshot(path=OUT + '/H-report-preview-ui.png'); pg.click('#rpvClose'); W(pg)
            ok('H2 report preview opens from the child page', prev)
            go(pg, '#/records', 700)
            with pg.expect_download() as d: pg.click('[data-a="recExport"][data-fmt="csv"]')
            cp = OUT + '/H-sessions.csv'; d.value.save_as(cp)
            with pg.expect_download() as d: pg.click('[data-a="recExport"][data-fmt="json"]')
            jp = OUT + '/H-sessions.json'; d.value.save_as(jp)
            import csv as _csv
            raw = open(cp, encoding='utf-8').read(); rows = list(_csv.DictReader(raw.lstrip('﻿').splitlines()))
            jd = json.load(open(jp)); nlist = ev(pg, "ARST.UI.recList.length")
            nact = ev(pg, "ARST.UI.recList.reduce((n,s)=>n+Math.max(1,(s.activities||[]).length),0)")
            ok('H3 CSV (UTF-8 BOM, 1 row per activity) + JSON (full sessions + scales) match the list', raw.startswith('﻿') and len(rows) == nact and len(jd['sessions']) == nlist and jd['format'] == 'ar.session-tracker.sessions' and 'sensory-integration' in jd['scales'],
               {'csvRows': len(rows), 'expected': nact, 'jsonSessions': len(jd['sessions']), 'cols': list(rows[0].keys())[:6]})
        except Exception as e: traceback.print_exc(); ok('H_exception', False, str(e))

    # ======================================================================== I) لقطات الشاشات (موبايل / تابلت / كمبيوتر، فاتح / داكن)
    if 'I' in SECTIONS:
        clear_modals(pg)
        print('\n[I] Responsive screenshots')
        try:
            kid = S['kids'][0]
            bak = S.get('bak') or OUT + '/E-backup.arbak'
            shots = []
            for (w, h, tag, scheme) in [(390, 844, 'mobile', 'light'), (390, 844, 'mobile-dark', 'dark'), (820, 1180, 'tablet', 'light'), (1280, 900, 'desktop', 'light'), (1280, 900, 'desktop-dark', 'dark')]:
                c = new_ctx(b, viewport={'width': w, 'height': h}, color_scheme=scheme, device_scale_factor=2 if w < 900 else 1, is_mobile=w < 900, has_touch=w < 900)
                q = open_app(c, 'shot-' + tag); go(q, '#/backup', 400); q.set_input_files('#rstFile', bak); q.wait_for_selector('#modal [data-mv="0"]'); modal_btn(q, 0); W(q, 1200)
                if not ev(q, "document.querySelector('#modal').hidden"): modal_btn(q, 0)
                ev(q, "async()=>{await ARST.Backup.exportFile().catch(()=>{})}") if False else None
                for route, nm in [('#/', 'home'), ('#/child/' + kid + '/plan', 'child'), ('#/session/new/' + kid, 'session'), ('#/day/' + ev(q, "ARST.U.today()"), 'day'), ('#/month', 'month'), ('#/backup', 'backup')]:
                    go(q, route, 800)
                    if ev(q, "!!document.querySelector('#modal:not([hidden]) [data-mv]')"): modal_btn(q, 1)
                    fn = f'{OUT}/I-{tag}-{nm}.png'; q.screenshot(path=fn, full_page=nm != 'session'); shots.append(fn)
                    ovf = ev(q, "document.documentElement.scrollWidth>window.innerWidth+1")
                    if ovf: R.setdefault('_overflow', []).append(tag + ':' + nm)
                c.close()
            ok('I1 screenshots captured; no horizontal overflow on any screen', not R.get('_overflow'), {'count': len(shots), 'overflow': R.get('_overflow')})
        except Exception as e: traceback.print_exc(); ok('I_exception', False, str(e))

    # ======================================================================== J) المزامنة بين التبويبات
    if 'J' in SECTIONS:
        clear_modals(pg)
        print('\n[J] Multi-tab live update')
        try:
            kid = S['kids'][1]; p2 = open_app(ctxM, 'sync-tab'); go(p2, '#/', 500)
            c0 = ev(p2, "(k)=>(ARST.Repo.stats.get(k)||{}).count||0", kid)
            save_session_ui(pg, kid, (3,), 'من تبويب تاني'); W(p2, 1500)
            c1 = ev(p2, "(k)=>(ARST.Repo.stats.get(k)||{}).count||0", kid)
            ok('J1 other tab refreshes automatically after a save (BroadcastChannel)', c1 == c0 + 1, {'before': c0, 'after': c1})
            p2.close()
        except Exception as e: traceback.print_exc(); ok('J_exception', False, str(e))

    b.close()
httpd.shutdown()
errs = [e for e in ERRS if 'favicon' not in str(e)]
R['_console_errors'] = errs
passed = sum(1 for k, v in R.items() if not k.startswith('_') and v['pass']); total = sum(1 for k in R if not k.startswith('_'))
print(f'\nRESULT: {passed}/{total} passed · console/page errors: {len(errs)}')
for e in errs[:20]: print('   ', e)
json.dump(R, open(OUT + '/test-results-' + ''.join(SECTIONS) + '.json', 'w'), ensure_ascii=False, indent=1)

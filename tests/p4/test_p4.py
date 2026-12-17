"""Phase 4 — voice dictation (expectations: tests/expectations/p4.md, frozen before this file ran).
The browser speech engine is replaced by a scripted fake injected before page load (no microphone/online service here).
Fake data only. Writes OUT/results-p4.json. Usage: AR_LAB=<run> python3 -B test_p4.py [V1 V2 ...]"""
import os, sys, json, time, traceback, urllib.parse, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lab", "harness"))
from lab import *
from playwright.sync_api import sync_playwright

ONLY = set(a for a in sys.argv[1:] if a[:1] == "V")
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "build": BASE2}
G = OUT + "/p4"; os.makedirs(G, exist_ok=True)
def want(k): return not ONLY or k in ONLY
def res(k, passed, **info):
    R[k] = dict(passed=bool(passed), **info); log(("  ✓ " if passed else "  ✗ ") + k, json.dumps(info, ensure_ascii=False)[:500]); save_json("results-p4.json", R)
def guard(k, fn):
    if not want(k): return
    try: fn()
    except Exception as e:
        R[k] = {"passed": False, "error": repr(e)[:400], "trace": traceback.format_exc()[-1500:]}; log("  ✗ " + k, "ERROR", repr(e)[:300]); save_json("results-p4.json", R)

FAKE = r"""
(()=>{window.__v={starts:0,opts:[],mr:0,gum:0,installs:[],avail:[]};
const MR=window.MediaRecorder;if(MR)window.MediaRecorder=function(){window.__v.mr++;return new MR(...arguments)};
if(navigator.mediaDevices&&navigator.mediaDevices.getUserMedia){const g=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);navigator.mediaDevices.getUserMedia=c=>{window.__v.gum++;return g(c)}}
if(window.__noSpeech||localStorage.getItem('__noSpeech')){delete window.SpeechRecognition;delete window.webkitSpeechRecognition;return}
class FR{constructor(){this.lang="";this.continuous=false;this.interimResults=false;this.processLocally=false}
 static available(o){window.__v.avail.push(o);return Promise.resolve(localStorage.getItem('__vAvail')||"unavailable")}
 static install(o){window.__v.installs.push(o);localStorage.setItem('__vAvail','available');return Promise.resolve(true)}
 start(){window.__v.starts++;window.__v.opts.push({lang:this.lang,local:this.processLocally,cont:this.continuous,interim:this.interimResults});
  const script=JSON.parse(localStorage.getItem('__vScript')||'["جملة تجربة (وهمي)"]'),err=localStorage.getItem('__vErr'),errAfter=+(localStorage.getItem('__vErrAfter')||script.length);
  setTimeout(()=>this.onstart&&this.onstart(),10);const all=[];const mk=(t,fin)=>{const r=[{transcript:t,confidence:.9}];r.isFinal=fin;return r};
  this.__t=[];const T=(f,ms)=>this.__t.push(setTimeout(f,ms));
  script.slice(0,errAfter).forEach((t,i)=>{T(()=>{this.onresult&&this.onresult({resultIndex:all.length,results:[...all,mk(t.slice(0,Math.ceil(t.length/2)),false)]})},60+i*90);
     T(()=>{all.push(mk(t,true));this.onresult&&this.onresult({resultIndex:all.length-1,results:all.slice()})},100+i*90)});
  if(err)T(()=>{this.onerror&&this.onerror({error:err});this.onend&&this.onend()},140+errAfter*90);
  else T(()=>this.onend&&this.onend(),160+script.length*90)}
 stop(){} abort(){(this.__t||[]).forEach(clearTimeout);this.onerror&&this.onerror({error:"aborted"});this.onend&&this.onend()}}
window.SpeechRecognition=FR;window.webkitSpeechRecognition=FR})();"""

def boot(pg, url):
    pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 500); clear_modals(pg)
def dev(pw, name):
    D = Device(pw, name, mobile=False); D.ctx.add_init_script(FAKE); return D
def setf(pg, script=None, err=None, err_after=None, avail=None, nospeech=None):
    ev(pg, """o=>{const s=(k,v)=>v==null?localStorage.removeItem(k):localStorage.setItem(k,v);
      s('__vScript',o.script?JSON.stringify(o.script):null);s('__vErr',o.err);s('__vErrAfter',o.err_after==null?null:String(o.err_after));
      if(o.avail!==undefined)s('__vAvail',o.avail);if(o.nospeech!==undefined)s('__noSpeech',o.nospeech?'1':null)}""",
       {"script": script, "err": err, "err_after": err_after, "avail": avail, "nospeech": nospeech})
def spy(pg): return ev(pg, "()=>window.__v")
def btn_with(pg, word):
    btns = ev(pg, "()=>[...document.querySelectorAll('#modal:not([hidden]) [data-mv]')].map(b=>b.innerText)")
    i = next((j for j, t in enumerate(btns) if word in t), None)
    if i is None: raise AssertionError("no button with «%s» in %s" % (word, btns))
    modal_btn(pg, i); return btns
def utp(name, kid):
    p = G + "/" + name
    json.dump([{"schema": "ar.utp", "schemaVersion": 1, "id": "p4-plan", "version": 1, "domain": "generic", "title": "خطة اختبار الصوت (وهمي)",
                "child": {"id": kid[0], "name": kid[1], "dob": "2020-01-01", "sex": "f"}, "goals": [{"id": "g1", "term": "long", "text": "هدف (وهمي)"}],
                "activities": [{"id": "a1", "title": "نشاط أول (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط تاني (وهمي)", "goalIds": ["g1"]}]}], open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return p
def open_session(pg, kid):
    go(pg, "#/session/new/" + kid, 800); clear_modals(pg)
    for i in range(pg.locator(".act").count()): pg.locator(".act").nth(i).locator(".rb.r2").click(); W(pg, 40)
def mic_for(pg, sel): pg.click(sel + " + .vmic"); W(pg, 600)
def run_dictation(pg, wait_ms=1500):
    pg.click("#vStart"); W(pg, wait_ms)
    return {"status": pg.inner_text("#vStatus"), "text": pg.input_value("#vText"), "interim_seen": ev(pg, "()=>window.__interimSeen||false")}
def close_panel(pg):
    if ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-close]')"): pg.click('#modal [data-close]'); W(pg, 300)
def save_form(pg):
    pg.click("#saveBtn"); W(pg, 600); clear_modals(pg); pg.wait_for_function("()=>!ARST.UI.form", timeout=15000); W(pg, 300)
NOTE = 'textarea[data-f="notes"]:not([data-alt])'
KID = ("ar:p4:v0001", "صوت اختبار (وهمي)")

SENTENCES = ["الطفل النهارده كان هادي ومتعاون في أول ربع ساعة (وهمي)",
             "عمل ٣ محاولات على لوح التوازن، ونجح في ٢ منهم",
             "رفض يلمس الرملة في الأول، وبعد التشجيع لمسها ١٠ ثواني",
             "مستوى المساعدة: إشارة لفظية بس — من غير مساعدة جسدية",
             "قال «مش عايز» مرتين، وبعدين كمّل النشاط للآخر؟ أيوه",
             "الأم قالت إنه بينام كويس الأسبوع ده، وده باين على تركيزه",
             "التمرين اتعمل 4 مرات بنسبة نجاح 75% تقريبًا",
             "مُلاحظة: اتعب بسرعة بعد النشاط الحركي، محتاج راحة قصيرة",
             "ركّز على تتبُّع الكورة بعينه لمدة أطول من المرة اللي فاتت",
             "الجلسة الجاية: نزوّد المدة دقيقتين ونجرب الأرجوحة",
             "لاحظت إن الأصوات العالية بتضايقه؛ نقلل الدوشة في الأوضة",
             "إجمالًا: تقدّم بسيط في التخطيط الحركي مقارنةً بالجلسة اللي قبلها"]

with sync_playwright() as pw:
    serve()
    A = dev(pw, "p4-A"); pg = A.pg; boot(pg, BASE2)
    R["version"] = ev(pg, "ARST.APP.version")
    import_file(pg, utp("p4.utp.json", KID)); apply_import(pg)

    def v1():
        open_session(pg, KID[0]); mic_for(pg, NOTE)
        txt = modal_text(pg); btns = btn_with(pg, "مش دلوقتي"); W(pg, 300)
        s = spy(pg); cfg = ev(pg, "ARST.Voice.cfg()")
        res("V1", "ما بيسجّلش ولا بيحفظ أي صوت" in txt and "Google" in txt and "إنترنت" in txt and any("على الجهاز بس" in b for b in btns) and s["starts"] == 0 and not cfg["mode"],
            dialog=txt[:500], buttons=btns, starts=s["starts"], stored=cfg)
    guard("V1", v1)

    def v2():
        pg.fill(NOTE, "ملاحظة قديمة (وهمي)"); W(pg, 200)
        setf(pg, script=["الطفل اتجاوب كويس النهارده", "وكمّل النشاط للآخر (وهمي)"])
        ev(pg, "()=>{window.__interimSeen=false;new MutationObserver(()=>{const e=document.querySelector('#vInterim');if(e&&e.textContent.includes('…'))window.__interimSeen=true}).observe(document.body,{subtree:true,childList:true,characterData:true})}")
        mic_for(pg, NOTE); btn_with(pg, "أونلاين"); W(pg, 500)
        before_insert = pg.input_value(NOTE)
        d = run_dictation(pg)
        mid_note = pg.input_value(NOTE)
        pg.click("#vAdd"); W(pg, 500)
        after = pg.input_value(NOTE); s = spy(pg); cfg = ev(pg, "ARST.Voice.cfg()")
        save_form(pg)
        saved = ev(pg, "async id=>(await ARST.Repo.sessions({childId:id}))[0].notes", KID[0])
        exp = "ملاحظة قديمة (وهمي)\nالطفل اتجاوب كويس النهارده وكمّل النشاط للآخر (وهمي)"
        o = s["opts"][-1] if s["opts"] else {}
        res("V2", cfg["mode"] == "online" and cfg.get("vendor") == "Google" and o.get("lang") == "ar-EG" and o.get("cont") and o.get("interim") and not o.get("local")
            and d["interim_seen"] and d["text"] == "الطفل اتجاوب كويس النهارده وكمّل النشاط للآخر (وهمي)" and mid_note == before_insert == "ملاحظة قديمة (وهمي)" and after == exp and saved == exp,
            stored=cfg, engine=o, dictation=d, note_before_add=mid_note, note_after_add=after, saved=saved)
    guard("V2", v2)

    def v3():
        open_session(pg, KID[0]); pg.fill(NOTE, "ملاحظة لازم تفضل (وهمي)")
        setf(pg, script=["نص جديد للاستبدال (وهمي)"]); mic_for(pg, NOTE); run_dictation(pg, 900)
        pg.click("#vRep"); W(pg, 300); q1 = pg.inner_text("#vRepQ"); pg.click("#vRepNo"); W(pg, 300)
        kept = pg.input_value(NOTE); still_open = ev(pg, "!!document.querySelector('#vText')&&document.querySelector('#vText').value==='نص جديد للاستبدال (وهمي)'")
        pg.click("#vRep"); W(pg, 300); pg.click("#vRepYes"); W(pg, 500)
        replaced = pg.input_value(NOTE)
        go(pg, "#/", 300); ev(pg, "async k=>{await ARST.Repo.dropDraft(k);return 1}", "new:" + KID[0])
        res("V3", "استبدال الملاحظة الموجودة" in q1 and kept == "ملاحظة لازم تفضل (وهمي)" and still_open and replaced == "نص جديد للاستبدال (وهمي)", confirm=q1[:200], kept=kept, replaced=replaced)
    guard("V3", v3)

    def v4():
        open_session(pg, KID[0])
        for i in range(pg.locator(".act").count()):
            ex = pg.locator(".act").nth(i).locator('[data-a="actX"]')
            if ex.count(): ex.first.click(); W(pg, 200)
        keys = ev(pg, "()=>[...document.querySelectorAll('input.anote')].map(i=>i.dataset.an)")
        setf(pg, script=["ملاحظة للنشاط التاني بس (وهمي)"])
        pg.click(f'input.anote[data-an="{keys[1]}"] + .vmic'); W(pg, 600); run_dictation(pg, 900); pg.click("#vAdd"); W(pg, 400)
        vals = ev(pg, "()=>[...document.querySelectorAll('input.anote')].map(i=>i.value)"); form = ev(pg, "()=>ARST.UI.form.activities.map(a=>a.notes)")
        save_form(pg)
        saved = ev(pg, "async id=>(await ARST.Repo.sessions({childId:id}))[0].activities.map(a=>a.notes)", KID[0])
        res("V4", len(keys) == 2 and vals == ["", "ملاحظة للنشاط التاني بس (وهمي)"] and saved == ["", "ملاحظة للنشاط التاني بس (وهمي)"], fields=vals, form=form, saved=saved)
    guard("V4", v4)

    def v5():
        go(pg, "#/childform/edit/" + urllib.parse.quote(KID[0], safe=""), 800); clear_modals(pg)
        setf(pg, script=["بيحب الأنشطة الهادية (وهمي)"]); mic_for(pg, "#cfNotes"); run_dictation(pg, 900); pg.click("#vAdd"); W(pg, 400)
        pg.click('[data-a="saveChild"]'); W(pg, 900); clear_modals(pg)
        n = ev(pg, "id=>ARST.Repo.children.get(id).notes", KID[0])
        res("V5", n == "بيحب الأنشطة الهادية (وهمي)", child_notes=n)
    guard("V5", v5)

    def v6():
        open_session(pg, KID[0]); pg.fill(NOTE, "قبل الانقطاع (وهمي)")
        setf(pg, script=["الجزء الأول اتسمع", "الجزء ده مش هيوصل"], err="network", err_after=1)
        mic_for(pg, NOTE); d = run_dictation(pg, 900)
        note = pg.input_value(NOTE)
        close_panel(pg); go(pg, "#/", 300); ev(pg, "async k=>{await ARST.Repo.dropDraft(k);return 1}", "new:" + KID[0])
        res("V6", "إنترنت" in d["status"] and d["text"] == "الجزء الأول اتسمع" and note == "قبل الانقطاع (وهمي)", dictation=d, note=note)
    guard("V6", v6)

    def v7():
        B = dev(pw, "p4-B"); q = B.pg; setf_ = lambda **k: setf(q, **k)
        boot(q, BASE2); setf_(avail="available", script=["على الجهاز (وهمي)"]); boot(q, BASE2)
        import_file(q, utp("p4b.utp.json", KID)); apply_import(q)
        open_session(q, KID[0]); mic_for(q, NOTE); txt = modal_text(q); btns = btn_with(q, "على الجهاز"); W(q, 500)
        badge = q.inner_text("#vMode"); run_dictation(q, 900); s = spy(q); B.close()
        o = s["opts"][-1] if s["opts"] else {}
        res("V7", "على الجهاز نفسه" in txt and o.get("local") is True and "الصوت ما بيخرجش من الجهاز" in badge and s["avail"] and s["avail"][0].get("processLocally") is True,
            dialog=txt[:300], buttons=btns, engine=o, badge=badge)
    guard("V7", v7)

    def v8():
        C = dev(pw, "p4-C"); q = C.pg
        boot(q, BASE2); setf(q, avail="downloadable", script=["بعد تنزيل الحزمة (وهمي)"]); boot(q, BASE2)
        import_file(q, utp("p4c.utp.json", KID)); apply_import(q)
        open_session(q, KID[0]); mic_for(q, NOTE); btn_with(q, "على الجهاز بس"); W(q, 500)
        before = spy(q)["installs"]; t2 = modal_text(q); btn_with(q, "تنزيل حزمة اللغة"); W(q, 1000)
        s = spy(q); opened = ev(q, "!!document.querySelector('#vStart')"); d = run_dictation(q, 900) if opened else {}
        s = spy(q); C.close(); o = s["opts"][-1] if s["opts"] else {}
        res("V8", before == [] and "حزمة اللغة" in t2 and s["installs"] and s["installs"][0].get("langs") == ["ar-EG"] and s["installs"][0].get("processLocally") is True and opened and o.get("local") is True,
            dialog=t2[:300], installs=s["installs"], engine=o, dictation=d)
    guard("V8", v8)

    def v9():
        s = spy(pg)
        found = ev(pg, """async()=>{const out=[];const db=ARST.DB;for(const n of ['children','plans','sessions','audit','meta','drafts','snapshots','sync']){let all=[];try{all=await db.getAll(n)}catch(e){continue}
          const walk=(v,p)=>{if(v==null)return;if(v instanceof Blob||v instanceof ArrayBuffer||ArrayBuffer.isView(v)){out.push(n+':'+p+':binary');return}
            if(typeof v==='string'){if(/audio\\//i.test(v)||/^data:audio/i.test(v))out.push(n+':'+p+':audio-string');return}
            if(typeof v==='object')for(const k in v)walk(v[k],p+'/'+k)};all.forEach((r,i)=>walk(r,String(i)))}
          for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i),v=localStorage.getItem(k);if(/audio\\//i.test(v))out.push('ls:'+k)}return out}""")
        res("V9", s["mr"] == 0 and s["gum"] == 0 and not found, media_recorder=s["mr"], get_user_media=s["gum"], binary_or_audio_values=found)
    guard("V9", v9)

    def v10():
        open_session(pg, KID[0]); setf(pg, script=SENTENCES); mic_for(pg, NOTE); d = run_dictation(pg, 2200); pg.click("#vAdd"); W(pg, 400)
        save_form(pg)
        sid = ev(pg, "async id=>(await ARST.Repo.sessions({childId:id}))[0].id", KID[0])
        saved = ev(pg, "async id=>(await ARST.Repo.session(id)).notes", sid)
        expect = " ".join(s.strip() for s in SENTENCES)
        go(pg, "#/backup", 600)
        with pg.expect_download() as dl: pg.click('[data-a="downloadBackup"]')
        bak = G + "/p4-arabic.arbak"; dl.value.save_as(bak); W(pg, 300); clear_modals(pg)
        Z = Device(pw, "p4-Z", mobile=False); boot(Z.pg, BASE2); q = Z.pg
        go(q, "#/backup", 600); q.set_input_files("#rstFile", bak); W(q, 900)
        for _ in range(40):
            if modal_open(q): break
            W(q, 250)
        modal_btn(q, 0); W(q, 2500); clear_modals(q)
        back = ev(q, "async id=>(await ARST.Repo.session(id)).notes", sid); Z.close()
        cps = lambda t: [hex(ord(c)) for c in t]
        res("V10", saved == expect and back == expect and cps(back) == cps(expect), nfc_already=unicodedata.normalize("NFC", back or "") == back,
            sentences=len(SENTENCES), chars=len(expect), saved_equal=saved == expect, restored_equal=back == expect, diff_at=next((i for i, (a, b) in enumerate(zip(back or "", expect)) if a != b), None))
    guard("V10", v10)

    def v11():
        N = dev(pw, "p4-N"); q = N.pg
        boot(q, BASE2); setf(q, nospeech=True); boot(q, BASE2)
        import_file(q, utp("p4n.utp.json", KID)); apply_import(q)
        open_session(q, KID[0]); mic_for(q, NOTE); t = modal_text(q); clear_modals(q)
        errs = [e for e in ERRS if e[0] == "p4-N" and e[1] == "pageerror"]; N.close()
        res("V11", "مش متاح" in t and "الكيبورد" in t and not errs, dialog=t[:300], page_errors=errs)
    guard("V11", v11)

    def v12():
        go(pg, "#/settings", 800); card = pg.inner_text("#voiceCard")
        pg.select_option("#vLang", "ar-SA"); W(pg, 600); lang = ev(pg, "ARST.Voice.cfg().lang")
        open_session(pg, KID[0]); setf(pg, script=["لغة تانية (وهمي)"]); mic_for(pg, NOTE); run_dictation(pg, 800); close_panel(pg)
        used = spy(pg)["opts"][-1]["lang"]
        go(pg, "#/", 300); ev(pg, "async k=>{await ARST.Repo.dropDraft(k);return 1}", "new:" + KID[0])
        go(pg, "#/settings", 800); pg.click('[data-a="voiceReset"]'); W(pg, 600); cleared = ev(pg, "ARST.Voice.cfg().mode")
        open_session(pg, KID[0]); mic_for(pg, NOTE); asked = "قبل أول استخدام" in modal_text(pg); clear_modals(pg)
        res("V12", "أونلاين عند Google" in card and lang == "ar-SA" and used == "ar-SA" and cleared == "" and asked, card=card[:300], lang=lang, engine_lang=used, cleared=cleared, asked_again=asked)
    guard("V12", v12)

    A.close()

R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
keys = [k for k in R if k[:1] == "V" and isinstance(R[k], dict) and "passed" in R[k]]
R["summary"] = {"passed": sum(R[k]["passed"] for k in keys), "total": len(keys), "failed": [k for k in keys if not R[k]["passed"]]}
save_json("results-p4.json", R); log("\nRESULT", R["summary"], "page errors:", len(R["page_errors"]))

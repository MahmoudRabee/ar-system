"""إضافات اختبار 1.3.0 فوق lab.py (نفس الأدوات بتاعة ط0 + قراءات للشاشات الجديدة)."""
import json, time, hashlib
from lab import *

def review130(pg):
    """صفوف شاشة المراجعة زي ما الأخصائي شايفها + الحاجات الجديدة في 1.3.0"""
    return ev(pg, """()=>{const st=ARST.UI.imp;if(!st||!st.rows)return null;const cards=[...document.querySelectorAll('.card.imp')];
      const t=s=>s?s.textContent.replace(/\\s+/g,' ').trim():'';
      return {integrity:st.res.integrity,format:st.res.format,count:t(document.querySelector('.imp-count')),
        skippedLine:t([...document.querySelectorAll('.card p.muted.small')].find(p=>p.textContent.startsWith('المتخطّيين'))),
        legacyOnlyNote:!!document.body.innerText.includes('الملف ده فيه جلسات قديمة بس'),
        rows:st.rows.map((r,i)=>{const c=cards[i]||null;return {
        name:(r.it.child||{}).name||'',id:(r.it.child||{}).id||'',dob:(r.it.child||{}).dob||'',match:r.match,tier:r.tier||'',why:r.why||'',dupOf:r.dupOf,sameRow:r.sameRow,
        tag:c?t(c.querySelector('.tag')):'',childAction:r.childAction,childOptions:c?[...c.querySelectorAll('.imp-child option')].map(o=>[o.value,o.textContent]):[],
        cand:r.cand?{id:r.cand.id,name:r.cand.name}:null,planState:r.planState,planAction:r.planAction,
        planOptions:c?[...c.querySelectorAll('.imp-plan option')].map(o=>[o.value,o.textContent]):[],
        diffs:c?[...c.querySelectorAll('.imp-upd')].map(b=>({k:b.dataset.k,checked:b.checked,label:t(b.parentElement)})):[],
        warns:c?[...c.querySelectorAll('.bn.warn, p.muted.small')].map(t).filter(Boolean):[],
        legacy:r.it.legacy.length,withLegacy:r.withLegacy,legacyBoxChecked:c&&c.querySelector('.imp-leg')?c.querySelector('.imp-leg').checked:null,
        legacyNote:c?t(c.querySelector('.imp-leg-note')):'',
        goals:r.it.plan?r.it.plan.goals.length:null,acts:r.it.plan?r.it.plan.activities.length:null}})}}""")

def set_upd(pg, i, k, on=True):
    """يعلّم/يشيل علامة تغيير خانة (الاسم/الميلاد/النوع) في صف — ولو الصف مفيهوش فرق في الخانة دي بيرجع False من غير ما يعمل حاجة"""
    box = pg.locator(f'.imp-upd[data-i="{i}"][data-k="{k}"]')
    if box.count() == 0: return False
    if box.is_checked() != on: box.click(); W(pg, 150)
    return True

def try_import(pg, path, pw=None):
    """يرفع الملف ويرجّع يا شاشة المراجعة يا رسالة الرفض (ومن غير ما يطبّق حاجة)"""
    go(pg, "#/import", 500)
    if ev(pg, "!!document.querySelector('[data-a=impReset]')"): pg.click("[data-a=impReset]"); W(pg)
    pg.set_input_files("#impFile", path)
    if pw is not None:
        pg.wait_for_selector("#pwIn", timeout=10000); pg.fill("#pwIn", pw); pg.click("#pwOk"); W(pg, 300)
    for _ in range(80):
        if ev(pg, "!!document.querySelector('[data-a=impApply]')"): W(pg, 300); return {"review": review130(pg)}
        if modal_open(pg):
            W(pg, 200); txt = modal_text(pg); modal_btn(pg, 0); return {"error": txt}
        W(pg, 250)
    return {"timeout": True}

def ids_state(pg):
    return ev(pg, "async()=>{const o={};for(const r of await ARST.DB.getAll('children')){const c=await ARST.Codec.dec(r.p);o[r.id]={name:c.name,dob:c.dob||'',sex:c.sex||'',aliases:c.aliases||[],del:r.del,rev:r.rev}}return o}")

def ids_ok(before, after):
    """N25: ولا معرّف موجود اتغيّر أو اختفى، والمعرّفات المرتبطة بتزيد بس"""
    bad = []
    for cid, b in before.items():
        a = after.get(cid)
        if not a: bad.append(cid + ": اختفى"); continue
        lost = [x for x in b["aliases"] if x not in a["aliases"]]
        if lost: bad.append(cid + ": مرتبط اتشال " + ",".join(lost))
    return {"ok": not bad, "problems": bad}

def state(pg):
    fp, n = fingerprint(pg); c = counts(pg)
    return {"fp": fp, "n": n, "audit": c["audit"], "snapshots": c["snapshots"], "children": c["children"], "plans": c["plans"], "activePlans": c["activePlans"], "sessions": c["sessions"]}

def unchanged(s0, s1):
    return {"fingerprint_same": s0["fp"] == s1["fp"], "audit_added": s1["audit"] - s0["audit"], "snapshots_added": s1["snapshots"] - s0["snapshots"]}

def plan_full(pg, cid):
    p = plan_of(pg, cid)
    return p

def result_card(pg):
    return ev(pg, "()=>{const c=document.querySelector('.ok-card');return c?c.innerText:''}")

def modal_buttons(pg):
    return ev(pg, "()=>[...document.querySelectorAll('#modal:not([hidden]) [data-mv]')].map(b=>b.textContent.trim())")

def modal_click(pg, text):
    """يدوس على زرار في النافذة بالنص بتاعه (مش بالترتيب) — علشان أزرار 1.3.0 اتغيّر ترتيبها"""
    i = ev(pg, "t=>[...document.querySelectorAll('#modal:not([hidden]) [data-mv]')].findIndex(b=>b.textContent.trim()===t||b.textContent.includes(t))", text)
    if i < 0: raise RuntimeError("button not found: " + text + " in " + json.dumps(modal_buttons(pg), ensure_ascii=False))
    modal_btn(pg, i); return i

def apply_legacy_confirmed(pg):
    """تطبيق استيراد فيه جلسات قديمة متعلّمة: بيطلع سؤال تأكيد في 1.3.0 — بيتسجّل نصه وبيتوافق عليه"""
    pg.click("[data-a=impApply]"); W(pg, 500)
    txt = modal_text(pg) if modal_open(pg) else ""
    if txt: modal_click(pg, "استيراد الجلسات القديمة")
    pg.wait_for_selector(".ok-card", timeout=30000); W(pg, 400)
    return {"confirm_text": txt, "summary": ev(pg, "()=>ARST.UI.imp&&ARST.UI.imp.summary||null")}

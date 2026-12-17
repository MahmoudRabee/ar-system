#!/usr/bin/env python3
"""AR Session Tracker v1.1.0 → v1.2.0
   - Live sync with the supervisor (src/sync.js) + DB v2 (store «sync» + index «rev» on sessions)
   - Quick session form: activities first, date/time folded, one-line note, «أحتاج رأي المشرف» flag, optional details folded
   - After saving a new session → back to the children list (not-yet-recorded first)
   - Arabic labels (Import Treatment Plans → استيراد الخطط), numeric PIN option (6+ digits)
   Every edit is an exact replacement with an asserted occurrence count (fails loudly if the source drifted)."""
import sys, os, re
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
log = []
def patch(fname, edits):
    p = os.path.join(SRC, fname); s = open(p, encoding="utf-8").read()
    for i, (old, new, *cnt) in enumerate(edits):
        n = s.count(old); want = cnt[0] if cnt else 1
        assert n == want, f"[{fname} #{i}] expected {want}, found {n}: {old[:110]!r}"
        s = s.replace(old, new); log.append((fname, i, n))
    open(p, "w", encoding="utf-8").write(s)

# ============================================================================ core.js
patch("core.js", [
 ('const APP={name:"AR Session Tracker",version:"1.1.0",build:"AR-ST-2026-v1.1",updated:"2026-11-16",dataSchema:1,',
  'const APP={name:"AR Session Tracker",version:"1.2.0",build:"AR-ST-2026-v1.2",updated:"2026-11-17",dataSchema:1,'),
 ('  name:"ar_session_tracker",version:1,db:null,',
  '  name:"ar_session_tracker",version:2,db:null,'),
 ('''    const sn=db.createObjectStore("snapshots",{keyPath:"id"});sn.createIndex("at","at");
  }}],''',
  '''    const sn=db.createObjectStore("snapshots",{keyPath:"id"});sn.createIndex("at","at");
  }},
  /* v2 (1.2.0): المزامنة مع المشرف — إيصالات الإرسال (بيانات جهاز بس: معرّف + rev، مش داخلة في النسخ) + فهرس rev للمقارنة السريعة. لا شيء قديم يتغير. */
  {v:2,up(db,tx){if(!db.objectStoreNames.contains("sync"))db.createObjectStore("sync",{keyPath:"id"});const se=tx.objectStore("sessions");if(!se.indexNames.contains("rev"))se.createIndex("rev","rev")}}],'''),
 ('const KEYPATH={children:"id",plans:"id",sessions:"id",drafts:"key",audit:"id",snapshots:"id",meta:"key"};',
  'const KEYPATH={children:"id",plans:"id",sessions:"id",drafts:"key",audit:"id",snapshots:"id",meta:"key",sync:"id"};'),
 # PIN: نوع كلمة السر بيتحفظ مع حالة التشفير (مش سر)
 ('const v={enabled:!!next.enabled,salt,check:next.enabled?await Codec.encWith({ok:"ar-session-tracker"},next.pass,salt):null,epoch:(Codec.epoch||0)+1,changedAt:U.now()};',
  'const v={enabled:!!next.enabled,salt,check:next.enabled?await Codec.encWith({ok:"ar-session-tracker"},next.pass,salt):null,epoch:(Codec.epoch||0)+1,changedAt:U.now(),kind:next.enabled?(next.kind==="pin"?"pin":"pass"):""};'),
])

# ============================================================================ ui1.js
patch("ui1.js", [
 # الرئيسية: أزرار عربية + سطر المزامنة + اللي لسه ما اتسجلوش الأول
 ('''   +'<div class="hero-a"><a class="btn" href="#/import" dir="ltr">⬇️ Import Treatment Plans</a><a class="btn ghost" href="#/childform/new">＋ طفل جديد</a></div></section>'
   +'<a class="today" href="#/day/'+today+'"><b>'+todayN+'</b> جلسة مسجلة اليوم <span>عرض اليوم ←</span></a>';''',
  '''   +'<div class="hero-a"><a class="btn" href="#/import">📥 استيراد الخطط</a><a class="btn ghost" href="#/childform/new">＋ طفل جديد</a></div></section>'
   +'<a class="today" href="#/day/'+today+'"><b>'+todayN+'</b> جلسة مسجلة اليوم <span>عرض اليوم ←</span></a>'
   +'<div id="syncLine">'+(typeof Sync!=="undefined"?Sync.line():"")+'</div>';'''),
 ('''<div class="row c"><a class="btn" href="#/import" dir="ltr">⬇️ Import Treatment Plans</a><a class="btn ghost" href="#/childform/new">＋ طفل جديد</a></div></div>';v.innerHTML=h;return}''',
  '''<div class="row c"><a class="btn" href="#/import">📥 استيراد الخطط</a><a class="btn ghost" href="#/childform/new">＋ طفل جديد</a></div></div>';v.innerHTML=h;return}'''),
 ('''  const draw=()=>{const nq=U.norm(UI.homeQ||"");const list=kids.filter(c=>!nq||U.norm(c.name).includes(nq));
    UI.$("#kids").innerHTML=list.map(c=>{const s=Repo.stats.get(c.id)||{count:0,last:""},ap=Repo.activePlan.get(c.id),done=s.last===today;
      return '<div class="kid'+(done?" done":"")+'">''',
  '''  const isDone=c=>(Repo.stats.get(c.id)||{}).last===today;
  const draw=()=>{const nq=U.norm(UI.homeQ||"");const list=kids.filter(c=>!nq||U.norm(c.name).includes(nq)).sort((a,b)=>isDone(a)-isDone(b)); /* اللي لسه ما اتسجلتلوش جلسة النهارده الأول */
    const nDone=list.filter(isDone).length,jsv=UI.justSaved;UI.justSaved=null;
    UI.$("#kids").innerHTML=list.map((c,i)=>{const s=Repo.stats.get(c.id)||{count:0,last:""},ap=Repo.activePlan.get(c.id),done=s.last===today;
      return (done&&nDone&&nDone<list.length&&(i===0||!isDone(list[i-1]))?'<p class="kdiv">✓ اتسجلت جلساتهم النهارده ('+nDone+')</p>':'')+'<div class="kid'+(done?" done":"")+(c.id===jsv?" just":"")+'">'''),
 # الخطة الفاضية
 ('''<a class="btn ghost" href="#/import" dir="ltr">Import Treatment Plans</a></div>''',
  '''<a class="btn ghost" href="#/import">📥 استيراد الخطط</a></div>'''),
 # كارت الجلسة: علامة الإرسال + علامة طلب رأي المشرف
 ('''    +(s.source&&s.source.type==="ar-assessment-legacy"?' <span class="tag">من التطبيق الأول</span>':'')+(s.conflictOf?' <span class="tag warn">نسخة متعارضة</span>':'')+'<small>'+E(String(s.notes||s.behavior||"").slice(0,90))+'</small></span>'
    +'<span class="sa">'+(avg!=null?UI.pctChip(avg,D.response.length-1):'')+'</span></a>'};''',
  '''    +(s.source&&s.source.type==="ar-assessment-legacy"?' <span class="tag">من التطبيق الأول</span>':'')+(s.conflictOf?' <span class="tag warn">نسخة متعارضة</span>':'')+(s.flag?' <span class="tag warn">🚩 للمشرف</span>':'')+'<small>'+E(String(s.notes||s.behavior||"").slice(0,90))+'</small></span>'
    +'<span class="sa">'+(avg!=null?UI.pctChip(avg,D.response.length-1):'')+(typeof Sync!=="undefined"?Sync.badge(s):'')+'</span></a>'};'''),
 # عرض الجلسة: حالة الإرسال
 ('''   +Views._sessDetail(s,D,goals)+'</div>'
   +'<div class="card"><h2>🕘 سجل التعديلات ('+hist.length+')</h2>'+''',
  '''   +(typeof Sync!=="undefined"&&Sync.on()?'<p class="syncs" data-syncs="'+E(s.id)+'" data-rev="'+E(s._rev)+'"></p>':'')
   +Views._sessDetail(s,D,goals)+'</div>'
   +'<div class="card"><h2>🕘 سجل التعديلات ('+hist.length+')</h2>'+'''),
 ('''  v.innerHTML=h;
};
Views._diff=''',
  '''  v.innerHTML=h;if(typeof Sync!=="undefined")Sync.paint();
};
Views._diff='''),
 ('''notes:"ملاحظات الأخصائي",difficulties:"الصعوبات",difficultyTags:"الصعوبات",next:"الجلسة القادمة"};''',
  '''notes:"ملاحظات الأخصائي",difficulties:"الصعوبات",difficultyTags:"الصعوبات",next:"الجلسة القادمة",flag:"طلب رأي المشرف"};'''),
 ('''  if(s.attendance!=="present")return '<p><span class="tag warn">'+(s.attendance==="absent"?"غياب":"اعتذار")+'</span></p>'+(s.notes?'<p class="pre">'+E(s.notes)+'</p>':'');
  return (s.goals&&s.goals.length?''',
  '''  if(s.attendance!=="present")return '<p><span class="tag warn">'+(s.attendance==="absent"?"غياب":"اعتذار")+'</span></p>'+(s.notes?'<p class="pre">'+E(s.notes)+'</p>':'');
  return (s.flag?'<p class="bn warn"><span>🚩 الأخصائي طلب رأي المشرف في الجلسة دي.</span></p>':'')+(s.goals&&s.goals.length?'''),
 # جلسة جديدة: علامة المشرف + المرحلة وقت التسجيل
 ('''          behaviorTags:[],behavior:"",notes:"",difficultyTags:[],difficulties:"",next:"",startedAt:U.now()}}''',
  '''          behaviorTags:[],behavior:"",notes:"",difficultyTags:[],difficulties:"",next:"",flag:false,
          phase:cur?{id:cur.id,title:cur.title,order:cur.order||null}:null,startedAt:U.now()}}'''),
])

# ---- نموذج الجلسة السريع (استبدال render + drawActs بالكامل)
p = os.path.join(SRC, "ui1.js"); s = open(p, encoding="utf-8").read()
a = s.index('  render(v){const F=UI.form,c=Repo.children.get(F.childId)||{name:"؟"}')
b = s.index('  async save(){')
NEW_RENDER = r'''  whenText(F){return (F.date===U.today()?"النهارده":U.fmtDay(F.date))+(F.time?" · "+F.time:"")+(F.durationMin?" · "+F.durationMin+" دقيقة":"")},
  when(){const t=UI.$("#whenTxt");if(t&&UI.form)t.textContent=Form.whenText(UI.form)},
  /* شاشة سريعة: الحضور ← الأنشطة والاستجابة ← ملاحظة سطر ← (أحتاج رأي المشرف) ← حفظ. كل الباقي مطوي في «تفاصيل إضافية» */
  render(v){const F=UI.form,c=Repo.children.get(F.childId)||{name:"؟"},ap=Repo.activePlan.get(F.childId),plan=ap?ap.plan:null,D=Domains.of(plan||{domain:F.domain});
    const goals=plan?plan.goals:[],avail=plan?plan.activities:[];
    const more=!!((F.goals||[]).length||(F.behaviorTags||[]).length||F.behavior||(F.difficultyTags||[]).length||F.difficulties||F.next);
    const sync=typeof Sync!=="undefined"&&Sync.on();
    v.innerHTML='<form class="sform" id="sform" autocomplete="off" onsubmit="return false">'
     +'<div class="card sf-h"><a class="back" href="#/child/'+encodeURIComponent(F.childId)+'">→ رجوع</a><div><h1>'+(F.mode==="edit"?"تعديل جلسة":"جلسة جديدة")+'</h1><p>'+UI.avatar(c,28)+' <b>'+E(c.name)+'</b>'+(plan?' · '+E(plan.title)+' v'+E(ap.rec.localRev):' · بدون خطة')+'</p></div></div>'
     +'<div class="card sf-top"><div class="seg sm" role="radiogroup" aria-label="الحضور">'+[["present","✓ حضر"],["absent","غاب"],["excused","اعتذر"]].map(([k,t])=>'<button type="button" role="radio" data-a="att" data-v="'+k+'" class="'+(F.attendance===k?"on":"")+'" aria-checked="'+(F.attendance===k)+'">'+t+'</button>').join("")+'</div>'
     +'<details class="when"><summary><span>📅 <b id="whenTxt">'+E(Form.whenText(F))+'</b></span><span class="lnk">تعديل</span></summary>'
     +'<div class="grid3"><label class="f">التاريخ<input type="date" data-f="date" value="'+E(F.date)+'" required></label><label class="f">الوقت<input type="time" data-f="time" value="'+E(F.time||"")+'"></label>'
     +'<div class="f">المدة (دقيقة)<div class="chips dur">'+[30,45,60].map(n=>'<button type="button" class="chip'+(+F.durationMin===n?" on":"")+'" data-a="dur" data-v="'+n+'">'+n+'</button>').join("")+'<input type="number" min="5" max="240" step="5" data-f="durationMin" value="'+E(F.durationMin||"")+'" aria-label="مدة مخصصة"></div></div></div></details></div>'
     +'<div id="sfBody"'+(F.attendance!=="present"?' hidden':'')+'>'
     +'<div class="card"><div class="plan-h"><h2>🧩 الأنشطة والاستجابة <small class="muted" id="actCnt"></small></h2><button type="button" class="btn sm ghost" data-a="copyLast">↺ نسخ أنشطة آخر جلسة</button></div>'
     +'<p class="rkey">'+D.response.slice().reverse().map(r=>'<span class="r'+r.v+'">'+E(r.s+" "+r.t)+'</span>').join("")+'</p><div id="acts"></div>'
     +(avail.length?'<details class="addacts"><summary>＋ إضافة نشاط من الخطة</summary><div class="chips wrap">'+avail.map(a=>'<button type="button" class="chip" data-a="addAct" data-id="'+E(a.id)+'">'+E(a.title.length>60?a.title.slice(0,60)+"…":a.title)+'</button>').join("")+'</div></details>':'')
     +'<div class="row addfree"><input type="text" id="freeAct" maxlength="200" placeholder="نشاط آخر (كتابة حرة)"><button type="button" class="btn sm" data-a="addFree">＋ إضافة</button></div></div>'
     +'<div class="card"><h2>📝 ملاحظة سريعة <small class="muted">(اختياري)</small></h2><textarea data-f="notes" rows="2" maxlength="3000" placeholder="أهم حاجة حصلت في الجلسة — سطر واحد يكفي">'+E(F.notes)+'</textarea>'
     +'<button type="button" class="flagb'+(F.flag?" on":"")+'" data-a="flag" aria-pressed="'+(!!F.flag)+'">🚩 أحتاج رأي المشرف في الجلسة دي</button></div>'
     +'<details class="card more"'+(more?" open":"")+'><summary><b>➕ تفاصيل إضافية</b><small class="muted">الأهداف · السلوك · الصعوبات · المطلوب للجلسة القادمة — اختياري</small></summary>'
     +(goals.length?'<h3>🎯 الأهداف التي تم العمل عليها</h3><div class="chips wrap">'+goals.map(g=>'<button type="button" class="chip goal'+(F.goals.includes(g.id)?" on":"")+'" data-a="goal" data-v="'+E(g.id)+'" title="'+E(g.text)+'">'+(g.term==="long"?"⭐ ":"")+E(g.text.length>48?g.text.slice(0,48)+"…":g.text)+'</button>').join("")+'</div>':'')
     +Form.tagSec("behaviorTags","behavior","🙂 الملاحظات السلوكية",D.behaviorTags,F)
     +Form.tagSec("difficultyTags","difficulties","⚠️ الصعوبات التي ظهرت",D.difficultyTags,F)
     +'<h3>➡️ المطلوب في الجلسة القادمة</h3><textarea data-f="next" rows="2" maxlength="2000" placeholder="توصيات أو أنشطة للجلسة القادمة">'+E(F.next)+'</textarea></details></div>'
     +'<div class="card" id="sfAbs"'+(F.attendance==="present"?' hidden':'')+'><h2>📝 ملاحظة</h2><textarea data-f="notes" data-alt="1" rows="2" maxlength="1000" placeholder="سبب الغياب أو ملاحظة">'+E(F.notes)+'</textarea></div>'
     +'<div class="savebar"><button type="button" class="btn big" id="saveBtn" data-a="saveSession">💾 حفظ الجلسة</button><span class="muted" id="sfHint">'+(sync?'بتتحفظ على الجهاز الأول، وبعدين تتبعت للمشرف تلقائياً.':'الحفظ التلقائي للمسودة شغّال — بياناتك مش هتضيع لو الصفحة اتقفلت.')+'</span></div></form>';
    Form.drawActs();},
  tagBox(tk,fk,title,tags,F){return '<div class="card"><h2>'+title+'</h2><div class="chips wrap">'+(tags||[]).map(t=>'<button type="button" class="chip'+((F[tk]||[]).includes(t)?" on":"")+'" data-a="tag" data-g="'+tk+'" data-v="'+E(t)+'">'+E(t)+'</button>').join("")+'</div><textarea data-f="'+fk+'" rows="2" maxlength="2000" placeholder="كتابة حرة">'+E(F[fk]||"")+'</textarea></div>'},
  tagSec(tk,fk,title,tags,F){return '<h3>'+title+'</h3><div class="chips wrap">'+(tags||[]).map(t=>'<button type="button" class="chip'+((F[tk]||[]).includes(t)?" on":"")+'" data-a="tag" data-g="'+tk+'" data-v="'+E(t)+'">'+E(t)+'</button>').join("")+'</div><textarea data-f="'+fk+'" rows="2" maxlength="2000" placeholder="كتابة حرة">'+E(F[fk]||"")+'</textarea>'},
  /* كل نشاط: الاستجابة بزرار كبير. مستوى المساعدة والملاحظة مطويين ورا «＋» (بيفتحوا لوحدهم لو فيهم بيانات) */
  drawActs(){const F=UI.form,ap=Repo.activePlan.get(F.childId),D=Domains.of(ap?ap.plan:{domain:F.domain}),el=UI.$("#acts");if(!el)return;F._ex=F._ex||{};
    el.innerHTML=F.activities.length?F.activities.map((a,i)=>{const ex=F._ex[a.k]||a.assist||a.notes;
      return '<div class="act'+(a.response===null?"":" done")+'" data-k="'+E(a.k)+'"><div class="act-h"><span class="num">'+(i+1)+'</span><b>'+E(a.title)+'</b><button type="button" class="x" data-a="rmAct" data-k="'+E(a.k)+'" aria-label="حذف النشاط">×</button></div>'
      +'<div class="resp" role="radiogroup" aria-label="الاستجابة">'+D.response.map(r=>'<button type="button" class="rb r'+r.v+(a.response===r.v?" on":"")+'" data-a="resp" data-k="'+E(a.k)+'" data-v="'+r.v+'" aria-checked="'+(a.response===r.v)+'" role="radio">'+E(r.s)+' '+E(r.t)+'</button>').join("")+'</div>'
      +(ex?'<div class="assist" role="radiogroup" aria-label="مستوى المساعدة">'+D.assist.map(s=>'<button type="button" class="chip sm'+(a.assist===s.v?" on":"")+'" data-a="assist" data-k="'+E(a.k)+'" data-v="'+s.v+'">'+E(s.t)+'</button>').join("")+'</div>'
        +'<input type="text" class="anote" data-an="'+E(a.k)+'" value="'+E(a.notes||"")+'" maxlength="300" placeholder="ملاحظة على النشاط (اختياري)">'
        :'<button type="button" class="ax" data-a="actX" data-k="'+E(a.k)+'">＋ مستوى المساعدة / ملاحظة</button>')+'</div>'}).join(""):'<p class="muted c">لسه مفيش أنشطة — أضف من الخطة أو كتابة حرة.</p>';
    const n=F.activities.filter(a=>a.response!==null).length,cnt=UI.$("#actCnt");if(cnt)cnt.textContent=F.activities.length?"("+n+" / "+F.activities.length+")":""},
'''
s = s[:a] + NEW_RENDER + s[b:]
open(p, "w", encoding="utf-8").write(s); log.append(("ui1.js", "render+drawActs", 1))

patch("ui1.js", [
 # بعد الحفظ: جلسة جديدة ← قائمة الأطفال (اللي فاضلين الأول) · تعديل ← عرض الجلسة
 ('''      UI.saveState("saved","✓ تم الحفظ والتحقق");UI.toast(r.already?"الجلسة كانت محفوظة بالفعل — مفيش تكرار.":"✓ اتحفظت الجلسة واتأكدنا إنها اتخزنت على الجهاز.","ok");''',
  '''      const sy=typeof Sync!=="undefined"&&Sync.on(),cn=(Repo.children.get(s.childId)||{}).name||"";if(sy)Sync.lastSaved={id:s.id,rev:r.rev||1};
      UI.saveState("saved","✓ تم الحفظ والتحقق");UI.toast(r.already?"الجلسة كانت محفوظة بالفعل — مفيش تكرار.":"✓ اتحفظت جلسة "+cn+" على الجهاز"+(sy?(navigator.onLine===false?" — وهتتبعت للمشرف أول ما النت يرجع.":" — وبتتبعت للمشرف…"):" واتأكدنا إنها اتخزنت."),"ok",3600);'''),
 ('''      UI.go("#/child/"+encodeURIComponent(s.childId)+"/sessions");return true;''',
  '''      if(F.mode==="edit")UI.go("#/session/view/"+encodeURIComponent(s.id));else{UI.justSaved=s.childId;UI.go("#/")}return true;'''),
])

# ---- النسخة الخارجية لما المزامنة شغالة: الجلسات محفوظة عند المشرف أول بأول، فالتذكير يبقى أهدى (أسبوعي) والتنبيه بعد كل حفظ يختفي
patch("ui1.js", [
 ("""    if(has&&!busy){
      if(days===null)h+='<div class="bn bad"><span>🛡️ لسه ما اتعملتش نسخة احتياطية خارجية. لو بيانات المتصفح اتمسحت، كل التسجيلات بتضيع.</span><button class="btn sm" data-a="backupNow">'+btn+'</button></div>';
      else if(days>=st.reminderDays||chg>=st.reminderChanges)h+=""",
  """    const cloud=typeof Sync!=="undefined"&&Sync.on()&&Sync.state().k==="ok",rDays=cloud?Math.max(7,st.reminderDays):st.reminderDays,rChg=cloud?Math.max(50,st.reminderChanges):st.reminderChanges;
    if(has&&!busy){
      if(days===null)h+=cloud?'<div class="bn"><span>☁️ الجلسات بتتحفظ عند المشرف أول بأول. ويُفضّل كمان نسخة كاملة للجهاز (الأطفال والخطط والجلسات) مرة في الأسبوع.</span><button class="btn sm ghost" data-a="backupNow">'+btn+'</button></div>'
        :'<div class="bn bad"><span>🛡️ لسه ما اتعملتش نسخة احتياطية خارجية. لو بيانات المتصفح اتمسحت، كل التسجيلات بتضيع.</span><button class="btn sm" data-a="backupNow">'+btn+'</button></div>';
      else if(days>=rDays||chg>=rChg)h+="""),
 ("""Backup.noteChange().then(()=>Backup.writeFolder(false)).then(()=>{const b=Meta.get("backup",{});if((b.changesSinceExternal||0)>=3)setTimeout(""",
  """Backup.noteChange().then(()=>Backup.writeFolder(false)).then(()=>{const b=Meta.get("backup",{});if((b.changesSinceExternal||0)>=(sy&&!Sync.st().errKind?50:3))setTimeout("""),
])

# ============================================================================ ui2.js
patch("ui2.js", [
 # الإعدادات: توضيح إن التذكير بالنسخة الخارجية بيبقى أهدى طول ما الربط مع المشرف شغال (القيم المكتوبة ما بتتغيرش)
 ("""   +'<label class="f">أو بعد عدد تغييرات<input id="sRC" type="number" min="1" max="500" value="'+E(s.reminderChanges)+'"></label>'""",
  """   +'<label class="f">أو بعد عدد تغييرات<input id="sRC" type="number" min="1" max="500" value="'+E(s.reminderChanges)+'"></label>'
   +(typeof Sync!=="undefined"&&Sync.on()?'<p class="muted small" style="grid-column:1/-1;margin:-4px 0 6px">☁️ طول ما الربط مع المشرف شغال، التذكير بيبقى كل 7 أيام أو 50 تغيير على الأقل — لأن الجلسات بتتحفظ عنده أول بأول.</p>':'')"""),
])

patch("ui2.js", [
 ('''  v.innerHTML='<section class="hero"><div class="hero-t"><h1 dir="ltr" class="ltr-t">Import Treatment Plans</h1><p>استيراد الخطط العلاجية</p></div></section>\'''',
  '''  v.innerHTML='<section class="hero"><div class="hero-t"><h1>📥 استيراد الخطط العلاجية</h1><p class="ltr-t" dir="ltr">Import Treatment Plans</p></div></section>\''''),
 ('''  v.innerHTML='<div class="more">'+item("#/import","📥",'<span dir="ltr">Import Treatment Plans</span>',"استيراد الخطط (.arplan · UTP · CSV)")''',
  '''  v.innerHTML='<div class="more">'+item("#/import","📥","استيراد الخطط","من تطبيق التقييم (.arplan) أو ملف CSV / UTP")'''),
 ('''   +item("#/settings","⚙️","الإعدادات","الأخصائي، المظهر، كلمة السر، التخصصات")''',
  '''   +item("#/settings","⚙️","الإعدادات","الربط مع المشرف، الأخصائي، المظهر، كلمة السر")'''),
 # الإعدادات: كارت الربط مع المشرف بعد الكارت العام
 ('''<button class="btn" data-a="saveSettings">حفظ الإعدادات</button></div>\'''',
  '''<button class="btn" data-a="saveSettings">حفظ الإعدادات</button></div>\'
   +(typeof Sync!=="undefined"?Sync.settingsCard():"")'''),
 ('''<b>لو كلمة السر اتنست مفيش أي طريقة لاسترجاع البيانات</b> إلا من نسخة احتياطية غير مشفّرة.</p><button class="btn ghost" data-a="pwEnable">تفعيل كلمة سر</button>')+'</div>\'''',
  '''<b>لو كلمة السر اتنست مفيش أي طريقة لاسترجاع البيانات</b> إلا من نسخة احتياطية غير مشفّرة.</p><button class="btn ghost" data-a="pwEnable">تفعيل كلمة سر</button>')+(cr.enabled&&cr.kind==="pin"?'<p class="muted small">🔢 القفل برقم سري (أرقام). قفل الموبايل نفسه لازم يكون مفعّل كمان.</p>':'')+'</div>\''''),
 # اليوم: عدد طلبات رأي المشرف
 ('''+kpi(avgs.length?Math.round(Progress.avg(avgs)/3*100)+"%":"—","متوسط الاستجابة")+'</div>\'''',
  '''+kpi(avgs.length?Math.round(Progress.avg(avgs)/3*100)+"%":"—","متوسط الاستجابة")+(ss.some(s=>s.flag)?kpi("🚩 "+ss.filter(s=>s.flag).length,"طلب رأي المشرف"):"")+'</div>'
   +(date===U.today()?'<div id="syncLine">'+(typeof Sync!=="undefined"?Sync.line():"")+'</div>':'')'''),
 # أحداث النموذج الجديدة
 ('''  copyLast(){Form.copyLast()},''',
  '''  copyLast(){Form.copyLast()},
  flag(el){const F=UI.form;if(!F)return;F.flag=!F.flag;el.classList.toggle("on",F.flag);el.setAttribute("aria-pressed",String(F.flag));Form.changed();if(F.flag)UI.toast("🚩 هتوصل للمشرف كتنبيه.","ok",2200)},
  actX(el){const F=UI.form;if(!F)return;F._ex=F._ex||{};F._ex[el.dataset.k]=true;Form.drawActs();const i=document.querySelector('.anote[data-an="'+CSS.escape(el.dataset.k)+'"]');if(i)i.focus()},'''),
 # رقم سري (أرقام) كبديل أسهل لكلمة السر
 ('''  async pwEnable(){const o=await UI.form2({title:"🔒 تفعيل كلمة سر",ok:"تفعيل التشفير",body:'<p class="muted">هيتم تنزيل نسخة احتياطية (غير مشفّرة) قبل التفعيل — احفظها في مكان آمن أو امسحها بعد ما تتأكد إن كله تمام.</p><label class="f">كلمة السر (8 حروف على الأقل)<input type="password" data-k="p1" autocomplete="new-password"></label><label class="f">تأكيد كلمة السر<input type="password" data-k="p2" autocomplete="new-password"></label><p class="bn warn"><span>لو نسيت كلمة السر، البيانات المشفّرة مش هتتفتح بأي طريقة.</span></p>'});
    if(!o)return;if(String(o.p1).length<8){UI.toast("كلمة السر لازم 8 حروف على الأقل.","warn");return}if(o.p1!==o.p2){UI.toast("كلمتا السر مش متطابقتين.","warn");return}
    await Act.cryptoRun({enabled:true,pass:o.p1},"✓ اتفعّل التشفير.")},''',
  '''  pwOk(o){if(o.kind==="pin"&&!/^\\d+$/.test(String(o.p1))&&String(o.p1).length>=8)o.kind="pass"; /* اختار «رقم» بس كتب كلمة سر طويلة؟ نعتبرها كلمة سر */
    const pin=o.kind==="pin";if(pin?!/^\\d{6,}$/.test(String(o.p1)):String(o.p1).length<8){UI.toast(pin?"الرقم السري لازم 6 أرقام على الأقل (أرقام بس).":"كلمة السر لازم 8 حروف على الأقل.","warn");return false}
    if(o.p1!==o.p2){UI.toast("التأكيد مش مطابق.","warn");return false}return true},
  pwKindSel:k=>'<label class="f">النوع<select data-k="kind"><option value="pin"'+(k==="pin"?" selected":"")+'>رقم سري (6 أرقام أو أكتر) — أسهل على الموبايل</option><option value="pass"'+(k!=="pin"?" selected":"")+'>كلمة سر (8 حروف أو أكتر) — أقوى</option></select></label>',
  async pwEnable(){const o=await UI.form2({title:"🔒 تفعيل الحماية",ok:"تفعيل التشفير",body:'<p class="muted">هيتم تنزيل نسخة احتياطية (غير مشفّرة) قبل التفعيل — احفظها في مكان آمن أو امسحها بعد ما تتأكد إن كله تمام.</p>'+Act.pwKindSel("pin")+'<label class="f">الرقم / كلمة السر<input type="password" data-k="p1" autocomplete="new-password"></label><label class="f">التأكيد<input type="password" data-k="p2" autocomplete="new-password"></label><p class="bn warn"><span>لو اتنسى، البيانات المشفّرة مش هتتفتح بأي طريقة. والرقم السري أسهل لكن أضعف — خليك مفعّل قفل الموبايل.</span></p>'});
    if(!o||!Act.pwOk(o))return;
    await Act.cryptoRun({enabled:true,pass:o.p1,kind:o.kind==="pin"?"pin":"pass"},"✓ اتفعّلت الحماية.")},'''),
 ('''  async pwChange(){const o=await UI.form2({title:"تغيير كلمة السر",ok:"تغيير",body:'<label class="f">كلمة السر الحالية<input type="password" data-k="old" autocomplete="current-password"></label><label class="f">الجديدة (8 حروف على الأقل)<input type="password" data-k="p1" autocomplete="new-password"></label><label class="f">تأكيد الجديدة<input type="password" data-k="p2" autocomplete="new-password"></label>'});
    if(!o)return;if(o.old!==Codec.pass){UI.toast("كلمة السر الحالية غير صحيحة.","bad");return}if(String(o.p1).length<8||o.p1!==o.p2){UI.toast("راجع كلمة السر الجديدة وتأكيدها.","warn");return}
    await Act.cryptoRun({enabled:true,pass:o.p1},"✓ اتغيرت كلمة السر.")},''',
  '''  async pwChange(){const o=await UI.form2({title:"تغيير الرقم / كلمة السر",ok:"تغيير",body:'<label class="f">الحالية<input type="password" data-k="old" autocomplete="current-password"></label>'+Act.pwKindSel(Sec.state().kind||"pass")+'<label class="f">الجديدة<input type="password" data-k="p1" autocomplete="new-password"></label><label class="f">تأكيد الجديدة<input type="password" data-k="p2" autocomplete="new-password"></label>'});
    if(!o)return;if(o.old!==Codec.pass){UI.toast("الرقم / كلمة السر الحالية غير صحيحة.","bad");return}if(!Act.pwOk(o))return;
    await Act.cryptoRun({enabled:true,pass:o.p1,kind:o.kind==="pin"?"pin":"pass"},"✓ اتغيرت.")},'''),
 # شاشة القفل: لوحة أرقام لو رقم سري
 ('''    el.innerHTML='<div class="lockbox"><img src="'+Reports.uri("icon")+'" alt="AR"><h1 dir="ltr">'+E(APP.name)+'</h1><p>البيانات على الجهاز ده محمية بكلمة سر.</p><input type="password" id="lkIn" autocomplete="current-password" aria-label="كلمة السر" placeholder="كلمة السر">''',
  '''    const pin=Sec.state().kind==="pin";
    el.innerHTML='<div class="lockbox"><img src="'+Reports.uri("icon")+'" alt="AR"><h1 dir="ltr">'+E(APP.name)+'</h1><p>البيانات على الجهاز ده محمية '+(pin?"برقم سري":"بكلمة سر")+'.</p><input type="password" id="lkIn" autocomplete="current-password" aria-label="'+(pin?"الرقم السري":"كلمة السر")+'" placeholder="'+(pin?"الرقم السري":"كلمة السر")+'"'+(pin?' inputmode="numeric" pattern="[0-9]*"':'')+'>'''),
 # تحديث سطر التاريخ/الوقت في النموذج المختصر
 ('''    if(k==="durationMin")document.querySelectorAll(".dur .chip").forEach(b=>b.classList.toggle("on",+b.dataset.v===F.durationMin));Form.changed()}''',
  '''    if(k==="durationMin")document.querySelectorAll(".dur .chip").forEach(b=>b.classList.toggle("on",+b.dataset.v===F.durationMin));if(k==="date"||k==="time"||k==="durationMin")Form.when();Form.changed()}'''),
 ('''  dur(el){const F=UI.form;if(!F)return;F.durationMin=+el.dataset.v;el.parentNode.querySelectorAll(".chip").forEach(b=>b.classList.toggle("on",b===el));const i=el.parentNode.querySelector("input");if(i)i.value=F.durationMin;Form.changed()},''',
  '''  dur(el){const F=UI.form;if(!F)return;F.durationMin=+el.dataset.v;el.parentNode.querySelectorAll(".chip").forEach(b=>b.classList.toggle("on",b===el));const i=el.parentNode.querySelector("input");if(i)i.value=F.durationMin;Form.when();Form.changed()},'''),
 # التشغيل: المزامنة بعد أول عرض — والـ boot() نفسه بيتنادى في آخر الملف المجمّع (بعد sync.js)
 ('''  Backup.writeFolder(false).catch(()=>{});
  if(window.isSecureContext''',
  '''  Backup.writeFolder(false).catch(()=>{});
  if(typeof Sync!=="undefined")Sync.init().catch(e=>console.warn("sync init",e));
  if(window.isSecureContext'''),
 ('''window.ARST={APP,U,DB,Store,Meta,Repo,Sec,Codec,Domains,UTP,Importers,ImportApply,Backup,Progress,Reports,Exporter,UI,Views,Form,PE,Act,Lock,Idle};
boot();''',
  '''window.ARST={APP,U,DB,Store,Meta,Repo,Sec,Codec,Domains,UTP,Importers,ImportApply,Backup,Progress,Reports,Exporter,UI,Views,Form,PE,Act,Lock,Idle};
/* boot() بيتنادى في آخر الملف المجمّع (بعد sync.js) — شوف build.py */'''),
])
patch("ui1.js", [
 ('''document.querySelectorAll("#nav a").forEach(a=>a.classList.toggle("on",a.dataset.r===({child:"home",session:"home",plan:"home",childform:"home",import:"more",backup:"more",trash:"more",settings:"more",about:"more"}[name]||name)));''',
  '''document.querySelectorAll("#nav a").forEach(a=>a.classList.toggle("on",a.dataset.r===({child:"home",session:"home",plan:"home",childform:"home",import:"more",backup:"more",trash:"more",settings:"more",about:"more",pair:"more"}[name]||name)));'''),
])

# ============================================================================ styles.css
CSS = r'''
/* ===================== v1.2.0 — المزامنة مع المشرف + النموذج السريع ===================== */
/* إصلاح: شرائط النسخة الخارجية في الوضع الداكن — ألوان 1.1.0 كانت فاتحة ثابتة فالنص الفاتح كان مش مقروء. الوضع الفاتح زي ما هو */
[data-theme=dark] .bn.bad{background:var(--b-bg);border-color:var(--b-bd);color:var(--b-fg)}
[data-theme=dark] .bn.ok{background:var(--o-bg);border-color:var(--o-bd);color:var(--o-fg)}
@media (prefers-color-scheme:dark){[data-theme=auto] .bn.bad{background:var(--b-bg);border-color:var(--b-bd);color:var(--b-fg)}[data-theme=auto] .bn.ok{background:var(--o-bg);border-color:var(--o-bd);color:var(--o-fg)}}
.syncl{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;border-radius:12px;padding:9px 12px;margin:0 0 12px;font-size:13.5px;font-weight:600;border:1px solid var(--line)}
.syncl small{font-weight:400;opacity:.85}
.syncl.ok{background:var(--o-bg);border-color:var(--o-bd);color:var(--o-fg)}
.syncl.busy{background:var(--i-bg);border-color:var(--i-bd);color:var(--i-fg)}
.syncl.wait{background:var(--w-bg);border-color:var(--w-bd);color:var(--w-fg)}
.syncl.bad{background:var(--b-bg);border-color:var(--b-bd);color:var(--b-fg)}
.cl{display:inline-block;min-width:22px;text-align:center;font-size:14px;margin-inline-start:6px;vertical-align:middle}
.cl.wait{filter:saturate(.6)}
.syncs{margin:4px 0 8px;font-size:13.5px}.syncs.ok b{color:var(--ok)}.syncs.wait b{color:var(--warn)}
.flagb{display:block;width:100%;margin-top:9px;min-height:46px;border-radius:12px;border:1.5px dashed var(--w-bd);background:transparent;color:var(--w-fg);font:700 14.5px var(--fa);cursor:pointer;touch-action:manipulation}
.flagb.on{background:var(--w-bg);border-style:solid;border-color:#f79009;color:var(--w-fg);box-shadow:inset 0 0 0 1px #f79009}
details.when{margin-top:2px}
details.when summary{list-style:none;cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:6px 2px;color:var(--ink)}
details.when summary::-webkit-details-marker{display:none}
details.when summary .lnk{color:var(--accent);font-weight:700;font-size:13px}
details.when[open] summary .lnk{opacity:.6}
details.more>summary{list-style:none;cursor:pointer;display:flex;flex-direction:column;gap:1px;padding:2px 0}
details.more>summary::-webkit-details-marker{display:none}
details.more>summary b{color:var(--accent);font-size:15px}
details.more[open]>summary{margin-bottom:6px;border-bottom:1px dashed var(--line);padding-bottom:8px}
details.more textarea{margin-bottom:6px}
.rkey{display:flex;gap:6px 12px;flex-wrap:wrap;font-size:12.5px;font-weight:700;margin:-4px 0 8px}
.rkey .r0{color:var(--r0)}.rkey .r1{color:var(--r1)}.rkey .r2{color:var(--r2)}.rkey .r3{color:var(--r3)}
.act.done{border-color:color-mix(in srgb,var(--accent2) 45%,var(--line))}
.ax{border:0;background:transparent;color:var(--accent);font:600 13px var(--fa);padding:4px 2px;cursor:pointer;min-height:34px}
.kdiv{grid-column:1/-1;margin:6px 2px 0;color:var(--muted);font-size:13px;font-weight:700;border-top:1px dashed var(--line);padding-top:8px}
.kid.just{animation:arjust 2.4s ease-out}
@keyframes arjust{0%{box-shadow:0 0 0 3px var(--accent2)}100%{box-shadow:var(--shadow)}}
.pairc .t{margin:10px 0}
#syncCard textarea{font:13px/1.4 ui-monospace,Consolas,monospace}
'''
with open(os.path.join(SRC, "styles.css"), "a", encoding="utf-8") as f: f.write(CSS)
log.append(("styles.css", "append", 1))
print("patched:", len(log), "edits")

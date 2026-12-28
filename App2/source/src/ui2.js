"use strict";
/* =====================================================================================
   AR Session Tracker — الواجهة (2): اليوم، الشهر، السجلات، الاستيراد، النسخ الاحتياطي، سلة المحذوفات،
   الإعدادات والحماية، عن التطبيق، بيانات الطفل، محرر الخطة، الأحداث، القفل، التشغيل
   ===================================================================================== */
const kpi=(v,t)=>'<div class="kpi"><b>'+v+'</b><span>'+E(t)+'</span></div>';
UI.visible=ss=>ss.filter(s=>{const c=Repo.children.get(s.childId);return !c||!c._del});
UI.domOf=s=>Domains.of({domain:s.domain});
/* نافذة عامة بمحتوى حر (التقارير، مكتبة الأنشطة، …) */
UI.panel=function({title,body,bind,onClose}){UI.closeModal();const m=UI.$("#modal");
  m.innerHTML='<div class="mbox wide" role="dialog" aria-modal="true" aria-labelledby="pTitle"><div class="mhead"><h2 id="pTitle">'+E(title)+'</h2><button type="button" class="x" data-close aria-label="إغلاق">×</button></div><div class="mbody">'+body+'</div></div>';
  m.hidden=false;let shut=false;const close=()=>{if(shut)return;shut=true;m.hidden=true;m.innerHTML="";m.onclick=null;document.removeEventListener("keydown",esc,true);if(onClose)onClose()};const esc=e=>{if(e.key==="Escape"){e.preventDefault();close()}};
  document.addEventListener("keydown",esc,true);m.querySelector("[data-close]").onclick=close;m.onclick=e=>{if(e.target===m)close()};
  if(bind)bind(m,close);const f=m.querySelector("input,select,textarea,button:not(.x)");if(f)f.focus();return close};
UI.typed=async(title,msg,word)=>{const v=await UI.modal({title,body:'<p class="pre">'+E(msg)+'</p><label class="f">اكتب «'+E(word)+'» للتأكيد<input id="mIn" type="text" autocomplete="off"></label>',buttons:[{v:"ok",t:"تأكيد",cls:"danger"},{v:null,t:"إلغاء"}]});
  if(v==="ok"&&(UI.mvals||{}).mIn!==word)UI.toast("الكلمة غير مطابقة — مفيش أي تغيير.","warn");return v==="ok"&&(UI.mvals||{}).mIn===word};
/* مودال بيقرأ قيمة الحقل قبل ما يتقفل */
UI.form2=function({title,body,ok,cls}){return new Promise(res=>{UI.panel({title,onClose:()=>res(null),body:body+'<div class="mbtns"><button type="button" class="btn '+(cls||"")+'" id="f2ok">'+E(ok||"حفظ")+'</button><button type="button" class="btn ghost" id="f2no">إلغاء</button></div>',
  bind:(m,close)=>{const vals=()=>{const o={};m.querySelectorAll("[data-k]").forEach(i=>o[i.dataset.k]=i.type==="checkbox"?i.checked:i.value);return o};
    m.querySelector("#f2ok").onclick=()=>{const o=vals();res(o);close()};m.querySelector("#f2no").onclick=()=>{res(null);close()};
    m.querySelectorAll("input").forEach(i=>i.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();m.querySelector("#f2ok").click()}}))}})})};

/* ---------------- اليوم ---------------- */
Views.day=async(v,[date])=>{
  date=/^\d{4}-\d{2}-\d{2}$/.test(date||"")?date:U.today();
  const ss=UI.visible(await Repo.sessions({date})).sort((a,b)=>String(a.time||"").localeCompare(b.time||""));
  const pres=ss.filter(s=>s.attendance==="present"),kids=new Set(ss.map(s=>s.childId));
  const shift=k=>{const d=new Date(date+"T00:00:00");d.setDate(d.getDate()+k);return d.getFullYear()+"-"+U.pad(d.getMonth()+1)+"-"+U.pad(d.getDate())};
  const notes=ss.filter(s=>s.notes||s.difficulties||(s.difficultyTags||[]).length||s.next||s.behavior||(s.behaviorTags||[]).length);
  const todo=date===U.today()?Repo.childList().filter(c=>!kids.has(c.id)):[];
  const avgs=pres.map(s=>Progress.sessionAvg(s)).filter(x=>x!=null);
  v.innerHTML='<section class="hero"><div class="hero-t"><h1>متابعة اليوم</h1><p>'+E(U.fmtDay(date))+(date===U.today()?' · اليوم':'')+'</p></div>'
   +'<div class="hero-a"><a class="btn ghost sm" href="#/day/'+shift(-1)+'" aria-label="اليوم السابق">→ السابق</a><input type="date" id="dayPick" value="'+date+'" aria-label="اختيار اليوم"><a class="btn ghost sm" href="#/day/'+shift(1)+'" aria-label="اليوم التالي">التالي ←</a><button class="btn sm" data-a="rptDay" data-d="'+date+'">📄 تقرير اليوم</button></div></section>'
   +'<div class="kpis">'+kpi(ss.length,"جلسة مسجلة")+kpi(kids.size,"طفل")+kpi(pres.length,"حضور")+kpi(ss.length-pres.length,"غياب / اعتذار")+kpi(avgs.length?Math.round(Progress.avg(avgs)/3*100)+"%":"—","متوسط الاستجابة")+(ss.some(s=>s.flag)?kpi("🚩 "+ss.filter(s=>s.flag).length,"طلب رأي المشرف"):"")+'</div>'
   +(date===U.today()?'<div id="syncLine">'+(typeof Sync!=="undefined"?Sync.line():"")+'</div>':'')
   +'<div class="card"><h2>الجلسات</h2>'+(ss.length?ss.map(s=>Views._sessCard(s,UI.domOf(s),Repo.children.get(s.childId)||{name:"؟"})).join(""):'<p class="muted c">لا توجد جلسات مسجلة في هذا اليوم.</p>')+'</div>'
   +(notes.length?'<div class="card"><h2>📝 مراجعة الملاحظات ('+notes.length+')</h2>'+notes.map(s=>{const c=Repo.children.get(s.childId)||{name:"؟"};
      return '<div class="note"><a href="#/session/view/'+encodeURIComponent(s.id)+'"><b>'+E(c.name)+'</b>'+(s.time?' · '+E(s.time):'')+'</a>'
       +((s.behaviorTags||[]).length||s.behavior?'<p><span class="muted">السلوك:</span> '+E([(s.behaviorTags||[]).join("، "),s.behavior].filter(Boolean).join(" — "))+'</p>':'')
       +(s.notes?'<p><span class="muted">ملاحظات:</span> '+E(s.notes)+'</p>':'')
       +((s.difficultyTags||[]).length||s.difficulties?'<p><span class="muted">الصعوبات:</span> '+E([(s.difficultyTags||[]).join("، "),s.difficulties].filter(Boolean).join(" — "))+'</p>':'')
       +(s.next?'<p><span class="muted">القادمة:</span> '+E(s.next)+'</p>':'')+'</div>'}).join("")+'</div>':'')
   +(todo.length?'<div class="card"><h2>لم تُسجّل لهم جلسة اليوم ('+todo.length+')</h2><div class="chips wrap">'+todo.map(c=>'<a class="chip" href="#/session/new/'+encodeURIComponent(c.id)+'">＋ '+E(c.name)+'</a>').join("")+'</div></div>':'');
  UI.$("#dayPick").onchange=e=>{if(e.target.value)UI.go("#/day/"+e.target.value)};
};

/* ---------------- الشهر ---------------- */
Views.month=async(v,[ym])=>{
  ym=/^\d{4}-\d{2}$/.test(ym||"")?ym:U.today().slice(0,7);const pym=U.shiftYM(ym,-1);
  const cur=UI.visible(await Repo.sessions({from:ym+"-01",to:ym+"-31"})),prev=UI.visible(await Repo.sessions({from:pym+"-01",to:pym+"-31"}));
  const by=new Map(),pby=new Map();cur.forEach(s=>{if(!by.has(s.childId))by.set(s.childId,[]);by.get(s.childId).push(s)});prev.forEach(s=>{if(!pby.has(s.childId))pby.set(s.childId,[]);pby.get(s.childId).push(s)});
  const ids=new Set([...by.keys(),...Repo.childList().map(c=>c.id)]);
  const mean=l=>Progress.meanOf(l);
  const rows=[...ids].map(id=>{const c=Repo.children.get(id)||{id,name:"(طفل غير موجود)"},l=by.get(id)||[],p=pby.get(id)||[],pres=l.filter(s=>s.attendance==="present").length;
    return {c,l,n:l.length,pres,abs:l.length-pres,days:[...new Set(l.map(s=>+s.date.slice(8,10)))].sort((a,b)=>a-b),avg:mean(l),pavg:mean(p),pn:p.length}}).sort((a,b)=>b.n-a.n||String(a.c.name).localeCompare(String(b.c.name),"ar"));
  const tot=cur.length,presAll=cur.filter(s=>s.attendance==="present").length,avg=mean(cur),served=rows.filter(r=>r.n).length;
  const pct=x=>x==null?"—":Math.round(x/3*100)+"%";
  v.innerHTML='<section class="hero"><div class="hero-t"><h1>المتابعة الشهرية</h1><p>'+E(U.fmtYM(ym))+'</p></div><div class="hero-a"><a class="btn ghost sm" href="#/month/'+U.shiftYM(ym,-1)+'">→ السابق</a><input type="month" id="monPick" value="'+ym+'" aria-label="اختيار الشهر"><a class="btn ghost sm" href="#/month/'+U.shiftYM(ym,1)+'">التالي ←</a></div></section>'
   +'<div class="kpis">'+kpi(tot,"جلسة في الشهر")+kpi(served,"طفل له جلسات")+kpi(tot?Math.round(presAll/tot*100)+"%":"—","نسبة الحضور")+kpi(pct(avg),"متوسط الاستجابة")+'</div>'
   +'<div class="card"><h2>الجلسات لكل طفل</h2>'+(rows.length?'<div class="tw"><table class="t stack"><thead><tr><th>الطفل</th><th>الجلسات</th><th>حضور / غياب</th><th>تواريخ الجلسات</th><th>متوسط الاستجابة</th><th>مقارنة بـ'+E(U.fmtYM(pym))+'</th><th></th></tr></thead><tbody>'
     +rows.map(r=>'<tr><td class="lead"><a href="#/child/'+encodeURIComponent(r.c.id)+'/progress"><b>'+E(r.c.name)+'</b></a></td><td class="c" data-l="الجلسات">'+r.n+'</td><td class="c" data-l="حضور / غياب">'+r.pres+' / '+r.abs+'</td><td data-l="التواريخ"><span class="days">'+(r.days.map(d=>'<span>'+d+'</span>').join("")||'<span class="muted">—</span>')+'</span></td>'
       +'<td class="c" data-l="متوسط الاستجابة">'+UI.pctChip(r.avg,3)+'</td><td class="c" data-l="مقارنة بالشهر السابق">'+('<small class="muted">'+(r.pavg!=null?'الشهر اللي فات: '+pct(r.pavg)+' · ':'')+r.pn+' جلسة</small>')+'</td>'
       +'<td class="nowrap" data-l=""><button class="btn sm ghost" data-a="rptMonthly" data-id="'+E(r.c.id)+'" data-ym="'+ym+'">📄 تقرير</button> <button class="btn sm ghost" data-a="rptSheet" data-id="'+E(r.c.id)+'" data-ym="'+ym+'">🗒️ ورقة</button></td></tr>').join("")+'</tbody></table></div>':'<p class="muted c">لا يوجد أطفال.</p>')+'</div>'
   +'<div class="card"><h2>⚖️ مقارنة فترتين لطفل</h2><div class="row"><label class="f">الطفل<select id="cmpC">'+Repo.childList().map(c=>'<option value="'+E(c.id)+'">'+E(c.name)+'</option>').join("")+'</select></label></div>'
   +'<div class="row"><label class="f">(أ) من<input type="date" id="cmpAf" value="'+pym+'-01"></label><label class="f">(أ) إلى<input type="date" id="cmpAt" value="'+U.lastDay(pym)+'"></label><label class="f">(ب) من<input type="date" id="cmpBf" value="'+ym+'-01"></label><label class="f">(ب) إلى<input type="date" id="cmpBt" value="'+U.lastDay(ym)+'"></label></div>'
   +'<button class="btn" data-a="cmpRun">قارن واعرض التقرير</button></div>';
  UI.$("#monPick").onchange=e=>{if(e.target.value)UI.go("#/month/"+e.target.value)};
};

/* ---------------- السجلات والبحث ---------------- */
Views.records=async(v)=>{
  const f=UI.rec=UI.rec||{child:"",from:"",to:"",att:"",q:"",goal:"",limit:60};
  const all=UI.visible(await Repo.sessions()),ixm=await Ident.ensureMany(all.map(s=>s.childId));
  const kids=Repo.childList(),ap=f.child?Repo.activePlan.get(f.child):null,goals=ap?ap.plan.goals:[];
  v.innerHTML='<section class="hero"><div class="hero-t"><h1>السجلات والبحث</h1><p>'+all.length+' جلسة مسجلة</p></div></section>'
   +'<div class="card filters"><label class="f">الطفل<select id="rC"><option value="">كل الأطفال</option>'+kids.map(c=>'<option value="'+E(c.id)+'"'+(f.child===c.id?" selected":"")+'>'+E(c.name)+'</option>').join("")+'</select></label>'
   +'<label class="f">من<input type="date" id="rF" value="'+E(f.from)+'"></label><label class="f">إلى<input type="date" id="rT" value="'+E(f.to)+'"></label>'
   +'<label class="f">الحضور<select id="rA"><option value="">الكل</option><option value="present"'+(f.att==="present"?" selected":"")+'>حضر</option><option value="absent"'+(f.att==="absent"?" selected":"")+'>غياب / اعتذار</option></select></label>'
   +(goals.length?'<label class="f">الهدف<select id="rG"><option value="">كل الأهداف</option>'+goals.map(g=>'<option value="'+E(g.id)+'"'+(f.goal===g.id?" selected":"")+'>'+E(g.text.slice(0,70))+'</option>').join("")+'</select></label>':'')
   +'<label class="f wide">بحث في الأهداف والأنشطة والملاحظات<input type="search" id="rQ" value="'+E(f.q)+'" placeholder="مثال: توازن، رفض، الأرجوحة…"></label></div>'
   +'<div class="row between"><b id="rCount"></b><span class="row"><button class="btn sm ghost" data-a="recExport" data-fmt="csv">⬇️ CSV</button><button class="btn sm ghost" data-a="recExport" data-fmt="json">⬇️ JSON</button></span></div><div id="rList"></div>';
  const hay=s=>{const c=Repo.children.get(s.childId)||{},p=(Repo.activePlan.get(s.childId)||{}).plan;
    return U.norm([c.name,(s.goals||[]).map(g=>{const r=Ident.goal(s,g,null,ixm.get(s.childId));return (r&&r.text||"")+" "+Reports.goalText(p,g)}).join(" "),(s.activities||[]).map(a=>a.title+" "+(a.notes||"")).join(" "),s.notes,s.behavior,(s.behaviorTags||[]).join(" "),s.difficulties,(s.difficultyTags||[]).join(" "),s.next].join(" "))};
  /* (1.4.1) فلتر الهدف بالهوية: جلسة قديمة شايلة نفس المعرّف بمعنى تاني ما تظهرش تحت هدف النهارده */
  const gKey=f.goal&&f.child?((Ident.activeOf(ixm.get(f.child),f.child)||{goals:new Map()}).goals.get(String(f.goal))||{}).key:null;
  const goalHit=s=>{if(!gKey)return (s.goals||[]).includes(f.goal);const ix=ixm.get(s.childId);return (s.goals||[]).some(g=>{const r=Ident.goal(s,g,null,ix);return r&&r.key===gKey})||(s.activities||[]).some(a=>{if(!a.goalId)return false;const r=Ident.goal(s,a.goalId,a,ix);return r&&r.key===gKey})};
  const run=()=>{const q=U.norm(f.q);
    UI.recList=all.filter(s=>(!f.child||s.childId===f.child)&&(!f.from||s.date>=f.from)&&(!f.to||s.date<=f.to)&&(!f.att||(f.att==="present"?s.attendance==="present":s.attendance!=="present"))&&(!f.goal||goalHit(s))&&(!q||hay(s).includes(q)));
    UI.$("#rCount").textContent=UI.recList.length+" نتيجة";
    UI.$("#rList").innerHTML=UI.recList.slice(0,f.limit).map(s=>Views._sessCard(s,UI.domOf(s),Repo.children.get(s.childId)||{name:"؟"})).join("")+(UI.recList.length>f.limit?'<button class="btn ghost wide" data-a="recMore">عرض المزيد ('+(UI.recList.length-f.limit)+')</button>':'')+(UI.recList.length?'':'<p class="muted c">مفيش نتائج.</p>')};
  const bind=(id,k,ev)=>{const e=UI.$(id);if(e)e.addEventListener(ev||"change",()=>{f[k]=e.value;f.limit=60;if(k==="child"){f.goal="";UI.keepScroll=true;Views.records(v);return}run()})};
  bind("#rC","child");bind("#rF","from");bind("#rT","to");bind("#rA","att");bind("#rG","goal");bind("#rQ","q","input");run();
};

/* ---------------- الاستيراد ---------------- */
Views.import=async(v)=>{
  const st=UI.imp;
  if(st&&st.summary){const s=st.summary;
    const L=a=>(a||[]).map(E).join("، ");
    v.innerHTML='<div class="card ok-card"><h1>✓ تم الاستيراد</h1><ul class="sum"><li>أطفال جدد: <b>'+s.childrenNew+'</b></li><li>أطفال اتحدّثت بياناتهم: <b>'+s.childrenUpdated+'</b>'+(s.linked?' (منهم '+s.linked+' اتربطوا بمعرف جديد)':'')+'</li>'
      +'<li>خطط اتفعّلت: <b>'+s.plansActivated+'</b></li><li>خطط اتحفظت كإصدار وارد بدون تفعيل: <b>'+s.plansInbox+'</b></li>'+(s.linksCarried?'<li>ربط أنشطة بالأهداف اتنقل من الخطة السابقة (نفس النشاط ونفس الهدف): <b>'+s.linksCarried+'</b></li>':'')+'<li>خطط مطابقة (بدون تغيير): <b>'+s.plansSame+'</b></li>'
      +'<li>خطط جاية ما اتفعّلتش والحالية فضلت زي ما هي: <b>'+(s.plansKept||0)+'</b></li>'+(s.plansAlreadySaved?'<li>خطط كانت محفوظة قبل كده كإصدار (ما اتكررتش): <b>'+s.plansAlreadySaved+'</b></li>':'')+'<li>جلسات سابقة من التطبيق الأول: <b>'+s.legacy+'</b></li>'
      +'<li>اتخطّى: <b>'+(s.skipped||[]).length+'</b>'+((s.skipped||[]).length?' <small class="muted">('+L(s.skipped)+')</small>':'')+'</li></ul>'
      +((s.keptData||[]).length?'<p class="muted">بيانات في الملف مختلفة وما اتغيّرتش لأنك ما علّمتش عليها: '+L(s.keptData)+'</p>':'')
      +((s.refused||[]).length?'<div class="bn warn"><span>⚠️ ما اتطبقش: '+L(s.refused)+'</span></div>':'')
      +'<p class="muted">سجل الجلسات الموجود ما اتمسحش ولا اتعدّل. اتعملت لقطة أمان داخلية قبل الاستيراد (من «النسخ الاحتياطي» تقدر ترجع لها).</p><div class="row"><a class="btn" href="#/">الرئيسية</a><button class="btn ghost" data-a="impReset">استيراد ملف تاني</button></div></div>';return}
  if(st&&st.rows){Views._impReview(v,st);return}
  v.innerHTML='<section class="hero"><div class="hero-t"><h1>📥 استيراد الخطط العلاجية</h1><p class="ltr-t" dir="ltr">Import Treatment Plans</p></div></section>'
   +'<div class="card"><label class="drop" id="drop"><input type="file" id="impFile" accept=".arplan,.json,.csv,.arbak,application/json,text/csv"><span class="drop-i">📥</span><b>اختر ملف أو اسحبه هنا</b><small>‎.arplan ‎· ‎.json ‎· ‎.csv ‎· ‎.arbak</small></label>'
   +'<p class="muted">استيراد خطة جديدة <b>لا يمسح أبداً</b> سجل الجلسات. لو الطفل موجود (بنفس المعرف الثابت) هتختار: تحديث الخطة أو الاحتفاظ بالحالية.</p></div>'
   +'<div class="card"><h2>الصيغ المدعومة</h2><ul class="fmt">'+Importers.list.map(x=>'<li>'+E(x.label)+'</li>').join("")+'</ul>'
   +'<p class="muted">ملف CSV: سطر لكل هدف أو نشاط أو توصية، أو سطر للطفل بس من غير خطة. لازم معرّف ثابت في child_id (زي ar:nextstep:r0001)، والتاريخ بالشكل 2019-05-10، والملف محفوظ من Excel «CSV UTF-8». أي سطر مش سليم بيرفض الملف كله قبل أي تغيير.</p><button class="btn sm ghost" data-a="csvTemplate">⬇️ تحميل قالب CSV</button></div>'
   +'<div class="card"><h2>🗂️ ملف الأطفال الرئيسي</h2><p class="muted">ملف واحد من الجهاز ده فيه الأطفال بمعرّفاتهم وخططهم الفعّالة (من غير جلسات ولا صور)، علشان أي جهاز تاني ياخد نفس المعرّفات. بيتستورد من نفس الشاشة دي.</p>'
   +'<div class="row"><a class="btn sm" href="#/master">⬇️ تصدير الملف الرئيسي</a><a class="btn sm ghost" href="#/dups">👥 مراجعة احتمالات التكرار ('+Dups.pairs().length+')</a></div></div>';
  const inp=UI.$("#impFile"),drop=UI.$("#drop");
  const take=async file=>{if(!file)return;UI.toast("جارٍ قراءة «"+file.name+"»…");
    try{const res=await Importers.read(file,UI.password);
      if(res.kind==="backup"){UI.pendingRestore={body:res.data,name:file.name};UI.go("#/backup");return}
      const rows=await ImportApply.analyze(res);rows.forEach(r=>{r.planState0=r.planState;r.legacyNew0=r.legacyNew});
      UI.imp={res,rows,name:file.name};Views.import(v)}
    catch(e){if(e.message!=="CANCEL")UI.modal({title:"تعذّر قراءة الملف",body:'<p class="pre">'+E(e.message||e)+'</p>'})}};
  inp.onchange=()=>take(inp.files[0]);
  drop.addEventListener("dragover",e=>{e.preventDefault();drop.classList.add("over")});drop.addEventListener("dragleave",()=>drop.classList.remove("over"));
  drop.addEventListener("drop",e=>{e.preventDefault();drop.classList.remove("over");take(e.dataTransfer.files[0])});
};
Views._impReview=(v,st)=>{const {res,rows}=st,src=res.source||{};
  const ps={new:"خطة جديدة",same:"مطابقة للخطة الحالية",changed:"خطة محدّثة",weaker:"خطة أقل من الحالية",none:"—"};
  const nmOf=j=>{const c=rows[j]&&rows[j].it.child||{};return c.name||("سطر "+(j+1))};
  const code=id=>" ("+U.shortCode(id)+")";
  const childOpts=r=>{const m=r.match,sk=["skip","تخطي"],nw=["new","طفل جديد مختلف"];
    if(m==="id")return [["existing","نفس الطفل الموجود ("+(r.via==="alias"?"معرّف مرتبط":"نفس المعرّف")+")"],sk];
    if(m==="trash")return [["skip","تخطي (الطفل في سلة المحذوفات)"],["existing","استرجاعه من السلة وتحديثه"]];
    if(m==="idname")return [["skip","تخطي (نفس المعرّف باسم مختلف)"],["existing","نفس الطفل برغم اختلاف الاسم"]];
    if(m==="similar")return [["skip","تخطي لحد ما أقرر"],["link","نفس الطفل الموجود: "+r.cand.name+code(r.cand.id)],nw];
    if(r.sameRow!=null)return [["row:"+r.sameRow,"نفس الطفل اللي في السطر "+(r.sameRow+1)+" (نفس المعرّف)"],sk];
    if(r.dupOf!=null)return [sk,["row:"+r.dupOf,"نفس الطفل اللي في السطر "+(r.dupOf+1)+": "+nmOf(r.dupOf)],nw];
    return [["new","إضافة طفل جديد"],sk]};
  const planOpts=r=>ImportApply.recsOnly(r.it.plan)&&r.planState!=="same"?[["inbox","حفظ التوصيات كإصدار وارد غير مفعّل (الافتراضي)"],["skip","تجاهل"]]
    :r.planState==="weaker"?[["inbox","الاحتفاظ بالحالية وحفظ الجديدة كإصدار وارد غير مفعّل (الافتراضي)"],["activate","تفعيل الخطة الأقل بدل الحالية"],["skip","تجاهل الخطة الجديدة"]]
    :r.planState==="changed"?[["activate","تحديث الخطة (تفعيل الجديدة)"],["inbox","الاحتفاظ بالحالية — حفظ الجديدة كإصدار وارد"],["skip","تجاهل الخطة الجديدة"]]
    :r.planState==="new"?[["activate","تفعيل كخطة حالية"],["inbox","حفظ كإصدار وارد بدون تفعيل"],["skip","تجاهل"]]:[];
  const sel=(cls,i,opts,val)=>'<select class="'+cls+'" data-i="'+i+'">'+opts.map(([k,t])=>'<option value="'+E(k)+'"'+(k===val?" selected":"")+'>'+E(t)+'</option>').join("")+'</select>';
  const tagOf=r=>r.match==="id"?["ok",r.via==="alias"?"موجود (معرّف مرتبط)":"موجود (نفس المعرف)"]:r.match==="trash"?["warn","في سلة المحذوفات"]:r.match==="idname"?["warn","نفس المعرّف باسم مختلف"]
    :r.match==="similar"?(r.tier==="strong"?["ok","نفس الطفل غالبًا"]:["warn","احتمال تشابه"]):r.sameRow!=null?["ok","نفس معرّف السطر "+(r.sameRow+1)]:r.dupOf!=null?["warn","يشبه سطر "+(r.dupOf+1)+" في نفس الملف"]:["","طفل جديد"];
  const W=p=>ImportApply.planWeight(p),LB={name:"الاسم",dob:"تاريخ الميلاد",sex:"النوع",notes:"الملاحظات"},
    val=(k,x)=>k==="dob"?(x?U.fmtDate(x):"فاضي"):k==="sex"?({m:"ذكر",f:"أنثى"}[x]||"فاضي"):(x||"فاضي");
  const syncOn=typeof Sync!=="undefined"&&Sync.on(),syncNames=syncOn&&(Sync.cfg()||{}).sendNames!==false;
  /* العدد = اللي لسه على «تخطي» من غير قرار — بيقل كل ما الأخصائي يختار (بروفة الخطوة 7: كان ثابت على 4 بعد 3 قرارات) */
  const needs=rows.filter(r=>(r.match==="similar"||r.match==="trash"||r.match==="idname"||(r.match==="new"&&r.dupOf!=null&&r.sameRow==null))&&String(r.childAction)==="skip").length;
  const cnt={n:0,u:0,s:0},skipped=[];rows.forEach(r=>{const a=String(r.childAction);if(a==="skip"){cnt.s++;skipped.push((r.it.child||{}).name||"بدون اسم")}else if(a==="new")cnt.n++;else cnt.u++});
  v.innerHTML='<section class="hero"><div class="hero-t"><h1>مراجعة الاستيراد</h1><p>'+E(st.name)+' · '+rows.length+' طفل</p></div><div class="hero-a"><button class="btn ghost sm" data-a="impReset">إلغاء</button></div></section>'
   +'<div class="card"><p><b>المصدر:</b> '+E(src.type==="ar-assessment"?(src.app||"AR Sensory Assessment")+(src.appVersion?" v"+src.appVersion:"")+(src.center&&src.center.name?" — "+src.center.name:""):src.type==="ar-master"?"ملف الأطفال الرئيسي"+(src.app?" — "+src.app+(src.appVersion?" v"+src.appVersion:""):""):src.type==="external-csv"?"ملف CSV":src.type==="ar-assessment-legacy"?"سجلات جلسات قديمة من التطبيق الأول":"ملف خارجي")+(src.exportedAt?' · تاريخ التصدير '+E(U.fmtDT(src.exportedAt)):'')+'</p>'
   +(res.integrity==="ok"?'<p class="okc">✓ سلامة الملف مؤكدة (بصمة SHA-256 مطابقة).</p>':res.integrity==="mismatch"?'<div class="bn bad"><span>⚠️ بصمة الملف مش مطابقة — الملف اتعدّل أو اتلف بعد التصدير. راجع البيانات كويس قبل الاستيراد.</span></div><label class="chk"><input type="checkbox" id="impForce"> أفهم ده وعايز أكمّل</label>':(res.integrity==="missing"||res.integrity==="empty")?'<div class="bn bad"><span>⚠️ الملف ده '+(res.integrity==="missing"?"مالوش بصمة سلامة":"بصمة السلامة فيه فاضية")+'، والملفات دي بتطلع دايمًا ببصمة. يعني الملف اتعدّل أو اتعمل برّه التطبيق. راجع البيانات كويس قبل الاستيراد.</span></div><label class="chk"><input type="checkbox" id="impForce"> أفهم ده وعايز أكمّل</label>':'')
   +(res.format==="legacy"?'<p class="muted">الملف ده فيه جلسات قديمة بس. علشان تتستورد لازم تعلّم على «استيراد سجلات الجلسات السابقة» عند كل طفل — اقرا الملاحظة اللي تحتها الأول.</p>':'')
   +(needs?'<div class="bn warn imp-needs"><span>⚠️ '+U.cnt(needs,["","طفل واحد محتاج","طفلين محتاجين","{n} أطفال محتاجين","{n} طفل محتاجين"])+' قرار منك (اسم شبه طفل موجود أو شبه سطر تاني، أو حالة خاصة). افتراضيهم «تخطي»: ما بيتربطوش ولا بيتضافوا لحد ما تختار بنفسك.</span></div>':'')
   +'<p class="imp-count">هيتضاف <b>'+cnt.n+'</b> · هيترْبط أو يتحدّث <b>'+cnt.u+'</b> · هيتخطّى <b>'+cnt.s+'</b></p>'+(skipped.length?'<p class="muted small">المتخطّيين: '+skipped.map(E).join("، ")+'</p>':'')
   +'<p class="muted">🛡️ مهما كان اختيارك: <b>سجل الجلسات الموجود لا يُمسح ولا يُعدّل</b>، وكل إصدار خطة بيتحفظ منفصل وتقدر ترجع له، وهتتعمل لقطة أمان قبل التطبيق. <b>واسم وميلاد أي طفل موجود ما بيتغيّروش غير لو علّمت عليهم بنفسك.</b></p></div>'
   +rows.map((r,i)=>{const inc=r.it.child||{},a=String(r.childAction),tg=tagOf(r),t=ImportApply.target(r),why=r.match==="similar"?r.why:r.dupOf!=null&&r.match==="new"?r.dupWhy:"";
     let h='<div class="card imp" data-row="'+i+'"><div class="imp-h">'+UI.avatar({name:inc.name},40)+'<div><b>'+(i+1)+'. '+E(inc.name||"بدون اسم")+'</b><small class="muted">'+E([inc.dob&&U.fmtDate(inc.dob),inc.id&&("المعرف: "+inc.id)].filter(Boolean).join(" · "))+'</small></div><span class="tag '+tg[0]+'">'+E(tg[1])+'</span></div>';
     if(why)h+='<p class="muted small">السبب: '+E(why)+'</p>';
     if(r.dupOf!=null&&r.match!=="new")h+='<p class="muted small">⚠️ وكمان يشبه السطر '+(r.dupOf+1)+' في نفس الملف («'+E(nmOf(r.dupOf))+'») — '+E(r.dupWhy)+'.</p>';
     if(r.match==="idname")h+='<p class="muted small">الاسم على الجهاز: «'+E(r.child.name)+'»</p>';
     h+='<div class="imp-g"><label class="f">الطفل'+sel("imp-child",i,childOpts(r),a)+'</label>';
     if(t&&(a==="link"||a==="existing")&&inc.id&&t.id!==inc.id)h+='<div class="bn warn imp-localid"><span>⚠️ معرّف الطفل على الجهاز ده مختلف عن الملف: هنا <code dir="ltr">'+E(t.id)+'</code> وفي الملف <code dir="ltr">'+E(inc.id)+'</code>. '
       +(a==="link"?'الربط بيضيف معرّف الملف كمعرّف مرتبط ومش بيغيّر المعرّف المحلي':'المعرّفين مرتبطين، والمعرّف المحلي ما بيتغيّرش')+'، فجلسات الجهاز ده هتفضل توصل للشيت بـ <code dir="ltr">'+E(U.shortCode(t.id))+'</code>.</span></div>';
     const dk=Object.keys(r.diff||{});
     if(dk.length&&(a==="existing"||a==="link"))h+='<div class="imp-diff"><p><b>بيانات في الملف مختلفة عن اللي على الجهاز:</b></p>'+dk.map(k=>'<label class="chk"><input type="checkbox" class="imp-upd" data-i="'+i+'" data-k="'+k+'"'+(r.upd&&r.upd[k]?" checked":"")+'> '+(r.diff[k][0]?'تغيير '+LB[k]+' من «'+E(val(k,r.diff[k][0]))+'» إلى «'+E(val(k,r.diff[k][1]))+'»':'تكميل '+LB[k]+': «'+E(val(k,r.diff[k][1]))+'»')+'</label>').join("")+'<p class="muted small">من غير علامة، اللي على الجهاز بيفضل زي ما هو.</p></div>';
     if(r.it.plan){const wi=W(r.it.plan),wc=r.cur?W(r.cur.plan):null,po=a==="skip"?[]:planOpts(r);
       h+='<label class="f">الخطة — <b>'+E(ps[r.planState]||"—")+'</b>'+(r.cur?' <small class="muted">(الحالية v'+E(r.cur.rec.localRev)+')</small>':'')+(po.length?sel("imp-plan",i,po,r.planAction):'<span class="muted">لا يلزم إجراء.</span>')+'</label>';
       const NA=n=>U.cnt(n,["صفر أنشطة","نشاط واحد","نشاطين","{n} أنشطة","{n} نشاط"]),NG=n=>U.cnt(n,["صفر أهداف","هدف واحد","هدفين","{n} أهداف","{n} هدف"]);
       if(ImportApply.recsOnly(r.it.plan)&&a!=="skip")h+='<div class="bn warn"><span>📥 في الملف توصيات بس ('+UTP.arr(r.it.plan.recommendations).length+') من غير أهداف ولا أنشطة. هتتحفظ كإصدار وارد غير مفعّل، ومراجعتها وتفعيلها من صفحة الطفل'+(wc?'، والخطة الحالية تفضل زي ما هي':'')+'.</span></div>';
       else if(r.planState==="weaker"&&wc&&a!=="skip")h+='<div class="bn warn"><span>⚠️ الخطة في الملف فيها '+NA(wi.a)+' و'+NG(wi.g)+(wi.as?" وملخص تقييم":" ومن غير ملخص تقييم")+'، والحالية فيها '+NA(wc.a)+' و'+NG(wc.g)+(wc.as?" وملخص تقييم":"")+'. الافتراضي: الخطة الحالية تفضل زي ما هي، والجديدة تتحفظ كإصدار وارد غير مفعّل تراجعه من صفحة الطفل.</span></div>';
       else if(!wi.a&&a!=="skip")h+='<p class="muted small">⚠️ الخطة دي من غير أنشطة — نموذج الجلسة هيفتح من غير قائمة أنشطة لحد ما تضيفها.</p>';
     }else h+='<p class="muted">لا توجد خطة في الملف لهذا الطفل'+(t&&Repo.activePlan.get(t.id)?' — الخطة الحالية بتفضل زي ما هي.':'.')+'</p>';
     if(r.it.legacy.length)h+='<label class="chk"><input type="checkbox" class="imp-leg" data-i="'+i+'"'+(r.withLegacy?" checked":"")+'> استيراد سجلات الجلسات السابقة: '+r.it.legacy.length+' جلسة ('+(a==="new"?r.it.legacy.length:r.legacyNew)+' جديدة، والمكرر المطابق بيتخطّى، والمختلف أو غير المؤكد بيتحفظ منفصل للمراجعة)</label>'
       +'<p class="muted small imp-leg-note">مش متعلّمة افتراضيًا. لو علّمتها: الجلسات القديمة هتظهر في سجل الطفل <b>وهتدخل في حساب التقدم و«آخر 5» والتقرير الشهري</b>'+(syncOn?'، و<b>الجهاز ده مربوط بالمشرف دلوقتي فهتتبعت للشيت'+(syncNames?' باسم الطفل':' برقم الملف')+'</b>':'، ولو ربطت الجهاز بالمشرف بعدين <b>هتتبعت للشيت</b>')+'.</p>';
     h+='</div>'+(r.it.plan?'<details><summary>محتوى الخطة</summary><p><b>'+E(r.it.plan.title)+'</b> · '+E(Domains.of(r.it.plan).label)+' · '+r.it.plan.goals.length+' هدف · '+r.it.plan.activities.length+' نشاط'+(r.it.plan.version?' · إصدار المصدر '+E(r.it.plan.version):'')+'</p>'
       +(r.it.plan.goals.length?'<ol>'+r.it.plan.goals.slice(0,12).map(g=>'<li>'+E(g.text)+'</li>').join("")+'</ol>':'')+'</details>':'')+'</div>';
     return h}).join("")
   +'<div class="savebar"><button class="btn big" data-a="impApply">✓ تطبيق الاستيراد</button><span class="muted">اتأكد من الاختيارات — تقدر بعدها تفعّل أي إصدار خطة سابق.</span></div>';
  v.querySelectorAll(".imp-child").forEach(s=>s.onchange=()=>{const r=rows[+s.dataset.i];r.childAction=s.value;r.planTouched=false;r.updTouched=false;
    r.legacyNew=s.value==="new"?r.it.legacy.length:r.legacyNew0;ImportApply.retarget(r,rows);UI.keepScroll=true;Views._impReview(v,st)});
  v.querySelectorAll(".imp-plan").forEach(s=>s.onchange=()=>{const r=rows[+s.dataset.i];r.planAction=s.value;r.planTouched=true});
  v.querySelectorAll(".imp-leg").forEach(c=>c.onchange=()=>{rows[+c.dataset.i].withLegacy=c.checked});
  v.querySelectorAll(".imp-upd").forEach(c=>c.onchange=()=>{const r=rows[+c.dataset.i];r.upd=Object.assign({},r.upd);r.upd[c.dataset.k]=c.checked;r.updTouched=true});
};

/* ---------------- النسخ الاحتياطي والاستعادة ---------------- */
Views.backup=async(v)=>{
  const isolated=await Backup.quarantine(),legacy=await Repo.legacyConflictIds();
  const unresolved=isolated.length+legacy.size;
  const b=Meta.get("backup",{}),snaps=await Backup.snapshots(),fs=Backup.fsSupported(),dir=Meta.get("backupDir",null),dirState=await Backup.folderState();
  let persisted=null,est=null;try{persisted=navigator.storage&&navigator.storage.persisted?await navigator.storage.persisted():null;est=navigator.storage&&navigator.storage.estimate?await navigator.storage.estimate():null}catch(e){}
  const nS=await DB.count("sessions"),nC=Repo.childList().length,ext=b.lastExternalAt,days=ext?U.daysAgo(ext.slice(0,10)):null,st=Meta.settings();
  const extOk=ext&&days<st.reminderDays&&(b.changesSinceExternal||0)<st.reminderChanges;
  const L=(ok,t,d)=>'<li class="'+(ok===true?"ok":ok===false?"no":"mid")+'"><span class="li-i">'+(ok===true?"✓":ok===false?"!":"•")+'</span><div><b>'+t+'</b><small>'+d+'</small></div></li>';
  v.innerHTML='<section class="hero"><div class="hero-t"><h1>النسخ الاحتياطي والاستعادة</h1><p>'+nC+' طفل · '+nS+' جلسة على هذا الجهاز</p></div></section>'
   +'<div class="card"><h2>تعارضات غير محسومة ('+unresolved+')</h2>'
   +(unresolved?'<p>النسخ دي معزولة عن المزامنة والتقارير والتقدم. احتفظ بنسخة خارجية للمراجعة.</p><details><summary>عرض المعرّفات</summary><ul>'
     +isolated.map(x=>'<li>'+E(x.store)+' · <bdi>'+E(x.record.id)+'</bdi></li>').join("")
     +[...legacy].map(id=>'<li>جلسة قديمة · <bdi>'+E(id)+'</bdi></li>').join("")+'</ul></details>':'')+'</div>'
   +'<div class="card"><h2>🛡️ طبقات حماية بياناتك</h2><ul class="layers">'
   +L(true,"1 · حفظ مؤكَّد على الجهاز","كل جلسة بتتكتب في قاعدة بيانات المتصفح (IndexedDB) في معاملة واحدة، وبعدها بنقرأها تاني ونطابقها قبل ما نقول «تم الحفظ».")
   +L(true,"2 · مسودة تلقائية أثناء الكتابة","النموذج بيتحفظ كمسودة كل نص ثانية تقريباً؛ لو الصفحة اتقفلت أو النت قطع ترجع تكمل.")
   +L(snaps.length?true:null,"3 · لقطات داخلية تلقائية ("+snaps.length+")","كل 12 ساعة، وكل 10 تغييرات، وقبل أي استيراد أو استعادة. آخر لقطة: "+E(b.lastSnapshotAt?U.fmtDT(b.lastSnapshotAt):"لا يوجد"))
   +L(persisted===true?true:persisted===false?null:null,"4 · تخزين دائم","حالة التخزين: "+(persisted===true?"دائم (المتصفح مش هيمسح البيانات تلقائياً لما المساحة تقل)":persisted===false?"عادي — اضغط «طلب التخزين الدائم»":"غير معروف")+(est?" · المستخدم "+(est.usage/1048576).toFixed(1)+" م.ب":""))
   +L(extOk?true:false,"5 · نسخة خارجية (ملف .arbak)","آخر نسخة: "+E(ext?U.fmtDT(ext)+" ("+(days===0?"اليوم":days+" يوم")+")":"لم تُعمل بعد")+(b.changesSinceExternal?" · "+b.changesSinceExternal+" تغيير بعدها":""))
   +L(dir?(dirState==="granted"?true:null):null,"6 · مجلد نسخ تلقائي",fs?(dir?"المجلد: "+E(dir.name)+(dirState==="granted"?" · آخر كتابة "+E(b.lastFolderAt?U.fmtDT(b.lastFolderAt):"—"):" · محتاج إذن"):"غير مفعّل"):"غير مدعوم في المتصفح ده (متاح في Chrome و Edge على الكمبيوتر)")
   +'</ul><div class="bn warn"><span>⚠️ <b>بصراحة:</b> الطبقات 1–4 كلها جوه المتصفح على نفس الجهاز. لو الجهاز اتلف أو اتسرق، أو بيانات المتصفح اتمسحت، أو المتصفح اتشال — البيانات بتضيع معاها. الحفظ التلقائي وحده <b>لا يضمن عدم الفقد بنسبة 100%</b>. الحماية الحقيقية = نسخة خارجية منتظمة (ملف .arbak) محفوظة في مكان تاني: فلاشة، Google Drive، أو إيميل.</span></div></div>'
   +(()=>{const b=Meta.get("backup",{}),ext=b.lastExternalAt?Date.parse(b.lastExternalAt):0,days=ext?Math.floor((Date.now()-ext)/864e5):null,ok=(c,t,w)=>'<li class="'+(c?"ok":"warn")+'">'+(c?"✅ ":"⚠️ ")+t+(c?"":'<small class="muted"> — '+w+'</small>')+'</li>';
    return '<div class="card"><h2>🛡️ حماية البيانات</h2><ul class="chk">'
     +ok(UI.isStandalone(),"التطبيق مثبّت على الشاشة الرئيسية","ثبّته من قائمة المتصفح (بيحمي من مسح Safari بعد 7 أيام)")
     +ok(persisted===true,"التخزين الدائم مفعّل","اضغط «طلب التخزين الدائم» (مش بيمنع المسح اليدوي)")
     +ok(Codec.enabled,"كلمة السر مفعّلة (النسخة مشفّرة)","فعّلها قبل مشاركة النسخة عبر Drive أو واتساب")
     +ok(days!==null&&days<=1,"في نسخة خارجية خلال آخر يوم","اعمل نسخة ومشاركتها دلوقتي")
     +ok(Backup.canShareFiles(),"المشاركة المباشرة (Drive / واتساب) متاحة","محتاجة رابط https ومتصفح موبايل حديث")
     +'</ul><p class="muted">أهم نقطة: المسح اليدوي لبيانات الموقع أو تطبيقات تنظيف الهاتف بيمسحوا كل شيء — النسخة الخارجية اليومية هي الأمان الحقيقي.</p></div>'})()
+'<div class="card"><h2>⬇️ نسخة احتياطية خارجية</h2><p class="muted">ملف واحد فيه كل الأطفال والخطط والجلسات وسجل التعديلات'+(Codec.enabled?" (مشفّر بكلمة السر)":"")+'، وعليه بصمة SHA-256 للتأكد من سلامته عند الاستعادة.</p><div class="row">'+(Backup.canShareFiles()?'<button class="btn" data-a="shareBackup">📤 مشاركة النسخة (Drive / واتساب)</button><button class="btn ghost" data-a="downloadBackup">⬇️ تنزيل ملف</button>':'<button class="btn" data-a="downloadBackup">⬇️ تنزيل نسخة احتياطية الآن</button>')+''+(persisted===false?'<button class="btn ghost" data-a="persist">طلب التخزين الدائم</button>':'')+'</div>'
   +(fs?'<h3>📁 النسخ التلقائي في مجلد</h3><p class="muted">اختار مجلد (ويُفضّل يكون متزامن مع Google Drive أو OneDrive): التطبيق هيكتب فيه نسخة يومية تلقائياً ويحتفظ بآخر 14 نسخة.</p><div class="row"><button class="btn ghost" data-a="pickFolder">'+(dir?"تغيير المجلد":"اختيار مجلد")+'</button>'+(dir?'<button class="btn ghost" data-a="writeFolder">كتابة نسخة في المجلد الآن</button>':'')+'</div>':'')+'</div>'
   +'<div class="card"><h2>♻️ الاستعادة من ملف</h2><p class="muted">من ملف .arbak (من الجهاز ده أو جهاز تاني). الافتراضي «دمج»: بيضيف الناقص ويحدّث الأقدم، <b>ومش بيمسح أي حاجة</b> موجودة.</p><label class="btn ghost filebtn">📂 اختيار ملف نسخة احتياطية<input type="file" id="rstFile" accept=".arbak,.json,.txt,application/json,text/plain"></label></div>'
   +'<div class="card"><div class="plan-h"><h2>📸 اللقطات الداخلية ('+snaps.length+' / '+Backup.KEEP+')</h2><button class="btn sm ghost" data-a="snapNow">لقطة الآن</button></div>'
   +(snaps.length?snaps.map(s=>'<div class="snap"><span><b>'+E(U.fmtDT(s.at))+'</b> · '+E(s.reason||"")+'<small class="muted"> — '+(s.counts?s.counts.children+" طفل، "+s.counts.sessions+" جلسة":"")+' · '+(s.bytes/1024).toFixed(0)+' ك.ب</small></span><span class="row"><button class="btn sm ghost" data-a="snapRestore" data-id="'+E(s.id)+'">استعادة</button><button class="btn sm ghost" data-a="snapDownload" data-id="'+E(s.id)+'">تنزيل</button></span></div>').join(""):'<p class="muted">لا توجد لقطات بعد.</p>')
   +'<p class="muted">اللقطات الداخلية بتحمي من الأخطاء (استيراد غلط، حذف بالخطأ) — لكنها على نفس الجهاز.</p></div>'
   +'<div class="card"><h2>📲 النقل لجهاز تاني</h2><ol class="steps"><li>على الجهاز الحالي: «تنزيل نسخة احتياطية الآن».</li><li>انقل الملف (.arbak) للجهاز الجديد (فلاشة، إيميل، Drive، واتساب).</li><li>على الجهاز الجديد: افتح AR Session Tracker ← «النسخ الاحتياطي» ← «الاستعادة من ملف» ← «دمج».</li><li>لو النسخة مشفّرة هيطلب كلمة السر اللي اتعملت بيها.</li></ol></div>';
  const rf=UI.$("#rstFile");rf.onchange=async()=>{const file=rf.files[0];if(!file)return;let body;try{body=JSON.parse(await file.text())}catch(e){UI.modal({title:"⛔ الملف تالف أو مش نسخة احتياطية",body:'<p>الملف ده مش مكتوب بصيغة سليمة، فمش هيتسترجع. يمكن اتقطع أثناء النقل أو اتعدّل.</p><p class="muted">البيانات الحالية ما اتغيّرتش.</p>'});rf.value="";return}try{await Act.restoreFlow(body,file.name)}catch(e){UI.modal({title:"تعذّر قراءة الملف",body:'<p class="pre">'+E(e.message||e)+'</p>'})}rf.value=""};
  if(UI.pendingRestore){const p=UI.pendingRestore;UI.pendingRestore=null;setTimeout(()=>Act.restoreFlow(p.body,p.name),50)}
};

/* ---------------- سلة المحذوفات ---------------- */
function purgeError(e){
  if(e.code==="DELETE_NOT_CONFIRMED"){
    UI.toast("الحذف معلّق. استرجع الطفل لمراجعة الجلسات والمسودات. اتصل بالشيت الأصلي واضغط إرسال الآن ثم أعد المحاولة، أو استرجع من السلة.","warn",9500);
    return
  }
  UI.toast("فشل الحذف: "+(e.message||e),"bad")
}
Views.trash=async(v)=>{
  const kids=Repo.childList(true).filter(c=>c._del),sess=(await Repo.sessions({includeDeleted:true})).filter(s=>s._del);
  const release=APP.channel==="release";
  const records=await DB.getAll("sessions"),rows=new Map(records.map(r=>[r.id,r]));
  const allDrafts=await DB.getAll("drafts"),drafts=[];
  for(const r of allDrafts){if(!r.del)continue;try{const d=await Codec.dec(r.p);d._key=r.key;d._delAt=r.delAt;drafts.push(d)}catch(e){}}
  const link=release&&(await DB.get("meta","sync"))?.v;
  const scope=link?.enabled&&link.url?await Sync.scopeOf(link.url):null;
  const alerts=release?(await DB.getAll("meta")).filter(m=>m.key.startsWith("late:")&&m.v?.unresolved===true).map(m=>m.v):[];
  const origins=new Set();
  if(release)await Promise.all(records.filter(r=>r.del&&r.deleteScope).map(async r=>{
    const pin=(await DB.get("meta","route:"+r.id))?.v;
    if(pin?.u===r.deleteScope&&pin.sheet&&!pin.ambiguous)origins.add(r.id)
  }));
  const button=(action,id,label,disabled=false,danger=false)=>'<button class="btn sm'+(danger?' ghost danger':'')+'" data-a="'+action+'" data-id="'+E(id)+'"'+(disabled?' disabled':'')+'>'+label+'</button>';
  const childRow=c=>{
    const sessions=records.filter(r=>r.childId===c.id);
    const hasDraft=allDrafts.some(d=>d.childId===c.id);
    const blocked=release&&(hasDraft||sessions.some(r=>!r.del||r.deleteHold||r.deleteLost||!origins.has(r.id)||r.deleteScope!==scope));
    return '<div class="snap"><span>'+UI.avatar(c,32)+' <b>'+E(c.name)+'</b> · '+sessions.length+' جلسة'
      +(blocked?'<br><small>الحذف معلّق. استرجع الطفل لمراجعة '+(hasDraft?'المسودات والجلسات':'الجلسات')+' من غير فقد السلة.</small>':'')
      +'</span><span class="row">'+button("restoreChild",c.id,"استرجاع")+button("purgeChild",c.id,"حذف نهائي",blocked,true)+'</span></div>'
  };
  const sessionRow=s=>{
    const r=rows.get(s.id),held=release&&r?.deleteHold,known=origins.has(s.id),paired=known&&r.deleteScope===scope;
    const lost=release&&r?.deleteLost;
    const state=lost?"أرشيف محلي · تم اعتبار الشيت مفقودًا نهائيًا. الحذف البعيد غير مؤكد. ارجع للتعليق قبل الاسترجاع أو الاستئناف.":!known?"الأصل غير معروف. تعذّر التأكيد.":!paired?"الشيت الأصلي غير مربوط.":"بانتظار التحقق من الشيت الأصلي.";
    return '<div class="snap"><span><b>'+E((Repo.children.get(s.childId)||{}).name||"؟")+'</b> · '+E(U.fmtDate(s.date))+(s.time?" "+E(s.time):"")+' <small class="muted">'+(s.activities||[]).length+' نشاط</small>'
      +(release?'<br><small role="status">'+(held?'محفوظة محليًا · الإرسال موقوف. ':'الحذف غير محسوم. ')+state+'</small>':'')
      +'</span><span class="row">'+button("restoreSession",s.id,"استرجاع",lost)
      +(release?(lost?button("reopenDelete",s.id,"الرجوع للتعليق"):held?
        button("resumeDelete",s.id,"استئناف مع الأصل",!paired)+button("lostDelete",s.id,"الأصل مفقود نهائيًا"):button("holdDelete",s.id,"حفظ محلي وإيقاف الإرسال")):"")
      +button("purgeSession",s.id,release?"تحقق وحذف نهائي":"حذف نهائي",release&&(held||lost||!paired),true)+'</span></div>'
  };
  const confirmed=release?(await DB.getAll("audit")).filter(a=>a.entity==="session"&&a.action==="purge"&&a.confirmed===true).reverse().slice(0,10):[];
  v.innerHTML='<section class="hero"><div class="hero-t"><h1>🗑️ سلة المحذوفات</h1><p>تقدر تسترجع المحذوف هنا.'
    +(release?' لو الشيت اختفى، احفظ الجلسة محليًا وصدّر نسخة احتياطية. ده ما بيلغيش طلب خرج بالفعل ولا بيثبت حذف الصف. لو رجع الشيت، اربط بالأصل واستأنف واضغط «إرسال الآن» ثم تحقق قبل الحذف. استرجاع الجلسة بيرجّعها للنشاط وقد يرسلها للوجهة المربوطة.':'')+'</p></div></section>'
    +(alerts.length?'<div class="card" role="alert"><h2>حذف غير محسوم بعد التحقق السابق</h2><p>قد تكون الجلسة نشطة في الشيت الأصلي. راجع الصف مع المشرف واحتفظ بالنسخة الاحتياطية قبل أي تعديل. لم تتم إعادة الإرسال أو الحذف تلقائيًا.</p>'+alerts.map(a=>'<p><bdi>'+E(a.id)+'</bdi> · '+E(U.fmtDT(a.at))+'</p>').join("")+'</div>':'')
    +'<div class="card"><h2>الأطفال ('+kids.length+')</h2>'+(kids.length?kids.map(childRow).join(""):'<p class="muted">لا يوجد.</p>')+'</div>'
    +'<div class="card"><h2>الجلسات ('+sess.length+')</h2>'+(sess.length?sess.map(sessionRow).join(""):'<p class="muted">لا يوجد.</p>')+'</div>'
    +(confirmed.length?'<div class="card"><h2>آخر عمليات حذف الجلسات المؤكدة وقت التنفيذ</h2>'+confirmed.map(a=>'<p><bdi>'+E(a.entityId)+'</bdi> · '+E(U.fmtDT(a.at))+'</p>').join("")+'</div>':'')
   +'<div class="card"><h2>مسودات متجاهَلة ('+drafts.length+')</h2>'+(drafts.length?drafts.map(d=>'<div class="snap"><span><b>'+E((Repo.children.get(d.childId)||{}).name||"؟")+'</b> · '+E(d.kind==="plan"?"مسودة خطة":"مسودة جلسة "+U.fmtDate(d.date))+' <small class="muted">'+E(U.fmtDT(d._delAt))+'</small></span><span class="row"><button class="btn sm" data-a="restoreDraft" data-id="'+E(d._key)+'">استرجاع</button><button class="btn sm ghost danger" data-a="purgeDraft" data-id="'+E(d._key)+'">حذف نهائي</button></span></div>').join(""):'<p class="muted">لا يوجد.</p>')+'</div>';
};

/* ---------------- الإعدادات والحماية ---------------- */
Views.settings=async(v)=>{
  const s=Meta.settings(),cr=Sec.state();
  v.innerHTML='<section class="hero"><div class="hero-t"><h1>الإعدادات</h1></div></section>'
   +'<div class="card"><h2>⚙️ عام</h2><div class="grid2"><label class="f">اسم الأخصائي (يظهر في التقارير)<input id="sSpec" value="'+E(s.specialist)+'" maxlength="80"></label>'
   +'<label class="f">مدة الجلسة الافتراضية (دقيقة)<input id="sDur" type="number" min="5" max="240" step="5" value="'+E(s.duration)+'"></label>'
   +'<label class="f">تذكير النسخ الخارجي بعد (أيام)<input id="sRD" type="number" min="1" max="60" value="'+E(s.reminderDays)+'"></label>'
   +'<label class="f">أو بعد عدد تغييرات<input id="sRC" type="number" min="1" max="500" value="'+E(s.reminderChanges)+'"></label>'
   +(typeof Sync!=="undefined"&&Sync.on()?'<p id="syncNote" class="muted small" style="grid-column:1/-1;margin:-4px 0 6px">'+Sync.noteText()+'</p>':'') /* (C3.1) */
   +'<label class="f">المظهر<select id="sTheme"><option value="auto"'+(s.theme==="auto"?" selected":"")+'>تلقائي (حسب الجهاز)</option><option value="light"'+(s.theme==="light"?" selected":"")+'>فاتح</option><option value="dark"'+(s.theme==="dark"?" selected":"")+'>داكن (مريح للعين ليلاً)</option></select></label>'
   +'<label class="f">القفل التلقائي بعد عدم الاستخدام (دقيقة، مع كلمة السر)<input id="sLock" type="number" min="0" max="240" value="'+E(s.autoLock)+'"></label></div><button class="btn" data-a="saveSettings">حفظ الإعدادات</button></div>'
   +(typeof Sync!=="undefined"?Sync.settingsCard():"")
   +'<div class="card"><h2>🔒 الحماية بكلمة سر</h2>'+(cr.enabled?'<p class="okc">✓ البيانات مشفّرة على الجهاز (AES-256-GCM، مفتاح PBKDF2-SHA256 بـ 600 ألف دورة — نفس خوارزمية تطبيق التقييم).</p><div class="row"><button class="btn ghost" data-a="lockNow">🔒 قفل الآن</button><button class="btn ghost" data-a="pwChange">تغيير كلمة السر</button><button class="btn ghost danger" data-a="pwDisable">إلغاء التشفير</button></div>'
     :'<p class="muted">اختياري: يشفّر أسماء الأطفال والخطط والجلسات على الجهاز، والتطبيق يطلب كلمة السر عند الفتح. <b>لو كلمة السر اتنست مفيش أي طريقة لاسترجاع البيانات</b> إلا من نسخة احتياطية غير مشفّرة.</p><button class="btn ghost" data-a="pwEnable">تفعيل كلمة سر</button>')+(cr.enabled&&cr.kind==="pin"?'<p class="muted small">🔢 القفل برقم سري (أرقام). قفل الموبايل نفسه لازم يكون مفعّل كمان.</p>':'')+'</div>'
   +'<div class="card"><h2>🧩 التخصصات (Modules)</h2><p class="muted">التطبيق مبني بوحدات: كل تخصص بيعرّف مقياس الاستجابة ومكتبة الأنشطة الخاصة به من غير ما يغيّر النواة أو البيانات.</p><ul class="mods">'
   +Domains.list.map(d=>'<li><b>'+E(d.label)+'</b> <span class="tag '+(d.status==="ready"?"ok":"")+'">'+(d.status==="ready"?"متاح":"قريباً — البنية جاهزة")+'</span>'+(d.library?'<small class="muted"> · مكتبة '+d.library.items.length+' نشاط</small>':'')+'</li>').join("")+'</ul></div>'
   +'<div class="card"><h2>ℹ️ الجهاز والبيانات</h2><table class="t kv"><tr><td>الإصدار</td><td dir="ltr">'+E(APP.name+" v"+APP.version+" ("+APP.build+")")+'</td></tr><tr><td>معرّف الجهاز</td><td dir="ltr">'+E(Meta.get("device",""))+'</td></tr><tr><td>بنية البيانات</td><td dir="ltr">IndexedDB «'+E(DB.name)+'» v'+DB.version+' · data schema '+APP.dataSchema+' · ws «'+E(WS)+'»</td></tr><tr><td>صيغة الخطط</td><td dir="ltr">ar.utp v1 · .arplan v1</td></tr></table></div>'
   +'<div class="card danger-zone"><h2>المسح الكامل موقوف</h2><p>المسح بيزيل اللقطات المحلية كمان. صدّر نسخة خارجية وتحقق منها على جهاز معزول.</p></div>';
};

/* ---------------- عن التطبيق ---------------- */
Views.about=async(v)=>{
  v.innerHTML='<div class="card about"><img class="ab-logo" src="'+Reports.uri("mark")+'" alt="AR — Ahmed Rabie">'
   +'<h1 dir="ltr">'+E(APP.name)+'</h1><p class="ab-by" dir="ltr">by <b>Ahmed Rabie</b> · AR</p><p class="ab-sub">تطبيق مستقل لتسجيل ومتابعة الجلسات العلاجية</p>'
   +'<p>أداة سريعة ومستقلة يستخدمها الأخصائي طول اليوم: يفتح التطبيق، يختار الطفل، يشوف خطته، ويسجّل الجلسة والاستجابات في خطوات قليلة. تعمل بدون إنترنت وبدون حساب أو خادم، وبياناتها محفوظة على الجهاز بطبقات حماية متعددة ونسخ احتياطية قابلة للنقل.</p>'
   +'<p>تقبل الخطط من <b>AR Sensory Assessment</b> (ملف ‎.arplan) أو من أي مصدر بصيغة الخطة الموحدة (UTP) أو CSV، أو الإدخال اليدوي — ولا تعتمد على وجود أي تطبيق آخر أثناء الاستخدام.</p>'
   +'<table class="t kv"><tr><td>التصميم والتطوير</td><td><b>Ahmed Rabie</b></td></tr><tr><td>الهوية</td><td>AR — Ahmed Rabie</td></tr><tr><td>الإصدار</td><td dir="ltr">v'+E(APP.version)+' · '+E(APP.build)+'</td></tr><tr><td>تاريخ التحديث</td><td dir="ltr">'+E(APP.updated)+'</td></tr></table>'
   +'<div class="ab-sig"><img src="'+Reports.uri("sig")+'" alt=""><p dir="ltr"><b>'+E(APP.sig)+'</b><br>'+E(APP.ip)+'</p></div>'
   +'<p class="muted small">التطبيق ملكية فكرية لصاحب التصميم والتطوير، ومستقل عن أي جهة أو مركز يستخدمه. المراكز والأخصائيون جهات مستخدِمة للأداة فقط.</p></div>';
};

/* ---------------- المزيد ---------------- */
Views.more=async(v)=>{const b=Meta.get("backup",{});
  const item=(h,i,t,d)=>'<a class="more-i" href="'+h+'"><span class="mi">'+i+'</span><span><b>'+t+'</b><small>'+d+'</small></span></a>';
  v.innerHTML='<div class="more">'+item("#/import","📥","استيراد الخطط","من تطبيق التقييم (.arplan) أو ملف CSV / UTP")
   +item("#/backup","🛡️","النسخ الاحتياطي والاستعادة","آخر نسخة خارجية: "+E(b.lastExternalAt?U.fmtDT(b.lastExternalAt):"لم تُعمل"))
   +item("#/records","🔎","السجلات والبحث والتصدير","بحث بالطفل والتاريخ والهدف · CSV / JSON")
   +item("#/library","📚","مكتبة التمارين","مكتبة المركز ("+Library.live().length+" تمرين) ومكتبة AR الأساسية")
   +item("#/dups","👥","مراجعة احتمالات التكرار",Dups.pairs().length?Dups.pairs().length+" احتمال للمراجعة":"مفيش أسماء متشابهة")
   +item("#/master","🗂️","ملف الأطفال الرئيسي","تصدير الأطفال بمعرّفاتهم وخططهم لجهاز تاني")
   +item("#/childform/new","➕","طفل جديد","إضافة طفل وخطته يدوياً")
   +item("#/trash","🗑️","سلة المحذوفات","استرجاع الأطفال والجلسات والمسودات")
   +item("#/settings","⚙️","الإعدادات","الربط مع المشرف، الأخصائي، المظهر، كلمة السر")
   +item("#/about","ⓘ","عن التطبيق","AR Session Tracker — Ahmed Rabie")+'</div>';
};

/* ---------------- (1.4.0) الأخصائيين على الجهاز (كارت في الإعدادات) ---------------- */
(()=>{const base=Views.settings;Views.settings=async v=>{await base(v);const list=Staff.all(),cur=Staff.current(),un=(await Repo.unclaimed()).length;
  const card=document.createElement("div");card.className="card";card.id="staffCard";
  card.innerHTML='<h2>👥 الأخصائيين على الجهاز</h2><p class="muted small">كل جلسة جديدة بتتسجل باسم الأخصائي الحالي، وكل تعديل بيتسجل باسم اللي عدّل. ده تنظيم على الجهاز، مش حسابات بكلمات سر.</p>'
    +(list.length?'<table class="t"><tr><th>الاسم</th><th>الدور</th><th></th></tr>'+list.map(x=>'<tr'+(x.off?' class="muted"':'')+'><td>'+(cur&&cur.id===x.id?'👤 <b>'+E(x.name)+'</b> (الحالي)':E(x.name))+(x.off?' — موقوف':'')+'</td><td>'+(x.role==="supervisor"?"مشرف":"أخصائي")+'</td><td class="nowrap">'
      +(!x.off&&!(cur&&cur.id===x.id)?'<button class="btn sm" data-a="staffCur" data-id="'+E(x.id)+'">اختيار</button> ':'')+'<button class="btn sm ghost" data-a="staffRole" data-id="'+E(x.id)+'">تغيير الدور</button> <button class="btn sm ghost" data-a="staffOff" data-id="'+E(x.id)+'">'+(x.off?"ترجيع":"إيقاف")+'</button></td></tr>').join("")+'</table>':'<p>مفيش أخصائيين متسجلين على الجهاز لسه.</p>')
    +'<div class="row"><input id="stName" placeholder="اسم أخصائي جديد" maxlength="80"><select id="stRole"><option value="specialist">أخصائي</option><option value="supervisor">مشرف</option></select><button class="btn sm" data-a="staffAdd">＋ إضافة</button></div>'
    +(un?'<p class="small">'+un+' جلسة متسجلة قبل 1.4.0 من غير اسم أخصائي. <button class="btn sm ghost" data-a="claimOld">مراجعة ونسبها لـ'+(cur?" "+E(cur.name):"لأخصائي")+'</button></p>':'');
  const first=v.querySelector(".card");if(first&&first.nextSibling)first.parentNode.insertBefore(card,first.nextSibling);else v.appendChild(card)}})();

/* ---------------- (1.4.0) مكتبة التمارين ---------------- */
Views.library=async(v,[tab])=>{tab=tab==="ar"?"ar":"center";const D=Domains.byId["sensory-integration"],ar=D&&D.library?D.library.items:[];
  const items=Library.live(),gone=Library.all().filter(x=>x.del);UI.libQ=UI.libQ||"";UI.libCat=UI.libCat||"";
  const cats=tab==="center"?Library.cats():[...new Set(ar.flatMap(x=>x.tags||[]))];if(!cats.includes(UI.libCat))UI.libCat="";
  v.innerHTML='<section class="hero"><div class="hero-t"><h1>📚 مكتبة التمارين</h1><p>'+items.length+' تمرين في مكتبة المركز · '+ar.length+' في مكتبة AR الأساسية</p></div>'+(tab==="center"?'<div class="hero-a"><button class="btn" data-a="libNew">＋ تمرين جديد</button></div>':'')+'</section>'
   +'<div class="seg sm"><a class="'+(tab==="center"?"on":"")+'" href="#/library">🏫 مكتبة المركز</a><a class="'+(tab==="ar"?"on":"")+'" href="#/library/ar">📚 مكتبة AR الأساسية</a></div>'
   +'<div class="card"><input type="search" id="lbQ" placeholder="🔎 بحث بالاسم أو الهدف أو التصنيف" value="'+E(UI.libQ)+'" autocomplete="off"><div class="chips wrap lib-tags"><button type="button" class="chip sm'+(UI.libCat?"":" on")+'" data-lcat="">الكل</button>'+cats.map(t=>'<button type="button" class="chip sm'+(UI.libCat===t?" on":"")+'" data-lcat="'+E(t)+'">'+E(t)+'</button>').join("")+'</div><div id="lbL"></div></div>'
   +(tab==="center"&&gone.length?'<details class="card"><summary>المحذوف من المكتبة ('+gone.length+')</summary>'+gone.map(x=>'<div class="tk"><span>'+E(x.title)+'</span><button class="btn sm ghost" data-a="libUndel" data-id="'+E(x.id)+'">استرجاع</button></div>').join("")+'</details>':'')
   +(tab==="ar"?'<p class="muted small c">مكتبة AR الأساسية جاية من تطبيق التقييم ومش بتتعدّل هنا. «نسخة للمركز» بتعمل تمرين في مكتبة المركز تقدر تكمّل تفاصيله.</p>':'<p class="muted small c">تعديل تمرين ما بيغيّرش الجلسات اللي اتسجلت قبل كده: كل جلسة محتفظة بتفاصيل التمرين وقت تسجيلها.</p>');
  const draw=()=>{const nq=U.norm(UI.libQ),el=UI.$("#lbL");if(!el)return;
    if(tab==="center"){const l=items.filter(x=>(!UI.libCat||x.cat===UI.libCat)&&(!nq||U.norm([x.title,x.cat,x.goal,x.tools].join(" ")).includes(nq)));
      el.innerHTML=l.length?l.map(x=>'<div class="lib-c"><div class="row"><b>'+E(x.title)+'</b>'+(x.cat?' <span class="tag">'+E(x.cat)+'</span>':'')+(x.basedOn?' <small class="muted">(مبني على تمرين من مكتبة AR)</small>':'')+'<span class="sp"></span><button class="btn sm ghost" data-a="libEdit" data-id="'+E(x.id)+'">✏️ تعديل</button><button class="btn sm ghost" data-a="libDel" data-id="'+E(x.id)+'" aria-label="شيل من المكتبة">🗑️</button></div>'
        +Library.FIELDS.filter(k=>k!=="title"&&k!=="cat"&&x[k]).map(k=>'<p class="small"><b>'+E(Library.LABELS[k])+':</b> <span class="pre">'+E(x[k])+'</span></p>').join("")+'<p class="muted small">مراجعة '+E(x.rev||1)+' · آخر تعديل '+E(U.fmtDT(x.upd))+'</p></div>').join(""):'<p class="muted c">'+(items.length?"مفيش نتايج.":"مكتبة المركز لسه فاضية. ابدأ بـ «＋ تمرين جديد» أو «نسخة للمركز» من مكتبة AR الأساسية.")+'</p>'}
    else{const l=ar.filter(x=>(!UI.libCat||(x.tags||[]).includes(UI.libCat))&&(!nq||U.norm(x.title).includes(nq)));
      el.innerHTML=l.map(x=>'<div class="tk"><span><span class="num">'+E(x.id)+'</span> '+E(x.title)+'<small class="muted"> — '+E((x.tags||[]).join("، "))+'</small></span><button class="btn sm ghost" data-a="libFork" data-id="'+E(x.id)+'">＋ نسخة للمركز</button></div>').join("")||'<p class="muted c">مفيش نتايج.</p>'}};
  draw();UI.$("#lbQ").oninput=e=>{UI.libQ=e.target.value;draw()};
  v.querySelectorAll("[data-lcat]").forEach(b=>b.onclick=()=>{UI.libCat=b.dataset.lcat;v.querySelectorAll("[data-lcat]").forEach(x=>x.classList.toggle("on",x===b));draw()})};
Views._libForm=x=>{const f=Library.FIELDS,L=Library.LABELS,cats=Library.cats();
  UI.panel({title:x.id?"✏️ تعديل تمرين":"＋ تمرين جديد في مكتبة المركز",body:'<div class="lib-form">'+f.map(k=>k==="title"||k==="cat"?'<label class="f">'+E(L[k])+(k==="title"?" *":"")+'<input data-lf="'+k+'" value="'+E(x[k]||"")+'" maxlength="160"'+(k==="cat"?' list="libCats"':'')+'></label>'
      :'<label class="f">'+E(L[k])+'<textarea data-lf="'+k+'" rows="'+(k==="steps"?5:3)+'" maxlength="4000">'+E(x[k]||"")+'</textarea></label>').join("")+'<datalist id="libCats">'+cats.map(c=>'<option value="'+E(c)+'">').join("")+'</datalist></div><div class="mbtns"><button class="btn" id="lfSave">💾 حفظ</button></div>',
    bind:(m,close)=>{m.querySelector("#lfSave").onclick=async()=>{const o={id:x.id,basedOn:x.basedOn||null};m.querySelectorAll("[data-lf]").forEach(i=>o[i.dataset.lf]=i.value);
      try{const r=await Library.save(o);close();UI.toast("✓ اتحفظ «"+r.title.slice(0,40)+"» في مكتبة المركز.");if(UI.route==="library")UI.go("#/library");else UI.render()}catch(e){UI.toast(e.message||String(e),"warn")}}}})};

/* ---------------- 1.3.0 (ت-أ): مراجعة احتمالات التكرار — للعرض بس، مفيش دمج ---------------- */
Views.dups=async(v)=>{const pairs=Dups.pairs();
  const card=c=>{const s=Repo.stats.get(c.id)||{count:0,last:""};return '<a class="more-i" href="#/child/'+encodeURIComponent(c.id)+'"><span class="mi">'+UI.avatar(c,36)+'</span><span><b>'+E(c.name)+' <small dir="ltr">'+E(U.shortCode(c.id))+'</small></b>'
    +'<small>'+E([c.dob?U.fmtDate(c.dob):"الميلاد ناقص",U.cnt(s.count,["صفر جلسات","جلسة واحدة","جلستين","{n} جلسات","{n} جلسة"]),Repo.activePlan.get(c.id)?"عنده خطة":"بدون خطة"].join(" · "))+'<br><span class="muted" dir="ltr">'+E(c.id)+'</span></small></span></a>'};
  v.innerHTML='<section class="hero"><div class="hero-t"><h1>👥 مراجعة احتمالات التكرار</h1><p>'+(pairs.length?pairs.length+" احتمال":"مفيش احتمالات")+'</p></div></section>'
   +'<div class="card"><p class="muted">الشاشة دي للمراجعة بس — <b>التطبيق ما بيدمجش ولا بيحذف حاجة لوحده</b>. لو اتنين طلعوا نفس الطفل: سجّل الجلسات الجاية على الملف الأساسي بس، ولو الملف التاني ملوش جلسات تقدر تنقله لسلة المحذوفات من صفحة بياناته. التوأم والإخوات (اسم أول مختلف) مش بيظهروا هنا.</p></div>'
   +(pairs.length?pairs.map(p=>'<div class="card"><p><span class="tag '+(p.tier==="strong"?"ok":"warn")+'">'+(p.tier==="strong"?"نفس الطفل غالبًا":"احتمال تشابه")+'</span> <small class="muted">'+E(p.why)+'</small></p><div class="more">'+card(p.a)+card(p.b)+'</div></div>').join("")
     :'<div class="card"><p>✓ مفيش أسماء متشابهة على الجهاز.</p></div>');
};
/* ---------------- 1.3.0 (ت-د): تصدير ملف الأطفال الرئيسي ---------------- */
Views.master=async(v)=>{const kids=Repo.childList();
  v.innerHTML='<section class="hero"><div class="hero-t"><h1>🗂️ ملف الأطفال الرئيسي</h1><p>'+kids.length+' طفل على الجهاز</p></div></section>'
   +'<div class="card"><p>ملف واحد فيه الأطفال اللي تختارهم: <b>المعرّف الأساسي والمعرّفات المرتبطة والاسم والميلاد والنوع والملاحظات والخطة الفعّالة</b> — <b>من غير جلسات ولا صور</b>. الجهاز التاني بيستورده من «استيراد الخطط»، والأطفال بيوصلوا عنده بنفس المعرّفات.</p>'
   +'<div class="bn warn"><span>⚠️ الملف فيه بيانات أطفال، وبيتشفّر بكلمة السر اللي هتكتبها تحت. ما تبعتش كلمة السر مع الملف في نفس الرسالة.</span></div></div>'
   +(kids.length?'<div class="card"><h2>الأطفال</h2><label class="chk"><input type="checkbox" id="mfAll" checked> <b>الكل ('+kids.length+')</b></label>'
     +kids.map(c=>'<label class="chk"><input type="checkbox" class="mf-k" value="'+E(c.id)+'" checked> '+E(c.name)+' <small class="muted" dir="ltr">'+E(c.id)+'</small>'+(Repo.activePlan.get(c.id)?'':' <small class="muted">(بدون خطة)</small>')+'</label>').join("")+'</div>'
     +'<div class="card"><label class="f">كلمة سر الملف<input type="password" id="mfPw" autocomplete="new-password"></label><label class="f">تأكيد كلمة السر<input type="password" id="mfPw2" autocomplete="new-password"></label>'
     +'<p class="muted small">6 حروف على الأقل. من غيرها الملف ما يتفتحش، ومفيش طريقة لاسترجاعها.</p><button class="btn big" data-a="masterExport">⬇️ تصدير الملف الرئيسي</button></div>'
     :'<div class="card"><p>مفيش أطفال على الجهاز.</p></div>');
  const all=UI.$("#mfAll");if(all)all.onchange=()=>v.querySelectorAll(".mf-k").forEach(b=>b.checked=all.checked);
};

/* ---------------- بيانات الطفل ---------------- */
Views.childform=async(v,[mode,id,part])=>{
  const isNew=mode!=="edit",c0=isNew?{id:"ch-"+U.uuid(),name:"",dob:"",sex:"",label:"",notes:"",photo:"",aliases:[]}:Repo.children.get(id);
  if(!c0){v.innerHTML='<div class="card"><p>الطفل غير موجود.</p></div>';return}
  const c=Object.assign({},c0);UI.cf=c;
  const key=isNew?"new":c.id,saved=f=>(ChildFile.field(c.file,f)||{}).v||"";
  const date=(id,label,val)=>'<div class="cf-d"><label class="f">'+label+'<input id="'+id+'" type="date" value="'+E(val)+'" max="'+U.today()+'"></label></div>';
  /* المسودة الجديدة ممكن تكون لطفل تاني، فلازم تقول اسمه. الاسم بيتثبت أول ما الكلام يرجع، علشان ما يتبدلش باسم اتكتب فوقه */
  const draft=ChildFile.drafts.get(key);
  if(draft&&isNew&&draft.name===undefined){draft.name=((draft.boxes.cfName||{}).v||"").trim();
    for(const [k,x] of Object.entries(draft.boxes))x.old=k!=="cfName"}
  const typedFor=draft&&draft.name||"";
  v.innerHTML='<div class="card" id="cfCard"><a class="back" href="'+(isNew?"#/":"#/child/"+encodeURIComponent(c.id))+'">→ رجوع</a><h1>'+(isNew?"طفل جديد":"بيانات "+E(c.name))+'</h1>'
   +'<div class="cf-photo"><span id="cfAv">'+UI.avatar(c,88)+'</span><div class="row"><label class="btn sm ghost filebtn">📷 صورة<input type="file" id="cfPhoto" accept="image/*"></label><button type="button" class="btn sm ghost" data-a="photoRm"'+(c.photo?'':' hidden')+'>إزالة الصورة</button></div></div>'
   +(draft?'<div class="cf-draft" role="status"><span>ده اللي كتبته'+(typedFor?' عن «<bdi>'+E(typedFor)+'</bdi>»':'')+' ولسه ما اتحفظش.</span><button type="button" class="btn ghost" data-a="cfDrop" data-key="'+E(key)+'">امسحه</button></div>':'')
   +'<p class="muted">الاسم بس هو اللي لازم. الباقي اختياري، وتقدر تكمّله بعدين.</p>'
   +'<div class="grid2"><label class="f wide">اسم الطفل *<input id="cfName" value="'+E(c.name)+'" maxlength="100" required></label>'+date("cfDob","تاريخ الميلاد",c.dob)+date("cfJoined","تاريخ الالتحاق بالمركز",saved("joined"))
   +ChildFile.area("cfDx","التشخيص",saved("dx"),150)
   +'<label class="f">النوع<select id="cfSex"><option value=""'+(!c.sex?" selected":"")+'>—</option><option value="m"'+(c.sex==="m"?" selected":"")+'>ذكر</option><option value="f"'+(c.sex==="f"?" selected":"")+'>أنثى</option></select></label>'
   +'<label class="f">الجهة / المجموعة (اختياري)<input id="cfLabel" value="'+E(c.label||"")+'" maxlength="80"></label></div>'
   +'<div class="f"><span>أيام الجلسات (لقائمة أطفال اليوم)</span><div class="chips wrap" id="cfDays">'+UI.WEEK.map(([d,t])=>'<label class="chip sm"><input type="checkbox" value="'+d+'"'+((c.schedule&&c.schedule.days||[]).includes(d)?" checked":"")+'> '+t+'</label>').join("")+'</div></div>'
   +'<label class="f">ميعاد الجلسة (اختياري)<input id="cfTime" type="time" value="'+E(c.schedule&&c.schedule.time||"")+'"></label>'
   +'<label class="f">ملاحظات عن الطفل<textarea id="cfNotes" rows="3" maxlength="2000">'+E(c.notes||"")+'</textarea></label>'
   +ChildFile.formHtml(c,(Repo.activePlan.get(c.id)||{}).plan,(draft||{}).boxes)
   +(!isNew?'<p class="muted small">المعرّف الثابت: <code dir="ltr">'+E(c.id)+'</code>'+((c.aliases||[]).length?' · معرّفات مرتبطة: <code dir="ltr">'+E(c.aliases.join(", "))+'</code>':'')+'</p>':'')
   +'<div class="row"><button class="btn big" data-a="saveChild" data-new="'+(isNew?1:0)+'">💾 حفظ</button>'+(!isNew?'<button class="btn ghost danger" data-a="delChild" data-id="'+E(c.id)+'">🗑️ نقل لسلة المحذوفات</button>':'')+'</div></div>';
  UI.$("#cfPhoto").onchange=async e=>{const f=e.target.files[0];if(!f)return;try{c.photo=await Act.resizePhoto(f);UI.$("#cfAv").innerHTML=UI.avatar(c,88);v.querySelector('[data-a="photoRm"]').hidden=false}catch(err){UI.toast("تعذّر قراءة الصورة.","bad")}};
  if(typeof Voice!=="undefined")Voice.decorate(v);
  UI.cfDraft=ChildFile.keepDraft(v.querySelector("#cfCard"),key);const restored=UI.cfDraft.restored,fold=v.querySelector("#cfCase");
  if(part==="case"||part==="screens"||restored.some(b=>fold.contains(b)))fold.open=true;
  const spot=ChildFile.SPOTS.get(part);
  if(part==="case"||spot)UI.keepScroll=true; /* keepScroll: الرسم ما يطلعش لأول الصفحة */
  if(part==="case")fold.scrollIntoView();
  else if(spot){const el=v.querySelector(spot);ChildFile.bring(el.closest("label")||el)}
};

/* ---------------- محرر الخطة (يدوي) — كل حفظ = إصدار جديد، والجلسات لا تتأثر ---------------- */
const PE={
  st:null,
  async open(v,childId){const c=Repo.children.get(childId);if(!c){v.innerHTML='<div class="card"><p>الطفل غير موجود.</p></div>';return}
    if(!PE.st||PE.st.childId!==childId){const ap=Repo.activePlan.get(childId),d=await Repo.getDraft("plan:"+childId);let plan=ap?JSON.parse(JSON.stringify(ap.plan)):UTP.empty("sensory-integration",c);
      if(d&&d.plan&&await UI.confirm("فيه تعديلات على الخطة لم تُحفظ (آخر تعديل "+U.fmtDT(d._upd)+"). استكمالها؟","استكمال","تجاهل"))plan=d.plan;else if(d)await Repo.dropDraft("plan:"+childId,{toTrash:true});
      PE.st={childId,plan,isNew:!ap,baseRev:ap?ap.rec.localRev:0,phase:(UTP.currentPhase(plan)||{}).id||""};PE.st.auto=U.debounce(()=>PE.autosave(),800)}
    PE.render(v)},
  changed(){if(PE.st){PE.st.dirty=true;PE.st.auto()}},
  /* (1.4.1) قوائم «الهدف» جنب كل نشاط بتتحدث وأنت بتكتب الهدف (قبل كده الهدف الجديد ما كانش بيظهر فيها غير بعد إعادة فتح المحرر) */
  goalMenus(v){const p=PE.st&&PE.st.plan;if(!p)return;const gs=p.goals.filter(g=>String(g.text||"").trim());
    v.querySelectorAll('select[data-pa="goal"]').forEach(s=>{const a=p.activities.find(x=>x.id===s.dataset.id),cur=a&&(a.goalIds||[])[0]||"";
      s.innerHTML='<option value="">🎯 الهدف: مش محدد</option>'+gs.map(g=>'<option value="'+E(g.id)+'"'+(cur===g.id?" selected":"")+'>'+E((g.term==="long"?"طويل: ":"قصير: ")+String(g.text).slice(0,60))+'</option>').join("")})},
  async autosave(){const st=PE.st;if(!st||Sec.locked)return;try{await Repo.putDraft("plan:"+st.childId,{childId:st.childId,kind:"plan",plan:st.plan});UI.saveState("draft","✓ مسودة الخطة محفوظة")}catch(e){if(e.code==="EPOCH")UI.onEpoch();else UI.saveState("error","⚠️ فشل حفظ مسودة الخطة")}},
  render(v){const st=PE.st,p=st.plan,c=Repo.children.get(st.childId),D=Domains.byId[p.domain]&&Domains.byId[p.domain].status==="ready"?Domains.byId[p.domain]:Domains.byId.generic;
    const gl=p.goals.filter(g=>g.term==="long"),gs=p.goals.filter(g=>g.term!=="long"),phases=p.phases||[];
    const actRow=a=>'<div class="pe-act"><span class="num">'+(a.ref&&typeof a.ref.id==="number"?a.ref.id:"★")+'</span><input data-pa="title" data-id="'+E(a.id)+'" value="'+E(a.title)+'" aria-label="اسم النشاط">'
      +'<select data-pa="goal" data-id="'+E(a.id)+'" class="pe-goal'+((a.goalIds||[]).length?"":" none")+'" aria-label="الهدف اللي النشاط بيخدمه"><option value="">🎯 الهدف: مش محدد</option>'+p.goals.filter(g=>g.text).map(g=>'<option value="'+E(g.id)+'"'+((a.goalIds||[])[0]===g.id?" selected":"")+'>'+E((g.term==="long"?"طويل: ":"قصير: ")+String(g.text).slice(0,60))+'</option>').join("")+'</select>'
      +(phases.length?'<select data-pa="phase" data-id="'+E(a.id)+'" aria-label="المرحلة"><option value="">— بدون مرحلة</option>'+phases.map(ph=>'<option value="'+E(ph.id)+'"'+((ph.activityIds||[]).includes(a.id)?" selected":"")+'>'+E(ph.title)+'</option>').join("")+'</select>':'')
      +'<button type="button" class="x" data-a="peRmAct" data-id="'+E(a.id)+'" aria-label="حذف">×</button></div>';
    v.innerHTML='<div class="card"><a class="back" href="#/child/'+encodeURIComponent(st.childId)+'/plan">→ رجوع</a><h1>'+(st.isNew?"خطة علاجية جديدة":"تعديل الخطة")+' — '+E(c.name)+'</h1>'
     +'<p class="muted">الحفظ بيعمل <b>إصدار جديد</b> من الخطة (v'+(st.baseRev+1)+')، والإصدارات السابقة وكل الجلسات بتفضل محفوظة.</p>'
     +'<div class="grid2"><label class="f">التخصص<select id="peDom">'+Domains.list.map(d=>'<option value="'+d.id+'"'+(d.id===p.domain?" selected":"")+(d.status!=="ready"?" disabled":"")+'>'+E(d.label)+(d.status!=="ready"?" (قريباً)":"")+'</option>').join("")+'</select></label>'
     +'<label class="f">عنوان الخطة<input id="peTitle" value="'+E(p.title)+'" maxlength="120"></label>'
     +'<label class="f">عدد الجلسات في الأسبوع<input id="pePW" type="number" min="1" max="7" value="'+E(p.schedule.sessionsPerWeek||"")+'"></label><label class="f">مدة الجلسة (دقيقة)<input id="peMin" type="number" min="5" max="240" step="5" value="'+E(p.schedule.sessionMinutes||"")+'"></label></div></div>'
     +'<div class="card"><h2>⭐ الأهداف طويلة المدى</h2>'+gl.map(g=>'<div class="pe-g"><textarea rows="2" data-pg="text" data-id="'+E(g.id)+'" aria-label="هدف طويل المدى">'+E(g.text)+'</textarea><button type="button" class="x" data-a="peRmGoal" data-id="'+E(g.id)+'" aria-label="حذف">×</button></div>').join("")+'<button class="btn sm ghost" data-a="peAddGoal" data-t="long">＋ هدف طويل المدى</button></div>'
     +'<div class="card"><h2>🎯 الأهداف قصيرة المدى</h2>'+gs.map(g=>'<div class="pe-g s"><textarea rows="2" data-pg="text" data-id="'+E(g.id)+'" aria-label="هدف قصير المدى">'+E(g.text)+'</textarea><div class="grid3"><input data-pg="baseline" data-id="'+E(g.id)+'" value="'+E(g.baseline||"")+'" placeholder="خط الأساس (اختياري)"><input data-pg="criteria" data-id="'+E(g.id)+'" value="'+E(g.criteria||"")+'" placeholder="معيار النجاح (اختياري)"><input data-pg="duration" data-id="'+E(g.id)+'" value="'+E(g.duration||"")+'" placeholder="المدة (اختياري)"></div><button type="button" class="x" data-a="peRmGoal" data-id="'+E(g.id)+'" aria-label="حذف">×</button></div>').join("")+'<button class="btn sm ghost" data-a="peAddGoal" data-t="short">＋ هدف قصير المدى</button></div>'
     +'<div class="card"><h2>🧩 الأنشطة المقترحة ('+p.activities.length+')</h2>'
     +(phases.length?'<div class="f">المرحلة الحالية<div class="chips wrap">'+phases.map(ph=>'<button type="button" class="chip'+(ph.current?" on":"")+'" data-a="pePhase" data-id="'+E(ph.id)+'">'+E((ph.order?ph.order+" · ":"")+ph.title)+'</button>').join("")+'</div></div>':'')
     +(p.activities.length?p.activities.map(actRow).join(""):'<p class="muted">لسه مفيش أنشطة.</p>')
     +'<div class="row">'+(D.library?'<button class="btn sm" data-a="peLib">📚 إضافة من مكتبة '+E(D.label)+' ('+D.library.items.length+')</button>':'')+(Library.live().length?'<button class="btn sm" data-a="peCLib">🏫 إضافة من مكتبة المركز ('+Library.live().length+')</button>':'')+'<input id="peFree" placeholder="نشاط حر — اكتبه واضغط إضافة" maxlength="200"><button class="btn sm ghost" data-a="peAddFree">＋ إضافة</button></div></div>'
     +'<div class="card"><h2>🏠 التوصيات</h2><textarea id="peRec" rows="4" placeholder="توصية في كل سطر">'+E(p.recommendations.map(r=>r.text).join("\n"))+'</textarea>'
     +'<h2>📝 ملاحظات الخطة</h2><textarea id="peNotes" rows="3">'+E(p.notes||"")+'</textarea><label class="f">الأخصائي<input id="peSpec" value="'+E(p.specialist&&p.specialist.name||"")+'" maxlength="80"></label></div>'
     +'<div class="savebar"><button class="btn big" data-a="peSave">💾 حفظ الخطة (إصدار جديد)</button><button class="btn ghost" data-a="peCancel">إلغاء</button></div>';
    const set=(id,fn)=>{const e=UI.$(id);if(e)e.addEventListener("input",()=>{fn(e.value);PE.changed()})};
    set("#peTitle",x=>p.title=x);set("#pePW",x=>p.schedule.sessionsPerWeek=parseInt(x,10)||null);set("#peMin",x=>p.schedule.sessionMinutes=parseInt(x,10)||null);
    set("#peRec",x=>p.recommendations=U.lines(x).map((t,i)=>({id:"r"+(i+1),type:"general",text:t})));set("#peNotes",x=>p.notes=x);set("#peSpec",x=>p.specialist=Object.assign({},p.specialist,{name:x}));
    UI.$("#peDom").onchange=async e=>{const d=e.target.value;if(d===p.domain)return;
      if((p.activities.length||p.phases.length)&&!(await UI.confirm("تغيير التخصص هيعيد ضبط المراحل (الأهداف والأنشطة الحالية هتفضل). متابعة؟"))){e.target.value=p.domain;return}
      const nd=Domains.byId[d];p.domain=d;p.phases=(nd.phases||[]).map((ph,i)=>Object.assign({},ph,{current:i===0,activityIds:[]}));PE.changed();PE.render(v)};
    v.querySelectorAll("[data-pg]").forEach(e=>e.addEventListener("input",()=>{const g=p.goals.find(x=>x.id===e.dataset.id);if(g){g[e.dataset.pg]=e.value;PE.changed();if(e.dataset.pg==="text")PE.goalMenus(v)}}));
    v.querySelectorAll("[data-pa]").forEach(e=>e.addEventListener(e.tagName==="SELECT"?"change":"input",()=>{const a=p.activities.find(x=>x.id===e.dataset.id);if(!a)return;
      if(e.dataset.pa==="title")a.title=e.value;else if(e.dataset.pa==="goal"){a.goalIds=e.value?[e.value]:[];e.classList.toggle("none",!e.value)}else{p.phases.forEach(ph=>ph.activityIds=(ph.activityIds||[]).filter(x=>x!==a.id));const ph=p.phases.find(x=>x.id===e.value);if(ph)ph.activityIds.push(a.id)}PE.changed()}));
    const fr=UI.$("#peFree");if(fr)fr.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();Act.peAddFree()}};
  },
  /* (1.4.1) عيب 2: المعرّف كان «عدد العناصر + 1»، فهدف أو نشاط جديد بعد حذف آخر واحد كان بياخد معرّف المحذوف والجلسات القديمة
     كانت بتتربط بيه. دلوقتي معرّف عشوائي ما بيتكررش (والحارس في Repo.addPlanVersion بيتأكد تاني قبل الحفظ) */
  nid:(p,prefix)=>{const ids=new Set(p.map(x=>String(x.id))),k=prefix==="a"?"a-":"g-";let n;do{n=k+U.uuid().replace(/-/g,"").slice(0,8)}while(ids.has(n));return n},
  addActivity(a){const st=PE.st,p=st.plan;if(a.ref&&p.activities.some(x=>x.ref&&x.ref.library===a.ref.library&&String(x.ref.id)===String(a.ref.id)))return false;
    a.id=a.id&&!p.activities.some(x=>x.id===a.id)?a.id:PE.nid(p.activities,"a");p.activities.push(a);const cur=UTP.currentPhase(p);if(cur)cur.activityIds.push(a.id);return true},
  /* (1.4.0) إضافة تمارين من مكتبة المركز للخطة — النشاط بيفضل مربوط بالتمرين (ref)، والجلسة بتاخد لقطة منه وقت تسجيلها */
  centerLib(){const st=PE.st,p=st.plan,items=Library.live();if(!items.length)return;let q="",cat="";
    UI.panel({title:"🏫 مكتبة المركز",body:'<input type="search" id="clQ" placeholder="🔎 بحث في التمارين" autocomplete="off"><div class="chips wrap lib-tags"><button type="button" class="chip sm on" data-cat="">الكل</button>'+Library.cats().map(t=>'<button type="button" class="chip sm" data-cat="'+E(t)+'">'+E(t)+'</button>').join("")+'</div><div id="clL" class="lib"></div><div class="mbtns"><button class="btn" id="clAdd">إضافة المحدد</button></div>',
      bind:(m,close)=>{const draw=()=>{const nq=U.norm(q);m.querySelector("#clL").innerHTML=items.filter(x=>(!cat||x.cat===cat)&&(!nq||U.norm(x.title+" "+x.goal+" "+x.cat).includes(nq))).map(x=>{const has=p.activities.some(a=>a.ref&&a.ref.library==="center"&&a.ref.id===x.id);
          return '<label class="lib-i'+(has?" has":"")+'"><input type="checkbox" value="'+E(x.id)+'"'+(has?" checked disabled":"")+'><span>'+E(x.title)+(x.cat?'<small class="muted"> — '+E(x.cat)+'</small>':'')+(x.goal?'<br><small class="muted">'+E(x.goal.slice(0,120))+'</small>':'')+'</span></label>'}).join("")||'<p class="muted">لا توجد نتائج.</p>'};
        draw();m.querySelector("#clQ").oninput=e=>{q=e.target.value;draw()};
        m.querySelectorAll("[data-cat]").forEach(b=>b.onclick=()=>{cat=b.dataset.cat;m.querySelectorAll("[data-cat]").forEach(x=>x.classList.toggle("on",x===b));draw()});
        m.querySelector("#clAdd").onclick=()=>{let n=0;m.querySelectorAll("#clL input:checked:not(:disabled)").forEach(i=>{const x=Library.get(i.value);if(x&&PE.addActivity({id:"cl"+String(x.id).slice(3,11),title:x.title,tags:x.cat?[x.cat]:[],ref:{library:"center",id:x.id}}))n++});
          close();PE.changed();PE.render(UI.$("#view"));UI.toast("اتضاف "+n+" تمرين من مكتبة المركز")}}})},
  library(){const st=PE.st,p=st.plan,D=Domains.byId[p.domain];if(!D||!D.library)return;const tags=[...new Set(D.library.items.flatMap(x=>x.tags))];let q="",tag="";
    UI.panel({title:"📚 مكتبة "+D.label,body:'<input type="search" id="libQ" placeholder="🔎 بحث في الأنشطة" autocomplete="off"><div class="chips wrap lib-tags"><button type="button" class="chip sm on" data-tag="">الكل</button>'+tags.map(t=>'<button type="button" class="chip sm" data-tag="'+E(t)+'">'+E(t)+'</button>').join("")+'</div><div id="libL" class="lib"></div><div class="mbtns"><button class="btn" id="libAdd">إضافة المحدد</button></div>',
      bind:(m,close)=>{const draw=()=>{const nq=U.norm(q);m.querySelector("#libL").innerHTML=D.library.items.filter(x=>(!tag||x.tags.includes(tag))&&(!nq||U.norm(x.title).includes(nq))).map(x=>{const has=p.activities.some(a=>a.ref&&a.ref.library===D.library.id&&String(a.ref.id)===String(x.id));
          return '<label class="lib-i'+(has?" has":"")+'"><input type="checkbox" value="'+E(x.id)+'"'+(has?" checked disabled":"")+'><span class="num">'+E(x.id)+'</span><span>'+E(x.title)+'<small class="muted"> — '+E(x.tags.join("، "))+'</small></span></label>'}).join("")||'<p class="muted">لا توجد نتائج.</p>'};
        draw();m.querySelector("#libQ").oninput=e=>{q=e.target.value;draw()};
        m.querySelectorAll("[data-tag]").forEach(b=>b.onclick=()=>{tag=b.dataset.tag;m.querySelectorAll("[data-tag]").forEach(x=>x.classList.toggle("on",x===b));draw()});
        m.querySelector("#libAdd").onclick=()=>{let n=0;m.querySelectorAll("#libL input:checked:not(:disabled)").forEach(i=>{const x=D.library.items.find(y=>String(y.id)===i.value);if(x&&PE.addActivity({id:"st-"+x.id,title:x.title,tags:x.tags.slice(),ref:{library:D.library.id,id:x.id}}))n++});
          close();PE.changed();PE.render(UI.$("#view"));UI.toast("اتضاف "+n+" نشاط"+(UTP.currentPhase(p)?" للمرحلة الحالية":""))}}})},
  async save(){const st=PE.st,p=st.plan;
    p.goals=p.goals.filter(g=>String(g.text||"").trim());p.activities=p.activities.filter(a=>String(a.title||"").trim());
    if(!p.goals.length&&!p.activities.length){UI.toast("أضف هدف أو نشاط واحد على الأقل.","warn");return}
    const ids=new Set(p.activities.map(a=>a.id));p.phases.forEach(ph=>ph.activityIds=(ph.activityIds||[]).filter(x=>ids.has(x)));
    const now=U.now();p.updatedAt=now;if(!p.source||p.source.type==="manual"){p.source={type:"manual",app:APP.name,appVersion:APP.version};p.version=st.isNew?1:(p.version||1)+1}else p.locallyModified=true;
    const c=Repo.children.get(st.childId);p.child={id:c.id,name:c.name,dob:c.dob||"",sex:c.sex||""};p.contentHash=await UTP.hash(p);
    try{const rec=await Repo.addPlanVersion(st.childId,p,{status:"active",source:{type:"manual-edit",app:APP.name,at:now},note:st.isNew?"إنشاء خطة يدوياً":"تعديل يدوي للخطة"});
      st.auto.cancel();await Repo.dropDraft("plan:"+st.childId).catch(()=>{});PE.st=null;UI.saveState("");Backup.noteChange().catch(()=>{});
      UI.toast("✓ اتحفظت الخطة (v"+rec.localRev+") — كل الجلسات السابقة محفوظة.");UI.go("#/child/"+encodeURIComponent(st.childId)+"/plan")}
    catch(e){if(e.code==="EPOCH")UI.onEpoch();else UI.modal({title:"فشل حفظ الخطة",body:'<p class="pre">'+E(e.message||e)+'\n\nالتعديلات لسه موجودة ومحفوظة كمسودة.</p>'})}}
};
Views.plan=(v,[childId])=>PE.open(v,childId);

/* =====================================================================================
   الأحداث (Actions) — زر واحد = دالة واحدة
   ===================================================================================== */
const Act={
  /* ---- نموذج الجلسة ---- */
  att(el){const F=UI.form;if(!F)return;F.attendance=el.dataset.v;el.parentNode.querySelectorAll("button").forEach(b=>{const on=b===el;b.classList.toggle("on",on);b.setAttribute("aria-checked",on)});
    UI.$("#sfBody").hidden=F.attendance!=="present";UI.$("#sfAbs").hidden=F.attendance==="present";Form.changed()},
  dur(el){const F=UI.form;if(!F)return;F.durationMin=+el.dataset.v;el.parentNode.querySelectorAll(".chip").forEach(b=>b.classList.toggle("on",b===el));const i=el.parentNode.querySelector("input");if(i)i.value=F.durationMin;Form.when();Form.changed()},
  goal(el){const F=UI.form;if(!F)return;const id=el.dataset.v,i=F.goals.indexOf(id);if(i<0)F.goals.push(id);else F.goals.splice(i,1);el.classList.toggle("on",i<0);Form.changed()},
  tag(el){const F=UI.form;if(!F)return;const g=el.dataset.g,t=el.dataset.v;F[g]=F[g]||[];const i=F[g].indexOf(t);if(i<0)F[g].push(t);else F[g].splice(i,1);el.classList.toggle("on",i<0);Form.changed()},
  resp(el){const F=UI.form;if(!F)return;const a=F.activities.find(x=>x.k===el.dataset.k);if(!a)return;const v=+el.dataset.v;a.response=a.response===v?null:v;Form.drawActs();Form.changed()},
  assist(el){const F=UI.form;if(!F)return;const a=F.activities.find(x=>x.k===el.dataset.k);if(!a)return;a.assist=a.assist===el.dataset.v?null:el.dataset.v;Form.drawActs();Form.changed()},
  rmAct(el){const F=UI.form;if(!F)return;const i=F.activities.findIndex(x=>x.k===el.dataset.k);if(i<0)return;const [a]=F.activities.splice(i,1);Form.drawActs();Form.changed();
    UI.toast("اتشال «"+a.title.slice(0,40)+"»")},
  addAct(el){const F=UI.form;if(!F)return;const ap=Repo.activePlan.get(F.childId),a=ap&&ap.plan.activities.find(x=>x.id===el.dataset.id);if(!a)return;
    F.activities.push(Form.newAct(a));Form.drawActs();Form.changed();UI.toast("اتضاف «"+a.title.slice(0,40)+"»")},
  addFree(){const F=UI.form,i=UI.$("#freeAct");if(!F||!i||!i.value.trim())return;F.activities.push({k:U.uuid(),activityId:null,title:i.value.trim(),goalId:null,mode:null,response:null,assist:null,notes:""});i.value="";Form.drawActs();Form.changed()},
  copyLast(){Form.copyLast()},
  /* (1.4.0) الأخصائيين والمراجعة */
  async reviewSession(el){try{await Repo.review(el.dataset.id);UI.toast("✓ اتسجلت مراجعتك.");UI.render()}catch(e){UI.toast(e.message||String(e),"warn")}},
  async staffAdd(){const n=UI.$("#stName"),r=UI.$("#stRole");try{await Staff.add(n&&n.value,r&&r.value,true);UI.toast("✓ اتضاف وبقى الأخصائي الحالي.");UI.render()}catch(e){UI.toast(e.message||String(e),"warn")}},
  async staffCur(el){await Staff.setCurrent(el.dataset.id);UI.toast("✓ الأخصائي الحالي: "+(Staff.current()||{}).name);UI.render()},
  async staffRole(el){const x=Staff.get(el.dataset.id);if(!x)return;await Staff.update(x.id,{role:x.role==="supervisor"?"specialist":"supervisor"});UI.render()},
  async staffOff(el){const x=Staff.get(el.dataset.id);if(!x||!(await UI.confirm("إيقاف «"+x.name+"» على الجهاز ده؟ جلساته بتفضل باسمه، وتقدر ترجّعه.","إيقاف","رجوع")))return;
    await Staff.update(x.id,{off:!x.off});if(Staff.st().cur===x.id&&!x.off)await Staff.put(Staff.all(),"");UI.render()},
  async claimOld(){const me=Staff.current();if(!me){UI.toast("اختار الأخصائي الحالي الأول.","warn");return}const list=await Repo.unclaimed();if(!list.length){UI.toast("مفيش جلسات من غير أخصائي.");return}
    const by=new Map();list.forEach(s=>{const n=(Repo.children.get(s.childId)||{}).name||s.childId;by.set(n,(by.get(n)||0)+1)});
    const ok=await UI.confirm("فيه "+list.length+" جلسة متسجلة قبل 1.4.0 من غير اسم أخصائي:\n"+[...by].slice(0,12).map(([n,k])=>"• "+n+": "+k).join("\n")+(by.size>12?"\n…":"")
      +"\n\nلو الجلسات دي كلها بتاعتك، هتتنسب لـ «"+me.name+"» وهيتسجل في سجل تعديلات كل جلسة إنك نسبتها لنفسك. لو فيها جلسات لزمايل، ما تنسبهاش — سيبها من غير اسم.\nالسجلات القديمة من التطبيق الأول مش داخلة.","دي كلها جلساتي","رجوع");
    if(!ok)return;const n=await Repo.claim(list.map(s=>s.id));UI.toast("✓ اتنسبت "+n+" جلسة لـ "+me.name+".");UI.render()},
  peCLib(){PE.centerLib()},
  libNew(){Views._libForm({})},
  libEdit(el){const x=Library.get(el.dataset.id);if(x)Views._libForm(x)},
  libFork(el){const D=Domains.byId["sensory-integration"],x=D&&D.library&&D.library.items.find(y=>String(y.id)===el.dataset.id);
    if(x)Views._libForm({title:x.title,cat:(x.tags||[])[0]||"",basedOn:{library:D.library.id,id:x.id}})},
  async libDel(el){const x=Library.get(el.dataset.id);if(!x||!(await UI.confirm("شيل «"+x.title+"» من مكتبة المركز؟ الجلسات اللي اتسجل فيها بتفضل محتفظة بتفاصيله، وتقدر ترجّعه من «المحذوف».","شيل","رجوع")))return;
    await Library.setDel(x.id,1);UI.toast("اتشال من المكتبة.");UI.render()},
  async libUndel(el){await Library.setDel(el.dataset.id,0);UI.toast("✓ رجع للمكتبة.");UI.render()},
  async linkOld(el){const id=el.dataset.id,pv=await Repo.linkPreview(id);
    if(!pv.acts){UI.modal({title:"ربط الجلسات السابقة",body:'<p>مفيش أنشطة قديمة ينفع تتربط تلقائي: لازم النشاط يكون من الخطة الحالية بنفس الاسم، والنشاط ده مربوط بهدف في الخطة.</p>'+(pv.left?'<p class="muted">'+pv.left+' نشاط هيفضل من غير هدف (أنشطة حرة أو مش موجودة في الخطة الحالية). تقدر تحدد هدفها من تعديل كل جلسة.</p>':'')});return}
    const ok=await UI.confirm("هيتربط "+pv.acts+" نشاط في "+pv.list.length+" جلسة بالهدف المربوط بيه نفس النشاط في الخطة الحالية (نفس المعرّف ونفس الاسم)."
      +(pv.left?"\n"+pv.left+" نشاط هيفضل من غير هدف (أنشطة حرة أو مش في الخطة الحالية).":"")
      +"\nمفيش أي ربط موجود هيتغيّر، وكل جلسة هيتسجل في سجل تعديلاتها إنها اتربطت بموافقتك، وهتتعمل لقطة أمان قبل التعديل."
      +(typeof Sync!=="undefined"&&Sync.on()?"\nالمزامنة شغالة: الجلسات دي هتتبعت للشيت تاني كتعديل.":""),"اربط","إلغاء");
    if(!ok)return;try{const n=await Repo.linkApply(pv);UI.toast("✓ اتربطت أنشطة "+n+" جلسة.");UI.render()}catch(e){UI.modal({title:"تعذّر الربط",body:'<p class="pre">'+E(e.message||e)+'</p>'})}},
  flag(el){const F=UI.form;if(!F)return;F.flag=!F.flag;el.classList.toggle("on",F.flag);el.setAttribute("aria-pressed",String(F.flag));Form.changed();if(F.flag)UI.toast("🚩 هتوصل للمشرف كتنبيه.","ok",2200)},
  actX(el){const F=UI.form;if(!F)return;F._ex=F._ex||{};F._ex[el.dataset.k]=true;Form.drawActs();const i=document.querySelector('.anote[data-an="'+CSS.escape(el.dataset.k)+'"]');if(i)i.focus()},
  saveSession(){Form.save()},
  /* ---- الجلسات والخطط ---- */
  async delSession(el){if(!(await UI.confirm("نقل الجلسة لسلة المحذوفات؟ (تقدر تسترجعها في أي وقت)","نقل للسلة")))return;const s=await Repo.session(el.dataset.id);
    try{await Repo.setDeleted("sessions",el.dataset.id,true,"session");await Repo.loadStats();Backup.noteChange().catch(()=>{});UI.toast("اتنقلت لسلة المحذوفات.");UI.go("#/child/"+encodeURIComponent(s.childId)+"/sessions")}catch(e){UI.toast("فشل: "+e.message,"bad")}},
  showVersions(){const d=document.getElementById("versions");if(!d)return;d.open=true;d.querySelectorAll("details.ver-c.inbox").forEach(x=>x.open=true);d.scrollIntoView({behavior:"smooth",block:"start"})},
  async activatePlan(el){let warn="";try{const v=(await Repo.planVersions(UI.params[0])).find(x=>x.rec.id===el.dataset.id);
      if(v&&!UTP.arr(v.plan.activities).length)warn="\n\n⚠️ الإصدار ده مفيهوش أنشطة"+(UTP.arr(v.plan.recommendations).length&&!UTP.arr(v.plan.goals).length?" (توصيات بس)":"")+"، فلو اتفعّل الجلسات الجاية هتبقى من غير أنشطة لحد ما تفعّل إصدار تاني."}catch(e){}
    if(!(await UI.confirm("تفعيل هذا الإصدار كخطة حالية؟ الجلسات السابقة لن تتأثر."+warn)))return;
    try{await Repo.activatePlan(el.dataset.id);Backup.noteChange().catch(()=>{});UI.toast("✓ اتفعّل الإصدار.");UI.keepScroll=true;UI.render()}catch(e){UI.toast("فشل: "+(e.message||e),"bad")}},
  reportsMenu(el){Reports.menu(el.dataset.id)},
  async rptSession(el){const h=await Reports.session(el.dataset.id);if(h)Reports.show(Reports.last.title,h)},
  async rptDay(el){const h=await Reports.daily(el.dataset.d);Reports.show(Reports.last.title,h)},
  async rptMonthly(el){const h=await Reports.monthly(el.dataset.id,el.dataset.ym);Reports.show(Reports.last.title,h)},
  async rptSheet(el){const r=await UI.modal({title:"ورقة متابعة الشهر",body:'<p>فاضية للكتابة باليد، ولا معبّأة من الجلسات المسجلة؟</p>',buttons:[{v:"filled",t:"معبّأة من الجلسات"},{v:"blank",t:"فاضية"},{v:null,t:"إلغاء"}]});if(!r)return;
    const h=await Reports.sheet(el.dataset.id,el.dataset.ym,r==="filled");Reports.show(Reports.last.title,h)},
  async cmpRun(){const g=id=>(UI.$(id)||{}).value||"",c=g("#cmpC");if(!c){UI.toast("اختار طفل.","warn");return}
    const h=await Reports.compare(c,{from:g("#cmpAf"),to:g("#cmpAt")},{from:g("#cmpBf"),to:g("#cmpBt")});Reports.show(Reports.last.title,h)},
  recExport(el){Exporter.download(UI.recList||[],el.dataset.fmt,"filtered",Object.assign({},UI.rec,{limit:undefined}))},
  recMore(){UI.rec.limit+=100;UI.keepScroll=true;Views.records(UI.$("#view"))},
  /* ---- الاستيراد ---- */
  csvTemplate(){U.download("AR-plan-template.csv",new Blob([Importers.list.find(x=>x.id==="csv").template],{type:"text/csv;charset=utf-8"}))},
  impReset(){UI.imp=null;UI.render()},
  async impApply(el){const st=UI.imp;if(!st)return;if(["mismatch","missing","empty"].includes(st.res.integrity)&&!(UI.$("#impForce")||{}).checked){UI.toast(st.res.integrity==="mismatch"?"أكّد إنك عايز تكمّل رغم إن بصمة الملف مش مطابقة.":"أكّد إنك عايز تكمّل رغم إن الملف من غير بصمة سلامة.","warn");return}
    const leg=st.rows.filter(r=>r.withLegacy===true&&String(r.childAction)!=="skip").reduce((n,r)=>n+r.it.legacy.length,0);
    if(leg&&!(await UI.confirm("هتستورد "+U.cnt(leg,["","جلسة قديمة واحدة","جلستين قديمتين","{n} جلسات قديمة","{n} جلسة قديمة"])+" من التطبيق الأول. هتظهر في سجل الطفل وهتدخل في «آخر 5» والتقرير الشهري"+(typeof Sync!=="undefined"&&Sync.on()?"، والجهاز ده مربوط بالمشرف فهتتبعت للشيت"+((Sync.cfg()||{}).sendNames!==false?" باسم الطفل":" برقم الملف"):"")+". تكمّل؟","استيراد الجلسات القديمة","رجوع")))return;
    el.disabled=true;el.textContent="⏳ جارٍ التطبيق…";
    try{st.summary=await ImportApply.apply(st.rows,st.res);Backup.noteChange().then(()=>Backup.writeFolder(false)).catch(()=>{});Views.import(UI.$("#view"))}
    catch(e){el.disabled=false;el.textContent="✓ تطبيق الاستيراد";if(e.code==="EPOCH")UI.onEpoch();else UI.modal({title:"فشل الاستيراد",body:'<p class="pre">'+E(e.message||e)+'\n\nلو جزء اتطبق قبل الخطأ، فيه لقطة أمان قبل الاستيراد في «النسخ الاحتياطي».</p>'})}},
  /* ---- النسخ الاحتياطي ---- */
  async downloadBackup(){try{const n=await Backup.exportFile();UI.toast("✓ اتنزلت النسخة: "+n+" — انقلها لمكان تاني (Drive / واتساب / إيميل).","ok",7000);UI.banner();if(UI.route==="backup"){UI.keepScroll=true;UI.render()}}catch(e){UI.toast("فشل إنشاء النسخة: "+(e.message||e),"bad")}},
  async backupNow(){if(Backup.canShareFiles())return Act.shareBackup();return Act.downloadBackup()},
  async shareBackup(){
    let p;try{UI.toast("⏳ بنجهّز النسخة…","ok",1500);p=await Backup.prepareShare()}catch(e){UI.toast("فشل إنشاء النسخة: "+(e.message||e),"bad");return}
    const n=p.counts||{};
    UI.modal({title:"📤 النسخة جاهزة للمشاركة",body:'<p>'+(n.children||0)+' طفل · '+(n.sessions||0)+' جلسة · '+(p.file.size/1024).toFixed(0)+' ك.ب'+(p.encrypted?' · <b>مشفّرة بكلمة السر</b>':'')+'</p>'
      +'<p class="muted">اضغط الزر، وفي القائمة اختار <b>Drive</b> أو <b>واتساب</b> (ويفضّل «رسالة لنفسك») أو الإيميل. '+(p.encrypted?'':'⚠️ الملف مش مشفّر — فعّل كلمة السر من «الإعدادات» لو هتبعته عبر تطبيق خارجي.')+'</p>'
      +'<button type="button" class="btn" id="shareGoBtn">📤 اختيار مكان الحفظ</button>',buttons:[{v:false,t:"إغلاق"}]});
    const b=UI.$("#shareGoBtn");if(!b)return;
    b.onclick=()=>{ /* النداء متزامن مع الضغطة (شرط iOS) */
      navigator.share({files:[p.file],title:"نسخة احتياطية — AR Session Tracker",text:"نسخة احتياطية "+U.today()}).then(async()=>{
        await Backup.markExternal("share");UI.closeModal();UI.toast("✓ اتبعتت النسخة. اتأكد إنها وصلت في Drive/واتساب قبل ما تعتمد عليها.","ok",7000);UI.banner();if(UI.route==="backup"){UI.keepScroll=true;UI.render()}
      }).catch(async e=>{if(e&&e.name==="AbortError")return;UI.closeModal();UI.toast("تعذّرت المشاركة ("+((e&&e.name)||"خطأ")+") — هننزّل الملف بدلها.","warn",5000);await Act.downloadBackup()})}},
  async dismissInstall(){await Meta.set("installDismissed",true);UI.keepScroll=true;UI.render()},
  async folderPerm(){const h=Meta.get("backupDir",null);if(!h)return;try{if((await h.requestPermission({mode:"readwrite"}))==="granted"){await Backup.writeFolder(true);UI.toast("✓ اتكتبت نسخة في المجلد.")}}catch(e){}UI.banner()},
  async pickFolder(){try{const n=await Backup.pickFolder();UI.toast("✓ المجلد «"+n+"» — اتكتبت أول نسخة.");UI.keepScroll=true;UI.render()}catch(e){if(e.name!=="AbortError")UI.toast("تعذّر اختيار المجلد: "+(e.message||e),"bad")}},
  async writeFolder(){const ok=await Backup.writeFolder(true);UI.toast(ok?"✓ اتكتبت نسخة في المجلد.":"تعذّرت الكتابة في المجلد — راجع الإذن.",ok?"ok":"bad");UI.keepScroll=true;UI.render()},
  async persist(){try{const ok=await navigator.storage.persist();UI.toast(ok?"✓ التخزين بقى دائم.":"المتصفح رفض الطلب — استخدم النسخ الخارجية بانتظام.",ok?"ok":"warn")}catch(e){}UI.keepScroll=true;UI.render()},
  async snapNow(){const id=await Backup.snapshot("يدوية");UI.toast(id?"✓ اتعملت لقطة داخلية.":"فشل إنشاء اللقطة.",id?"ok":"bad");UI.keepScroll=true;UI.render()},
  /* (1.4.1) اللقطة اللي بتتنزل كملف بتاخد علامة قناة الجهاز ده وصيغتها (Backup.snapFile) — قبل كده كانت من غير علامة فالنسخة الحقيقية كانت بتقبل لقطة تجريبية */
  async snapDownload(el){const s=await DB.get("snapshots",el.dataset.id);if(!s)return;const body=await Backup.snapFile(s);
    U.download(Backup.pfx()+"snapshot-"+s.at.slice(0,16).replace(/[:T]/g,"-")+".arbak",new Blob([JSON.stringify(body)],{type:"application/json"}))},
  async snapRestore(el){const s=await DB.get("snapshots",el.dataset.id);if(s)await Act.restoreFlow(s.p,"لقطة "+U.fmtDT(s.at),{internal:true})},
  async restoreFlow(body,name,opt){
    try{
      let preview=await Backup.preview(body,"merge",UI.password,name,opt);
      const n=k=>(body.data[k]||[]).length;
      const info='<p>المصدر <bdi>'+E(name)+'</bdi> · '+E(U.fmtDT(body.createdAt))+' · إصدار <bdi>'+E(body.app?.version||"—")+'</bdi></p>'
        +'<p>'+n("children")+' طفل · '+n("plans")+' إصدار خطة · '+n("sessions")+' جلسة · '+n("audit")+' سجل تعديل</p>'
        +'<p>'+(opt?.internal?"لقطة داخلية من الجهاز ده":"✓ البصمة مطابقة (SHA-256)")+(body.encrypted?" · مشفّرة":"")+'</p>';
      const mode=await UI.modal({title:"♻️ معاينة الاستعادة",wide:true,body:info
        +'<p><b>دمج (موصى به)</b> يضيف '+preview.added+' سجل. إجمالي الاختلافات للمراجعة '+preview.conflicts+' (بما فيها المعزولة قبل كده)، من غير حذف أو كتابة فوق السجلات الحالية. بنحفظ لقطة أمان ونتحقق منها الأول.</p>'
        +'<p>الاستبدال الكامل له معاينة وتأكيد منفصل. الشيت مش نسخة احتياطية.</p>',
        buttons:[{v:"merge",t:"دمج (موصى به)"},{v:"replace",t:"معاينة الاستبدال الكامل",cls:"ghost danger"},{v:null,t:"إلغاء"}]});
      if(!mode)return;
      if(mode==="replace"){
        preview=await Backup.preview(body,mode,UI.password,name,opt);
        const label={local:"محلية",pending:"بانتظار الإرسال",delivered:"وصلت حسب آخر فحص",diverged:"نسخة تانية",unconfirmed:"غير مؤكدة",rejected:"مرفوضة","other-destination":"وجهة سابقة"};
        const list=preview.removed.map(r=>'<li><bdi>'+E(r.id)+'</bdi> · '+E(r.date)+' · '+E(label[r.state]||r.state)+'</li>').join("");
        const proceed=await UI.modal({title:"معاينة الاستبدال الكامل",wide:true,body:info
          +'<p>الأطفال والخطط والجلسات الحالية اللي مش في الملف هتتشال. سجل التغييرات والمعزولات هيفضلوا. هنضيف '+preview.added+' سجل ونغيّر '+preview.updated+'.</p>'
          +'<p><b>جلسات هتختفي أو تتبدل ('+preview.removed.length+')</b></p><ul>'+list+'</ul>'
          +'<p class="muted">بصمة المعاينة <bdi>'+E(preview.digest)+'</bdi></p>'
          +(preview.blocked?'<p>الاستبدال موقوف لحماية الجلسات المرتبطة بالمشرف. ارجع واختار الدمج.</p>':'<p>لن يتم الاستبدال إلا بعد التحقق من لقطة الأمان.</p>'),
          buttons:preview.blocked?[{v:null,t:"رجوع"}]:[{v:null,t:"إلغاء"},{v:true,t:"متابعة",cls:"ghost danger"}]});
        if(!proceed||preview.blocked||!await UI.typed("تأكيد الاستبدال الكامل","راجع المصدر والجلسات المتأثرة قبل التأكيد.","استبدال"))return
      }
      const s=await Backup.restore(body,mode,UI.password,null,{preview});
      Backup.noteChange().catch(()=>{});
      UI.modal({title:"✓ تمت الاستعادة",body:'<p>اتضاف '+s.added+'، اتحدّث '+s.updated+'، بدون تغيير '+s.kept+'، '+(mode==='merge'?'إجمالي الاختلافات '+preview.conflicts+'، منها ':'')+'تعارضات جديدة معزولة '+s.conflicts+'.</p><p>لقطة الأمان موجودة في «اللقطات الداخلية».</p>'});
      UI.keepScroll=true;UI.render()
    }catch(e){
      if(e.message==="CANCEL")return;
      if(e.code==="EPOCH")return UI.onEpoch();
      UI.modal({title:e.committed?"تم الحفظ وتعذّر تحديث العرض":e.code==="UNTRUSTED"?"⛔ الملف ده مش هيتسترجع":"فشل الاستعادة",
        body:'<p class="pre">'+E(e.message||e)+'</p>'+(e.committed?'':'<p>لم يتم تطبيق الاستعادة. تقدر تنزّل نسخة خارجية من صفحة النسخ الاحتياطي وتتحقق منها على جهاز معزول.</p>')})
    }
  },
  /* ---- سلة المحذوفات ---- */
  async restoreChild(el){await Repo.setDeleted("children",el.dataset.id,false,"child");await Repo.reload();UI.toast("✓ اتسترجع.");UI.keepScroll=true;UI.render()},
  async purgeChild(el){const c=Repo.children.get(el.dataset.id);if(!c)return;const n=(await DB.getAll("sessions","childId",IDBKeyRange.only(c.id))).length;
    if(!(await UI.typed("حذف نهائي","حذف «"+c.name+"» نهائياً مع "+n+" جلسة وكل إصدارات خطته. (التطبيق هيحاول يعمل لقطة أمان قبل الحذف)","حذف")))return;
    try{const r=await Repo.purgeChild(c.id);UI.toast("اتحذف نهائياً ("+r.sessions+" جلسة).");UI.keepScroll=true;UI.render()}catch(e){purgeError(e)}},
  async holdDelete(el){await Act.changeDeleteHold(el,true)},
  async resumeDelete(el){await Act.changeDeleteHold(el,false)},
  async lostDelete(el){
    if(await UI.confirm("اعتبار الشيت الأصلي مفقودًا نهائيًا؟ هنحتفظ بالجلسة على الجهاز ونوقف الإرسال والاسترجاع والحذف النهائي. ده لا يلغي طلب سابق ولا يحذف صف الشيت. صدّر نسخة احتياطية لحمايتها من فقد الجهاز. تقدر ترجع للتعليق لاحقًا.","أرشفة محلية"))
      await Act.changeDeleteHold(el,true,"lost")
  },
  async reopenDelete(el){
    if(await UI.confirm("الرجوع للتعليق هيسمح بالاسترجاع أو الاستئناف لاحقًا. الإرسال يفضل موقوف ومفيش تغيير للوجهة.","الرجوع للتعليق"))
      await Act.changeDeleteHold(el,true,"reopen")
  },
  async changeDeleteHold(el,hold,decision=null){
    try{
      await Repo.holdDelete(el.dataset.id,hold,decision);
      UI.toast(hold?"اتحفظت محليًا. الحذف غير محسوم.":"تم الاستئناف. اضغط إرسال الآن وتحقق من الأصل.")
    }catch(e){purgeError(e)}
    UI.keepScroll=true;UI.render()
  },
  async restoreSession(el){
    const link=APP.channel==="release"?(await DB.get("meta","sync"))?.v||null:undefined;
    if(link?.enabled&&
       !await UI.confirm("استرجاع الجلسة هيرجعها للنشاط وقد يرسلها للشيت المربوط حاليًا. اتأكد من الوجهة قبل المتابعة.","استرجاع"))return;
    try{
      if(!await Repo.setDeleted("sessions",el.dataset.id,false,"session",link))throw Error("STALE")
    }catch(e){UI.toast("تعذر الاسترجاع. راجع حالة الأرشيف والوجهة ثم حاول مجددًا.","warn");UI.render();return}
    await Repo.loadStats();UI.toast("✓ اتسترجعت الجلسة.");UI.keepScroll=true;UI.render()},
  async purgeSession(el){if(!(await UI.confirm("حذف الجلسة نهائياً؟ لا يمكن التراجع (إلا من نسخة احتياطية).","حذف نهائي")))return;try{await Repo.purge("sessions",el.dataset.id,"session")}catch(e){purgeError(e);return}UI.toast("اتحذفت نهائياً.");UI.keepScroll=true;UI.render()},
  async restoreDraft(el){const r=await DB.get("drafts",el.dataset.id);if(!r)return;const orig=r.key.replace(/^trash:/,"").replace(/:\d+$/,"");const exists=await DB.get("drafts",orig);
    const key=exists?orig+"#"+Date.now().toString(36):orig;const rec=Object.assign({},r,{key,del:0,delAt:null});delete rec.del;delete rec.delAt;
    await Store.commit({puts:[{store:"drafts",rec}],deletes:[{store:"drafts",key:r.key}]});UI.toast(exists?"✓ اتسترجعت (فيه مسودة أحدث لنفس الطفل، فدي اتحفظت جنبها).":"✓ اتسترجعت المسودة — تلاقيها في الرئيسية.");UI.keepScroll=true;UI.render()},
  async purgeDraft(el){if(!(await UI.confirm("حذف المسودة نهائياً؟")))return;await Store.commit({deletes:[{store:"drafts",key:el.dataset.id}],verify:false});UI.keepScroll=true;UI.render()},
  /* ---- الطفل ---- */
  resizePhoto(file){return new Promise((res,rej)=>{const url=URL.createObjectURL(file),im=new Image();im.onload=()=>{const S=256,c=document.createElement("canvas");c.width=S;c.height=S;const x=c.getContext("2d"),s=Math.min(im.naturalWidth,im.naturalHeight);
      x.fillStyle="#fff";x.fillRect(0,0,S,S);x.drawImage(im,(im.naturalWidth-s)/2,(im.naturalHeight-s)/2,s,s,0,0,S,S);URL.revokeObjectURL(url);res(c.toDataURL("image/jpeg",.85))};im.onerror=()=>{URL.revokeObjectURL(url);rej(new Error("IMG"))};im.src=url})},
  photoRm(el){if(UI.cf){UI.cf.photo="";UI.$("#cfAv").innerHTML=UI.avatar(UI.cf,88);el.hidden=true}},
  cfDrop(el){ChildFile.drafts.delete(el.dataset.key);UI.render()},
  async saveChild(el){const c=UI.cf;if(!c)return;const g=id=>(UI.$(id)||{}).value||"";c.name=g("#cfName").trim();c.dob=g("#cfDob");c.sex=g("#cfSex");c.label=g("#cfLabel").trim();c.notes=g("#cfNotes");
    c.schedule={days:[...document.querySelectorAll("#cfDays input:checked")].map(x=>+x.value).sort(),time:g("#cfTime")};if(!c.schedule.days.length&&!c.schedule.time)delete c.schedule;
    if(!c.name){UI.toast("اكتب اسم الطفل.","warn");UI.$("#cfName").focus();return}const isNew=el.dataset.new==="1";
    if(!ChildFile.check())return;
    const stored=Repo.children.get(c.id),file=ChildFile.stamp(stored&&stored.file,ChildFile.typed()); /* بالمقارنة بالمحفوظ على الجهاز */
    if(file!==undefined)c.file=file;else delete c.file;
    const kept=UI.cfDraft,was=isNew?kept.ask(c.name):"";
    if(was){const r=await UI.modal({title:"الكلام ده لنفس الطفل؟",body:'<p style="overflow-wrap:anywhere">فيه خانات لسه فيها كلام كتبته قبل كده عن «<bdi>'+E(was)+'</bdi>»، والاسم دلوقتي «<bdi>'+E(c.name)+'</bdi>».</p>',
        buttons:[{v:"drop",t:"طفل تاني، امسح الكلام القديم"},{v:"same",t:"نفس الطفل، احفظ"},{v:null,t:"رجوع"}]});
      if(r==="drop")kept.drop();
      if(r!=="same")return;
      kept.keep(c.name)}
    if(isNew){const sims=Repo.childList(true).map(x=>({x,s:U.nameSim(c,x)})).filter(o=>o.s).sort((p,q)=>(p.s.tier==="strong"?0:1)-(q.s.tier==="strong"?0:1)); /* 1.3.0 (ت-أ) */
      if(sims.length){const body='<p>'+(sims.length===1?"فيه طفل اسمه شبه الاسم ده على الجهاز:":"فيه أطفال أسماؤهم شبه الاسم ده على الجهاز:")+'</p><ul>'+sims.map(o=>'<li><b>'+E(o.x.name)+'</b> <small dir="ltr">'+E(U.shortCode(o.x.id))+'</small>'
          +(o.x.dob?' · '+E(U.fmtDate(o.x.dob)):'')+(o.x._del?' · <b>في سلة المحذوفات</b>':'')+'<br><small class="muted">'+E(o.s.why)+'</small></li>').join("")+'</ul><p class="muted">لو هو نفس الطفل افتح ملفه بدل ما تعمل ملف جديد — الملف المكرر بيقسم جلسات الطفل على ملفين.</p>';
        const r=await UI.modal({title:"الاسم ده شبه طفل موجود",body,buttons:sims.slice(0,3).map(o=>({v:"open:"+o.x.id,t:(o.x._del?"افتح سلة المحذوفات («":"افتح ملف «")+o.x.name+"»"+(o.x._del?")":"")})).concat([{v:"add",t:"إضافة طفل جديد برضه"},{v:null,t:"رجوع"}])});
        if(typeof r==="string"&&r.startsWith("open:")){const x=Repo.children.get(r.slice(5));UI.cf=null;UI.go(x&&x._del?"#/trash":"#/child/"+encodeURIComponent(r.slice(5)));return}
        if(r!=="add")return}}
    el.disabled=true;try{const saved=await Repo.saveChild(c,isNew?{isNew:true}:{expectRev:c._rev});Backup.noteChange().catch(()=>{});UI.toast("✓ اتحفظت بيانات الطفل.");ChildFile.drafts.delete(isNew?"new":c.id);UI.cf=null;UI.go("#/child/"+encodeURIComponent(saved.id))}
    catch(e){el.disabled=false;if(e.code==="EPOCH")UI.onEpoch();else UI.toast(e.code==="REV"?"البيانات اتعدلت في تبويب تاني — افتح الصفحة تاني.":"فشل الحفظ: "+(e.message||e),"bad",6000)}},
  async masterExport(el){const ids=[...document.querySelectorAll(".mf-k:checked")].map(b=>b.value),pw=(UI.$("#mfPw")||{}).value||"",pw2=(UI.$("#mfPw2")||{}).value||"";
    if(!ids.length){UI.toast("اختار طفل واحد على الأقل.","warn");return}
    if(pw.length<6){UI.toast("كلمة سر الملف لازم 6 حروف على الأقل.","warn");return}
    if(pw!==pw2){UI.toast("كلمة السر والتأكيد مش زي بعض.","warn");return}
    el.disabled=true;try{const r=await MasterFile.exportFile(ids,pw);UI.toast("✓ اتنزل «"+r.name+"»: "+r.children+" طفل و"+r.plans+" خطة — من غير جلسات.","ok",8000)}
    catch(e){UI.toast("فشل التصدير: "+(e.message||e),"bad",6000)}finally{el.disabled=false}},
  async delChild(el){const c=Repo.children.get(el.dataset.id);if(!c||!(await UI.confirm("نقل «"+c.name+"» لسلة المحذوفات؟ جلساته وخطته هتفضل محفوظة وتقدر تسترجعه في أي وقت.","نقل للسلة")))return;
    await Repo.setDeleted("children",c.id,true,"child");await Repo.reload();Backup.noteChange().catch(()=>{});UI.toast("اتنقل لسلة المحذوفات.");UI.go("#/")},
  /* ---- محرر الخطة ---- */
  peAddGoal(el){const p=PE.st.plan;p.goals.push({id:PE.nid(p.goals,el.dataset.t==="long"?"lg":"sg"),term:el.dataset.t==="long"?"long":"short",text:""});PE.changed();PE.render(UI.$("#view"));const t=[...document.querySelectorAll('[data-pg="text"]')].pop();if(t)t.focus()},
  peRmGoal(el){const p=PE.st.plan;p.goals=p.goals.filter(g=>g.id!==el.dataset.id);p.activities.forEach(a=>{if((a.goalIds||[]).includes(el.dataset.id))a.goalIds=a.goalIds.filter(x=>x!==el.dataset.id)});PE.changed();UI.keepScroll=true;PE.render(UI.$("#view"))},
  peRmAct(el){const p=PE.st.plan;p.activities=p.activities.filter(a=>a.id!==el.dataset.id);p.phases.forEach(ph=>ph.activityIds=(ph.activityIds||[]).filter(x=>x!==el.dataset.id));PE.changed();PE.render(UI.$("#view"))},
  peAddFree(){const i=UI.$("#peFree");if(!i||!i.value.trim())return;PE.addActivity({title:i.value.trim(),tags:[]});PE.changed();PE.render(UI.$("#view"));const n=UI.$("#peFree");if(n)n.focus()},
  pePhase(el){const p=PE.st.plan;p.phases.forEach(ph=>ph.current=ph.id===el.dataset.id);PE.changed();PE.render(UI.$("#view"))},
  peLib(){PE.library()},
  peSave(){PE.save()},
  async peCancel(){const st=PE.st;if(st&&st.dirty&&!(await UI.confirm("تجاهل التعديلات على الخطة؟ (المسودة هتتنقل لسلة المحذوفات)","تجاهل","رجوع")))return;
    if(st){st.auto.cancel();if(st.dirty)await Repo.dropDraft("plan:"+st.childId,{toTrash:true}).catch(()=>{})}PE.st=null;UI.saveState("");UI.go("#/child/"+encodeURIComponent(st?st.childId:"")+"/plan")},
  /* ---- الإعدادات والحماية ---- */
  async saveSettings(){const g=id=>(UI.$(id)||{}).value,n=(id,d,min,max)=>{const x=parseInt(g(id),10);return isNaN(x)?d:Math.max(min,Math.min(max,x))};
    const s={specialist:String(g("#sSpec")||"").trim(),duration:n("#sDur",45,5,240),reminderDays:n("#sRD",3,1,60),reminderChanges:n("#sRC",20,1,500),theme:g("#sTheme")||"auto",autoLock:n("#sLock",15,0,240)};
    await Meta.set("settings",s);await Staff.ensureFromSettings();Theme.apply();UI.toast("✓ اتحفظت الإعدادات.");UI.banner()},
  lockNow(){Idle.lockNow()},
  pwOk(o){if(o.kind==="pin"&&!/^\d+$/.test(String(o.p1))&&String(o.p1).length>=8)o.kind="pass"; /* اختار «رقم» بس كتب كلمة سر طويلة؟ نعتبرها كلمة سر */
    const pin=o.kind==="pin";if(pin?!/^\d{6,}$/.test(String(o.p1)):String(o.p1).length<8){UI.toast(pin?"الرقم السري لازم 6 أرقام على الأقل (أرقام بس).":"كلمة السر لازم 8 حروف على الأقل.","warn");return false}
    if(o.p1!==o.p2){UI.toast("التأكيد مش مطابق.","warn");return false}return true},
  pwKindSel:k=>'<label class="f">النوع<select data-k="kind"><option value="pin"'+(k==="pin"?" selected":"")+'>رقم سري (6 أرقام أو أكتر) — أسهل على الموبايل</option><option value="pass"'+(k!=="pin"?" selected":"")+'>كلمة سر (8 حروف أو أكتر) — أقوى</option></select></label>',
  async pwEnable(){const o=await UI.form2({title:"🔒 تفعيل الحماية",ok:"تفعيل التشفير",body:'<p class="muted">هيتم تنزيل نسخة احتياطية (غير مشفّرة) قبل التفعيل — احفظها في مكان آمن أو امسحها بعد ما تتأكد إن كله تمام.</p>'+Act.pwKindSel("pin")+'<label class="f">الرقم / كلمة السر<input type="password" data-k="p1" autocomplete="new-password"></label><label class="f">التأكيد<input type="password" data-k="p2" autocomplete="new-password"></label><p class="bn warn"><span>لو اتنسى، البيانات المشفّرة مش هتتفتح بأي طريقة. والرقم السري أسهل لكن أضعف — خليك مفعّل قفل الموبايل.</span></p>'});
    if(!o||!Act.pwOk(o))return;
    await Act.cryptoRun({enabled:true,pass:o.p1,kind:o.kind==="pin"?"pin":"pass"},"✓ اتفعّلت الحماية.")},
  async pwChange(){const o=await UI.form2({title:"تغيير الرقم / كلمة السر",ok:"تغيير",body:'<label class="f">الحالية<input type="password" data-k="old" autocomplete="current-password"></label>'+Act.pwKindSel(Sec.state().kind||"pass")+'<label class="f">الجديدة<input type="password" data-k="p1" autocomplete="new-password"></label><label class="f">تأكيد الجديدة<input type="password" data-k="p2" autocomplete="new-password"></label>'});
    if(!o)return;if(o.old!==Codec.pass){UI.toast("الرقم / كلمة السر الحالية غير صحيحة.","bad");return}if(!Act.pwOk(o))return;
    await Act.cryptoRun({enabled:true,pass:o.p1,kind:o.kind==="pin"?"pin":"pass"},"✓ اتغيرت.")},
  async pwDisable(){const o=await UI.form2({title:"إلغاء التشفير",ok:"إلغاء التشفير",cls:"danger",body:'<p>البيانات هتتخزن على الجهاز بدون تشفير.</p><label class="f">كلمة السر الحالية للتأكيد<input type="password" data-k="old" autocomplete="current-password"></label>'});
    if(!o)return;if(o.old!==Codec.pass){UI.toast("كلمة السر غير صحيحة.","bad");return}await Act.cryptoRun({enabled:false},"✓ اتلغى التشفير.")},
  async cryptoRun(next,msg){UI.toast("جارٍ تنزيل نسخة احتياطية قبل التغيير…");try{await Backup.exportFile()}catch(e){if(!(await UI.confirm("تعذّر تنزيل النسخة الاحتياطية. متابعة بدونها؟")))return}
    UI.modal({title:"⏳ جارٍ إعادة ترميز البيانات…",body:'<p>ما تقفلش الصفحة. كل البيانات بتتكتب في معاملة واحدة: يا تتم كلها يا ما يتغيرش حاجة.</p>',buttons:[]});
    try{const r=await Sec.migrate(next);UI.closeModal();await Repo.reload();UI.toast(msg+(r.skipped?" ("+r.skipped+" قيمة قديمة تعذّر فكها فاتسابت كما هي)":""),"ok",6000);UI.keepScroll=true;UI.render()}
    catch(e){UI.closeModal();UI.modal({title:"لم يتم التغيير",body:'<p class="pre">'+E(e.message||e)+'\n\nالبيانات زي ما هي بدون أي تغيير.</p>'})}},
  async wipeAll(){try{await Backup.wipe()}catch(e){UI.modal({title:"المسح موقوف",body:"<p>"+E(e.message)+"</p>"})}},

  /* ---- أخرى ---- */
  async unlockAgain(){await UI.onEpoch()}
};

/* =====================================================================================
   القفل، الخمول، المظهر، التبويبات المتعددة
   ===================================================================================== */
const Theme={apply(){const t=Meta.settings().theme;document.documentElement.dataset.theme=t==="dark"||t==="light"?t:"auto"}};
const Lock={
  show(){return new Promise(res=>{const el=UI.$("#lock");document.body.classList.add("locked");
    const pin=Sec.state().kind==="pin";
    el.innerHTML='<div class="lockbox"><img src="'+Reports.uri("icon")+'" alt="AR"><h1 dir="ltr">'+E(APP.name)+'</h1><p>البيانات على الجهاز ده محمية '+(pin?"برقم سري":"بكلمة سر")+'.</p><input type="password" id="lkIn" autocomplete="current-password" aria-label="'+(pin?"الرقم السري":"كلمة السر")+'" placeholder="'+(pin?"الرقم السري":"كلمة السر")+'"'+(pin?' inputmode="numeric" pattern="[0-9]*"':'')+'><p class="err" id="lkErr" role="alert"></p><button class="btn big" id="lkGo">🔓 فتح</button><button class="lnk" id="lkForgot">نسيت كلمة السر؟</button><p class="lk-sig" dir="ltr">'+E(APP.sig)+'</p></div>';
    el.hidden=false;const inp=el.querySelector("#lkIn"),err=el.querySelector("#lkErr"),btn=el.querySelector("#lkGo");setTimeout(()=>inp.focus(),30);
    const go=async()=>{btn.disabled=true;err.textContent="";const ok=await Sec.unlock(inp.value);btn.disabled=false;
      if(ok){el.hidden=true;el.innerHTML="";document.body.classList.remove("locked");Idle.last=Date.now();res(true)}else{err.textContent="كلمة السر غير صحيحة.";inp.select()}};
    btn.onclick=go;inp.onkeydown=e=>{if(e.key==="Enter")go()};el.querySelector("#lkForgot").onclick=()=>Lock.forgot()})},
  async forgot(){const r=await UI.modal({title:"نسيت كلمة السر",body:'<p>مفيش طريقة لفتح البيانات من غير كلمة السر. تقدر تنزّل نسخة مشفّرة وتسترجعها لو افتكرت كلمة السر. المسح الكامل موقوف لحماية النسخ المحلية.</p>',
      buttons:[{v:"dump",t:"⬇️ تنزيل البيانات المشفّرة"},{v:null,t:"رجوع"}]});
    if(r==="dump"){try{await Backup.exportFile();UI.toast("بدأ تنزيل النسخة المشفّرة. اتأكد من وجودها.")}catch(e){UI.toast("فشل: "+(e.message||e),"bad")}}},
  async wipe(){return Backup.wipe()}
};
const Idle={last:Date.now(),
  init(){["pointerdown","keydown","touchstart","wheel"].forEach(ev=>addEventListener(ev,()=>{Idle.last=Date.now()},{passive:true,capture:true}));setInterval(()=>Idle.check(),15000)},
  async check(){const m=Meta.settings().autoLock;if(!Codec.enabled||Sec.locked||!m)return;if(Date.now()-Idle.last>=m*60000)await Idle.lockNow()},
  async lockNow(){if(!Codec.enabled||Sec.locked)return;const F=UI.form;if(F&&F._auto&&F._pending){F._auto.cancel();await Form.autosave(F)}if(PE.st&&PE.st.dirty){PE.st.auto.cancel();await PE.autosave()}
    if(F&&F._inflight)await F._inflight;Sec.lock();UI.$("#view").innerHTML="";UI.saveState("");await Lock.show();await Repo.reload();
    if(UI.form)Form.render(UI.$("#view"));else if(PE.st&&UI.route==="plan")PE.render(UI.$("#view"));else UI.render()}
};
/* إعداد الحماية اتغير في تبويب تاني (أو كتابة اترفضت بسبب EPOCH): نعيد التحميل ونطلب كلمة السر لو لازم — بيانات النموذج المفتوح تفضل في الذاكرة */
UI.onEpoch=async()=>{if(UI._epochBusy)return;UI._epochBusy=true;
  try{await Meta.load();const c=Sec.load();
    if(c.enabled){Codec.pass=null;Sec.locked=true;UI.toast("إعدادات الحماية اتغيرت من تبويب تاني — اكتب كلمة السر الحالية. البيانات اللي في النموذج محفوظة.","warn",8000);await Lock.show()}
    await Repo.reload();if(UI.form){Form.render(UI.$("#view"));Form.changed()}else if(PE.st&&UI.route==="plan"){PE.render(UI.$("#view"));PE.changed()}else UI.render()}
  finally{UI._epochBusy=false}};

/* =====================================================================================
   ربط الأحداث العامة والتشغيل
   ===================================================================================== */
document.addEventListener("click",e=>{const el=e.target.closest("[data-a]");if(!el||el.disabled)return;const fn=Act[el.dataset.a];if(!fn)return;e.preventDefault();
  Promise.resolve().then(()=>fn(el,e)).catch(err=>{console.error(err);UI.toast("حصل خطأ: "+(err.message||err),"bad",6000)})});
document.addEventListener("input",e=>{const t=e.target,F=UI.form;if(!F||!t.closest||!t.closest("#sform"))return;
  if(t.dataset.f){const k=t.dataset.f;F[k]=k==="durationMin"?(parseInt(t.value,10)||null):t.value;
    if(k==="notes")document.querySelectorAll('[data-f="notes"]').forEach(x=>{if(x!==t)x.value=t.value});
    if(k==="durationMin")document.querySelectorAll(".dur .chip").forEach(b=>b.classList.toggle("on",+b.dataset.v===F.durationMin));if(k==="date"||k==="time"||k==="durationMin")Form.when();Form.changed()}
  else if(t.dataset.an){const a=F.activities.find(x=>x.k===t.dataset.an);if(a){a.notes=t.value;Form.changed()}}
  else if(t.dataset.ag){const a=F.activities.find(x=>x.k===t.dataset.ag);if(a){a.goalId=t.value||null;t.classList.toggle("none",!a.goalId);Form.changed()}}
  else if(t.dataset.am){const a=F.activities.find(x=>x.k===t.dataset.am);if(a){a.mode=t.value||null;Form.changed()}}});
document.addEventListener("keydown",e=>{if(e.key==="Enter"&&e.target&&e.target.id==="freeAct"){e.preventDefault();Act.addFree()}});
/* قبل قفل الصفحة أو إخفائها: حفظ المسودة فوراً */
const flushAll=()=>{const F=UI.form;if(F&&F._auto&&F._pending)F._auto.flush();if(PE.st&&PE.st.dirty)PE.st.auto.flush()};
document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="hidden")flushAll()});
addEventListener("pagehide",flushAll);
addEventListener("beforeunload",e=>{const F=UI.form;if(F&&F._pending){flushAll();e.preventDefault();e.returnValue=""}});
Bus.on(async(m,remote)=>{if(!remote)return;
  if(m.type==="wiped"){location.reload();return}
  if(m.type==="crypto"){await UI.onEpoch();return}
  if(m.type==="changed"){clearTimeout(UI._busT);UI._busT=setTimeout(async()=>{if(Sec.locked)return;await Meta.load();await Repo.reload();
    const a=document.activeElement,typing=a&&a.matches&&a.matches("input,textarea,select");
    if(!UI.form&&!PE.st&&UI.$("#modal").hidden&&!typing&&["home","child","day","month","trash","backup"].includes(UI.route)){UI.keepScroll=true;UI.render()}else UI.banner()},400)}});

async function boot(){
  document.querySelectorAll("img[data-ar]").forEach(i=>i.src=Reports.uri(i.dataset.ar));
  if(window.isSecureContext&&/^https?:$/.test(location.protocol)){const l=document.createElement("link");l.rel="manifest";l.href="manifest.webmanifest";document.head.appendChild(l)}
  const fatal=(t,m)=>{document.body.classList.remove("booting");UI.$("#view").innerHTML='<div class="card fatal"><h1>'+E(t)+'</h1><p class="pre">'+E(m)+'</p></div>'};
  try{await DB.open()}catch(e){fatal("تعذّر فتح قاعدة البيانات على الجهاز",
    (e.message==="IDB_BLOCKED"?"فيه نسخة أقدم من التطبيق مفتوحة في تبويب تاني — اقفلها وأعد التحميل.":
     "المتصفح مانع التخزين المحلي (ممكن وضع التصفح الخاص/المتخفي، أو إعدادات الخصوصية).\nافتح التطبيق في نافذة عادية في Chrome أو Edge أو Safari أو Firefox.")+"\n\n("+(e.message||e)+")");return}
  Bus.init();await Meta.load();
  /* (1.4.1) قاعدة البيانات نفسها عليها علامة القناة. لو بناء غلط فتح قاعدة القناة التانية (اسم القاعدة اتلخبط)، التطبيق بيقف قبل ما يكتب أي حاجة */
  {const want=APP.channel,byName=(String(DB.name).match(/__([a-z]{3,12})$/)||[])[1]||"release",tag=Meta.get("channel",null);
   if(byName!==want||(tag&&tag!==want)){document.body.classList.remove("booting");
     UI.$("#view").innerHTML='<div class="card fatal" id="chanBlock"><h1>⛔ التطبيق ده مش هيفتح البيانات دي</h1><p class="pre">'+E("النسخة دي من التطبيق «"+(want==="trial"?"تجريبية":"حقيقية")+"»، وقاعدة البيانات اللي اتفتحت عليها علامة «"+(tag||byName)+"».\nعلشان البيانات التجريبية والحقيقية ما يختلطوش، التطبيق وقف من غير ما يغيّر أي حاجة.\nاقفل الصفحة وافتح النسخة الصح من التطبيق، أو ابعت الرسالة دي للمسؤول عن التطبيق.")+'</p></div>';return}
   if(!tag)await Meta.set("channel",want)}
  // Only after validating the database channel. Never touch release pairings.
  if(APP.channel!=="release"&&Meta.get("sync"))await Meta.set("sync",null);
  if(!Meta.get("device"))await Meta.set("device","dev-"+U.uuid().slice(0,8));
  if(!Meta.get("installedAt"))await Meta.set("installedAt",U.now());
  try{await Staff.ensureFromSettings()}catch(e){console.warn("staff",e)} /* (1.4.0) اسم الأخصائي في الإعدادات = الأخصائي الحالي */
  Theme.apply();const cr=Sec.load();document.body.classList.remove("booting");
  if(cr.enabled)await Lock.show();
  try{await Repo.recoverMirror()}catch(e){}
  await Repo.reload();
  try{if(Repo.children.size&&navigator.storage&&navigator.storage.persist&&!(await navigator.storage.persisted()))await navigator.storage.persist()}catch(e){}
  Backup.maybeAuto().catch(()=>{});
  addEventListener("hashchange",()=>UI.render());
  Idle.init();
  await UI.render();
  Backup.writeFolder(false).catch(()=>{});
  if(typeof Sync!=="undefined")Sync.init().catch(e=>console.warn("sync init",e));
  if(window.isSecureContext&&/^https?:$/.test(location.protocol)&&"serviceWorker" in navigator)navigator.serviceWorker.register("sw.js").catch(()=>{});
}
window.ARST={APP,U,DB,Store,Meta,Repo,Sec,Codec,Domains,UTP,Importers,ImportApply,MasterFile,Dups,Backup,Progress,Ident,Reports,Exporter,UI,Views,ChildFile,Form,PE,Act,Lock,Idle,Library,SessInfo};
/* boot() بيتنادى في آخر الملف المجمّع (بعد sync.js) — شوف build.py */

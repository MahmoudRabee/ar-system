"use strict";
/* =====================================================================================
   AR Session Tracker — الواجهة (1): الهيكل، التنقل، النوافذ، الرئيسية، ملف الطفل، الجلسة
   ===================================================================================== */
const E=U.esc;
const UI={
  form:null,route:"",params:[],
  $:s=>document.querySelector(s),
  /* ---------------- رسائل ونوافذ ---------------- */
  toast(msg,kind,ms){const t=document.createElement("div");t.className="toast "+(kind||"ok");t.setAttribute("role","status");t.textContent=msg;UI.$("#toasts").appendChild(t);setTimeout(()=>t.classList.add("out"),ms||3200);setTimeout(()=>t.remove(),(ms||3200)+400)},
  nudge(msg,btn,act,ms){const t=document.createElement("div");t.className="toast warn nudge";t.setAttribute("role","status");
    const s=document.createElement("span");s.textContent=msg;const b=document.createElement("button");b.className="btn sm";b.textContent=btn;b.setAttribute("data-a",act);
    t.appendChild(s);t.appendChild(b);UI.$("#toasts").appendChild(t);setTimeout(()=>t.classList.add("out"),ms||14000);setTimeout(()=>t.remove(),(ms||14000)+400)},
  isStandalone(){try{return (window.matchMedia&&matchMedia("(display-mode: standalone)").matches)||navigator.standalone===true}catch(e){return false}},
  isIOS(){return /iphone|ipad|ipod/i.test(navigator.userAgent)||(navigator.platform==="MacIntel"&&navigator.maxTouchPoints>1)},
  modal({title,body,buttons,wide}){return new Promise(res=>{const m=UI.$("#modal");
    m.innerHTML='<div class="mbox'+(wide?" wide":"")+'" role="dialog" aria-modal="true" aria-labelledby="mTitle"><h2 id="mTitle">'+E(title||"")+'</h2><div class="mbody">'+(body||"")+'</div><div class="mbtns">'+(buttons||[{v:true,t:"تم"}]).map((b,i)=>'<button type="button" class="btn '+(b.cls||(i?"ghost":""))+'" data-mv="'+i+'">'+E(b.t)+'</button>').join("")+'</div></div>';
    if(UI._mdone)UI._mdone(null); /* نافذة واحدة في كل مرة — أي نافذة سابقة بتتقفل بشكل سليم */
    m.hidden=false;m.onclick=null;let closed=false;
    const done=v=>{if(closed)return;closed=true;if(UI._mdone===done)UI._mdone=null;m.hidden=true;m.innerHTML="";document.removeEventListener("keydown",esc,true);res(v)};UI._mdone=done;
    const esc=e=>{if(e.key==="Escape"){e.preventDefault();done(null)}};document.addEventListener("keydown",esc,true);
    /* قيم الحقول بتتقري قبل ما النافذة تتقفل (UI.ask / UI.typed) */
    m.querySelectorAll("[data-mv]").forEach(b=>b.onclick=()=>{UI.mvals={};m.querySelectorAll("input[id],textarea[id],select[id]").forEach(i=>UI.mvals[i.id]=i.value);const bt=(buttons||[{v:true}])[+b.dataset.mv];done(bt.v===undefined?bt.t:bt.v)});
    const f=m.querySelector("input,textarea,select")||m.querySelector(".btn");if(f)f.focus()})},
  closeModal(){if(UI._mdone)UI._mdone(null)},
  confirm(msg,ok,cancel){return UI.modal({title:"تأكيد",body:'<p class="pre">'+E(msg)+'</p>',buttons:[{v:true,t:ok||"نعم"},{v:false,t:cancel||"إلغاء"}]})},
  async ask(title,label,val){const v=await UI.modal({title,body:'<label class="f">'+E(label)+'<input id="mIn" type="text" value="'+E(val||"")+'"></label>',buttons:[{v:"ok",t:"حفظ"},{v:null,t:"إلغاء"}]});return v==="ok"?(UI.mvals||{}).mIn:null},
  password(msg,retry){return new Promise(res=>{const m=UI.$("#modal");
    m.innerHTML='<div class="mbox" role="dialog" aria-modal="true"><h2>🔒 كلمة السر</h2><p class="pre">'+E(msg)+'</p>'+(retry?'<p class="err">كلمة السر غير صحيحة — حاول تاني.</p>':'')+'<input id="pwIn" type="password" class="pw" autocomplete="off"><div class="mbtns"><button class="btn" id="pwOk">فتح</button><button class="btn ghost" id="pwNo">إلغاء</button></div></div>';
    m.hidden=false;const i=m.querySelector("#pwIn");i.focus();const done=v=>{m.hidden=true;m.innerHTML="";res(v)};
    m.querySelector("#pwOk").onclick=()=>done(i.value);m.querySelector("#pwNo").onclick=()=>done(null);i.onkeydown=e=>{if(e.key==="Enter")done(i.value)}})},
  saveState(kind,text){const p=UI.$("#saveState");if(!p)return;clearTimeout(UI._ssT);if(!kind){p.hidden=true;return}p.hidden=false;p.className="pill "+kind;p.textContent=text;
    if(kind==="saved")UI._ssT=setTimeout(()=>{if(!UI.form)p.hidden=true},5000)},
  /* ---------------- التنقل ---------------- */
  go(h){if(location.hash===h)UI.render();else location.hash=h},
  parse(){const h=(location.hash||"#/").slice(1).split("?")[0];const parts=h.split("/").filter(Boolean).map(decodeURIComponent);return {name:parts[0]||"home",params:parts.slice(1)}},
  async render(){
    const {name,params}=UI.parse();UI.route=name;UI.params=params;
    if(UI.form)UI.leaveForm(); /* أي تنقل = حفظ مسودة النموذج الحالي فوراً */
    document.querySelectorAll("#nav a").forEach(a=>a.classList.toggle("on",a.dataset.r===({child:"home",session:"home",plan:"home",childform:"home",import:"more",backup:"more",trash:"more",settings:"more",about:"more",pair:"more",master:"more",dups:"more"}[name]||name)));
    const v=UI.$("#view");v.setAttribute("aria-busy","true");
    try{const fn=Views[name]||Views.home;await fn(v,params)}catch(e){console.error(e);v.innerHTML='<div class="card"><h2>حصل خطأ</h2><p class="pre">'+E(e.message||e)+'</p><a class="btn" href="#/">الرئيسية</a></div>'}
    v.removeAttribute("aria-busy");UI.banner();if(!UI.keepScroll)window.scrollTo(0,0);UI.keepScroll=false;
  },
  /* ---------------- عناصر مشتركة ---------------- */
  avatar(c,size){const s=size||48;if(c&&c.photo)return '<img class="av" style="width:'+s+'px;height:'+s+'px" src="'+E(c.photo)+'" alt="">';
    const n=String(c&&c.name||"؟").trim(),ini=n.split(/\s+/).slice(0,2).map(x=>x[0]).join(" ");let h=0;for(const ch of n)h=(h*31+ch.charCodeAt(0))%360;
    return '<span class="av ini" style="width:'+s+'px;height:'+s+'px;background:hsl('+h+',45%,88%);color:hsl('+h+',45%,28%)" aria-hidden="true">'+E(ini)+'</span>'},
  respChip(v,D){if(typeof v!=="number")return '<span class="rc rx">—</span>';const r=D.response.find(x=>x.v===v);return '<span class="rc r'+v+'">'+E(r?r.s+" "+r.t:v)+'</span>'},
  pctChip(v,max){if(v==null)return '<span class="muted">—</span>';const p=Math.round(v/max*100);return '<span class="pct" style="--p:'+p+'%">'+p+'%</span>'},
  /* (1.4.0) أيام الأسبوع بترتيب مصر (السبت الأول) — القيمة = getDay() */
  WEEK:[[6,"السبت"],[0,"الأحد"],[1,"الاتنين"],[2,"التلات"],[3,"الأربع"],[4,"الخميس"],[5,"الجمعة"]],
  todayKids(){const wd=new Date().getDay();return Repo.childList().filter(c=>c.schedule&&(c.schedule.days||[]).includes(wd)).sort((a,b)=>String(a.schedule.time||"99").localeCompare(String(b.schedule.time||"99")))},
  trendG(g){return g.insufficient?'<span class="tr na" title="بيانات غير كافية للحكم على الاتجاه">بيانات غير كافية</span>':UI.trend(g.trend)},
  trend(t){if(t==null)return "";if(t>0.15)return '<span class="tr up" title="تحسن">▲</span>';if(t<-0.15)return '<span class="tr dn" title="تراجع">▼</span>';return '<span class="tr eq" title="ثابت">●</span>'},
  /* content:// على الموبايل ملف برضه، و isSecureContext بيبقى true للملف */
  fromFile(protocol=location.protocol){return protocol!=="http:"&&protocol!=="https:"},
  async banner(){
    const el=UI.$("#banner");if(!el)return;const b=Meta.get("backup",{}),st=Meta.settings(),has=Repo.children.size>0;
    let h=(UI.route==="home"||!Views[UI.route])&&UI.fromFile()?'<div class="bn warn" id="fromFile"><span>⚠️ البرنامج مفتوح من ملف. افتحه كل مرة من نفس الملف ومن نفس المكان، علشان ممكن اللي سجّلته ما يظهرش لو فتحته بطريقة تانية. وخد نسخة احتياطية بانتظام.</span></div>':"";
    const ext=b.lastExternalAt?Date.parse(b.lastExternalAt):0,days=ext?Math.floor((Date.now()-ext)/864e5):null,hrs=ext?Math.floor((Date.now()-ext)/36e5):null;
    const busy=UI.route==="backup"||(UI.route==="session"&&(UI.params[0]==="new"||UI.params[0]==="edit"))||UI.route==="plan";
    const share=Backup.canShareFiles(),btn=share?"📤 مشاركة نسخة":"نسخة الآن",chg=b.changesSinceExternal||0;
    const hold=typeof Sync!=="undefined"&&Sync.on()&&!Sync.ready, /* (C3.1 r4) التذكير بيستنى أول تحميل بعد الفتح */cloud=typeof Sync!=="undefined"&&Sync.healthy(), /* (C3.1 r3) زي تذكير ما بعد الحفظ: مفيش خطأ ومفيش جلسة مرفوضة أو محتاجة تأكيد أو عليها نسخة تانية */rDays=cloud?Math.max(7,st.reminderDays):st.reminderDays,rChg=cloud?Math.max(50,st.reminderChanges):st.reminderChanges;
    if(has&&!busy&&!hold){
      if(days===null)h+=cloud?'<div class="bn"><span>☁️ الجلسات بتتحفظ عند المشرف أول بأول. ويُفضّل كمان نسخة كاملة للجهاز (الأطفال والخطط والجلسات) مرة في الأسبوع.</span><button class="btn sm ghost" data-a="backupNow">'+btn+'</button></div>'
        :'<div class="bn bad"><span>🛡️ لسه ما اتعملتش نسخة احتياطية خارجية. لو بيانات المتصفح اتمسحت، كل التسجيلات بتضيع.</span><button class="btn sm" data-a="backupNow">'+btn+'</button></div>';
      else if(days>=rDays||chg>=rChg)h+='<div class="bn warn"><span>🛡️ آخر نسخة خارجية '+(days>=1?"من "+days+" يوم":"النهارده")+(chg?" ("+chg+" تغيير بعدها)":"")+'. النسخة الخارجية هي الحماية الوحيدة لو بيانات المتصفح اتمسحت أو الجهاز اتلف.</span><button class="btn sm" data-a="backupNow">'+btn+'</button></div>';
      else h+='<div class="bn ok"><span>🟢 آخر نسخة خارجية: '+(hrs<1?"من أقل من ساعة":hrs<24?"من "+hrs+" ساعة":"من "+days+" يوم")+(chg?" ("+chg+" تغيير بعدها)":" — مفيش تغييرات بعدها")+'</span><button class="btn sm ghost" data-a="backupNow">'+(share?"📤 مشاركة":"نسخة")+'</button></div>';
    }
    if(Meta.get("backupDir",null)&&(await Backup.folderState())==="prompt")h+='<div class="bn"><span>📁 النسخ التلقائي في المجلد محتاج إذن تاني من المتصفح.</span><button class="btn sm ghost" data-a="folderPerm">السماح</button></div>';
    el.innerHTML=h},
  leaveForm(){const F=UI.form;if(F&&F._auto&&F._dirty&&!F._saving)F._auto.flush();UI.form=null;UI.saveState("")}
};

/* =====================================================================================
   الشاشات
   ===================================================================================== */
const Views={};

/* ---------------- الرئيسية ---------------- */
Views.home=async(v)=>{
  const kids=Repo.childList(),today=U.today(),q=UI.homeQ||"";
  const todayN=(await Repo.sessions({date:today})).length,drafts=await Repo.drafts();
  let h='<section class="hero"><div class="hero-t"><h1>الأطفال</h1><p>'+kids.length+' طفل · اليوم '+U.fmtDay(today)+'</p></div>'
   +'<div class="hero-a"><a class="btn" href="#/import">📥 استيراد الخطط</a><a class="btn ghost" href="#/childform/new">＋ طفل جديد</a></div></section>'
   +'<a class="today" href="#/day/'+today+'"><b>'+todayN+'</b> جلسة مسجلة اليوم <span>عرض اليوم ←</span></a>'+Views._todayList(today)
   +'<div id="syncLine">'+(typeof Sync!=="undefined"?Sync.line():"")+'</div>';
  if(!UI.isStandalone()&&!Meta.get("installDismissed",false)&&!UI.fromFile()){
    const ios=UI.isIOS();
    h+='<div class="card install"><h2>📲 ثبّت التطبيق قبل أول تسجيل</h2><p class="muted">التثبيت على الشاشة الرئيسية بيحمي البيانات'+(ios?' من مسح Safari بعد 7 أيام من عدم الاستخدام':'')+' وبيخلّي التطبيق يفتح بنقرة. <b>مهم:</b> '+(ios?'على iPhone النسخة المثبّتة ليها مخزن منفصل عن Safari — ثبّت التطبيق <b>الأول</b> ثم استورد الخطط، وأي بيانات اتدخلت في Safari قبل التثبيت لازم تتنقل بنسخة احتياطية.':'ثبّته قبل ما تدخل بيانات، ومتفتحوش بعد كده من متصفح تاني.')+'</p>'
     +'<ol class="steps">'+(ios?'<li>افتح الرابط في <b>Safari</b>.</li><li>اضغط زر <b>المشاركة</b> ⬆️ ثم <b>إضافة إلى الشاشة الرئيسية</b>.</li><li>افتح التطبيق من الأيقونة الجديدة.</li>':'<li>افتح الرابط في <b>Chrome</b>.</li><li>اضغط ⋮ ثم <b>تثبيت التطبيق</b> (أو <b>إضافة إلى الشاشة الرئيسية</b>).</li><li>افتح التطبيق من الأيقونة الجديدة.</li>')+'</ol>'
     +(window.isSecureContext?'':'<p class="muted">⚠️ الصفحة مفتوحة من ملف مش من رابط https، فالتثبيت والمشاركة المباشرة مش هيشتغلوا. اطلب الرابط من المشرف.</p>')
     +'<div class="row"><button class="btn" data-a="dismissInstall">تمام، ثبّته</button><button class="btn ghost" data-a="dismissInstall">بعدين</button></div></div>';
  }
  if(drafts.length)h+='<div class="card drafts"><h2>📝 لم يُحفظ بعد ('+drafts.length+')</h2>'+drafts.map(d=>{const c=Repo.children.get(d.childId);
    const href=d.kind==="plan"?"#/plan/"+encodeURIComponent(d.childId):"#/session/"+(d.mode==="edit"?"edit/"+encodeURIComponent(d.id):"new/"+encodeURIComponent(d.childId));
    return '<div class="dr"><span>'+E(c?c.name:"طفل")+' — '+(d.kind==="plan"?"تعديل الخطة العلاجية":(d.mode==="edit"?"تعديل جلسة ":"جلسة ")+E(U.fmtDate(d.date)))+' <small class="muted">(آخر تعديل '+E(U.fmtDT(d._upd))+')</small></span><a class="btn sm" href="'+href+'">استكمال</a></div>'}).join("")+'</div>';
  if(!kids.length){h+='<div class="card empty"><div class="em-ico">🗂️</div><h2>ابدأ بإضافة الأطفال وخططهم</h2><p>استورد الخطط من تطبيق التقييم (ملف <b dir="ltr">.arplan</b>) أو من ملف خارجي، أو أضف طفل وخطته يدوياً.</p><div class="row c"><a class="btn" href="#/import">📥 استيراد الخطط</a><a class="btn ghost" href="#/childform/new">＋ طفل جديد</a></div></div>';v.innerHTML=h;return}
  h+='<div class="search"><input id="homeQ" type="search" placeholder="🔎 بحث سريع باسم الطفل" value="'+E(q)+'" aria-label="بحث باسم الطفل" autocomplete="off"></div><div class="kids" id="kids"></div>';
  v.innerHTML=h;
  const isDone=c=>(Repo.stats.get(c.id)||{}).last===today;
  const sim=Dups.similarIds(); /* 1.3.0 (ت-هـ): رقم الملف المختصر بيظهر جنب الأسماء المتشابهة بس */
  const draw=()=>{const q=(UI.homeQ||"").trim(),nq=U.nameKey(q),cq=q.toUpperCase().replace(/[^A-Z0-9]/g,""),code=c=>U.shortCode(c.id).replace(/[^A-Z0-9]/g,"");
    /* 1.3.0 (ت-أ): البحث بمفتاح الاسم (أي كتابة) أو برقم الملف */
    const list=kids.filter(c=>!q||nq&&U.nameKey(c.name).includes(nq)||cq.length>=2&&code(c).includes(cq)).sort((a,b)=>isDone(a)-isDone(b)); /* اللي لسه ما اتسجلتلوش جلسة النهارده الأول */
    const nDone=list.filter(isDone).length,jsv=UI.justSaved;UI.justSaved=null;
    UI.$("#kids").innerHTML=list.map((c,i)=>{const s=Repo.stats.get(c.id)||{count:0,last:""},ap=Repo.activePlan.get(c.id),done=s.last===today;
      return (done&&nDone&&nDone<list.length&&(i===0||!isDone(list[i-1]))?'<p class="kdiv">✓ اتسجلت جلساتهم النهارده ('+nDone+')</p>':'')+'<div class="kid'+(done?" done":"")+(c.id===jsv?" just":"")+'"><a class="kid-main" href="#/child/'+encodeURIComponent(c.id)+'">'+UI.avatar(c,52)+'<span class="kid-t"><b>'+E(c.name)+(sim.has(c.id)?' <small class="kcode" dir="ltr" style="font-weight:600;white-space:nowrap">'+E(U.shortCode(c.id))+'</small>':'')+'</b><small>'+E([U.age(c.dob),c.label].filter(Boolean).join(" · ")||"—")+'</small>'
        +'<span class="kid-m"><span>🗓️ '+E(U.rel(s.last))+'</span><span>📊 '+s.count+' جلسة</span>'+(ap?'<span class="tag">خطة v'+E(ap.rec.localRev)+'</span>':'<span class="tag warn">بدون خطة</span>')+'</span></span></a>'
        +'<a class="btn add" href="#/session/new/'+encodeURIComponent(c.id)+'" aria-label="جلسة جديدة لـ '+E(c.name)+'">'+(done?"✓ ":"＋ ")+'جلسة</a></div>'}).join("")||'<p class="muted c">مفيش نتائج.</p>'};
  draw();const qi=UI.$("#homeQ");qi.oninput=()=>{UI.homeQ=qi.value;draw()};
};

/* ---------------- ملف الطفل ---------------- */
/* (1.4.0) قائمة أطفال اليوم حسب أيام الجلسات، والطفل اللي بعده بعد الحفظ */
Views._todayList=today=>{const list=UI.todayKids(),isDone=c=>(Repo.stats.get(c.id)||{}).last===today,left=list.filter(c=>!isDone(c));
  if(!list.length)return Repo.children.size?'<p class="muted small c">علشان تظهر «أطفال النهارده»، حدد أيام الجلسات في بيانات كل طفل.</p>':'';
  const next=left.length&&(left.length<list.length||UI.justSaved)?left[0]:null; /* بعد أول جلسة في اليوم: زرار مباشر للطفل اللي بعده */
  return (next?'<a class="btn big next-kid" href="#/session/new/'+encodeURIComponent(next.id)+'">➡️ الطفل اللي بعده: <b>'+E(next.name)+'</b>'+(next.schedule.time?' · '+E(next.schedule.time):'')+'</a>':'')
   +'<div class="card today-list"><h2>📋 أطفال النهارده ('+(list.length-left.length)+' / '+list.length+')</h2>'+list.map(c=>{const d=isDone(c);
     return '<div class="tk'+(d?" done":"")+'"><a href="#/child/'+encodeURIComponent(c.id)+'"><b>'+E(c.name)+'</b>'+(c.schedule.time?' <small class="muted">'+E(c.schedule.time)+'</small>':'')+'</a>'
      +(d?'<span class="okc">✓ اتسجلت</span>':'<a class="btn sm" href="#/session/new/'+encodeURIComponent(c.id)+'">＋ جلسة</a>')+'</div>'}).join("")+'</div>'};
Views.child=async(v,[id,tab])=>{
  const c=Repo.children.get(id);if(!c){v.innerHTML='<div class="card"><p>الطفل غير موجود (ممكن يكون في سلة المحذوفات).</p><a class="btn" href="#/">رجوع</a></div>';return}
  if(!tab)return ChildFile.page(v,c);
  const ap=Repo.activePlan.get(id),plan=ap?ap.plan:null,D=Domains.of(plan);
  const ss=await Repo.sessions({childId:id}),ix=await Ident.ensure(id),P=Progress.summary(ss,plan,ix);
  let h='<a class="back kf-back" href="#/child/'+encodeURIComponent(id)+'">→ ملف الطفل</a><section class="ch-head card">'+UI.avatar(c,72)+'<div class="ch-t"><h1>'+E(c.name)+(Dups.similarIds().has(id)?' <small class="kcode muted" dir="ltr" style="font-size:.55em;white-space:nowrap">'+E(U.shortCode(id))+'</small>':'')+'</h1><p>'+E([U.age(c.dob),c.dob?U.fmtDate(c.dob):"",c.sex==="f"?"أنثى":c.sex==="m"?"ذكر":"",c.label].filter(Boolean).join(" · "))+'</p>'
   +'<div class="chips-s"><span class="tag">'+ss.length+' جلسة</span><span class="tag">آخر جلسة: '+E(U.rel(P.last))+'</span>'+(plan?'<span class="tag">'+E(D.label)+' · خطة v'+E(ap.rec.localRev)+'</span>':'<span class="tag warn">بدون خطة</span>')+'</div></div>'
   +'<div class="ch-a"><a class="btn big" href="#/session/new/'+encodeURIComponent(id)+'">＋ جلسة جديدة</a><a class="btn ghost" href="#/childform/edit/'+encodeURIComponent(id)+'">✏️ البيانات</a><button class="btn ghost" data-a="reportsMenu" data-id="'+E(id)+'">📄 التقارير</button></div></section>'
   +'<div class="seg" role="tablist">'+[["plan","الخطة العلاجية"],["sessions","سجل الجلسات ("+ss.length+")"],["progress","التقدم"]].map(([k,t])=>'<a role="tab" class="'+(tab===k?"on":"")+'" href="#/child/'+encodeURIComponent(id)+'/'+k+'">'+t+'</a>').join("")+'</div>';
  if(tab==="plan")h+=await Views._plan(c,ap);
  else if(tab==="sessions")h+=Views._sessList(c,ss,plan,D);
  else h+=Views._progress(c,ss,plan,D,P);
  v.innerHTML=h;
  if(tab==="sessions")Views._sessFilters(c,ss,plan,D);
};
Views._plan=async(c,ap)=>{
  const versions=await Repo.planVersions(c.id),inbox=versions.filter(x=>x.rec.status==="inbox");
  if(!ap)return '<div class="card empty"><div class="em-ico">🗂️</div><h2>مفيش خطة علاجية لـ '+E(c.name)+'</h2><p>استورد الخطة من تطبيق التقييم، أو أنشئها هنا يدوياً.</p><div class="row c"><a class="btn" href="#/plan/'+encodeURIComponent(c.id)+'">✏️ إنشاء خطة يدوياً</a><a class="btn ghost" href="#/import">📥 استيراد الخطط</a></div>'
    +(inbox.length?'<p class="muted">فيه '+inbox.length+' خطة واردة لم تُفعّل — محتواها تحت.</p>'+Views._versions(versions,true):'')+'</div>';
  const p=ap.plan,D=Domains.of(p),cur=UTP.currentPhase(p);
  const src=p.source||{},srcT=src.type==="ar-assessment"?"AR Sensory Assessment"+(src.center&&src.center.name?" — "+src.center.name:""):src.type==="manual"?"إدخال يدوي":src.type==="external-csv"?"ملف CSV":"ملف خارجي";
  let h='<div class="card plan"><div class="plan-h"><div><h2>'+E(p.title)+'</h2><p class="muted">'+E(D.label)+' · الإصدار المحلي v'+E(ap.rec.localRev)+(p.version?' · إصدار المصدر '+E(p.version):'')+' · المصدر: '+E(srcT)+' · '+E(U.fmtDate(p.updatedAt))+'</p></div>'
   +'<div class="row"><a class="btn ghost sm" href="#/plan/'+encodeURIComponent(c.id)+'">✏️ تعديل الخطة</a></div></div>';
  if(inbox.length)h+='<div class="bn"><span>📥 فيه '+inbox.length+' إصدار وارد للخطة لم يُفعّل.</span><button class="btn sm" data-a="showVersions">مراجعة</button></div>';
  if(p.assessment){const a=p.assessment;h+='<details class="sec"><summary>📋 نتائج التقييم المعتمدة'+(a.date?' — '+E(U.fmtDate(a.date)):"")+'</summary>'+(a.summary?'<p>'+E(a.summary)+'</p>':'')
    +(a.needs&&a.needs.length?'<p><b>جوانب تحتاج تدخل:</b> '+a.needs.map(E).join("، ")+'</p>':'')+(a.strengths&&a.strengths.length?'<p><b>جوانب قوة:</b> '+a.strengths.map(E).join("، ")+'</p>':'')
    +(a.results&&a.results.length?'<div class="tw"><table class="t"><tr><th>الحاسة</th><th>فرط</th><th>نقص</th><th>النسبة</th><th>الشدة</th></tr>'+a.results.map(r=>'<tr><td>'+E(r.label)+'</td><td>'+E(r.hyper)+'</td><td>'+E(r.hypo)+'</td><td>'+E(r.percent)+'%</td><td><span class="sev s-'+E(r.severity)+'">'+E(r.severityLabel||r.severity)+'</span></td></tr>').join("")+'</table></div>':'')+'</details>'}
  const gl=p.goals.filter(g=>g.term==="long"),gs=p.goals.filter(g=>g.term!=="long");
  h+='<details class="sec" open><summary>🎯 الأهداف العلاجية ('+p.goals.length+')</summary>'+(gl.length?'<h3>طويلة المدى</h3><ol>'+gl.map(g=>'<li>'+E(g.text)+'</li>').join("")+'</ol>':'')
    +(gs.length?'<h3>قصيرة المدى</h3><ol>'+gs.map(g=>'<li>'+E(g.text)+(g.baseline||g.criteria?'<small class="muted"> — '+E([g.baseline&&"خط الأساس: "+g.baseline,g.criteria&&"معيار النجاح: "+g.criteria,g.duration&&"المدة: "+g.duration].filter(Boolean).join(" · "))+'</small>':'')+'</li>').join("")+'</ol>':'')+(!p.goals.length?'<p class="muted">لا توجد أهداف مسجلة.</p>':'')+'</details>';
  const phases=p.phases&&p.phases.length?p.phases:[{id:"_all",title:"الأنشطة",current:true,activityIds:p.activities.map(a=>a.id)}];
  h+='<details class="sec" open><summary>🧩 الأنشطة المقترحة'+(cur?' — المرحلة الحالية: '+E(cur.title):'')+'</summary>'+phases.map(ph=>{const acts=UTP.phaseActivities(p,ph.id==="_all"?null:ph);if(!acts.length&&!ph.current)return "";
    return '<div class="phase'+(ph.current?" cur":"")+'"><h3>'+(ph.order?E(ph.order)+" · ":"")+E(ph.title)+(ph.current?' <span class="tag">الحالية</span>':'')+'</h3>'+(acts.length?'<ul class="acts">'+acts.map(a=>'<li>'+(a.ref&&a.ref.id!=null?'<span class="num">'+E(typeof a.ref.id==="number"?a.ref.id:"★")+'</span>':'')+E(a.title)+(a.tags&&a.tags.length?'<small class="muted"> — '+E(a.tags.join("، "))+'</small>':'')+'</li>').join("")+'</ul>':'<p class="muted">لا توجد أنشطة.</p>')+'</div>'}).join("")+'</details>';
  if(p.schedule&&(p.schedule.sessionsPerWeek||p.schedule.sessionMinutes))h+='<p class="muted">⏱️ '+[p.schedule.sessionsPerWeek?p.schedule.sessionsPerWeek+" جلسات أسبوعياً":"",p.schedule.sessionMinutes?"مدة الجلسة "+p.schedule.sessionMinutes+" دقيقة":""].filter(Boolean).join(" · ")+(p.specialist&&p.specialist.name?' · الأخصائي: '+E(p.specialist.name):'')+'</p>';
  if(p.recommendations.length)h+='<details class="sec"><summary>🏠 التوصيات ('+p.recommendations.length+')</summary><ol>'+p.recommendations.map(r=>'<li>'+E(r.text)+'</li>').join("")+'</ol></details>';
  if(p.notes)h+='<details class="sec"><summary>📝 ملاحظات الخطة</summary><p class="pre">'+E(p.notes)+'</p></details>';
  h+=Views._versions(versions)+'</div>';return h;
};
Views._versions=(versions,openInbox)=>{if(!versions.length)return "";const st={active:"مفعّلة",superseded:"إصدار سابق",inbox:"واردة — لم تُفعّل"};
  return '<details class="sec" id="versions"'+(openInbox?' open':'')+'><summary>🕘 إصدارات الخطة ('+versions.length+') — الجلسات السابقة محفوظة دائماً</summary><div class="vers">'+versions.map(x=>{const p=x.plan,s=p.importedFrom||p.source||{};
    return '<div class="ver"><span><b>v'+E(x.rec.localRev)+'</b> · '+E(st[x.rec.status]||x.rec.status)+' · '+E(U.fmtDT(p.receivedAt||x.rec.createdAt))+' · '+E(s.file||s.type||"")+(p.version?' · المصدر v'+E(p.version):'')+'</span>'
      +(x.rec.status!=="active"?'<button class="btn sm ghost" data-a="activatePlan" data-id="'+E(x.rec.id)+'">تفعيل هذا الإصدار</button>':'<span class="tag">الحالية</span>')+'</div>'
      +(x.rec.status!=="active"?Views._verBody(x,openInbox):'')}).join("")+'</div></details>'};
/* 1.3.0 (القرار 6 و7): محتوى أي إصدار مش مفعّل يتقري من غير ما يتفعّل — الأهداف والأنشطة والتوصيات (قراءة بس) */
Views._verBody=(x,openInbox)=>{const p=x.plan,g=UTP.arr(p.goals),a=UTP.arr(p.activities),r=UTP.arr(p.recommendations);
  const L=(t,xs,f)=>xs.length?'<p><b>'+t+' ('+xs.length+')</b></p><ol>'+xs.map(f).join("")+'</ol>':'';
  return '<details class="ver-c'+(x.rec.status==="inbox"?' inbox':'')+'"'+(openInbox&&x.rec.status==="inbox"?' open':'')+' style="margin:2px 0 10px;padding:6px 10px;border:1px dashed var(--line,#ccd);border-radius:10px"><summary>عرض محتوى الإصدار <bdi dir="ltr">v'+E(x.rec.localRev)+'</bdi> — '+g.length+' هدف · '+a.length+' نشاط · '+r.length+' توصية</summary>'
    +(L("🎯 الأهداف",g,y=>'<li>'+E(y.text)+(y.term==="long"?' <small class="muted">— طويل المدى</small>':'')+'</li>')
     +L("🧩 الأنشطة",a,y=>'<li>'+E(y.title)+(y.tags&&y.tags.length?' <small class="muted">— '+E(y.tags.join("، "))+'</small>':'')+'</li>')
     +L("🏠 التوصيات",r,y=>'<li>'+E(y.text)+'</li>')||'<p class="muted">الإصدار ده فاضي.</p>')
    +(!a.length?'<p class="muted small">⚠️ مفيهوش أنشطة — لو اتفعّل، الجلسات الجاية هتبقى من غير أنشطة لحد ما تفعّل إصدار تاني.</p>':'')+'</details>'};
/* full (صفحة الطفل): كلمة الحضور وأسماء التمارين لو حضر، أو الملاحظات */
Views._sessCard=(s,D,child,full)=>{const avg=Progress.sessionAvg(s),done=full&&s.attendance==="present"?(s.activities||[]).map(a=>a.title).filter(Boolean).join("، "):"";
  return '<a class="sess'+(s.attendance!=="present"?" abs":"")+'" href="#/session/view/'+encodeURIComponent(s.id)+'"><span class="sd"><b>'+E(U.fmtDay(s.date))+'</b><small>'+E([s.time,s.durationMin?s.durationMin+" د":""].filter(Boolean).join(" · "))+'</small></span>'
    +'<span class="sb">'+(child?'<b>'+E(child.name)+'</b> ':'')+(s.attendance==="present"?(full?'<span><span class="tag ok">حضر</span> ':'')+(s.activities||[]).length+' نشاط'+(s.goals&&s.goals.length?' · '+s.goals.length+' هدف':'')+(full?'</span>':''):'<span class="tag warn">'+(s.attendance==="absent"?"غياب":"اعتذار")+'</span>')
    +(s.source&&s.source.type==="ar-assessment-legacy"?' <span class="tag">من التطبيق الأول</span>':'')+(s.conflictOf?' <span class="tag warn">نسخة متعارضة</span>':'')+(s.flag?' <span class="tag warn">🚩 للمشرف</span>':'')+(s.by?' <span class="tag who">✍️ '+E(s.by.name)+'</span>':'')+(s.reviewedBy?' <span class="tag ok">✓ اتراجعت</span>':'')+'<small>'+E(done||String(s.notes||s.behavior||"").slice(0,90))+'</small></span>'
    +'<span class="sa">'+(avg!=null?UI.pctChip(avg,D.response.length-1):'')+(typeof Sync!=="undefined"?Sync.badge(s):'')+'</span></a>'};
Views._sessList=(c,ss,plan,D)=>{
  const goals=plan?plan.goals:[];
  return '<div class="card"><div class="filters"><label class="f">من<input type="date" id="sfFrom"></label><label class="f">إلى<input type="date" id="sfTo"></label>'
   +(goals.length?'<label class="f">الهدف<select id="sfGoal"><option value="">كل الأهداف</option>'+goals.map(g=>'<option value="'+E(g.id)+'">'+E(g.text.slice(0,60))+'</option>').join("")+'</select></label>':'')+'</div><div id="sfList"></div></div>'};
Views._sessFilters=(c,ss,plan,D)=>{const draw=()=>{const f=(UI.$("#sfFrom")||{}).value,t=(UI.$("#sfTo")||{}).value,g=(UI.$("#sfGoal")||{}).value;
    const list=ss.filter(s=>(!f||s.date>=f)&&(!t||s.date<=t)&&(!g||(s.goals||[]).includes(g)||(s.activities||[]).some(a=>a.goalId===g)));
    UI.$("#sfList").innerHTML=(list.length?list.map(s=>Views._sessCard(s,D)).join(""):'<p class="muted c">مفيش جلسات'+(ss.length?" مطابقة للفلتر":" مسجلة لسه")+'.</p>')};
  ["#sfFrom","#sfTo","#sfGoal"].forEach(s=>{const e=UI.$(s);if(e)e.onchange=draw});draw()};
Views._progress=(c,ss,plan,D,P)=>{
  const mx=D.response.length-1,month=U.today().slice(0,7),inMonth=ss.filter(s=>U.ymOf(s.date)===month).length;
  const chrono=ss.filter(s=>s.attendance==="present"&&Progress.counts(s)).sort((a,b)=>(a.date+(a.time||"")).localeCompare(b.date+(b.time||""))).slice(-24);
  const pts=chrono.map(s=>Progress.sessionAvg(s)).map(x=>x==null?null:x/mx);
  let spark="";if(pts.filter(x=>x!=null).length>1){const W=560,H=90,n=pts.length;const xy=pts.map((y,i)=>y==null?null:[10+i*(W-20)/Math.max(1,n-1),H-8-y*(H-16)]).filter(Boolean);
    spark='<svg class="spark" viewBox="0 0 '+W+' '+H+'" role="img" aria-label="متوسط الاستجابة لآخر الجلسات"><line x1="10" x2="'+(W-10)+'" y1="'+(H-8)+'" y2="'+(H-8)+'" class="ax"/><polyline points="'+xy.map(p=>p.join(",")).join(" ")+'" class="ln"/>'+xy.map(p=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="3.2" class="dt"/>').join("")+'</svg>'}
  return '<div class="kpis"><div class="kpi"><b>'+P.total+'</b><span>إجمالي الجلسات</span></div><div class="kpi"><b>'+inMonth+'</b><span>جلسات هذا الشهر</span></div><div class="kpi"><b>'+(P.attendance==null?"—":P.attendance+"%")+'</b><span>نسبة الحضور</span></div>'
   +'<div class="kpi"><b>'+(P.recentAvg==null?"—":Math.round(P.recentAvg/mx*100)+"%")+'</b><span>متوسط كل الاستجابات (آخر 5 جلسات)</span></div>'
   +'<div class="kpi"><b>'+P.goalsTrend+' / '+P.goals.length+'</b><span>أهداف بياناتها كافية للاتجاه</span></div></div>'
   +(spark?'<div class="card"><h2>📈 متوسط كل الاستجابات في آخر الجلسات</h2>'+spark+'<p class="muted small">وصف للجلسات بس، وبيخلط أهداف مختلفة. تقدم كل هدف في الجدول اللي تحت.</p></div>':'')
   +(P.goals.length?'<div class="card"><h2>🎯 تقدم الأهداف</h2><div class="tw"><table class="t stack"><thead><tr><th>الهدف</th><th>جلسات فيها بيانات للهدف</th><th>المتوسط</th><th>الاتجاه</th><th>آخر بيانات</th></tr></thead><tbody>'+P.goals.map(g=>'<tr><td class="lead">'+E(g.goal.text)+'</td><td data-l="جلسات فيها بيانات">'+g.count+(g.worked>g.count?' <small class="muted">(اتشغل عليه '+g.worked+')</small>':'')+'</td><td data-l="المتوسط">'+(g.avg==null&&g.count?'<span class="muted small">بيانات غير كافية</span>':UI.pctChip(g.avg,mx))+'</td><td data-l="الاتجاه">'+UI.trendG(g)+'</td><td data-l="آخر بيانات">'+E(g.last?U.fmtDate(g.last):"—")+'</td></tr>').join("")+'</tbody></table></div><p class="muted">تقدم كل هدف من استجابات الأنشطة المربوطة بيه بس. الاتجاه محتاج '+Progress.MIN_TREND+' جلسات فيها بيانات للهدف في كل نص من الفترة، والمتوسط محتاج '+Progress.MIN_AVG+' جلسات على الأقل. والجلسات القديمة من التطبيق الأول مش داخلة في الحساب.</p></div>':'')
   +Views._quality(P.quality,(plan&&plan.activities.some(a=>(a.goalIds||[]).length)&&P.quality.unlinkedActs)?c.id:null)
   +(P.activities.length?'<div class="card"><h2>🧩 أكثر الأنشطة تنفيذاً</h2>'+P.activities.slice(0,10).map(a=>'<div class="bar"><span>'+E(a.title)+'</span><span class="muted">'+a.n+' مرة</span>'+UI.pctChip(a.avg,mx)+'</div>').join("")+'</div>':'')
   +(!P.total?'<p class="muted c">التقدم يظهر بعد تسجيل الجلسات.</p>':'');
};

/* (1.4.0) جودة البيانات: اللي مش داخل في حساب التقدم وسببه */
Views._quality=(q,linkFor)=>{if(!q)return "";const it=[[q.unlinkedActs,"نشاط من غير هدف محدد (مش بيتحسب لأي هدف)"],[q.noResponse,"نشاط من غير استجابة"],[q.noActivities,"جلسة حضور من غير أنشطة"],
    [q.legacy,"جلسة قديمة من التطبيق الأول (مش داخلة في التقدم)"],[q.conflicts,"جلسة اتعدّلت في مكانين ومحتاجة مراجعة"]].filter(x=>x[0]);
  return it.length?'<div class="card quality"><h2>🔎 جودة البيانات</h2><ul>'+it.map(x=>'<li><b>'+x[0]+'</b> '+E(x[1])+'</li>').join("")+'</ul>'
    +(linkFor?'<button class="btn sm ghost" data-a="linkOld" data-id="'+E(linkFor)+'">🔗 ربط أنشطة الجلسات السابقة بالأهداف (بعد معاينة)</button>':'')+'</div>':""};

/* ---------------- عرض جلسة ---------------- */
Views.session=async(v,[mode,id])=>{
  if(mode==="new"||mode==="edit")return Form.open(v,mode,id);
  const s=await Repo.session(id);if(!s){v.innerHTML='<div class="card"><p>الجلسة غير موجودة.</p><a class="btn" href="#/">رجوع</a></div>';return}
  const ix=await Ident.ensure(s.childId);
  const c=Repo.children.get(s.childId)||{name:"(طفل محذوف)"},ap=Repo.activePlan.get(s.childId),D=Domains.of(ap?ap.plan:{domain:s.domain}),goals=ap?ap.plan.goals:[];
  const hist=await Repo.history(s.id);
  let h='<div class="card"><div class="plan-h"><div><h1>جلسة '+E(c.name)+'</h1><p class="muted">'+E(U.fmtDay(s.date))+(s.time?" · "+E(s.time):"")+(s.durationMin?" · "+E(s.durationMin)+" دقيقة":"")+'</p></div>'
   +'<div class="row">'+(s._del?'<span class="tag warn">في سلة المحذوفات</span>':'<a class="btn" href="#/session/edit/'+encodeURIComponent(s.id)+'">✏️ تعديل</a><button class="btn ghost" data-a="rptSession" data-id="'+E(s.id)+'">📄 تقرير الجلسة</button><button class="btn ghost danger" data-a="delSession" data-id="'+E(s.id)+'">🗑️ حذف</button>')+'</div></div>'
   +(typeof Sync!=="undefined"&&Sync.on()?'<p class="syncs" data-syncs="'+E(s.id)+'" data-rev="'+E(s._rev)+'"></p>':'')
   +Views._sessDetail(s,D,goals,ix)+'</div>'
   +'<div class="card"><h2>🕘 سجل التعديلات ('+hist.length+')</h2>'+hist.map(x=>'<div class="hist"><b>'+E({create:"إنشاء",update:"تعديل",delete:"حذف",restore:"استعادة",import:"استيراد",purge:"حذف نهائي"}[x.action]||x.action)+'</b> · '+E(U.fmtDT(x.at))+(x.rev?' · rev '+E(x.rev):'')+(x.before&&x.after?'<small class="muted"> — '+E(Views._diff(x.before,x.after))+'</small>':'')+(x.by?'<small> · '+E(x.by.name)+'</small>':'')+(x.note?'<small class="muted"> — '+E(x.note)+'</small>':'')+'</div>').join("")
   +'<p class="muted">أنشئت '+E(U.fmtDT(s.createdAt))+' · آخر تعديل '+E(U.fmtDT(s.updatedAt))+' · المعرف <code dir="ltr">'+E(s.id)+'</code></p></div>';
  /* (1.4.0) مين سجّل ومين عدّل ومين راجع */
  const au='<div class="card who"><p>✍️ سجّلها: '+(s.by?'<b>'+E(s.by.name)+'</b>'+(s.by.claimedAt?' <small class="muted">(اتنسبت '+E(U.fmtDT(s.by.claimedAt))+')</small>':''):'<span class="muted">مش مسجّل (جلسة قبل 1.4.0'+(s.source&&s.source.type==="ar-assessment-legacy"?'، قديمة من التطبيق الأول':'')+')</span>')+'</p>'
    +(s.editedBy?'<p>✏️ آخر تعديل: <b>'+E(s.editedBy.name)+'</b> · '+E(U.fmtDT(s.editedBy.at))+'</p>':'')
    +(s.reviewedBy?'<p>✓ راجعها: <b>'+E(s.reviewedBy.name)+'</b> · '+E(U.fmtDT(s.reviewedBy.at))+'</p>':'')
    +(Staff.isSupervisor()&&!s._del&&!(s.reviewedBy&&s.reviewedBy.id===Staff.current().id&&s.reviewedBy.at>=(s.updatedAt||""))?'<button class="btn sm" data-a="reviewSession" data-id="'+E(s.id)+'">✓ تمت المراجعة</button>':'')+'</div>';
  h=h.replace('<div class="card"><h2>🕘 سجل التعديلات',au+'<div class="card"><h2>🕘 سجل التعديلات');
  v.innerHTML=h;if(typeof Sync!=="undefined")Sync.paint();
};
/* (1.4.0) تفاصيل التمرين زي ما كانت وقت الجلسة (لقطة) */
Views._exSnap=a=>{const x=a&&a.ex;if(!x)return "";const f=Library.FIELDS.filter(k=>k!=="title"&&x[k]);if(!f.length)return "";
  return '<details class="exs"><summary>تفاصيل التمرين وقت الجلسة</summary>'+f.map(k=>'<p><b>'+E(Library.LABELS[k])+':</b> <span class="pre">'+E(x[k])+'</span></p>').join("")+(x.lib==="center"?'<p class="muted small">من مكتبة المركز · مراجعة '+E(x.rev||1)+'</p>':'<p class="muted small">من مكتبة AR الأساسية</p>')+'</details>'};
Views._diff=(a,b)=>{const L={date:"التاريخ",time:"الوقت",durationMin:"المدة",attendance:"الحضور",goals:"الأهداف",activities:"الأنشطة",behavior:"السلوك",behaviorTags:"السلوك",notes:"ملاحظات الأخصائي",difficulties:"الصعوبات",difficultyTags:"الصعوبات",next:"الجلسة القادمة",flag:"طلب رأي المشرف"};
  const ch=Object.keys(L).filter(k=>U.canon(a[k])!==U.canon(b[k])).map(k=>L[k]);return ch.length?"تغيّر: "+[...new Set(ch)].join("، "):"بدون تغيير في المحتوى"};
/* (1.4.1) عيب 3: نص الهدف في الجلسة = النص وقت الجلسة (Ident.goal)، مش النص الحالي. لو الهدف ده (نفس الهوية) صياغته في الخطة الحالية مختلفة،
   بتظهر تحته «في الخطة الحالية: …» — صياغة محايدة لأن في بيانات قبل 1.4.1 ممكن يكون نفس المعرّف اتستخدم لهدف تاني في نفس التعديل */
Views._goalCell=(s,gid,a,max,ix)=>{const r=Ident.goal(s,gid,a,ix);if(!r||!r.text)return E("هدف من خطة سابقة");const cur=r.src!=="current"?Ident.current(s,r.key,ix):null;
  return E(String(r.text).slice(0,max||80))+(cur&&Ident.T(cur.text)!==Ident.T(r.text)?'<br><small class="muted">في الخطة الحالية: '+E(String(cur.text).slice(0,max||80))+'</small>':'')};
Views._sessDetail=(s,D,goals,ix)=>{const as=D.assist;
  if(s.attendance!=="present")return '<p><span class="tag warn">'+(s.attendance==="absent"?"غياب":"اعتذار")+'</span></p>'+(s.notes?'<p class="pre">'+E(s.notes)+'</p>':'');
  return (s.flag?'<p class="bn warn"><span>🚩 الأخصائي طلب رأي المشرف في الجلسة دي.</span></p>':'')+(s.goals&&s.goals.length?'<h3>🎯 الأهداف التي تم العمل عليها</h3><ul>'+s.goals.map(g=>'<li>'+Views._goalCell(s,g,null,200,ix)+'</li>').join("")+'</ul>':'')
   +'<h3>🧩 الأنشطة ('+(s.activities||[]).length+')</h3>'+((s.activities||[]).length?'<div class="tw"><table class="t"><tr><th>النشاط</th><th>الهدف</th><th>الاستجابة</th><th>المساعدة</th><th>ملاحظة</th></tr>'+s.activities.map(a=>'<tr><td>'+E(a.title)+(a.mode?' <small class="tag">'+E(SessInfo.mode(a.mode))+'</small>':'')+Views._exSnap(a)+'</td><td>'+(a.goalId?Views._goalCell(s,a.goalId,a,80,ix):'<span class="muted small">مش محدد</span>')+'</td><td>'+UI.respChip(a.response,D)+'</td><td>'+E((as.find(x=>x.v===a.assist)||{}).t||"—")+'</td><td>'+E(a.notes||"")+'</td></tr>').join("")+'</table></div>':'<p class="muted">لا توجد أنشطة.</p>')
   +((s.behaviorTags||[]).length||s.behavior?'<h3>🙂 الملاحظات السلوكية</h3><p>'+(s.behaviorTags||[]).map(t=>'<span class="tag">'+E(t)+'</span>').join(" ")+' '+E(s.behavior||"")+'</p>':'')
   +(s.notes?'<h3>📝 ملاحظات الأخصائي</h3><p class="pre">'+E(s.notes)+'</p>':'')
   +((s.difficultyTags||[]).length||s.difficulties?'<h3>⚠️ الصعوبات</h3><p>'+(s.difficultyTags||[]).map(t=>'<span class="tag warn">'+E(t)+'</span>').join(" ")+' '+E(s.difficulties||"")+'</p>':'')
   +(s.next?'<h3>➡️ المطلوب في الجلسة القادمة</h3><p class="pre">'+E(s.next)+'</p>':'')};

/* =====================================================================================
   نموذج تسجيل الجلسة — سريع، اختيارات جاهزة، حفظ تلقائي للمسودة، تحقق بعد الحفظ
   ===================================================================================== */
const Form={
  async open(v,mode,id){
    let F;
    if(mode==="edit"){const s=await Repo.session(id);if(!s){v.innerHTML='<div class="card"><p>الجلسة غير موجودة.</p></div>';return}
      const d=await Repo.getDraft("edit:"+id);
      F=d&&d.rev===s._rev&&await UI.modal({title:"تعديل لم يُحفظ",body:'<p>فيه تعديل محفوظ كمسودة للجلسة دي (آخر تعديل '+E(U.fmtDT(d._upd))+').</p>',buttons:[{v:true,t:"استكمال التعديل"},{v:false,t:"تجاهل المسودة"}]})?d:null;
      if(!F){if(d)await Repo.dropDraft("edit:"+id,{toTrash:true});F=Object.assign({},s,{mode:"edit",expectRev:s._rev,nonce:s.nonce||""})}
    }else{
      const childId=id,c=Repo.children.get(childId);if(!c){v.innerHTML='<div class="card"><p>الطفل غير موجود.</p></div>';return}
      const d=await Repo.getDraft("new:"+childId);
      if(d){const r=await UI.modal({title:"جلسة لم تُحفظ",body:'<p>فيه جلسة لـ <b>'+E(c.name)+'</b> بدأت تتسجل ومتحفظة كمسودة (آخر تعديل '+E(U.fmtDT(d._upd))+').</p>',buttons:[{v:"cont",t:"استكمال المسودة"},{v:"new",t:"بدء جلسة جديدة"}]});
        if(r==="cont"||r===null)F=d;else{await Repo.dropDraft("new:"+childId,{toTrash:true});UI.toast("المسودة القديمة اتنقلت لسلة المحذوفات.")}}
      if(!F){const ap=Repo.activePlan.get(childId),plan=ap?ap.plan:null,cur=plan?UTP.currentPhase(plan):null,st=Meta.settings();
        const acts=plan?UTP.phaseActivities(plan,cur):[];
        F={mode:"new",id:"s-"+U.uuid(),nonce:U.uuid(),childId,planRef:ap?ap.rec.id:null,planVersion:plan?plan.version:null,domain:plan?plan.domain:"generic",
          date:U.today(),time:U.hhmm(),durationMin:(plan&&plan.schedule&&plan.schedule.sessionMinutes)||st.duration||45,attendance:"present",goals:[],
          activities:acts.map(a=>Form.newAct(a)),
          behaviorTags:[],behavior:"",notes:"",difficultyTags:[],difficulties:"",next:"",flag:false,
          phase:cur?{id:cur.id,title:cur.title,order:cur.order||null}:null,startedAt:U.now()}}
    }
    if(F.mode==="new"){const prev=(await Repo.sessions({childId:F.childId})).find(s=>s.attendance==="present"&&s.id!==F.id&&Progress.counts(s));
      const ixl=prev?await Ident.ensure(F.childId):null; /* (1.4.1) أهداف آخر جلسة بنصها وقتها */
      F._last=prev?{date:prev.date,next:prev.next||"",avg:Progress.sessionAvg(prev),goals:(prev.goals||[]).slice(),goalsText:(prev.goals||[]).map(g=>{const r=Ident.goal(prev,g,null,ixl);return r&&r.text?r.text:String(g)}),n:(prev.activities||[]).length}:null}
    UI.form=F;F._auto=U.debounce(()=>Form.autosave(F),500);Form.render(v);
  },
  key:F=>F.mode==="edit"?"edit:"+F.id:"new:"+F.childId,
  /* (1.4.0) الهدف اللي النشاط بيخدمه ونوع التنفيذ — التكرار مش خطأ */
  MODES:ACT_MODES,
  /* (1.4.0) فحص البيانات قبل اعتماد الجلسة: كل الملاحظات في خطوة واحدة */
  review(F){const w=[];if(F.date>U.today())w.push("تاريخ الجلسة بعد النهارده ("+U.fmtDate(F.date)+").");if(F.attendance!=="present")return w;
    if(!F.activities.length&&!F.notes)w.push("الجلسة من غير أنشطة ولا ملاحظات.");
    const nr=F.activities.filter(a=>a.response===null).length;if(nr)w.push(nr+" نشاط من غير استجابة.");
    if(F.durationMin&&(F.durationMin<10||F.durationMin>180))w.push("مدة الجلسة "+F.durationMin+" دقيقة، اتأكد منها.");return w},
  /* نشاط جديد في الجلسة من نشاط في الخطة — ولو النشاط من مكتبة، بتتحفظ لقطة التمرين وقت الجلسة */
  newAct(a){const o={k:U.uuid(),activityId:a.id,title:a.title,goalId:Form.goalOf(a),mode:null,response:null,assist:null,notes:""};const x=Library.snap(a.ref);if(x)o.ex=x;return o},
  goalOf(a){return a&&Array.isArray(a.goalIds)&&a.goalIds[0]?String(a.goalIds[0]):null},
  /* (1.4.1) عيب 3: الجلسة بتحفظ نص الهدف وقتها جنب معرّفه (a.goal و goalsAt)، فلو الهدف اتعدّل أو اتشال بعدين السجل يفضل زي ما اتسجّل.
     جلسة جديدة أو هدف اتغيّر في التعديل = من الخطة الحالية (منها بيختار الأخصائي). هدف ما اتغيرش في تعديل جلسة قديمة = معناه وقت الجلسة */
  async snapGoals(s,mode){const ix=await Ident.ensure(s.childId),ap=Repo.activePlan.get(s.childId),cur=ap?ap.plan.goals||[]:[];
    const before=mode==="edit"?await Repo.session(s.id):null,bk=new Map((before&&before.activities||[]).map(a=>[a.k,a])),bg=new Set((before&&before.goals||[]).map(String));
    const now=gid=>{const g=cur.find(x=>String(x.id)===String(gid));return g?{id:String(g.id),text:String(g.text||""),term:g.term==="long"?"long":"short"}:null};
    const then=(gid,a)=>{const r=Ident.goal(before||s,gid,a||{},ix);return r&&r.text?{id:String(gid),text:r.text,term:r.term==="long"?"long":"short"}:null};
    (s.activities||[]).forEach(a=>{if(!a.goalId){delete a.goal;return}const b=bk.get(a.k),same=b&&String(b.goalId)===String(a.goalId);
      const g=mode==="edit"&&same?(then(a.goalId,b)||now(a.goalId)):(now(a.goalId)||then(a.goalId,null));if(g)a.goal=g;else delete a.goal});
    const keep=(before&&before.goalsAt)||[];
    s.goalsAt=(s.goals||[]).map(g=>mode==="edit"&&bg.has(String(g))?(keep.find(x=>x&&String(x.id)===String(g))||then(g,null)||now(g)):(now(g)||then(g,null))).filter(Boolean)},
  data(F){const o={};Object.keys(F).forEach(k=>{if(k[0]!=="_")o[k]=F[k]});return o},
  /* حفظ تلقائي للمسودة: لكل نموذج مؤقّته الخاص، والحفظ النهائي بيستنى أي حفظ مسودة شغّال */
  async autosave(F){F=F||UI.form;if(!F||F._saving||Sec.locked)return;const mine=UI.form===F;if(mine)UI.saveState("saving","جارٍ حفظ المسودة…");
    const job=Repo.putDraft(Form.key(F),Form.data(F));F._inflight=job.catch(()=>{});
    try{await job;F._pending=false;if(UI.form===F)UI.saveState(F._failed?"error":"draft",F._failed?"⚠️ الجلسة لم تُحفظ بعد — المسودة محفوظة":"✓ المسودة محفوظة "+U.hhmm())}
    catch(e){if(UI.form===F)UI.saveState("error","⚠️ فشل حفظ المسودة");
      if(e.code==="EPOCH"){UI.onEpoch();return}
      UI.toast("تعذّر حفظ المسودة على الجهاز ("+(e.message||e)+"). البيانات لسه في النموذج — جرّب الحفظ.","bad",6000)}},
  changed(){const F=UI.form;if(F){F._dirty=true;F._pending=true;UI.saveState("saving","تعديل غير محفوظ…");F._auto()}},
  whenText(F){return (F.date===U.today()?"النهارده":U.fmtDay(F.date))+(F.time?" · "+F.time:"")+(F.durationMin?" · "+F.durationMin+" دقيقة":"")},
  when(){const t=UI.$("#whenTxt");if(t&&UI.form)t.textContent=Form.whenText(UI.form)},
  /* شاشة سريعة: الحضور ← الأنشطة والاستجابة ← ملاحظة سطر ← (أحتاج رأي المشرف) ← حفظ. كل الباقي مطوي في «تفاصيل إضافية» */
  render(v){const F=UI.form,c=Repo.children.get(F.childId)||{name:"؟"},ap=Repo.activePlan.get(F.childId),plan=ap?ap.plan:null,D=Domains.of(plan||{domain:F.domain});
    const goals=plan?plan.goals:[],avail=plan?plan.activities:[];
    const more=!!((F.goals||[]).length||(F.behaviorTags||[]).length||F.behavior||(F.difficultyTags||[]).length||F.difficulties||F.next);
    const sync=typeof Sync!=="undefined"&&Sync.on();
    v.innerHTML='<form class="sform" id="sform" autocomplete="off" onsubmit="return false">'
     +'<div class="card sf-h"><a class="back" href="#/child/'+encodeURIComponent(F.childId)+'">→ رجوع</a><div><h1>'+(F.mode==="edit"?"تعديل جلسة":"جلسة جديدة")+'</h1><p>'+UI.avatar(c,28)+' <b>'+E(c.name)+'</b>'+(plan?' · '+E(plan.title)+' v'+E(ap.rec.localRev):' · بدون خطة')+'</p>'
       +'<p class="muted small">👤 '+(Staff.current()?'الأخصائي: <b>'+E(Staff.current().name)+'</b>':'<b>مفيش أخصائي محدد</b> — الجلسة هتتحفظ من غير اسم')+' · <a href="#/settings">تغيير</a></p></div></div>'
     +(F.mode==="edit"&&F.by&&Staff.current()&&F.by.id!==Staff.current().id?'<div class="bn warn"><span>الجلسة دي سجّلها <b>'+E(F.by.name)+'</b>. تعديلك هيتسجل باسمك («'+E(Staff.current().name)+'») واسمها هيفضل باسمها.</span></div>':'')
     +'<div class="card sf-top"><div class="seg sm" role="radiogroup" aria-label="الحضور">'+[["present","✓ حضر"],["absent","غاب"],["excused","اعتذر"]].map(([k,t])=>'<button type="button" role="radio" data-a="att" data-v="'+k+'" class="'+(F.attendance===k?"on":"")+'" aria-checked="'+(F.attendance===k)+'">'+t+'</button>').join("")+'</div>'
     +'<details class="when"><summary><span>📅 <b id="whenTxt">'+E(Form.whenText(F))+'</b></span><span class="lnk">تعديل</span></summary>'
     +'<div class="grid3"><label class="f">التاريخ<input type="date" data-f="date" value="'+E(F.date)+'" required></label><label class="f">الوقت<input type="time" data-f="time" value="'+E(F.time||"")+'"></label>'
     +'<div class="f">المدة (دقيقة)<div class="chips dur">'+[30,45,60].map(n=>'<button type="button" class="chip'+(+F.durationMin===n?" on":"")+'" data-a="dur" data-v="'+n+'">'+n+'</button>').join("")+'<input type="number" min="5" max="240" step="5" data-f="durationMin" value="'+E(F.durationMin||"")+'" aria-label="مدة مخصصة"></div></div></div></details></div>'
     +(F._last?'<div class="card resume"><h2>↩️ نقطة التوقف</h2><p>آخر جلسة: <b>'+E(U.fmtDate(F._last.date))+'</b> · '+F._last.n+' نشاط'+(F._last.avg!=null?' · متوسط الاستجابة '+Math.round(F._last.avg/(D.response.length-1)*100)+'%':'')+'</p>'
       +(F._last.next?'<p class="next-req">➡️ <b>المطلوب في الجلسة دي:</b> '+E(F._last.next)+'</p>':'<p class="muted small">مفيش «مطلوب في الجلسة القادمة» مكتوب في آخر جلسة.</p>')
       +(F._last.goals.length&&plan?'<p class="muted small">أهداف آخر جلسة: '+E((F._last.goalsText||F._last.goals.map(id=>(plan.goals.find(g=>g.id===id)||{}).text||id)).join("، "))+'</p>':'')+'</div>':'')
     +(plan&&plan.goals.length&&plan.activities.length&&!plan.activities.some(a=>(a.goalIds||[]).length)?'<div class="bn warn"><span>🎯 أنشطة الخطة دي مش مربوطة بالأهداف، فالتقدم مش هيتحسب لكل هدف. تقدر تحدد الهدف لكل نشاط هنا، أو تربطها مرة واحدة من «تعديل الخطة».</span></div>':'')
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
    Form.drawActs();if(typeof Voice!=="undefined")Voice.decorate(v);},
  tagBox(tk,fk,title,tags,F){return '<div class="card"><h2>'+title+'</h2><div class="chips wrap">'+(tags||[]).map(t=>'<button type="button" class="chip'+((F[tk]||[]).includes(t)?" on":"")+'" data-a="tag" data-g="'+tk+'" data-v="'+E(t)+'">'+E(t)+'</button>').join("")+'</div><textarea data-f="'+fk+'" rows="2" maxlength="2000" placeholder="كتابة حرة">'+E(F[fk]||"")+'</textarea></div>'},
  tagSec(tk,fk,title,tags,F){return '<h3>'+title+'</h3><div class="chips wrap">'+(tags||[]).map(t=>'<button type="button" class="chip'+((F[tk]||[]).includes(t)?" on":"")+'" data-a="tag" data-g="'+tk+'" data-v="'+E(t)+'">'+E(t)+'</button>').join("")+'</div><textarea data-f="'+fk+'" rows="2" maxlength="2000" placeholder="كتابة حرة">'+E(F[fk]||"")+'</textarea>'},
  /* كل نشاط: الاستجابة بزرار كبير. مستوى المساعدة والملاحظة مطويين ورا «＋» (بيفتحوا لوحدهم لو فيهم بيانات) */
  drawActs(){const F=UI.form,ap=Repo.activePlan.get(F.childId),D=Domains.of(ap?ap.plan:{domain:F.domain}),el=UI.$("#acts");if(!el)return;F._ex=F._ex||{};const goals=(ap&&ap.plan.goals)||[];
    el.innerHTML=F.activities.length?F.activities.map((a,i)=>{const ex=F._ex[a.k]||a.assist||a.notes;
      return '<div class="act'+(a.response===null?"":" done")+'" data-k="'+E(a.k)+'"><div class="act-h"><span class="num">'+(i+1)+'</span><b>'+E(a.title)+'</b><button type="button" class="x" data-a="rmAct" data-k="'+E(a.k)+'" aria-label="حذف النشاط">×</button></div>'
      +'<div class="act-meta"><select class="ag'+(a.goalId?"":" none")+'" data-ag="'+E(a.k)+'" aria-label="الهدف اللي النشاط بيخدمه"><option value="">🎯 الهدف: مش محدد</option>'+goals.map(g=>'<option value="'+E(g.id)+'"'+(a.goalId===g.id?" selected":"")+'>'+E((g.term==="long"?"طويل: ":"قصير: ")+String(g.text).slice(0,70))+'</option>').join("")
        +(a.goalId&&!goals.some(g=>g.id===a.goalId)?'<option value="'+E(a.goalId)+'" selected>هدف من خطة سابقة ('+E(a.goalId)+')</option>':"")+'</select>'
      +'<select class="am" data-am="'+E(a.k)+'" aria-label="نوع التنفيذ"><option value="">نوع التنفيذ</option>'+Form.MODES.map(m=>'<option value="'+m.v+'"'+(a.mode===m.v?" selected":"")+'>'+E(m.t)+'</option>').join("")+'</select></div>'
      +'<div class="resp" role="radiogroup" aria-label="الاستجابة">'+D.response.map(r=>'<button type="button" class="rb r'+r.v+(a.response===r.v?" on":"")+'" data-a="resp" data-k="'+E(a.k)+'" data-v="'+r.v+'" aria-checked="'+(a.response===r.v)+'" role="radio">'+E(r.s)+' '+E(r.t)+'</button>').join("")+'</div>'
      +(ex?'<div class="assist" role="radiogroup" aria-label="مستوى المساعدة">'+D.assist.map(s=>'<button type="button" class="chip sm'+(a.assist===s.v?" on":"")+'" data-a="assist" data-k="'+E(a.k)+'" data-v="'+s.v+'">'+E(s.t)+'</button>').join("")+'</div>'
        +'<input type="text" class="anote" data-an="'+E(a.k)+'" value="'+E(a.notes||"")+'" maxlength="300" placeholder="ملاحظة على النشاط (اختياري)">'
        :'<button type="button" class="ax" data-a="actX" data-k="'+E(a.k)+'">＋ مستوى المساعدة / ملاحظة</button>')+'</div>'}).join(""):'<p class="muted c">لسه مفيش أنشطة — أضف من الخطة أو كتابة حرة.</p>';
    const n=F.activities.filter(a=>a.response!==null).length,cnt=UI.$("#actCnt");if(cnt)cnt.textContent=F.activities.length?"("+n+" / "+F.activities.length+")":"";if(typeof Voice!=="undefined")Voice.decorate(el)},
  async save(){
    const F=UI.form;if(!F||F._saving)return;const btn=UI.$("#saveBtn");
    if(!F.date){UI.toast("اكتب تاريخ الجلسة.","bad");return}
    const warns=Form.review(F);if(warns.length&&!(await UI.confirm("راجع قبل الحفظ:\n• "+warns.join("\n• "),"حفظ كده","رجوع للتعديل")))return;
    if(F.mode==="new"){const same=(await Repo.sessions({childId:F.childId,date:F.date})).filter(s=>s.id!==F.id);
      const near=same.find(s=>!s.time||!F.time||Math.abs((+s.time.slice(0,2)*60+ +s.time.slice(3,5))-(+F.time.slice(0,2)*60+ +F.time.slice(3,5)))<=30);
      if(near){const r=await UI.modal({title:"جلسة مسجلة بالفعل؟",body:'<p>فيه جلسة لنفس الطفل يوم '+E(U.fmtDate(near.date))+(near.time?' الساعة '+E(near.time):'')+'. لو دي نفس الجلسة، افتح الموجودة بدل ما تتكرر.</p>',buttons:[{v:"open",t:"فتح الجلسة الموجودة"},{v:"save",t:"دي جلسة مختلفة — احفظ"},{v:null,t:"رجوع"}]});
        if(r==="open"){UI.go("#/session/view/"+encodeURIComponent(near.id));return}if(r!=="save")return}}
    F._saving=true;F._auto.cancel();if(btn){btn.disabled=true;btn.textContent="⏳ جارٍ الحفظ والتحقق…"}UI.saveState("saving","جارٍ الحفظ…");
    if(F._inflight)await F._inflight;
    const s=Form.data(F);delete s.mode;delete s.expectRev;delete s.startedAt;s.source=s.source||{type:"app",app:APP.name,version:APP.version};
    try{await Form.snapGoals(s,F.mode)}catch(e){console.warn("goal snapshot",e)}
    /* (1.4.0) الجلسة الجديدة بتاخد الأخصائي الحالي، والتعديل بيتسجل باسم اللي عدّل — ومفيش نسب تلقائي لجلسة قديمة ملهاش أخصائي */
    const me=Staff.stamp();if(F.mode==="new"){if(me&&!s.by)s.by=me}else if(me)s.editedBy=Object.assign({},me,{at:U.now()});
    try{const r=await Repo.saveSession(s,{isNew:F.mode==="new",expectRev:F.expectRev,draftKey:Form.key(F)});
      const sy=typeof Sync!=="undefined"&&Sync.on(),cn=(Repo.children.get(s.childId)||{}).name||"";if(sy)Sync.noteSaved(s.id,r.rev||1); /* (C3.1) الحساب بياخد رقم المراجعة الجديد فوراً */
      UI.saveState("saved","✓ تم الحفظ والتحقق");UI.toast(r.already?"الجلسة كانت محفوظة بالفعل — مفيش تكرار.":"✓ اتحفظت جلسة "+cn+" على الجهاز"+(sy?(navigator.onLine===false?" — وهتتبعت للمشرف أول ما النت يرجع.":" — وبتتبعت للمشرف…"):" واتأكدنا إنها اتخزنت."),"ok",3600);
      try{localStorage.removeItem("arst_draft_mirror")}catch(e){}
      F._pending=false;UI.form=null;Backup.noteChange().then(()=>Backup.writeFolder(false)).then(()=>{const b=Meta.get("backup",{});if((b.changesSinceExternal||0)>=(sy&&Sync.healthy()?50:3)) /* (C3.1) 50 بس لو المزامنة سليمة: مفيش خطأ ومفيش جلسة مرفوضة أو محتاجة تأكيد أو عليها نسخة تانية */setTimeout(()=>UI.nudge("📤 "+b.changesSinceExternal+" تسجيلات من غير نسخة خارجية — شارك نسخة (30 ثانية).",Backup.canShareFiles()?"مشاركة النسخة":"نسخة الآن","backupNow"),1200)}).catch(()=>{});
      if(F.mode==="edit")UI.go("#/session/view/"+encodeURIComponent(s.id));else{UI.justSaved=s.childId;UI.go("#/")}return true;
    }catch(e){F._saving=false;F._failed=true;if(btn){btn.disabled=false;btn.textContent="💾 حفظ الجلسة"}
      UI.saveState("error","⚠️ فشل الحفظ");
      if(e.code==="EPOCH"){UI.onEpoch();return}
      Form.autosave(F);
      if(e.code==="REV"){const r=await UI.modal({title:"الجلسة اتعدلت من مكان تاني",body:'<p>الجلسة دي اتعدلت في تبويب أو نافذة تانية بعد ما فتحتها. تعديلك محفوظ كمسودة ومش هيضيع.</p>',buttons:[{v:"copy",t:"احفظ تعديلي كجلسة جديدة"},{v:"open",t:"افتح النسخة الحالية"},{v:null,t:"رجوع"}]});
        if(r==="copy"){const oldKey=Form.key(F);F.mode="new";F.id="s-"+U.uuid();F.nonce=U.uuid();delete F.expectRev;if(await Form.save())Repo.dropDraft(oldKey).catch(()=>{})}else if(r==="open"){UI.form=null;UI.go("#/session/view/"+encodeURIComponent(s.id))}}
      else UI.modal({title:"⚠️ فشل الحفظ",body:'<p class="pre">الجلسة ما اتحفظتش ('+E(e.code||e.message||e)+').\n\nالبيانات لسه في النموذج ومحفوظة كمسودة. جرّب الحفظ تاني، ولو المشكلة استمرت صدّر نسخة احتياطية من «النسخ الاحتياطي».</p>'})}
  },
  async copyLast(){const F=UI.form,ss=(await Repo.sessions({childId:F.childId})).filter(s=>s.id!==F.id&&s.attendance==="present");if(!ss.length){UI.toast("مفيش جلسة سابقة للطفل ده.","warn");return}
    const last=ss[0];if(F.activities.some(a=>a.response!==null||a.notes)&&!(await UI.confirm("استبدال الأنشطة الحالية بأنشطة جلسة "+U.fmtDate(last.date)+"؟")))return;
    const ap=Repo.activePlan.get(F.childId),pa=id=>ap&&id?ap.plan.activities.find(x=>x.id===id):null;
    F.activities=(last.activities||[]).map(a=>{const m=pa(a.activityId),o={k:U.uuid(),activityId:a.activityId,title:a.title,goalId:a.goalId||Form.goalOf(m),mode:null,response:null,assist:null,notes:""};const x=m&&Library.snap(m.ref);if(x)o.ex=x;return o});F.goals=(last.goals||[]).slice();
    Form.render(UI.$("#view"));Form.changed();UI.toast("اتنسخت أنشطة جلسة "+U.fmtDate(last.date)+" — سجّل الاستجابات.")}
};

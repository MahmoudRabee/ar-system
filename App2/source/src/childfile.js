"use strict";
/* =====================================================================================
   AR Session Tracker — ملف الطفل: البيانات اللي الأخصائي بيكتبها، وصفحة الطفل، ورسمة التقييم
   child.file = { <حقل>: {v, src:"hand", at, by:{id,name}|null} } — الحقل الفاضي من غير مفتاح
   ===================================================================================== */
const ChildFile={
  NOTES:[["ref","سبب الإحالة"],["n1","مشاكل أثناء الحمل"],["n2","مشاكل أثناء الولادة"],["n3","مشاكل بعد الولادة"],["note","ملاحظات أخرى"]],
  SCREENS:[["tv","TV"],["mob","موبايل / تابلت"],["pc","لابتوب / كمبيوتر"]],
  /* الحواس بترتيب وأسماء برنامج التقييم، مش بترتيب وأسماء ملف الخطة */
  SENSES:[["auditory","سمعية"],["visual","بصرية"],["tactile","لمسية"],["tactile-contact","تلامسية"],["proprioceptive","الحس العميق"],
    ["vestibular","دهليزية"],["muscular","عضلية"],["gustatory","تذوقية"],["olfactory","شمية"],["interoceptive","حشوية"]],

  /* قيمة الخانة زي ما هتتحفظ (null = فاضية). scr = {tv,mob,pc,note}، والباقي نص */
  value(f,x){
    const text=s=>String(s==null?"":s).replace(/\r\n?/g,"\n").trim();
    if(f!=="scr")return text(x)||null;
    const s=x||{},v={tv:!!s.tv,mob:!!s.mob,pc:!!s.pc,note:text(s.note)};
    return v.tv||v.mob||v.pc||v.note?v:null},
  /* للمقارنة بس: فرق المسافات مش تغيير، وفرق السطور تغيير */
  same(a,b){
    const flat=s=>String(s||"").replace(/[^\S\n]+/g," ").replace(/ ?\n ?/g,"\n").trim();
    return typeof a==="string"||typeof b==="string"?flat(a)===flat(b)
      :["tv","mob","pc"].every(k=>!!a[k]===!!b[k])&&flat(a.note)===flat(b.note)},
  /* الخانة المحفوظة لو شكلها سليم، وإلا null. القراءة من child.file بتعدي من هنا، علشان سجل شكله غلط ما يقفلش صفحة */
  field(file,f){
    const x=file&&file[f],v=x&&x.v;
    if(f==="scr"){
      if(!v||typeof v!=="object")return null;
      const s=this.value(f,{...v,note:typeof v.note==="string"?v.note:""});
      return s?{...x,v:s}:null}
    if(typeof v!=="string"||!v.trim())return null;
    return f!=="joined"||this.realDate(v)?x:null},
  realDate(d){const t=new Date(d+"T00:00:00Z");return /^\d{4}-\d{2}-\d{2}$/.test(d)&&!isNaN(t)&&t.toISOString().slice(0,10)===d},
  /* التاريخ واسم الأخصائي بيتغيروا مع تغيير حقيقي بس. خانة مش موجودة في typed بتفضل زي ما هي.
     قيمة محفوظة ما تتقريش: بتفضل زي ما هي لو خانتها فاضية، وبتتبدل لو اتكتب فيها */
  stamp(old,typed){
    const out=old&&typeof old==="object"?{...old}:{},at=U.now(),by=Staff.stamp();let wrote=false;
    for(const [f,x] of Object.entries(typed||{})){
      const v=this.value(f,x),was=this.field(out,f);
      if(v===null){if(was)delete out[f]}
      else if(!was||!this.same(was.v,v)){out[f]={v,src:"hand",at,by};wrote=true}
    }
    if(!wrote&&old!==undefined&&(!old||typeof old!=="object"))return old;
    return Object.keys(out).length?out:undefined},

  /* ملاحظات التقييم بتتعرف من عنوانها مش من ترتيبها، وبتتقري من التقييم من غير ما تتنسخ */
  fromAssessment(a){
    const out={ref:"",n1:"",n2:"",n3:"",note:""},add=(f,t)=>{if(t)out[f]+=(out[f]?"\n":"")+t};
    if(a&&typeof a.referral==="string")out.ref=a.referral.trim();
    for(const raw of UTP.arr(a&&a.observations)){
      if(typeof raw!=="string")continue;
      const line=raw.replace(/[\u061C\u200E\u200F\u202A-\u202E\u2066-\u2069]/g,"").trim()
        .replace(/^[0-9٠-٩]+\s*[.)\-](?![0-9٠-٩])\s*/,""); /* رقم السطر */
      const hit=this.NOTES.slice(1,4).find(([,label])=>line.startsWith(label));
      if(hit)add(hit[0],line.slice(hit[1].length).replace(/^\s*:?\s*-?\s*/,""));
      else add("note",line);
    }
    return out},

  /* المعلومات بترتيب NOTES وبعدها الشاشات. لو الخانة فيها قيمة من التقييم وقيمة مكتوبة، الاتنين بيرجعوا */
  facts(child,plan){
    const a=plan&&plan.assessment,test=this.fromAssessment(a),file=child&&child.file,out=[];
    for(const [f,label] of this.NOTES){
      const hand=this.field(file,f);
      if(test[f])out.push({f,label,v:test[f],src:"test",at:a.date||""});
      if(hand)out.push({f,label,v:hand.v,src:"hand",at:hand.at});
    }
    const scr=this.field(file,"scr");
    if(scr)out.push({f:"scr",label:"التعرض للشاشات",v:scr.v,src:"hand",at:scr.at});
    return out},

  /* التاريخ اللي بيظهر، أو "" لو مش معروف */
  shownDate:x=>x.at&&!isNaN(new Date(x.at))?U.fmtDate(x.at):"",
  sourceText(x,handWord="مكتوب"){
    const d=this.shownDate(x);
    if(x.src==="test")return "من التقييم"+(d?"، "+d:"");
    return handWord+" بالإيد"+(d?"، آخر تغيير "+d:"")},
  oneSource(list){return list.every(x=>x.src===list[0].src&&this.shownDate(x)===this.shownDate(list[0]))},

  /* ---------- خانات الملف في نموذج الطفل ---------- */
  BOXES:{joined:"cfJoined",dx:"cfDx",ref:"cfRef",n1:"cfN1",n2:"cfN2",n3:"cfN3",note:"cfOther"},
  area(id,label,v,max){return '<label class="f wide">'+label+'<textarea id="'+id+'" rows="2" maxlength="'+max+'">'+E(v||"")+'</textarea></label>'},
  /* الجزء المطوي: دراسة الحالة والشاشات. ملاحظة التقييم للقراءة بس، وخانتها بتظهر لو فيه كلام مكتوب بالإيد (محفوظ أو لسه) */
  formHtml(child,plan,draft={}){
    const a=plan&&plan.assessment,test=this.fromAssessment(a);
    const s=(this.field(child.file,"scr")||{}).v||{};
    const notes=this.NOTES.map(([f,label])=>{const id=this.BOXES[f],hand=(this.field(child.file,f)||{}).v;
      return (test[f]?'<div class="cf-ro" data-ro="'+f+'"><b>'+label+'</b><p>'+E(test[f])+'</p><p class="muted small">'+E(this.sourceText({src:"test",at:a.date||""}))+'</p></div>':'')
        +(!test[f]||hand||id in draft?this.area(id,label,hand,600):'')}).join("");
    return '<details id="cfCase"><summary><h2>دراسة الحالة والتعرض للشاشات</h2></summary>'
      +(Object.values(test).some(Boolean)?'<p class="muted small">اللي جاي من التقييم بيتغيّر من برنامج التقييم بس.</p>':'')+notes
      +'<fieldset><legend>التعرض للشاشات</legend><p class="muted small" id="cfScrHint">ممكن تعلّم على أكتر من واحد.</p>'
      +this.SCREENS.map(([f,label])=>{const id="cf"+f[0].toUpperCase()+f.slice(1);
        return '<label class="cf-tick"><input type="checkbox" id="'+id+'"'+(s[f]?" checked":"")+' aria-describedby="cfScrHint"><bdi>'+label+'</bdi></label>'}).join("")
      +this.area("cfScr","ملاحظات عن الشاشات",s.note,600)+'</fieldset></details>'},
  /* اللي في الخانات دلوقتي. خانة مش في الصفحة مش بترجع، فالحفظ ما يمسحهاش */
  typed(){
    const out={},el=id=>document.getElementById(id);
    for(const [f,id] of Object.entries(this.BOXES)){const b=el(id);if(b)out[f]=b.value}
    if(el("cfScr"))out.scr={tv:el("cfTv").checked,mob:el("cfMob").checked,pc:el("cfPc").checked,note:el("cfScr").value};
    return out},

  /* رسالة واحدة جنب التاريخ الغلط. true = التاريخين سليمين */
  check(){
    this.clearError();
    const dob=document.getElementById("cfDob"),joined=document.getElementById("cfJoined"),today=U.today();
    for(const b of [dob,joined]){
      if(b.validity.badInput)return this.showError(b,"التاريخ مش كامل. اختار اليوم والشهر والسنة.");
      if(b.value>today)return this.showError(b,"التاريخ ده لسه ما جاش. اختار تاريخ النهارده أو قبله.")}
    if(dob.value&&joined.value&&joined.value<dob.value){
      this.showError(joined,"التاريخ ده قبل تاريخ ميلاد الطفل. راجع التاريخين.");
      document.getElementById("cfErr").dataset.both="1";return false} /* الغلط بين تاريخين: تغيير أي واحد فيهم بيشيلها */
    return true},
  showError(box,text){
    const p=document.createElement("p");p.id="cfErr";p.className="err cf-err";p.setAttribute("role","alert");p.textContent=text;
    box.closest(".cf-d").append(p);box.setAttribute("aria-invalid","true");this.describe(box,p.id,true);box.focus();
    return false},
  clearError(){
    const p=document.getElementById("cfErr");if(!p)return;
    const box=p.parentNode.querySelector("[aria-invalid]");if(box){box.removeAttribute("aria-invalid");this.describe(box,p.id,false)}
    p.remove()},
  /* خانة ممكن يكون ليها أكتر من رسالة: كل واحدة بتتضاف وتتشال لوحدها */
  describe(box,id,on){
    const ids=(box.getAttribute("aria-describedby")||"").split(" ").filter(x=>x&&x!==id);
    if(on)ids.push(id);
    if(ids.length)box.setAttribute("aria-describedby",ids.join(" "));else box.removeAttribute("aria-describedby")},

  /* العروض اللي في صفحة الطفل: الكلمة اللي في آخر العنوان -> الجزء اللي الفورم يتفتح عنده */
  SPOTS:new Map([["joined","#cfJoined"],["dx","#cfDx"],["screens","#cfCase fieldset"]]),
  /* بيطلّع الجزء تحت آخر شريط لازق فوق (وارتفاع شريط النسخة التجريبية بيتغير مع عرض الشاشة). من غير focus */
  bring(el){
    const under=Math.max(0,...[...document.querySelectorAll(".chan-banner,.top,#nav")].map(b=>{const s=getComputedStyle(b);
      return s.position==="sticky"?parseFloat(s.top)+b.offsetHeight:0}));
    window.scrollBy(0,el.getBoundingClientRect().top-under-8)},

  /* ---------- كلام لسه ما اتحفظش: في الذاكرة بس، عمره ما يتكتب على الجهاز ---------- */
  drafts:new Map(), /* مفتاح الطفل ("new" للجديد) -> {boxes:{خانة:{v, over: القيمة المحفوظة اللي اتكتب فوقها}}} */
  /* سطر تحت خانة قيمتها المحفوظة اتغيّرت بعد ما الكلام اتكتب. aria-hidden علشان ما يدخلش في اسم الخانة، وبيتقري كوصف ليها */
  changed(box,saved){
    const shown=!saved?"":box.type==="date"?U.fmtDate(saved):box.tagName==="SELECT"?[...box.options].find(o=>o.value===saved).text:saved;
    const line=document.createElement("span");line.className="cf-was";line.id="cfWas-"+box.id;line.setAttribute("aria-hidden","true");
    line.innerHTML=shown?'الخانة دي اتغيّرت في الملف بعد ما كتبت. المحفوظ دلوقتي: «<bdi>'+E(shown)+'</bdi>». لو حفظت، اللي كتبته هياخد مكانه.'
      :'الخانة دي اتغيّرت في الملف بعد ما كتبت، وبقت فاضية. لو حفظت، اللي كتبته هياخد مكانه.';
    box.closest("label").append(line);this.describe(box,line.id,true)},
  /* card لسه مرسومة بالقيم المحفوظة. بيرجع الكلام اللي ما اتحفظش ويتابع التغيير، ويرجع الخانات اللي رجّعها */
  keepDraft(card,key){
    const boxes=[...card.querySelectorAll("input:not([type=file]),textarea,select")].map(b=>[b.id||"day"+b.value,b]);
    const prop=b=>b.type==="checkbox"?"checked":"value",base=new Map(boxes.map(([k,b])=>[k,b[prop(b)]]));
    const store=now=>{if(Object.keys(now).length)this.drafts.set(key,{boxes:now});else this.drafts.delete(key)};
    const saved=(this.drafts.get(key)||{}).boxes||{},over=new Map(base),back={},restored=[];
    for(const [k,b] of boxes){
      if(!(k in saved))continue;
      b[prop(b)]=saved[k].v;
      if(b[prop(b)]===base.get(k))continue;
      over.set(k,saved[k].over);back[k]={v:b[prop(b)],over:saved[k].over};restored.push(b);
      if(saved[k].over!==base.get(k))this.changed(b,base.get(k))}
    store(back);
    card.addEventListener("input",e=>{
      if(e.target.hasAttribute("aria-invalid")||(e.target.type==="date"&&document.querySelector("#cfErr[data-both]")))this.clearError();
      const now={};
      /* تاريخ نصه مكتوب قيمته فاضية: لو اتخزن هيرجع فاضي ويمسح المحفوظ */
      for(const [k,b] of boxes)if(!b.validity.badInput&&b[prop(b)]!==base.get(k))now[k]={v:b[prop(b)],over:over.get(k)};
      store(now)});
    return restored},

  /* كلام الطفل الجديد ما بيرجعش لوحده، علشان ما يتحفظش في ملف طفل تاني: الكارت ده بيسأل بدل الفورم.
     resume: المستخدم دايس «كمّل» دلوقتي، وللرسمة دي بس */
  resume:false,
  /* التانية من دوسة مزدوجة بتنزل على زرار لسه مرسوم. علشان كده «كمّل» و«ابدأ طفل تاني» و«امسحه» ما بيعملوش حاجة أول 600ms */
  drawnAt:0,
  justDrawn(){return performance.now()-this.drawnAt<600},
  askCard(boxes){
    const name=((boxes.cfName||{}).v||"").trim(),who="«<bdi>"+E(name)+"</bdi>»";
    /* أول خانة كتابة فيها كلام، بترتيب الفورم. التاريخ والنوع والميعاد اختيارات مش كلام */
    const [,first]=Object.entries(boxes).find(([k,x])=>!["cfDob","cfJoined","cfSex","cfTime"].includes(k)&&typeof x.v==="string"&&x.v.trim())||[];
    const cut=first?Array.from(first.v.trim()):[];
    const said=name?"فيه كلام كتبته عن "+who+" ولسه ما اتحفظش."
      :first?"فيه كلام كتبته من غير اسم ولسه ما اتحفظش: «<bdi>"+E(cut.slice(0,60).join(""))+(cut.length>60?"…":"")+"</bdi>»"
      :"فيه حاجات اخترتها من غير اسم ولسه ما اتحفظتش.";
    const button=(data,text)=>'<button type="button" class="btn ghost" '+data+'><span>'+text+'</span></button>';
    return '<div class="card cf-ask"><a class="back" href="#/">→ رجوع</a><h1>طفل جديد</h1><p class="cf-said">'+said+'</p>'
      +button('data-a="cfGo"',name?"كمّل بيانات "+who:"كمّل اللي بدأته")+button('data-a="cfDrop" data-key="new"',"ابدأ طفل تاني")
      +'<p class="muted small">لو بدأت طفل تاني، الكلام ده هيتمسح.</p></div>'},

  /* ---------- صفحة الطفل ---------- */
  FLOW:["next","prog","goals","graph","case","sessions"], /* ترتيب العمود الواحد */
  folds:new Set(),foldsOf:null, /* الأجزاء المفتوحة: في الذاكرة بس، ولطفل واحد */
  section(id,title,sub,body){
    return '<section class="kf-sec" id="'+id+'" aria-labelledby="'+id+'-h"><h2 id="'+id+'-h">'+title+'</h2>'
      +(!sub?'':sub[0]==="<"?sub:'<p class="muted">'+sub+'</p>')+body+'</section>'},
  fold(key,title,body){
    return '<details class="kf-fold" data-fold="'+key+'"'+(this.folds.has(key)?' open':'')+'><summary><h3>'+title+'</h3></summary>'+body+'</details>'},
  /* سطر بيفتح صفحة تانية */
  row(href,title,sub){
    return '<a class="kf-go" href="'+href+'"><span><b>'+title+'</b>'+(sub?'<small>'+sub+'</small>':'')+'</span><i aria-hidden="true">‹</i></a>'},

  /* "من ..." بعد تاريخ الالتحاق. U.age بيدي صفر لأقل من شهر، و"من سنتان" غلط */
  since(d){
    const n=U.daysAgo(d);
    if(n===0)return "النهارده";
    if(n<0||isNaN(n))return "";
    const age=U.age(d);
    if(!/^0 /.test(age))return "من "+age.replace("سنتان","سنتين").replace("شهران","شهرين");
    return "من "+(n===1?"يوم":n===2?"يومين":n<=10?n+" أيام":n+" يوم")},

  /* سطر "الكلام ده جاي منين" */
  source(x,word){return '<p class="muted small kf-src src">'+E(this.sourceText(x,word))+'</p>'},

  who(c,plan){
    const id=encodeURIComponent(c.id),dx=this.field(c.file,"dx"),joined=this.field(c.file,"joined"),a=plan&&plan.assessment,sch=c.schedule||{};
    const days=UI.WEEK.filter(([d])=>UTP.arr(sch.days).includes(d)).map(x=>x[1]).join("، ");
    const when=days?"أيام الجلسات: "+days+(sch.time?" · الميعاد "+sch.time:""):sch.time?"ميعاد الجلسة: "+sch.time:"";
    const date=a?this.shownDate({at:a.date}):"";
    const kind=a?"مرتبط بتقييم"+(date?" "+date:""):c.source?"ملف جاي من استيراد":"ملف مكتوب بالإيد";
    const facts=[];
    if(dx)facts.push({t:"التشخيص",v:E(dx.v),x:dx});
    if(joined){const s=this.since(joined.v);
      facts.push({t:"الالتحاق بالمركز",v:E(U.fmtDate(joined.v))+(s?' <span class="nowrap">('+E(s)+')</span>':''),x:joined})}
    const one=facts.length&&this.oneSource(facts.map(f=>f.x));
    const spot=!joined?"/joined":!dx?"/dx":"";
    const offer=!dx&&!joined?"＋ ضيف التشخيص وتاريخ الالتحاق بالمركز":!dx?"＋ ضيف التشخيص"
      :!joined?"＋ ضيف تاريخ الالتحاق بالمركز":"عدّل بيانات الطفل";
    return '<section class="card ch-head" id="kf-who">'+UI.avatar(c,72)+'<div class="ch-t"><h1>'+E(c.name)
      +(Dups.similarIds().has(c.id)?' <small class="kcode muted" dir="ltr">'+E(U.shortCode(c.id))+'</small>':'')+'</h1>'
      +'<p>'+E([U.age(c.dob),c.dob?U.fmtDate(c.dob):"",c.sex==="f"?"أنثى":c.sex==="m"?"ذكر":"",c.label].filter(Boolean).join(" · "))+'</p>'
      +(when?'<p>'+E(when)+'</p>':'')+'<p class="small">'+E(kind)+'</p></div>'
      +(facts.length?'<div class="kf-facts"><dl>'+facts.map(f=>'<div><dt>'+f.t+'</dt><dd>'+f.v+'</dd>'+(one?'':'<dd class="kf-own">'+this.source(f.x)+'</dd>')+'</div>').join("")+'</dl>'
        +(one?this.source(facts[0].x,facts.length>1?"مكتوبين":"مكتوب"):'')+'</div>':'')
      +'<div class="ch-a"><a class="btn ghost" href="#/childform/edit/'+id+spot+'">'+offer+'</a><button type="button" class="btn ghost" data-a="reportsMenu" data-id="'+E(c.id)+'">📄 التقارير</button></div></section>'},

  /* أول جلسة (من الأحدث) مكتوب فيها المطلوب */
  next(ss){
    const s=ss.find(x=>String(x.next||"").trim());if(!s)return "";
    const l=ss[0],why=l===s?"":l.attendance==="absent"?"، لأن آخر جلسة كانت غياب"
      :l.attendance==="excused"?"، لأن آخر جلسة كانت اعتذار":"، لأن آخر جلسة مش مكتوب فيها المطلوب";
    const year=String(s.date).slice(0,4)===U.today().slice(0,4)?undefined:"numeric";
    return '<section class="card kf-sec" id="kf-next" aria-labelledby="kf-next-h"><h2 id="kf-next-h">المطلوب في الجلسة دي</h2>'
      +'<p class="kf-big">'+E(s.next)+'</p><p>من جلسة '+E(U.fmtDate(s.date,{weekday:"long",day:"numeric",month:"long",year}))+why+'.</p></section>'},

  goals(c,plan){
    const href="#/child/"+encodeURIComponent(c.id)+"/plan";
    if(!plan)return this.section("kf-goals","الأهداف","",'<div class="card kf-rows"><p>مفيش خطة للطفل ده، فمفيش أهداف لسه.</p>'+this.row(href,"ضيف خطة")+'</div>');
    const list=g=>'<ul class="card kf-rows">'+g.map(x=>'<li>'+E(x.text)+'</li>').join("")+'</ul>';
    const all=UTP.arr(plan.goals),near=all.filter(g=>g.term!=="long"),main=all.filter(g=>g.term==="long");
    return this.section("kf-goals","الأهداف","",
      (near.length?'<h3>أهداف قريبة ('+near.length+')</h3>'+list(near):'')
      +(main.length?this.fold("main","الأهداف الرئيسية ("+main.length+")",list(main)):'')
      +'<div class="card kf-rows">'+(all.length?'':'<p>الخطة مفيهاش أهداف مكتوبة لسه.</p>')
      +this.row(href,"الخطة كاملة","الأنشطة، وتوصيات البيت، وتعديل الخطة")+'</div>')},

  /* [{n,over,under}] للعشر حواس، أو null لو حاسة ناقصة أو رقم مش رقم: مفيش نص رسم */
  senses(results){
    if(!Array.isArray(results))return null;
    const ok=v=>Number.isFinite(v)&&v>=0,out=[];
    for(const [key,n] of this.SENSES){
      const r=results.find(x=>x&&x.key===key);
      if(!r||!ok(r.hyper)||!ok(r.hypo))return null;
      out.push({n,over:r.hyper,under:r.hypo})}
    return out},

  /* رسمة برنامج التقييم على مقاس الموبايل: الوحدة هنا بكسل تقريباً على شاشة 360. الألوان ثابتة لأن الكارت أبيض دايماً */
  graph(senses){
    const W=310,L=22,R=26,T=34,P=200,H=T+P+84,y0=T+P/2,slot=(W-L-R)/10;
    const max=Math.max(10,Math.ceil(Math.max(1,...senses.flatMap(s=>[s.over,s.under]))/10)*10),sc=P/2/max;
    let g='<text x="'+(W-R)+'" y="16" font-size="14" font-weight="700" fill="#053A62" text-anchor="end">ملخص البروفايل</text>';
    for(let i=0;i<10;i+=2)g+='<rect x="'+(W-R-slot*(i+1))+'" y="'+T+'" width="'+slot+'" height="'+P+'" fill="#f1f5fa"/>'; /* أنهي أعمدة تبع أنهي اسم */
    for(const v of [-max,-max/2,0,max/2,max]){const y=y0-v*sc;
      g+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+y+'" y2="'+y+'" stroke="'+(v?'#cbd5e1':'#475569')+'" stroke-width="'+(v?1:1.5)+'"/>'
        +'<text x="'+(W-R+5)+'" y="'+(y+4)+'" font-size="11.5" fill="#475569">'+v+'</text>'}
    senses.forEach(({n,over,under},i)=>{
      const cx=W-R-slot*(i+.5),ly=T+P+20;
      if(over)g+='<rect data-over="'+over+'" x="'+(cx-8.5)+'" y="'+(y0-over*sc)+'" width="8" height="'+over*sc+'" fill="#1F5A9E" stroke="#022C4D" stroke-width=".5"/>'
        +'<text x="'+(cx-4.5)+'" y="'+(y0-over*sc-4)+'" font-size="12" font-weight="600" fill="#022C4D" text-anchor="middle">'+over+'</text>';
      if(under)g+='<rect data-under="'+under+'" x="'+(cx+.5)+'" y="'+y0+'" width="8" height="'+under*sc+'" fill="#A4C306" stroke="#6F8A00" stroke-width=".75"/>'
        +'<text x="'+(cx+4.5)+'" y="'+(y0+under*sc+12)+'" font-size="12" font-weight="600" fill="#3F4F00" text-anchor="middle">'+under+'</text>';
      g+='<text x="'+(cx+4)+'" y="'+ly+'" font-size="12" fill="#16213e" text-anchor="end" transform="rotate(-32 '+(cx+4)+' '+ly+')">'+n+'</text>'});
    const key=(x,c,s,w)=>'<rect x="'+x+'" y="'+(H-13)+'" width="11" height="11" fill="'+c+'" stroke="'+s+'" stroke-width=".75"/>'
      +'<text x="'+(x-5)+'" y="'+(H-3)+'" font-size="12" fill="#334155" text-anchor="end">'+w+'</text>';
    g=g.replace(/<text /g,'<text paint-order="stroke" stroke="#fff" stroke-width="2.5" stroke-linejoin="round" ');
    g+=key(W/2+62,'#1F5A9E','#022C4D','فرط (لفوق)')+key(W/2-24,'#A4C306','#6F8A00','نقص (لتحت)');
    return '<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="رسم ملخص البروفايل لعشر حواس، والأرقام مكتوبة بعده">'+g+'</svg>'
      +'<ul class="kf-sr" id="kf-graph-text">'+senses.map(s=>'<li>'+s.n+': فرط '+s.over+'، نقص '+s.under+'</li>').join("")+'</ul>'},

  assessment(c,plan){
    const title="نتيجة التقييم",a=plan&&plan.assessment;
    if(!a)return this.section("kf-graph",title,"",'<p class="card">مفيش تقييم للطفل ده لسه. الرسم هيظهر هنا لما يتربط بتقييم.</p>');
    const date=this.shownDate({at:a.date}),senses=this.senses(a.results);
    return this.section("kf-graph",title,date?"بتاريخ "+E(date):"",senses?'<div class="card kf-chart">'+this.graph(senses)+'</div>'
      :'<div class="card kf-rows">'+this.row("#/child/"+encodeURIComponent(c.id)+"/plan","نتيجة التقييم موجودة في صفحة الخطة.")+'</div>')},

  /* سبب الإحالة والشاشات ظاهرين، والباقي مطوي. ملاحظات الطفل القديمة من غير مصدر: البرنامج ما سجلش جت منين */
  caseStudy(c,plan){
    const title="دراسة الحالة والتعرض للشاشات",facts=this.facts(c,plan),old=String(c.notes||"").trim();
    const add=(text,spot)=>'<a class="btn ghost" href="#/childform/edit/'+encodeURIComponent(c.id)+'/'+spot+'">'+text+'</a>';
    if(!facts.length&&!old)return this.section("kf-case",title,"",
      '<div class="card"><p>مفيش دراسة حالة مكتوبة، والتعرض للشاشات مش متسجل.</p>'+add("＋ ضيف دراسة الحالة","case")+'</div>');
    /* سطر مصدر واحد للقسم كله، بس لو مفيش ملاحظات قديمة ممكن يتفهم إنه بتاعها */
    const one=facts.length&&!old&&this.oneSource(facts),from=x=>one?'':this.source(x);
    const typed=s=>'<p class="kf-typed">'+E(s)+'</p>';
    const block=(f,label,body)=>'<div data-note="'+f+'"><h3>'+label+'</h3>'+body+'</div>';
    /* خانة واحدة لكل معلومة، ولو ليها قيمتين فقيمة التقييم الأول */
    const note=([f,label])=>{const values=facts.filter(x=>x.f===f);
      return values.length?block(f,label,values.map(x=>'<div>'+typed(x.v)+from(x)+'</div>').join("")):''};
    const screens=x=>{
      if(!x)return '<p>مش متسجل.</p>'+add("＋ سجّل التعرض للشاشات","screens");
      const on=this.SCREENS.filter(([f])=>x.v[f]).map(([,label])=>'<bdi>'+label+'</bdi>').join("، ");
      return (on?'<p><b>'+on+'</b></p>':'')+(x.v.note?typed(x.v.note):'')+from(x)};
    const [ref,...others]=this.NOTES,rest=others.map(note).filter(Boolean);
    if(old)rest.push(block("old","ملاحظات عن الطفل",typed(old)));
    return this.section("kf-case",title,one?this.source(facts[0],"مكتوبة"):"",
      '<div class="card kf-rows">'+note(ref)+block("scr","التعرض للشاشات",screens(facts.find(x=>x.f==="scr")))+'</div>'
      +(rest.length?this.fold("case","باقي دراسة الحالة ("+rest.length+")",'<div class="card kf-rows">'+rest.join("")+'</div>'):''))},

  sessions(c,ss,D){
    const title="آخر الجلسات";
    if(!ss.length)return this.section("kf-sessions",title,"",'<p class="card">لسه ما اتسجلتش جلسات للطفل ده.</p>');
    return this.section("kf-sessions",title,"",'<div class="card kf-rows">'+ss.slice(0,3).map(s=>Views._sessCard(s,D,null,true)).join("")
      +this.row("#/child/"+encodeURIComponent(c.id)+"/sessions","كل الجلسات ("+ss.length+")")+'</div>')},

  async page(v,c){
    const id=encodeURIComponent(c.id),address=location.hash;
    const ss=await Repo.sessions({childId:c.id}),inbox=(await Repo.planVersions(c.id)).filter(x=>x.rec.status==="inbox");
    if(location.hash!==address)return; /* القراءة اتأخرت والمستخدم راح صفحة تانية */
    const ap=Repo.activePlan.get(c.id),plan=ap?ap.plan:null;
    if(this.foldsOf!==c.id){this.folds.clear();this.foldsOf=c.id}
    v.innerHTML='<div id="kf">'+this.who(c,plan)
      +(inbox.length?'<div class="bn"><span>📥 فيه '+inbox.length+' إصدار وارد للخطة لم يُفعّل.</span><a class="btn sm" href="#/child/'+id+'/plan">مراجعة</a></div>':'')
      +'<div class="kf-body">'+this.next(ss)
      +'<section class="kf-sec" id="kf-prog">'+'<div class="card kf-rows">'+this.row("#/child/"+id+"/progress","أرقام التقدم","الحضور، وتقدم كل هدف، والأنشطة")+'</div></section>'
      +this.goals(c,plan)+this.assessment(c,plan)+this.caseStudy(c,plan)+this.sessions(c,ss,Domains.of(plan))
      +'</div><a class="btn big" id="kf-new" href="#/session/new/'+id+'">＋ جلسة جديدة</a></div>';
    this.columns(v,matchMedia(this.WIDE).matches);
    if(typeof Sync!=="undefined")Sync.paint()},

  /* من 768px عمودين، كل واحد بيتملي لوحده. القسم اللي مش موجود بيتساب */
  WIDE:"(min-width:768px)",
  columns(root,wide){
    const body=root.querySelector(".kf-body");if(!body)return;
    const put=(box,names)=>{for(const n of names){const s=body.querySelector("#kf-"+n);if(s)box.append(s)}return box};
    if(wide)body.replaceChildren(...[["next","prog","graph"],["goals","case","sessions"]].map(names=>{
      const col=document.createElement("div");col.className="kf-col";return put(col,names)}));
    else body.replaceChildren(put(document.createDocumentFragment(),this.FLOW));
    body.classList.toggle("two",wide)}
};
/* toggle مش بيطلع لفوق، فبيتسمع وهو نازل */
document.addEventListener("toggle",e=>{const d=e.target;if(d.dataset&&d.dataset.fold)ChildFile.folds[d.open?"add":"delete"](d.dataset.fold)},true);
matchMedia(ChildFile.WIDE).addEventListener("change",e=>ChildFile.columns(document,e.matches));

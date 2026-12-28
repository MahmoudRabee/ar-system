"use strict";
/* =====================================================================================
   AR Session Tracker — ملف الطفل: البيانات اللي الأخصائي بيكتبها
   child.file = { <حقل>: {v, src:"hand", at, by:{id,name}|null} } — الحقل الفاضي من غير مفتاح
   ===================================================================================== */
const ChildFile={
  NOTES:[["ref","سبب الإحالة"],["n1","مشاكل أثناء الحمل"],["n2","مشاكل أثناء الولادة"],["n3","مشاكل بعد الولادة"],["note","ملاحظات أخرى"]],
  SCREENS:[["tv","TV"],["mob","موبايل / تابلت"],["pc","لابتوب / كمبيوتر"]],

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
  /* التاريخ واسم الأخصائي بيتغيروا مع تغيير حقيقي بس. خانة مش موجودة في typed بتفضل زي ما هي */
  stamp(old,typed){
    const out=Object.assign({},old),at=U.now(),by=Staff.stamp();
    for(const [f,x] of Object.entries(typed||{})){
      const v=this.value(f,x);
      if(v===null)delete out[f];
      else if(!out[f]||!this.same(out[f].v,v))out[f]={v,src:"hand",at,by};
    }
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
    const a=plan&&plan.assessment,test=this.fromAssessment(a),file=child&&child.file||{},out=[];
    for(const [f,label] of this.NOTES){
      if(test[f])out.push({f,label,v:test[f],src:"test",at:a.date||""});
      if(file[f])out.push({f,label,v:file[f].v,src:"hand",at:file[f].at});
    }
    if(file.scr)out.push({f:"scr",label:"التعرض للشاشات",v:file.scr.v,src:"hand",at:file.scr.at});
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
    const file=child.file||{},a=plan&&plan.assessment,test=this.fromAssessment(a);
    const s=file.scr&&file.scr.v||{};
    const notes=this.NOTES.map(([f,label])=>{const id=this.BOXES[f],hand=file[f]&&file[f].v;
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
    if(dob.value&&joined.value&&joined.value<dob.value)return this.showError(joined,"التاريخ ده قبل تاريخ ميلاد الطفل. راجع التاريخين.");
    return true},
  showError(box,text){
    const p=document.createElement("p");p.id="cfErr";p.className="err cf-err";p.setAttribute("role","alert");p.textContent=text;
    box.closest(".cf-d").append(p);box.setAttribute("aria-invalid","true");box.setAttribute("aria-describedby",p.id);box.focus();
    return false},
  clearError(){
    const p=document.getElementById("cfErr");if(!p)return;
    const box=p.parentNode.querySelector("[aria-invalid]");if(box){box.removeAttribute("aria-invalid");box.removeAttribute("aria-describedby")}
    p.remove()},

  /* ---------- كلام لسه ما اتحفظش: في الذاكرة بس، عمره ما يتكتب على الجهاز ---------- */
  drafts:new Map(), /* مفتاح الطفل ("new" للجديد) -> {خانة: قيمتها} */
  /* card لسه مرسومة بالقيم المحفوظة. بيرجع الكلام اللي ما اتحفظش ويتابع التغيير، ويرجع الخانات اللي رجّعها */
  keepDraft(card,key){
    const boxes=[...card.querySelectorAll("input:not([type=file]),textarea,select")].map(b=>[b.id||"day"+b.value,b]);
    const prop=b=>b.type==="checkbox"?"checked":"value",base=new Map(boxes.map(([k,b])=>[k,b[prop(b)]]));
    const store=values=>{if(Object.keys(values).length)this.drafts.set(key,values);else this.drafts.delete(key)};
    const saved=this.drafts.get(key)||{},back={},restored=[];
    for(const [k,b] of boxes){
      if(!(k in saved))continue;
      b[prop(b)]=saved[k];
      if(b[prop(b)]!==base.get(k)){back[k]=b[prop(b)];restored.push(b)}}
    store(back);
    card.addEventListener("input",e=>{
      if(e.target.hasAttribute("aria-invalid"))this.clearError();
      const now={};
      /* تاريخ نصه مكتوب قيمته فاضية: لو اتخزن هيرجع فاضي ويمسح المحفوظ */
      for(const [k,b] of boxes)if(!b.validity.badInput&&b[prop(b)]!==base.get(k))now[k]=b[prop(b)];
      store(now)});
    return restored}
};

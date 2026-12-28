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
  oneSource(list){return list.every(x=>x.src===list[0].src&&this.shownDate(x)===this.shownDate(list[0]))}
};

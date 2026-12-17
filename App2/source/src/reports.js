"use strict";
/* =====================================================================================
   AR Session Tracker — التقارير (معاينة + طباعة / حفظ PDF) والتصدير (CSV / JSON)
   كل تقرير: ترويسة AR + علامة مائية خفيفة + تذييل ملكية في كل صفحة + رقم الصفحة + تاريخ الإنشاء
   ===================================================================================== */
const SYM={0:"⊘",1:"✗",2:"○",3:"✓"};
const Reports={
  ts:"",last:null,
  stamp(){const d=new Date();return d.getFullYear()+"-"+U.pad(d.getMonth()+1)+"-"+U.pad(d.getDate())+" "+U.pad(d.getHours())+":"+U.pad(d.getMinutes())},
  uri:k=>"data:image/webp;base64,"+AR_B64[k],
  footLine(){return APP.sig+"  ·  "+APP.ip+"  ·  "+APP.name+" v"+APP.version+"  ·  Generated "+this.ts},
  css(o){o=o||{};const land=!!o.landscape;
    return '*{box-sizing:border-box}html,body{margin:0}'
     +'@page{size:A4'+(land?' landscape':'')+';margin:'+(land?'8mm 9mm 11mm':'13mm 12mm 15mm')+';@bottom-center{content:"'+this.footLine()+'";font:500 7.5px "Montserrat","Cairo",Tahoma,Arial,sans-serif;color:#5b6b80}@bottom-left{content:"صفحة " counter(page) " من " counter(pages);font:9px "Cairo",Tahoma,Arial,sans-serif;color:#5b6b80}}'
     +'body{direction:rtl;font:12px/1.7 "Cairo","IBM Plex Sans Arabic",Tahoma,Arial,sans-serif;color:#1d2939;-webkit-print-color-adjust:exact;print-color-adjust:exact}'
     +'.arwm{position:fixed;left:50%;top:50%;width:'+(land?110:120)+'mm;height:auto;transform:translate(-50%,-50%);opacity:.06;z-index:0;pointer-events:none}'
     +'.doc{position:relative;z-index:1}'
     +'.arstrip{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 0 10px;padding:0 0 6px;border-bottom:2px solid #00A99D;break-inside:avoid}'
     +'.arstrip img{height:'+(land?9:11.5)+'mm;width:auto;display:block;flex:none}'
     +'.arstrip-t{display:flex;flex-direction:column;line-height:1.45;color:#0B2D6B}.arstrip-t b{font:700 '+(land?12.5:15)+'px "Montserrat","Cairo",Tahoma,Arial,sans-serif;text-align:right}'
     +'.arstrip-t .en{font:600 9px "Montserrat",Tahoma,Arial,sans-serif;color:#2c4a7a;text-align:right}.arstrip-t small{font-size:9.5px;color:#5b6b80}'
     +'h1{font-size:'+(land?15:18)+'px;color:#0B2D6B;text-align:center;margin:2px 0 8px}'
     +'h2{font-size:13.5px;color:#0B2D6B;background:#E6EEF6;border-right:4px solid #00A99D;border-radius:3px;margin:12px 0 6px;padding:2px 9px;break-after:avoid}'
     +'h3{font-size:12.5px;color:#0B2D6B;margin:9px 0 3px;break-after:avoid}p{margin:4px 0;orphans:3;widows:3}ul,ol{margin:3px 0;padding-right:20px}'
     +'table{width:100%;border-collapse:collapse;margin:5px 0}tr{break-inside:avoid}thead{display:table-header-group}'
     +'td,th{border:1px solid #c9d6e6;padding:3px 6px;font-size:11px;text-align:right;vertical-align:top}th{background:#0B2D6B;color:#fff;font-weight:700}'
     +'tbody tr:nth-child(even) td{background:#f5f8fc}td.c,th.c{text-align:center}td.nw{white-space:nowrap}'
     +'.info td.l{background:#E6EEF6;font-weight:700;width:17%;color:#0B2D6B}'
     +'.kpis{display:flex;gap:6px;margin:6px 0;break-inside:avoid}.kpi{flex:1;border:1px solid #c9d6e6;border-radius:6px;padding:4px 6px;text-align:center;background:#fbfcfe}'
     +'.kpi b{display:block;font-size:16px;color:#0B2D6B;line-height:1.3}.kpi span{font-size:9.5px;color:#5b6b80}'
     +'.r0{color:#b42318;font-weight:700}.r1{color:#c2410c;font-weight:700}.r2{color:#a16207;font-weight:700}.r3{color:#047857;font-weight:700}'
     +'.up{color:#047857}.dn{color:#b42318}.eq{color:#5b6b80}.muted{color:#5b6b80}.tag{display:inline-block;border:1px solid #c9d6e6;border-radius:9px;padding:0 6px;margin:0 0 0 3px;font-size:10px}'
     +'.box{border:1px solid #c9d6e6;border-radius:6px;padding:5px 8px;margin:6px 0;break-inside:avoid}.box h3{margin-top:0}'
     +'.bar{height:7px;background:#e6eef6;border-radius:4px;overflow:hidden;min-width:60px}.bar i{display:block;height:100%;background:#00A99D}'
     +'.signs{display:flex;gap:24px;margin:22px 0 6px;break-inside:avoid}.signs div{flex:1;border-top:1px dashed #98a2b3;padding-top:3px;text-align:center;font-size:10.5px;color:#5b6b80}'
     +'.arend{display:flex;align-items:center;justify-content:center;gap:8px;margin:14px 0 0;font:500 8.5px "Montserrat",Tahoma,Arial,sans-serif;color:#5b6b80;direction:ltr;break-inside:avoid}.arend img{height:7mm;width:auto}'
     +'@media screen{html{background:#dfe6ef}body{max-width:'+(land?'297mm':'210mm')+';margin:14px auto;background:#fff;padding:'+(land?'9mm':'13mm 12mm')+';box-shadow:0 2px 14px rgba(11,45,107,.18);min-height:'+(land?'210mm':'297mm')+'}.arwm{position:absolute;top:140mm}.screenfoot{display:block}}'
     +'.screenfoot{display:none;margin-top:12px;border-top:1px solid #d5dfeb;padding-top:4px;text-align:center;font:500 8px "Montserrat",Tahoma,Arial,sans-serif;color:#5b6b80;direction:ltr}'
     +(o.extra||"")},
  /* هوية AR: الرمز المعتمد (mark) كما هو + اسم المنتج كنص — بدون شعار بديل */
  strip(sub){return '<div class="arstrip"><div class="arstrip-t"><b dir="ltr">'+E(APP.name)+'</b><span class="en" dir="ltr">AR · Ahmed Rabie · v'+E(APP.version)+'</span><small>'+(sub?E(sub)+' · ':'')+'تاريخ إنشاء التقرير: <bdi dir="ltr">'+E(this.ts)+'</bdi></small></div><img src="'+this.uri("mark")+'" alt="AR — Ahmed Rabie"></div>'},
  end(){return '<div class="arend"><img src="'+this.uri("mark")+'" alt=""><span>'+E(APP.sig)+'  ·  '+E(APP.ip)+'</span></div>'},
  doc(title,body,o){this.ts=this.ts||this.stamp();
    return '<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+E(title)+'</title>'
     +'<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&family=Montserrat:wght@500;600&display=swap" rel="stylesheet"><style>'+this.css(o)+'</style></head><body>'
     +'<img class="arwm" src="'+this.uri("mark")+'" alt="" aria-hidden="true"><div class="doc">'+body+'</div><div class="screenfoot">'+E(this.footLine())+'</div></body></html>'},
  /* معاينة داخل التطبيق + طباعة/حفظ PDF */
  show(title,html){this.last={title,html};this.ts="";
    const o=UI.$("#rpv");o.innerHTML='<div class="rpv-bar"><b>'+E(title)+'</b><span class="grow"></span><button class="btn" id="rpvPrint">🖨️ طباعة / حفظ PDF</button><button class="btn ghost" id="rpvTab">↗ نافذة جديدة</button><button class="btn ghost" id="rpvClose">إغلاق</button></div><iframe id="rpvf" title="معاينة التقرير"></iframe><p class="rpv-hint">للحفظ PDF: من نافذة الطباعة اختر «حفظ بصيغة PDF»، وفعّل «رسومات الخلفية».</p>';
    o.hidden=false;document.body.classList.add("noscroll");const f=o.querySelector("#rpvf");f.srcdoc=html;
    const close=()=>{o.hidden=true;o.innerHTML="";document.body.classList.remove("noscroll");document.removeEventListener("keydown",esc,true)};const esc=e=>{if(e.key==="Escape")close()};document.addEventListener("keydown",esc,true);
    o.querySelector("#rpvClose").onclick=close;
    o.querySelector("#rpvPrint").onclick=()=>{try{f.contentWindow.focus();f.contentWindow.print()}catch(e){UI.toast("تعذّر فتح الطباعة — استخدم «نافذة جديدة».","bad")}};
    o.querySelector("#rpvTab").onclick=()=>{const u=URL.createObjectURL(new Blob([html],{type:"text/html"}));window.open(u,"_blank");setTimeout(()=>URL.revokeObjectURL(u),120000)};
    o.querySelector("#rpvPrint").focus()},
  /* ---------------- أدوات مشتركة ---------------- */
  ctx(childId){const c=Repo.children.get(childId)||{id:childId,name:"(طفل غير موجود)"},ap=Repo.activePlan.get(childId),plan=ap?ap.plan:null;return {c,ap,plan,D:Domains.of(plan)}},
  resp(v,D){if(typeof v!=="number")return '<span class="muted">—</span>';const r=D.response.find(x=>x.v===v);return '<span class="r'+v+'">'+E(r?r.s+" "+r.t:v)+'</span>'},
  pct(v,max){return v==null?"—":Math.round(v/max*100)+"%"},
  trend(t){if(t==null)return '<span class="muted">—</span>';if(t>0.15)return '<span class="up">▲ تحسن</span>';if(t<-0.15)return '<span class="dn">▼ تراجع</span>';return '<span class="eq">● ثابت</span>'},
  bar(v,max){return v==null?"":'<div class="bar"><i style="width:'+Math.round(v/max*100)+'%"></i></div>'},
  info(c,plan,extra){const pairs=[["اسم الطفل",c.name],["العمر",U.age(c.dob)||"—"],["تاريخ الميلاد",c.dob?U.fmtDate(c.dob):"—"],["الجهة / المجموعة",c.label||"—"],
      ["الخطة الحالية",plan?plan.title+" (v"+(plan.localRev||1)+")":"—"],["التخصص",plan?Domains.of(plan).label:"—"],["الأخصائي",(plan&&plan.specialist&&plan.specialist.name)||Meta.settings().specialist||"—"]].concat(extra||[]);
    const rows=[];for(let i=0;i<pairs.length;i+=2)rows.push(pairs.slice(i,i+2));
    return '<table class="info"><tbody>'+rows.map(r=>'<tr>'+r.map((x,j)=>'<td class="l">'+E(x[0])+'</td><td'+(r.length===1?' colspan="3"':'')+'>'+E(x[1])+'</td>').join("")+'</tr>').join("")+'</tbody></table>'},
  goalText(plan,id){const g=(plan&&plan.goals||[]).find(x=>x.id===id);return g?g.text:id},
  /* (1.4.1) نص الهدف زي ما كان وقت الجلسة (Ident.goal) — التقارير بتستنى Ident.ensure قبلها */
  goalAt(s,gid,a){const r=Ident.goal(s,gid,a,this.ixOf(s.childId));return r&&r.text?r.text:"هدف من خطة سابقة"},
  /* الفهرس بيتحمّل في أول كل تقرير ويتمسك هنا (مش من الذاكرة العامة) — لو المزامنة أو تبويب تاني حدّثوا الذاكرة في النص، التقرير ما يتغيّرش */
  ix:new Map(),ixOf(id){return this.ix.get(id)||Ident.get(id)},
  async prep(ids){const m=await Ident.ensureMany([].concat(ids));m.forEach((v,k)=>this.ix.set(k,v));return m},
  att:s=>s.attendance==="present"?"حضر":s.attendance==="absent"?"غياب":"اعتذار",
  kpis(list){return '<div class="kpis">'+list.map(([v,t])=>'<div class="kpi"><b>'+E(v)+'</b><span>'+E(t)+'</span></div>').join("")+'</div>'},
  sessDetail(s,plan,D,withChild){const as=D.assist;
    let h='<div class="box"><h3>'+(withChild?E((Repo.children.get(s.childId)||{}).name||"")+" — ":"")+E(U.fmtDay(s.date))+(s.time?" · "+E(s.time):"")+(s.durationMin?" · "+E(s.durationMin)+" د":"")+(s.attendance!=="present"?' · <span class="dn">'+this.att(s)+'</span>':'')+'</h3>';
    if(s.attendance==="present"){
      if((s.goals||[]).length)h+='<p><b>الأهداف:</b> '+s.goals.map(g=>E(this.goalAt(s,g,null))).join("، ")+'</p>';
      if((s.activities||[]).length)h+='<table><colgroup><col style="width:34%"><col style="width:22%"><col style="width:13%"><col style="width:12%"><col></colgroup><thead><tr><th>النشاط</th><th>الهدف</th><th class="c">الاستجابة</th><th class="c">المساعدة</th><th>ملاحظة</th></tr></thead><tbody>'+s.activities.map(a=>'<tr><td>'+E(a.title)+(a.mode?' <small>('+E(SessInfo.mode(a.mode))+')</small>':'')+'</td><td>'+(a.goalId?E(String(this.goalAt(s,a.goalId,a)).slice(0,90)):'<span class="muted">مش محدد</span>')+'</td><td class="c nw">'+this.resp(a.response,D)+'</td><td class="c">'+E((as.find(x=>x.v===a.assist)||{}).t||"—")+'</td><td>'+E(a.notes||"")+'</td></tr>').join("")+'</tbody></table>';
      if((s.behaviorTags||[]).length||s.behavior)h+='<p><b>السلوك:</b> '+E([(s.behaviorTags||[]).join("، "),s.behavior].filter(Boolean).join(" — "))+'</p>';
      if((s.difficultyTags||[]).length||s.difficulties)h+='<p><b>الصعوبات:</b> '+E([(s.difficultyTags||[]).join("، "),s.difficulties].filter(Boolean).join(" — "))+'</p>';
    }
    if(s.notes)h+='<p><b>ملاحظات الأخصائي:</b> '+E(s.notes)+'</p>';
    if(s.next)h+='<p><b>المطلوب في الجلسة القادمة:</b> '+E(s.next)+'</p>';
    h+='<p class="muted small">المصدر: '+E(SessInfo.source(s))+(SessInfo.by(s)?' · الأخصائي: '+E(SessInfo.by(s)):'')+'</p>';
    return h+'</div>'},
  sessTable(list,D){const mx=D.response.length-1;
    return '<table><thead><tr><th>التاريخ</th><th class="c">الوقت</th><th class="c">المدة</th><th class="c">الحضور</th><th class="c">الأنشطة</th><th class="c">متوسط الاستجابة</th><th>ملاحظات</th><th>المصدر</th></tr></thead><tbody>'
     +list.map(s=>'<tr><td>'+E(U.fmtDate(s.date))+'</td><td class="c">'+E(s.time||"—")+'</td><td class="c">'+E(s.durationMin||"—")+'</td><td class="c">'+this.att(s)+'</td><td class="c">'+((s.activities||[]).length||"—")+'</td><td class="c">'+this.pct(Progress.sessionAvg(s),mx)+'</td><td>'+E(String(s.notes||"").slice(0,140))+'</td><td><small>'+E(SessInfo.source(s))+(SessInfo.by(s)?' · '+E(SessInfo.by(s)):'')+'</small></td></tr>').join("")+'</tbody></table>'},
  goalsTable(P,D){const mx=D.response.length-1;if(!P.goals.length)return '<p class="muted">لا توجد أهداف في الخطة.</p>';
    const na='<span class="muted">بيانات غير كافية</span>';
    return '<table><thead><tr><th>الهدف</th><th class="c">المدى</th><th class="c">جلسات فيها بيانات للهدف</th><th class="c">المتوسط</th><th class="c">النصف الأول</th><th class="c">النصف الثاني</th><th class="c">الاتجاه</th></tr></thead><tbody>'
     +P.goals.map(g=>'<tr><td>'+E(g.goal.text)+(g.goal.criteria?'<br><small class="muted">معيار النجاح: '+E(g.goal.criteria)+'</small>':'')+((g.wording||[]).length>1?'<br><small class="muted">الصياغة اتغيرت — كانت: '+E(g.wording.filter(w=>w!==g.goal.text).map(w=>"«"+String(w).slice(0,60)+"»").join("، "))+'</small>':'')+'</td><td class="c">'+(g.goal.term==="long"?"طويل":"قصير")+'</td><td class="c">'+g.count+'</td><td class="c">'+(g.avg==null&&g.count?na:this.pct(g.avg,mx)+this.bar(g.avg,mx))+'</td><td class="c">'+(g.insufficient?"—":this.pct(g.first,mx))+'</td><td class="c">'+(g.insufficient?"—":this.pct(g.second,mx))+'</td><td class="c">'+(g.insufficient?na:this.trend(g.trend))+'</td></tr>').join("")+'</tbody></table>'
      +'<p class="muted small">تقدم كل هدف محسوب من استجابات الأنشطة المربوطة بيه بس. الاتجاه بيظهر لما يبقى فيه '+Progress.MIN_TREND+' جلسات فيها بيانات للهدف في كل نص من الفترة، والمتوسط من '+Progress.MIN_AVG+' جلسات. التقرير ده وصف للبيانات، والقرار المهني للأخصائي.</p>'},
  /* (1.4.1) أهداف من خطط سابقة (اتشالت أو اتبدّلت): بياناتها بتظهر بصياغتها وقت الجلسات، ومش بتتحسب على أهداف الخطة الحالية */
  earlierTable(P,D){const L=(P&&P.earlier||[]).filter(g=>g.count||g.worked);if(!L.length)return "";const mx=D.response.length-1;
    return '<h3>أهداف من خطط سابقة</h3><table><thead><tr><th>الهدف (بصياغته وقت الجلسات)</th><th class="c">المدى</th><th class="c">جلسات فيها بيانات للهدف</th><th class="c">المتوسط</th><th class="c">آخر جلسة</th></tr></thead><tbody>'
      +L.map(g=>'<tr><td>'+E(g.goal.text||"هدف من خطة سابقة")+'</td><td class="c">'+(g.goal.term==="long"?"طويل":"قصير")+'</td><td class="c">'+g.count+'</td><td class="c">'+(g.avg==null?'<span class="muted">—</span>':this.pct(g.avg,mx))+'</td><td class="c">'+E(g.last?U.fmtDate(g.last):"—")+'</td></tr>').join("")+'</tbody></table>'},
  /* (1.4.0) مقارنة كل هدف بين فترتين. مفيش مقارنة لمتوسط بيخلط أهداف مختلفة، ومفيش تغيّر من غير بيانات كافية في الفترتين */
  goalsDelta(plan,A,B,la,lb,mx){const gs=(plan&&plan.goals||[]).map((g,i)=>({g,a:A.goals[i],b:B.goals[i]})).filter(x=>x.a&&x.b&&(x.a.count||x.b.count));
    const na='<span class="muted">بيانات غير كافية</span>';
    return '<h3>كل هدف لوحده</h3>'+(gs.length?'<table><thead><tr><th>الهدف</th><th class="c">'+E(la)+'<br><small>جلسات فيها بيانات / متوسط</small></th><th class="c">'+E(lb)+'<br><small>جلسات فيها بيانات / متوسط</small></th><th class="c">التغير</th></tr></thead><tbody>'
      +gs.map(x=>{const d=Progress.delta(x.a,x.b);return '<tr><td>'+E(x.g.text)+'</td><td class="c">'+x.a.count+' / '+this.pct(x.a.mean,mx)+'</td><td class="c">'+x.b.count+' / '+this.pct(x.b.mean,mx)+'</td><td class="c">'+(d==null?na:this.trend(d))+'</td></tr>'}).join("")+'</tbody></table>'
      +'<p class="muted small">التغيّر بيظهر لما يبقى فيه '+Progress.MIN_TREND+' جلسات على الأقل فيها بيانات للهدف في كل فترة. متوسط كل الاستجابات بيخلط أهداف مختلفة، فمش بيتقاس بيه تقدم.</p>'
      :'<p class="muted">مفيش بيانات مربوطة بالأهداف في الفترتين.</p>')},
  adherence(A){if(!A)return "";
    return '<h2>الالتزام بالخطة</h2><table><tbody><tr><td>جلسات حضور</td><td class="c">'+A.present+(A.planned!=null?' من '+A.planned+' مخطط ('+A.spw+' في الأسبوع)':' <small class="muted">(الخطة مفيهاش عدد جلسات في الأسبوع)</small>')+'</td></tr>'
      +'<tr><td>أنشطة من الخطة / أنشطة تانية</td><td class="c">'+A.fromPlan+' / '+A.other+'</td></tr>'
      +(A.phaseTotal?'<tr><td>أنشطة المرحلة الحالية'+(A.phase?' ('+E(A.phase)+')':'')+' اللي اتنفذت مرة على الأقل</td><td class="c">'+A.phaseCovered+' من '+A.phaseTotal+'</td></tr>':'')+'</tbody></table>'
      +(A.phaseMissing.length&&A.phaseMissing.length<=12?'<p class="small"><b>لسه ما اتنفذتش في الفترة:</b> '+A.phaseMissing.map(t=>E(t)).join("، ")+'</p>':'')
      +'<p class="muted small">وصف لمطابقة الجلسات للخطة، مش حكم على الأخصائي أو الطفل.</p>'},
  /* (1.4.0) جودة البيانات: اللي مش داخل في الحساب وسببه، علشان التقرير ما يبانش أوثق من بياناته */
  quality(P){const q=P&&P.quality;if(!q)return "";const it=[[q.unlinkedActs,"نشاط من غير هدف محدد، فمش محسوب لأي هدف"],[q.noResponse,"نشاط من غير استجابة"],[q.noActivities,"جلسة حضور من غير أنشطة"],
      [q.legacy,"جلسة قديمة من التطبيق الأول، مش داخلة في حساب التقدم"],[q.conflicts,"جلسة اتعدّلت في مكانين ومحتاجة مراجعة، مش داخلة في الحساب"],[q.earlierGoals,"هدف من خطط سابقة (اتشال أو اتبدّل) — بياناته في جدول «أهداف من خطط سابقة» ومش محسوبة على أهداف الخطة الحالية"]].filter(x=>x[0]);
    return '<h2>جودة البيانات</h2>'+(it.length?'<ul>'+it.map(x=>'<li><b>'+x[0]+'</b> '+E(x[1])+'</li>').join("")+'</ul>':'<p class="muted">كل الجلسات في الفترة فيها بيانات كاملة ومربوطة بالأهداف.</p>')},
  actsTable(P,D){const mx=D.response.length-1;if(!P.activities.length)return "";
    return '<table><thead><tr><th>النشاط</th><th class="c">مرات التنفيذ</th><th class="c">متوسط الاستجابة</th></tr></thead><tbody>'+P.activities.map(a=>'<tr><td>'+E(a.title)+'</td><td class="c">'+a.n+'</td><td class="c">'+this.pct(a.avg,mx)+this.bar(a.avg,mx)+'</td></tr>').join("")+'</tbody></table>'},
  key(D){return '<p class="muted">مقياس الاستجابة: '+D.response.slice().reverse().map(r=>'<span class="r'+r.v+'">'+E(r.s+" "+r.t)+'</span>').join(" · ")+'</p>'},

  /* ---------------- 1) تقرير جلسة ---------------- */
  async session(id){const s=await Repo.session(id);if(!s)return;await this.prep(s.childId);const {c,plan,D}=this.ctx(s.childId);this.ts=this.stamp();
    const body=this.strip("تقرير جلسة")+'<h1>تقرير جلسة — '+E(c.name)+'</h1>'+this.info(c,plan,[["تاريخ الجلسة",U.fmtDay(s.date)],["الوقت / المدة",[s.time,s.durationMin?s.durationMin+" دقيقة":""].filter(Boolean).join(" · ")||"—"]])
      +this.sessDetail(s,plan,D)+this.key(D)+'<div class="signs"><div>توقيع الأخصائي</div><div>اطلاع ولي الأمر</div></div>'+this.end();
    return this.out("تقرير جلسة — "+c.name,body)},
  /* ---------------- 2) تقرير يومي ---------------- */
  async daily(date){const ss=(await Repo.sessions({date})).sort((a,b)=>String(a.time||"").localeCompare(b.time||""));await this.prep(ss.map(s=>s.childId));this.ts=this.stamp();
    const pres=ss.filter(s=>s.attendance==="present"),avgs=pres.map(s=>Progress.sessionAvg(s)).filter(x=>x!=null),mx=3;
    let body=this.strip("تقرير يومي")+'<h1>تقرير الجلسات اليومي — '+E(U.fmtDay(date))+'</h1>'
      +this.kpis([[ss.length,"جلسة مسجلة"],[new Set(ss.map(s=>s.childId)).size,"طفل"],[pres.length,"حضور"],[ss.length-pres.length,"غياب / اعتذار"],[avgs.length?Math.round(Progress.avg(avgs)/mx*100)+"%":"—","متوسط الاستجابة"]]);
    if(!ss.length)body+='<p class="muted">لا توجد جلسات مسجلة في هذا اليوم.</p>';
    else{body+='<h2>ملخص الجلسات</h2><table><thead><tr><th>الطفل</th><th class="c">الوقت</th><th class="c">المدة</th><th class="c">الحضور</th><th class="c">الأنشطة</th><th class="c">متوسط الاستجابة</th></tr></thead><tbody>'
        +ss.map(s=>{const {c,D}=this.ctx(s.childId);return '<tr><td>'+E(c.name)+'</td><td class="c">'+E(s.time||"—")+'</td><td class="c">'+E(s.durationMin||"—")+'</td><td class="c">'+this.att(s)+'</td><td class="c">'+((s.activities||[]).length||"—")+'</td><td class="c">'+this.pct(Progress.sessionAvg(s),D.response.length-1)+'</td></tr>'}).join("")+'</tbody></table>';
      body+='<h2>تفاصيل الجلسات والملاحظات</h2>'+ss.map(s=>{const {plan,D}=this.ctx(s.childId);return this.sessDetail(s,plan,D,true)}).join("")}
    body+='<div class="signs"><div>توقيع الأخصائي</div><div>اعتماد المشرف</div></div>'+this.end();
    return this.out("تقرير يومي — "+date,body)},
  /* ---------------- 3) تقرير شهري لطفل (مع مقارنة بالشهر السابق) ---------------- */
  async monthly(childId,ym){await this.prep(childId);const {c,plan,D}=this.ctx(childId),mx=D.response.length-1;this.ts=this.stamp();
    const cur=(await Repo.sessions({childId,from:ym+"-01",to:ym+"-31"})).reverse(),pym=U.shiftYM(ym,-1),prev=await Repo.sessions({childId,from:pym+"-01",to:pym+"-31"});
    const P=Progress.summary(cur,plan,this.ixOf(childId)),PP=Progress.summary(prev,plan,this.ixOf(childId)),all=Progress.meanOf(cur),pall=Progress.meanOf(prev);
    let body=this.strip("تقرير شهري")+'<h1>التقرير الشهري — '+E(c.name)+' — '+E(U.fmtYM(ym))+'</h1>'+this.info(c,plan)
      +this.kpis([[P.total,"جلسة في الشهر"],[P.present,"حضور"],[P.absent,"غياب / اعتذار"],[P.attendance==null?"—":P.attendance+"%","نسبة الحضور"],[this.pct(all,mx),"متوسط كل الاستجابات"]])
      +'<h2>المقارنة بالشهر السابق ('+E(U.fmtYM(pym))+')</h2><table><thead><tr><th>المؤشر</th><th class="c">'+E(U.fmtYM(pym))+'</th><th class="c">'+E(U.fmtYM(ym))+'</th><th class="c">التغير</th></tr></thead><tbody>'
      +'<tr><td>عدد الجلسات</td><td class="c">'+PP.total+'</td><td class="c">'+P.total+'</td><td class="c">'+(P.total-PP.total>0?"+":"")+(P.total-PP.total)+'</td></tr>'
      +'<tr><td>نسبة الحضور</td><td class="c">'+(PP.attendance==null?"—":PP.attendance+"%")+'</td><td class="c">'+(P.attendance==null?"—":P.attendance+"%")+'</td><td class="c">'+(P.attendance!=null&&PP.attendance!=null?(P.attendance-PP.attendance>0?"+":"")+(P.attendance-PP.attendance)+"%":"—")+'</td></tr>'
      +'<tr><td>متوسط كل الاستجابات <small class="muted">(وصف بس)</small></td><td class="c">'+this.pct(pall,mx)+'</td><td class="c">'+this.pct(all,mx)+'</td><td class="c">—</td></tr></tbody></table>'
      +this.goalsDelta(plan,PP,P,U.fmtYM(pym),U.fmtYM(ym),mx);
    body+='<h2>جلسات الشهر</h2>'+(cur.length?this.sessTable(cur,D):'<p class="muted">لا توجد جلسات مسجلة في هذا الشهر.</p>');
    body+='<h2>تقدم الأهداف خلال الشهر</h2>'+(P.goals.some(g=>g.count)?this.goalsTable({goals:P.goals.filter(g=>g.count)},D):'<p class="muted">مفيش بيانات مربوطة بالأهداف في الشهر ده.</p>')+this.earlierTable(P,D)+this.quality(P);
    body+=this.adherence(Progress.adherence(cur,plan,ym+"-01",U.lastDay(ym),this.ixOf(childId)));
    if(P.activities.length)body+='<h2>الأنشطة المنفذة</h2>'+this.actsTable(P,D);
    const notes=cur.filter(s=>s.difficulties||(s.difficultyTags||[]).length||s.next);
    if(notes.length)body+='<h2>الصعوبات والتوصيات</h2><table><thead><tr><th>التاريخ</th><th>الصعوبات</th><th>المطلوب للجلسة القادمة</th></tr></thead><tbody>'+notes.map(s=>'<tr><td>'+E(U.fmtDate(s.date))+'</td><td>'+E([(s.difficultyTags||[]).join("، "),s.difficulties].filter(Boolean).join(" — "))+'</td><td>'+E(s.next||"")+'</td></tr>').join("")+'</tbody></table>';
    body+=this.key(D)+'<div class="signs"><div>توقيع الأخصائي</div><div>اعتماد المشرف</div><div>اطلاع ولي الأمر</div></div>'+this.end();
    return this.out("تقرير شهري — "+c.name+" — "+ym,body)},
  /* ---------------- 4) تقرير شامل لفترة ---------------- */
  async period(childId,from,to){await this.prep(childId);const {c,plan,D}=this.ctx(childId),mx=D.response.length-1;this.ts=this.stamp();
    const ss=(await Repo.sessions({childId,from:from||"",to:to||"9999"})).reverse(),P=Progress.summary(ss,plan,this.ixOf(childId));
    const all=Progress.meanOf(ss);
    let body=this.strip("تقرير شامل")+'<h1>التقرير الشامل — '+E(c.name)+'</h1><p style="text-align:center" class="muted">الفترة: '+E(from?U.fmtDate(from):"من البداية")+' — '+E(to?U.fmtDate(to):"حتى اليوم")+'</p>'+this.info(c,plan)
      +this.kpis([[P.total,"إجمالي الجلسات"],[P.attendance==null?"—":P.attendance+"%","نسبة الحضور"],[this.pct(all,mx),"متوسط كل الاستجابات"],[P.goalsTrend+" / "+P.goals.length,"أهداف بياناتها كافية للاتجاه"]]);
    if(plan){const gl=plan.goals.filter(g=>g.term==="long"),gs=plan.goals.filter(g=>g.term!=="long"),cp=UTP.currentPhase(plan);
      body+='<h2>الخطة العلاجية</h2>'+(gl.length?'<h3>الأهداف طويلة المدى</h3><ol>'+gl.map(g=>'<li>'+E(g.text)+'</li>').join("")+'</ol>':'')+(gs.length?'<h3>الأهداف قصيرة المدى</h3><ol>'+gs.map(g=>'<li>'+E(g.text)+'</li>').join("")+'</ol>':'')
        +(cp?'<p><b>المرحلة الحالية:</b> '+E(cp.title)+'</p>':'')}
    body+='<h2>تقدم الأهداف</h2>'+this.goalsTable(P,D)+this.earlierTable(P,D)+this.quality(P)+this.adherence(Progress.adherence(ss,plan,from,to,this.ixOf(childId)));
    if(P.activities.length)body+='<h2>الأنشطة</h2>'+this.actsTable({activities:P.activities.slice(0,25)},D);
    body+='<h2>سجل الجلسات</h2>'+(ss.length?this.sessTable(ss,D):'<p class="muted">لا توجد جلسات في الفترة.</p>');
    const tl=ss.filter(s=>s.notes||s.difficulties||s.next||s.behavior);
    if(tl.length)body+='<h2>الملاحظات عبر الجلسات</h2>'+tl.map(s=>'<p><b>'+E(U.fmtDate(s.date))+':</b> '+E([s.notes,s.behavior&&"السلوك: "+s.behavior,s.difficulties&&"الصعوبات: "+s.difficulties,s.next&&"القادمة: "+s.next].filter(Boolean).join(" — "))+'</p>').join("");
    if(plan&&plan.recommendations.length)body+='<h2>توصيات الخطة</h2><ol>'+plan.recommendations.map(r=>'<li>'+E(r.text)+'</li>').join("")+'</ol>';
    body+=this.key(D)+'<div class="signs"><div>توقيع الأخصائي</div><div>اعتماد المشرف</div></div>'+this.end();
    return this.out("تقرير شامل — "+c.name,body)},
  /* ---------------- 5) ملخص تقدم الأهداف ---------------- */
  async goals(childId,from,to){await this.prep(childId);const {c,plan,D}=this.ctx(childId);this.ts=this.stamp();
    const ss=await Repo.sessions({childId,from:from||"",to:to||"9999"}),P=Progress.summary(ss,plan,this.ixOf(childId));
    let body=this.strip("ملخص تقدم الأهداف")+'<h1>ملخص تقدم الأهداف — '+E(c.name)+'</h1><p style="text-align:center" class="muted">الفترة: '+E(from?U.fmtDate(from):"من البداية")+' — '+E(to?U.fmtDate(to):"حتى اليوم")+' · '+P.present+' جلسة حضور</p>'+this.info(c,plan)
      +'<h2>الأهداف</h2>'+this.goalsTable(P,D)+this.earlierTable(P,D)+this.quality(P)
      +this.key(D)+'<div class="signs"><div>توقيع الأخصائي</div><div>اعتماد المشرف</div></div>'+this.end();
    return this.out("تقدم الأهداف — "+c.name,body)},
  /* ---------------- 6) مقارنة فترتين ---------------- */
  async compare(childId,a,b){await this.prep(childId);const {c,plan,D}=this.ctx(childId),mx=D.response.length-1;this.ts=this.stamp();
    const sA=await Repo.sessions({childId,from:a.from||"",to:a.to||"9999"}),sB=await Repo.sessions({childId,from:b.from||"",to:b.to||"9999"});
    const A=Progress.summary(sA,plan,this.ixOf(childId)),B=Progress.summary(sB,plan,this.ixOf(childId));
    const mA=Progress.meanOf(sA),mB=Progress.meanOf(sB);
    const lab=r=>(r.from?U.fmtDate(r.from):"البداية")+" — "+(r.to?U.fmtDate(r.to):"اليوم");
    let body=this.strip("مقارنة فترتين")+'<h1>مقارنة فترتين — '+E(c.name)+'</h1>'+this.info(c,plan)
      +'<table><thead><tr><th>المؤشر</th><th class="c">الفترة (أ)<br><small>'+E(lab(a))+'</small></th><th class="c">الفترة (ب)<br><small>'+E(lab(b))+'</small></th><th class="c">التغير</th></tr></thead><tbody>'
      +'<tr><td>عدد الجلسات</td><td class="c">'+A.total+'</td><td class="c">'+B.total+'</td><td class="c">'+(B.total-A.total>0?"+":"")+(B.total-A.total)+'</td></tr>'
      +'<tr><td>نسبة الحضور</td><td class="c">'+(A.attendance==null?"—":A.attendance+"%")+'</td><td class="c">'+(B.attendance==null?"—":B.attendance+"%")+'</td><td class="c">'+(A.attendance!=null&&B.attendance!=null?(B.attendance-A.attendance>0?"+":"")+(B.attendance-A.attendance)+"%":"—")+'</td></tr>'
      +'<tr><td>متوسط كل الاستجابات <small class="muted">(وصف بس)</small></td><td class="c">'+this.pct(mA,mx)+'</td><td class="c">'+this.pct(mB,mx)+'</td><td class="c">—</td></tr></tbody></table>';
    body+=this.goalsDelta(plan,A,B,"(أ)","(ب)",mx)+this.quality(B);
    body+=this.key(D)+this.end();
    return this.out("مقارنة فترتين — "+c.name,body)},
  /* ---------------- 7) ورقة متابعة الشهر الورقية (نفس ورقة التطبيق الأول: أنشطة × 4 أسابيع) ---------------- */
  SHEET_ROWS:21,STAGE_SHORT:["عامة","سمعي/بصري","تدريجي","كلي","إدراك ولغة"],WEEKS:["الأسبوع الأول","الأسبوع الثاني","الأسبوع الثالث","الأسبوع الرابع"],
  async sheetData(childId,ym,filled,pw){await this.prep(childId);const {c,plan,D}=this.ctx(childId);pw=Math.max(1,Math.min(7,pw||(plan&&plan.schedule&&plan.schedule.sessionsPerWeek)||3));
    const caps=[pw,pw,pw,pw+(pw>=6?3:0)],total=caps.reduce((a,b)=>a+b,0),off=[0,caps[0],caps[0]+caps[1],caps[0]+caps[1]+caps[2]];
    const R={rows:[],dates:Array(total).fill(""),notes:[],extra:0,pw,caps,total,c,plan,D},seen=new Map();
    const ss=filled?(await Repo.sessions({childId,from:ym+"-01",to:ym+"-31"})).sort((a,b)=>(a.date+(a.time||"")).localeCompare(b.date+(b.time||""))):[];
    const slots=Array(total).fill(null),cnt=[0,0,0,0],wk=d=>Math.min(3,Math.floor((parseInt(d.slice(8,10),10)-1)/7));
    ss.forEach(s=>{const w=wk(s.date);if(cnt[w]<caps[w]){slots[off[w]+cnt[w]]=s;cnt[w]++}else R.extra++});
    const keyOf=a=>a.activityId||("t:"+a.title),phaseOf=id=>{const ph=(plan&&plan.phases||[]).find(p=>(p.activityIds||[]).includes(id));return ph?(plan.domain==="sensory-integration"?this.STAGE_SHORT[(ph.order||1)-1]||ph.title:ph.title):""};
    const label=a=>{const ref=a.ref||((plan&&plan.activities||[]).find(x=>x.id===a.activityId)||{}).ref;return (ref&&typeof ref.id==="number"?"("+ref.id+") ":"")+a.title};
    const add=(k,title,ph)=>{if(!seen.has(k)){const r={k,title,stage:ph,cells:Array(total).fill("")};seen.set(k,r);R.rows.push(r)}return seen.get(k)};
    ss.forEach(s=>(s.activities||[]).forEach(a=>add(keyOf(a),label(a),phaseOf(a.activityId))));
    const phs=(plan&&plan.phases||[]).slice().sort((a,b)=>(a.order||0)-(b.order||0));
    if(plan){phs.forEach(ph=>UTP.phaseActivities(plan,ph).forEach(a=>add(a.id,label(a),phaseOf(a.id))));plan.activities.forEach(a=>add(a.id,label(a),phaseOf(a.id)))}
    slots.forEach((s,k)=>{if(!s)return;const dd=parseInt(s.date.slice(8,10),10);R.dates[k]=pw>=5?String(dd):dd+"/"+parseInt(s.date.slice(5,7),10);
      if(s.attendance!=="present"){R.rows.forEach(r=>{r.cells[k]="غ"});return}
      (s.activities||[]).forEach(a=>{const r=seen.get(keyOf(a));if(r)r.cells[k]=typeof a.response==="number"?SYM[a.response]:"•"})});
    ss.forEach(s=>{const parts=[];if(s.attendance!=="present")parts.push(this.att(s));if(s.notes)parts.push(s.notes);(s.activities||[]).forEach(a=>{if(a.notes)parts.push(a.title.slice(0,30)+": "+a.notes)});if(s.next)parts.push("القادمة: "+s.next);
      if(parts.length)R.notes.push({day:String(parseInt(s.date.slice(8,10),10)),text:parts.join(" — ")})});
    while(R.rows.length<this.SHEET_ROWS)R.rows.push({k:null,title:"",stage:"",cells:Array(total).fill("")});
    return R},
  async sheet(childId,ym,filled,pw){const R=await this.sheetData(childId,ym,filled,pw),c=R.c;this.ts=this.stamp();
    const p=R.pw,fz=p<=3?10:p===4?9:p<=5?8:7,nmw=p<=3?84:p===4?72:p<=5?60:50,mx=p<=3?54:p===4?46:p<=5?38:32,cell=x=>'<td>'+E(x)+'</td>';
    const head="متابعة جلسات "+(c.sex==="f"?"الطفلة":"الطفل")+": "+c.name+"      عن شهر: "+ym.slice(5,7)+" / "+ym.slice(0,4);
    const extra='table.sheet{table-layout:fixed;margin:3px 0}table.sheet td,table.sheet th{font-size:'+fz+'px;padding:1px 3px;height:6.1mm;text-align:center;border:1px solid #c9d6e6}table.sheet td.nm{text-align:right;overflow:hidden;white-space:nowrap}table.sheet tbody tr:nth-child(even) td{background:#fff}.dt td{background:#E6EEF6!important}.keyl{font-size:10px;margin:2px 0 3px;text-align:center}.nt td{height:8.4mm}';
    const cols='<colgroup><col style="width:7mm"><col style="width:19mm"><col style="width:'+nmw+'mm">'+Array(R.total).fill('<col>').join("")+'</colgroup>';
    const t1='<table class="sheet">'+cols+'<thead><tr><th>م</th><th>المرحلة</th><th style="text-align:right">اسم النشاط / التمرين</th>'+this.WEEKS.map((w,i)=>'<th colspan="'+R.caps[i]+'">'+w+'</th>').join("")+'</tr></thead><tbody><tr class="dt"><td></td><td></td><td style="text-align:right">'+(p>=5?"اليوم":"التاريخ")+'</td>'+R.dates.map(cell).join("")+'</tr>'
      +R.rows.map((r,i)=>'<tr><td>'+(i+1)+'</td><td>'+E(r.stage)+'</td><td class="nm">'+E(r.title.length>mx?r.title.slice(0,mx)+"…":r.title)+'</td>'+r.cells.map(cell).join("")+'</tr>').join("")+'</tbody></table>';
    const nr=R.notes.slice();while(nr.length<14)nr.push({day:"",text:""});
    const t2='<table class="sheet nt"><colgroup><col style="width:18mm"><col></colgroup><thead><tr><th>اليوم</th><th style="text-align:right">ملاحظات</th></tr></thead><tbody>'+nr.map(n=>'<tr><td>'+E(n.day)+'</td><td style="text-align:right">'+E(n.text)+'</td></tr>').join("")+'</tbody></table>';
    const body=this.strip("ورقة متابعة الشهر")+'<h1>'+E(head)+'</h1><div class="keyl">مفتاح الرموز:&nbsp;&nbsp; ✓ جيدة &nbsp;&nbsp; ○ متوسطة &nbsp;&nbsp; ✗ ضعيفة &nbsp;&nbsp; ⊘ رفض / لا استجابة &nbsp;&nbsp; غ غياب &nbsp;&nbsp;|&nbsp;&nbsp; الجلسات الأسبوعية: '+p+((R.plan&&R.plan.specialist&&R.plan.specialist.name)||Meta.settings().specialist?' &nbsp;|&nbsp; الأخصائي: '+E((R.plan&&R.plan.specialist&&R.plan.specialist.name)||Meta.settings().specialist):'')+'</div>'+t1
      +(R.extra?'<div class="keyl">ملاحظة: في الشهر '+R.extra+' جلسة إضافية لم تتسع لها الأعمدة — زوّد «عدد الجلسات في الأسبوع».</div>':'')
      +'<div style="break-before:page"><h2>الملاحظات إن وجدت:-</h2>'+t2+this.end()+'</div>';
    return this.out(head,body,{landscape:true,extra})},
  out(title,body,o){const html=this.doc(title,body,o);this.last={title,html};return html},

  /* ---------------- قائمة تقارير الطفل ---------------- */
  menu(childId){const c=Repo.children.get(childId);if(!c)return;const ym=U.today().slice(0,7),ap=Repo.activePlan.get(childId),pw=ap&&ap.plan.schedule&&ap.plan.schedule.sessionsPerWeek||3;
    UI.panel({title:"📄 تقارير "+c.name,body:
      '<div class="rgrid">'
      +'<section><h3>📅 التقرير الشهري</h3><p class="muted">جلسات الشهر، الأهداف، الأنشطة، والمقارنة بالشهر السابق.</p><label class="f">الشهر<input type="month" id="rM" value="'+ym+'"></label><button class="btn" data-r="monthly">عرض التقرير</button></section>'
      +'<section><h3>🗒️ ورقة متابعة الشهر</h3><p class="muted">ورقة A4 أفقية: الأنشطة × 4 أسابيع (فاضية للكتابة باليد أو معبّأة من الجلسات).</p><div class="row"><label class="f">الشهر<input type="month" id="rS" value="'+ym+'"></label><label class="f">جلسات/أسبوع<select id="rPW">'+[1,2,3,4,5,6,7].map(n=>'<option'+(n===pw?" selected":"")+'>'+n+'</option>').join("")+'</select></label></div>'
      +'<label class="f">المحتوى<select id="rSF"><option value="blank">فاضية — للكتابة باليد</option><option value="filled">معبّأة من الجلسات المسجلة</option></select></label><button class="btn" data-r="sheet">عرض الورقة</button></section>'
      +'<section><h3>📘 تقرير شامل لفترة</h3><div class="row"><label class="f">من<input type="date" id="rF"></label><label class="f">إلى<input type="date" id="rT"></label></div><button class="btn" data-r="period">التقرير الشامل</button> <button class="btn ghost" data-r="goals">ملخص تقدم الأهداف</button></section>'
      +'<section><h3>⚖️ مقارنة فترتين</h3><div class="row"><label class="f">(أ) من<input type="date" id="rAf"></label><label class="f">إلى<input type="date" id="rAt"></label></div><div class="row"><label class="f">(ب) من<input type="date" id="rBf"></label><label class="f">إلى<input type="date" id="rBt"></label></div><button class="btn" data-r="compare">قارن</button></section>'
      +'<section><h3>⬇️ تصدير جلسات الطفل</h3><p class="muted">كل الجلسات بالتفاصيل — للأرشفة أو التحليل.</p><button class="btn ghost" data-r="csv">CSV</button> <button class="btn ghost" data-r="json">JSON</button></section>'
      +'</div>',
      bind:(m,close)=>{const v=id=>(m.querySelector(id)||{}).value||"";
        m.querySelectorAll("[data-r]").forEach(b=>b.onclick=async()=>{const k=b.dataset.r;let html,t;
          try{
            if(k==="monthly"){html=await Reports.monthly(childId,v("#rM")||ym)}
            else if(k==="sheet"){html=await Reports.sheet(childId,v("#rS")||ym,v("#rSF")==="filled",+v("#rPW")||pw)}
            else if(k==="period"){html=await Reports.period(childId,v("#rF"),v("#rT"))}
            else if(k==="goals"){html=await Reports.goals(childId,v("#rF"),v("#rT"))}
            else if(k==="compare"){if(!v("#rAf")&&!v("#rAt")||!v("#rBf")&&!v("#rBt")){UI.toast("حدد الفترتين.","warn");return}html=await Reports.compare(childId,{from:v("#rAf"),to:v("#rAt")},{from:v("#rBf"),to:v("#rBt")})}
            else if(k==="csv"||k==="json"){await Exporter.download(await Repo.sessions({childId}),k,"child-"+U.safeName(c.name));return}
            t=Reports.last.title;close();Reports.show(t,html)}catch(e){console.error(e);UI.toast("تعذّر إنشاء التقرير: "+(e.message||e),"bad")}})}})}
};

/* =====================================================================================
   التصدير: CSV (سطر لكل نشاط) و JSON (بيانات كاملة + القواميس)
   ===================================================================================== */
const Exporter={
  COLS:["child_id","child_name","session_id","date","time","duration_min","attendance","goals","activity","response_code","response_label","assist","activity_note","behavior","specialist_notes","difficulties","next_session","plan_version","created_at","updated_at"],
  rows(sessions){const out=[];
    sessions.forEach(s=>{const {c,plan,D}=Reports.ctx(s.childId);
      const base={child_id:s.childId,child_name:c.name,session_id:s.id,date:s.date,time:s.time||"",duration_min:s.durationMin||"",attendance:s.attendance,
        goals:(s.goals||[]).map(g=>Reports.goalAt(s,g,null)).join(" | "),behavior:[(s.behaviorTags||[]).join("، "),s.behavior].filter(Boolean).join(" — "),specialist_notes:s.notes||"",
        difficulties:[(s.difficultyTags||[]).join("، "),s.difficulties].filter(Boolean).join(" — "),next_session:s.next||"",plan_version:s.planVersion||"",created_at:s.createdAt||"",updated_at:s.updatedAt||""};
      const acts=s.activities||[];
      if(!acts.length)out.push(Object.assign({},base,{activity:"",response_code:"",response_label:"",assist:"",activity_note:""}));
      acts.forEach(a=>out.push(Object.assign({},base,{activity:a.title,response_code:typeof a.response==="number"?a.response:"",response_label:(D.response.find(r=>r.v===a.response)||{}).t||"",assist:(D.assist.find(x=>x.v===a.assist)||{}).t||"",activity_note:a.notes||""})))});
    return out},
  json(sessions,filter){const ids=[...new Set(sessions.map(s=>s.childId))];
    return {format:"ar.session-tracker.sessions",formatVersion:1,app:{name:APP.name,version:APP.version},exportedAt:U.now(),filter:filter||null,
      scales:Object.fromEntries(Domains.ready().map(d=>[d.id,{response:d.response,assist:d.assist}])),
      children:ids.map(id=>{const c=Repo.children.get(id)||{id};return {id,name:c.name||"",dob:c.dob||"",sex:c.sex||"",label:c.label||"",aliases:c.aliases||[]}}),
      sessions:sessions.map(s=>{const o=Object.assign({},s);delete o._del;delete o._rev;delete o._upd;delete o.nonce;return o}),
      legal:{signature:APP.sig,ip:APP.ip}}},
  async download(sessions,fmt,label,filter){const name="AR-Sessions-"+(label||"all")+"-"+U.today();await Reports.prep(sessions.map(s=>s.childId));
    if(fmt==="csv")U.download(name+".csv",new Blob([U.csv(this.rows(sessions),this.COLS)],{type:"text/csv;charset=utf-8"}));
    else U.download(name+".json",new Blob([JSON.stringify(this.json(sessions,filter),null,1)],{type:"application/json"}));
    UI.toast("✓ اتصدّر "+sessions.length+" جلسة ("+fmt.toUpperCase()+").")}
};

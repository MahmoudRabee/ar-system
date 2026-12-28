/* ==================================================================================================
   (1.4.0) الإملاء الصوتي — صوت ← نص، للملاحظات بس
   - التحويل بيعمله المتصفح نفسه (Web Speech API). التطبيق ما بيسجّلش ولا بيحفظ أي صوت، وما بيستخدمش MediaRecorder.
   - على الجهاز (processLocally) لو المتصفح بيدعمه وحزمة اللغة موجودة: الصوت والنص ما بيخرجوش من الجهاز.
   - غير كده التحويل أونلاين عند خدمة المتصفح (Google في Chrome، Microsoft في Edge، Apple في Safari) — وده محتاج إنترنت
     وموافقة صريحة بعد ما الأخصائي يعرف إن الصوت بيتبعت للخدمة دي. مفيش أي خدمة مدفوعة ولا مفتاح API.
   - النص بيظهر في خانة مراجعة قابلة للتعديل، وما بيدخلش الملاحظة غير لما الأخصائي يدوس «إضافة» (أو «استبدال» بتأكيد).
   ================================================================================================== */
const Voice={
  Rec:()=>window.SpeechRecognition||window.webkitSpeechRecognition||null,
  supported(){return !!this.Rec()},
  cfg(){return Object.assign({mode:"",lang:"ar-EG",at:""},Meta.get("voice",{}))},
  async setCfg(o){await Meta.set("voice",Object.assign(this.cfg(),o))},
  vendor(){const u=navigator.userAgent||"";return /Edg\//.test(u)?"Microsoft":/(iPhone|iPad|Macintosh).*Safari/.test(u)&&!/Chrome|CriOS|Edg/.test(u)?"Apple":/Chrome|CriOS/.test(u)?"Google":"مزوّد المتصفح"},
  LANGS:[["ar-EG","العربية — مصر"],["ar-SA","العربية — السعودية"],["ar","العربية (عام)"]],
  /* هل التحويل على الجهاز متاح للغة دي؟ available / downloadable / downloading / unavailable / unknown */
  async local(lang){const R=this.Rec();if(!R||typeof R.available!=="function")return "unknown";
    try{return await R.available({langs:[lang],processLocally:true})}catch(e){return "unknown"}},
  ERR:{"not-allowed":"المتصفح مش مسموح له يستخدم الميكروفون. اسمح بالميكروفون للموقع ده من إعدادات المتصفح وجرّب تاني.",
    "service-not-allowed":"خدمة تحويل الكلام مش مسموحة في المتصفح ده دلوقتي.",
    "audio-capture":"مفيش ميكروفون شغّال على الجهاز.",
    "no-speech":"ما اتسمعش كلام. قرّب من الميكروفون وجرّب تاني.",
    "network":"مفيش اتصال بخدمة تحويل الكلام (محتاجة إنترنت). النص اللي اتكتب لحد دلوقتي فاضل في الخانة، وتقدر تكمّل بإيدك.",
    "language-not-supported":"اللغة دي مش مدعومة في تحويل الكلام هنا. جرّب لغة تانية من الإعدادات.",
    "phrases-not-supported":"خاصية العبارات مش مدعومة هنا."},
  /* أول مرة: إفصاح وموافقة. بيرجّع "local" أو "online" أو null */
  async consent(lang){
    const c=this.cfg();
    if(APP.channel!=="release"){
      if(await this.local(lang)!=="available"){
        UI.modal({title:"الإملاء المحلي",body:"<p>النسخة التجريبية بتستخدم حزمة لغة مثبتة على الجهاز فقط. التحويل السحابي غير متاح.</p>"});
        return null
      }
      if(c.mode==="local")return "local";
      const choice=await UI.modal({title:"إملاء على الجهاز",body:"<p>راجع النص قبل إضافته. التطبيق لا يحفظ الصوت.</p>",
        buttons:[{v:"local",t:"على الجهاز فقط"},{v:null,t:"رجوع"}]});
      if(choice!=="local")return null;
      await this.setCfg({mode:"local",at:U.now()});return "local"
    }
    if(c.mode)return c.mode;
    const st=await this.local(lang),v=this.vendor(),onDevice=st==="available";
    const r=await UI.modal({title:"🎤 الإملاء الصوتي — قبل أول استخدام",wide:true,body:
      '<p>الإملاء بيحوّل كلامك لنص في خانة الملاحظات. التطبيق نفسه <b>ما بيسجّلش ولا بيحفظ أي صوت</b>، وبيحفظ النص بس بعد ما تراجعه وتدوس «إضافة».</p>'
      +(onDevice?'<p class="okc">✓ التحويل متاح <b>على الجهاز نفسه</b> للغة دي: الصوت والنص مش هيخرجوا من الجهاز، ومش محتاج إنترنت.</p>'
        :'<div class="bn warn"><span>التحويل على الجهاز مش متاح هنا'+(st==="downloadable"?" (ممكن تنزّل حزمة اللغة من الإعدادات)":"")+'. لو وافقت، المتصفح هيبعت الصوت لخدمة <b>'+E(v)+'</b> علشان تحوّله لنص وترجعه — ده محتاج إنترنت، ومحكوم بسياسة الخصوصية بتاعة '+E(v)+'، والتطبيق ما بيدفعش ولا بيستخدم أي حساب.</span></div>')
      +'<p class="muted small">نصيحة: وانت بتملي، ما تقولش الاسم الكامل للطفل أو بيانات تعرّف بيه. استخدم «الطفل» أو أول اسم بس.</p>'
      +'<p class="muted small">تقدر تغيّر القرار ده في أي وقت من «الإعدادات ← الإملاء الصوتي». ولو مش عايز الإملاء خالص، ميكروفون الكيبورد (زي Gboard أو كيبورد iPhone) بيكتب في أي خانة.</p>',
      buttons:onDevice?[{v:"local",t:"تمام — على الجهاز"},{v:null,t:"مش دلوقتي"}]:[{v:"online",t:"موافق — أونلاين عند "+v},{v:"local",t:"على الجهاز بس"},{v:null,t:"مش دلوقتي"}]});
    if(!r)return null;await this.setCfg({mode:r,at:U.now(),vendor:v,localState:st});return r},
  /* فتح لوحة الإملاء لخانة معيّنة */
  async open(target,label){
    if(!this.supported()){UI.modal({title:"🎤 الإملاء مش متاح في المتصفح ده",body:'<p>المتصفح ده مفيهوش خدمة تحويل الكلام لنص.</p><p>البديل: ميكروفون الكيبورد بتاع الموبايل (زي Gboard على أندرويد أو الكيبورد على iPhone) بيكتب في أي خانة ملاحظات هنا. الكيبورد بيستخدم خدمة الشركة بتاعته، فنفس النصيحة: ما تقولش بيانات تعرّف بالطفل.</p>'});return}
    const c=this.cfg(),lang=c.lang||"ar-EG",mode=await this.consent(lang);if(!mode)return;
    let st=await this.local(lang);
    if(APP.channel!=="release"&&st!=="available")return;
    if(mode==="local"&&st!=="available"){
      const R=this.Rec(),canInstall=st==="downloadable"&&typeof R.install==="function";
      const r=await UI.modal({title:"🎤 التحويل على الجهاز مش جاهز",body:'<p>اخترت «على الجهاز بس»، وحزمة اللغة '+(canInstall?'مش متنزّلة لسه. التنزيل بيحصل مرة واحدة من '+E(this.vendor())+' (محتاج إنترنت)، وبعدها التحويل بيشتغل من غير إنترنت.':'مش متاحة في المتصفح ده.')+'</p><p class="muted small">تقدر تغيّر اختيارك لـ «أونلاين» من الإعدادات، أو تستخدم ميكروفون الكيبورد.</p>',
        buttons:canInstall?[{v:"install",t:"تنزيل حزمة اللغة"},{v:null,t:"رجوع"}]:[{v:null,t:"تمام"}]});
      if(r!=="install")return;
      try{UI.toast("جارٍ تنزيل حزمة اللغة…");const ok=await R.install({langs:[lang],processLocally:true});if(!ok)throw new Error("install");st=await this.local(lang)}
      catch(e){UI.modal({title:"تعذّر تنزيل حزمة اللغة",body:'<p>ما قدرناش ننزّل حزمة اللغة دلوقتي. جرّب تاني وانت متصل بالإنترنت، أو استخدم ميكروفون الكيبورد.</p>'});return}
      if(st!=="available")return}
    const useLocal=st==="available";
    this.panel(target,label,lang,useLocal)},
  panel(target,label,lang,useLocal){
    const R=this.Rec();let rec=null,final="",running=false,closed=false;
    const has=()=>String(target.value||"").trim().length>0;
    UI.panel({title:"🎤 إملاء: "+label,body:
      '<p class="muted small" id="vMode">'+(useLocal?"🔒 التحويل على الجهاز — الصوت ما بيخرجش من الجهاز":"🌐 التحويل أونلاين عند "+E(this.vendor())+" (بموافقتك)")+' · اللغة: '+E((this.LANGS.find(l=>l[0]===lang)||[lang,lang])[1])+'</p>'
      +'<p id="vStatus" class="vstat" role="status" aria-live="polite">جاهز — دوس «ابدأ» واتكلم</p>'
      +'<p id="vInterim" class="muted small" dir="rtl"></p>'
      +'<label class="f">النص (راجعه وعدّله قبل ما تضيفه)<textarea id="vText" rows="5" maxlength="3000" dir="rtl"></textarea></label>'
      +'<div class="mbtns vbtns"><button class="btn" id="vStart">⏺️ ابدأ</button><button class="btn ghost" id="vStop" hidden>⏹️ إيقاف</button>'
      +'<button class="btn" id="vAdd">✓ إضافة للملاحظة</button>'+(has()?'<button class="btn ghost" id="vRep">استبدال الملاحظة</button>':'')+'</div>'
      +(has()?'<div class="bn warn" id="vRepQ" hidden><span>استبدال الملاحظة الموجودة بالنص الجديد؟ الملاحظة القديمة هتتشال من الخانة (ولو الجلسة محفوظة قبل كده، القديمة بتفضل في سجل التعديلات).</span>'
        +'<span class="row"><button class="btn sm danger" id="vRepYes">استبدال فعلًا</button><button class="btn sm ghost" id="vRepNo">رجوع</button></span></div>':'')
      +(has()?'<p class="muted small">الملاحظة دلوقتي: «'+E(String(target.value).slice(0,120))+(String(target.value).length>120?"…":"")+'» — «إضافة» بتحط النص بعدها ومش بتمسحها.</p>':''),
      onClose:()=>{closed=true;if(rec&&running){try{rec.abort()}catch(e){}}},
      bind:(m,close)=>{const $=s=>m.querySelector(s),txt=$("#vText"),stat=$("#vStatus"),inter=$("#vInterim");
        const set=(s,cls)=>{stat.textContent=s;stat.className="vstat "+(cls||"")};
        const ui=on=>{running=on;$("#vStart").hidden=on;$("#vStop").hidden=!on};
        const start=()=>{try{rec=new R();rec.lang=lang;rec.continuous=true;rec.interimResults=true;rec.maxAlternatives=1;if(useLocal){if(!("processLocally" in rec))throw Error("التعرف المحلي غير متاح");rec.processLocally=true;if(!rec.processLocally)throw Error("التعرف المحلي غير متاح")}}catch(e){set("تعذّر تشغيل الإملاء: "+(e.message||e),"bad");return}
          final=txt.value;
          rec.onstart=()=>{ui(true);set("بيسمع… اتكلم","on")};
          rec.onresult=ev=>{let it="";for(let i=ev.resultIndex;i<ev.results.length;i++){const r=ev.results[i],t=r[0]&&r[0].transcript||"";
              if(r.isFinal){final=(final?final.replace(/\s+$/,"")+" ":"")+t.trim();txt.value=final}else it+=t}
            inter.textContent=it?"… "+it:""};
          rec.onerror=ev=>{const code=ev&&ev.error||"";if(code==="aborted")return;set("⚠️ "+(Voice.ERR[code]||"حصلت مشكلة في الإملاء ("+code+")."),"bad")};
          rec.onend=()=>{ui(false);inter.textContent="";if(!closed&&!/^⚠️/.test(stat.textContent))set(txt.value.trim()?"خلص — راجع النص وبعدين «إضافة»":"ما اتسجلش نص. جرّب تاني.",txt.value.trim()?"ok":"")};
          try{rec.start()}catch(e){ui(false);set("⚠️ تعذّر بدء الإملاء: "+(e.message||e),"bad")}};
        $("#vStart").onclick=start;
        $("#vStop").onclick=()=>{if(rec){set("بيحوّل آخر جزء…");try{rec.stop()}catch(e){}}};
        const put=mode=>{const t=txt.value.trim();if(!t){UI.toast("مفيش نص يتضاف.","warn");return}
          if(rec&&running){try{rec.abort()}catch(e){}}
          target.value=mode==="replace"||!has()?t:String(target.value).replace(/\s+$/,"")+(target.tagName==="TEXTAREA"?"\n":" ")+t;
          target.dispatchEvent(new Event("input",{bubbles:true}));target.dispatchEvent(new Event("change",{bubbles:true}));
          closed=true;close();UI.toast("✓ النص اتضاف للملاحظة — راجعه واحفظ.")};
        $("#vAdd").onclick=()=>put("append");
        /* تأكيد الاستبدال جوه اللوحة نفسها، علشان «رجوع» ما يضيّعش النص اللي اتملى */
        const rp=$("#vRep"),q=$("#vRepQ");if(rp&&q){rp.onclick=()=>{q.hidden=false;$("#vRepNo").focus()};$("#vRepNo").onclick=()=>{q.hidden=true};$("#vRepYes").onclick=()=>put("replace")}
      }})},
  /* زرار 🎤 جنب خانات الملاحظات */
  FIELDS:[['textarea[data-f="notes"]',"ملاحظة الجلسة"],['textarea[data-f="behavior"]',"الملاحظات السلوكية"],['textarea[data-f="difficulties"]',"الصعوبات"],['textarea[data-f="next"]',"المطلوب في الجلسة القادمة"],
    ['input.anote',"ملاحظة النشاط"],['#cfNotes',"ملاحظات الطفل"],
    ['#cfDx',"التشخيص"],['#cfRef',"سبب الإحالة"],['#cfN1',"مشاكل أثناء الحمل"],['#cfN2',"مشاكل أثناء الولادة"],['#cfN3',"مشاكل بعد الولادة"],['#cfOther',"ملاحظات أخرى"],['#cfScr',"ملاحظات عن الشاشات"]],
  decorate(root){if(!root)return;this.FIELDS.forEach(([sel,label])=>root.querySelectorAll(sel).forEach(el=>{if(el.dataset.vmic)return;el.dataset.vmic="1";
      const b=document.createElement("button");b.type="button";b.className="vmic";b.dataset.a="voice";b.dataset.vlabel=label;b.setAttribute("aria-label","إملاء صوتي: "+label);b.title="إملاء صوتي";b.textContent="🎤";
      el.insertAdjacentElement("afterend",b)}))},
  targetOf(btn){const el=btn.previousElementSibling;return el&&(el.tagName==="TEXTAREA"||el.tagName==="INPUT")?el:null}
};
Act.voice=el=>{const t=Voice.targetOf(el);if(t)Voice.open(t,el.dataset.vlabel||"ملاحظة")};
Act.voiceLang=async el=>{await Voice.setCfg({lang:el.value||"ar-EG"});UI.toast("✓ اتحفظت لغة الإملاء.");UI.render()};
Act.voiceReset=async()=>{await Voice.setCfg({mode:"",at:""});UI.toast("✓ الموافقة على الإملاء اتمسحت — هتتسأل تاني أول ما تستخدمه.");UI.render()};
/* كارت «الإملاء الصوتي» في الإعدادات */
(()=>{const base=Views.settings;Views.settings=async v=>{await base(v);const c=Voice.cfg(),sup=Voice.supported(),st=sup?await Voice.local(c.lang||"ar-EG"):"none";
  const ST={available:"متاح على الجهاز",downloadable:"ممكن تنزيله على الجهاز (مرة واحدة، محتاج إنترنت)",downloading:"بيتنزّل دلوقتي",unavailable:"مش متاح على الجهاز",unknown:"المتصفح ما بيقولش"};
  const card=document.createElement("div");card.className="card";card.id="voiceCard";
  card.innerHTML='<h2>🎤 الإملاء الصوتي</h2>'+(!sup?'<p>المتصفح ده مفيهوش خدمة تحويل الكلام لنص. البديل: ميكروفون الكيبورد بتاع الموبايل.</p>'
    :'<table class="t kv"><tr><td>القرار</td><td>'+(APP.channel!=="release"?"محلي فقط في النسخة التجريبية":c.mode==="local"?"🔒 على الجهاز بس":c.mode==="online"?"🌐 أونلاين عند "+E(c.vendor||Voice.vendor())+" (بموافقتك "+E(U.fmtDT(c.at))+")":"لسه ما اتسألتش")+'</td></tr>'
    +'<tr><td>التحويل على الجهاز</td><td>'+E(ST[st]||st)+'</td></tr><tr><td>الصوت</td><td>التطبيق ما بيسجّلش ولا بيحفظ أي صوت — النص بس بعد مراجعتك</td></tr></table>'
    +'<label class="f">لغة الإملاء<select id="vLang">'+Voice.LANGS.map(([k,t])=>'<option value="'+k+'"'+((c.lang||"ar-EG")===k?" selected":"")+'>'+E(t)+'</option>').join("")+'</select></label>'
    +(c.mode?'<button class="btn sm ghost" data-a="voiceReset">مسح الموافقة (هتتسأل تاني)</button>':''));
  const first=v.querySelector(".card");if(first&&first.nextSibling)first.parentNode.insertBefore(card,first.nextSibling);else v.appendChild(card);
  const sel=card.querySelector("#vLang");if(sel)sel.onchange=()=>Act.voiceLang(sel)}})();
window.ARST.Voice=Voice;

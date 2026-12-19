"use strict";
/* =====================================================================================
   AR Session Tracker — المزامنة اللحظية مع المشرف (AR Live Sync) — اختيارية
   Designed & Developed by Ahmed Rabie · Intellectual Property © Ahmed Rabie
   المبدأ: «الجهاز أولاً».
   • الجلسة بتتحفظ وتتأكد على الجهاز بالظبط زي الأول. المزامنة بتقرا بس — عمرها ما بتمسح أو تعدّل حاجة على الجهاز.
   • بعد الحفظ بتتبعت تلقائياً لشيت المشرف، ومش بتتعلّم «وصلت» غير بإيصال من الخادم بنفس (المعرف + رقم الإصدار rev).
   • أي تعديل بعدها (rev أكبر) = بتتبعت تاني والخادم بيحدّث نفس الصف — مفيش تكرار.
   • النت قاطع أو الخادم مش راد = الجلسة تفضل في الطابور، والمحاولة تتعاد تلقائياً (15ث ← 30ث ← 1د ← 2د ← 5د)،
     ومع رجوع النت أو فتح التطبيق. الطابور نفسه محسوب من قاعدة البيانات (rev الجلسة ضد آخر إيصال) فمستحيل يتلخبط.
   • حالة الإرسال (sync) بيانات جهاز بس: مش داخلة في النسخ الاحتياطية، ومش مشفّرة (معرّفات وأرقام إصدار — مفيش بيانات أطفال).
   الناقل (Transport) منفصل: النهارده Google Apps Script، وبكرة ممكن أي خادم تاني بنفس الطلب/الرد.
   (C3 — نسخة تطوير) الشيت المحدّث بيقول في كل إيصال هل النسخة اللي عنده هي نسخة الجهاز بالظبط (match: بصمة = rev + آخر تعديل).
   لما الشيت يحكم، حكمه هو اللي بيتاخد — مش الأدلة المحلية. ومن غير حكم: «وصلت» بس بدليل إن شيت أكد النسخة دي بالظبط قبل كده،
   وغير كده «محتاج تأكيد» أو «نسخة تانية». والـping بيسأل الشيت المحدّث عن جلسات اتسلّمت قبل كده (قراية بس).
   (C3.1 — نسخة تطوير) حالة واحدة لكل الشاشات: السطر العام والإعدادات وكل الرسايل بتتحسب من tally() — نفس stateOf اللي بتستخدمه
   شارة كل جلسة، على رقم المراجعة الحالي لكل جلسة على الجهاز. «كل الجلسات وصلت» بس لما كل جلسة وصلت فعلاً ومفيش خطأ اتصال.
   ===================================================================================== */
const Transport={
  google:{
    id:"google-apps-script",
    URL_RE:/^https:\/\/script\.google\.com\/macros\/s\/[\w-]{10,}\/exec$/,
    /* text/plain = طلب «بسيط» (من غير preflight) — ده الشكل اللي Apps Script بيقبله، والرد بيعدّي بتحويلة 302 لـ googleusercontent */
    async post(url,body,timeout){
    if(APP.channel!=="release")throw new Error("المزامنة غير متاحة في النسخة التجريبية.");
      const ctl=typeof AbortController!=="undefined"?new AbortController():null,t=setTimeout(()=>ctl&&ctl.abort(),timeout||30000);
      let r,txt;
      try{r=await fetch(url,{method:"POST",body:JSON.stringify(body),headers:{"Content-Type":"text/plain;charset=utf-8"},redirect:"follow",cache:"no-store",credentials:"omit",signal:ctl?ctl.signal:undefined});txt=await r.text()}
      catch(e){const err=new Error(e&&e.name==="AbortError"?"TIMEOUT":"NETWORK");err.kind=e&&e.name==="AbortError"?"timeout":"network";throw err}
      finally{clearTimeout(t)}
      let j=null;try{j=JSON.parse(txt)}catch(e){}
      if(!j){const err=new Error(r.status>=500?"HTTP "+r.status:"BAD_RESPONSE");err.kind="server";err.code=r.status>=500?"HTTP":"BAD_RESPONSE";err.detail=/<html|<!doctype/i.test(txt||"")?"الرابط رجّع صفحة مش رد AR Live Sync — اتأكد إن النشر Web app «Anyone»":String(txt||"").slice(0,120);throw err}
      if(!j.ok){const err=new Error(j.message||j.error||"ERROR");err.kind=j.error==="AUTH"?"auth":j.error==="BUSY"?"busy":"server";err.code=String(j.error||"");err.retryAfter=j.retryAfter;throw err}
      return j}
  }
};

const Sync={
  FORMAT:"ar.session-sync",V:1,BATCH:20,TIMEOUT:30000,BACKOFF:[15,30,60,120,300],HEARTBEAT:10*60e3,
  acks:new Map(),bad:new Set(),pending:0,issues:{rejected:0,unconfirmed:0},timer:null,running:false,again:false,fails:0,scope:"",lastSaved:null,lastPing:0,_inited:false,revs:new Map(),revsLoaded:false,ready:false,seen:null,quiet:false,MAXMISS:3,VERIFY:50,
  transport:Transport.google,
  cfg(){return APP.channel==="release"?Meta.get("sync",null):null},
  on(){const c=this.cfg();return !!(c&&c.enabled&&c.url&&c.token)},
  st(){try{return JSON.parse(localStorage.getItem("arst_sync_state")||"{}")}catch(e){return {}}},
  setSt(o){const s=Object.assign(this.st(),o);try{localStorage.setItem("arst_sync_state",JSON.stringify(s))}catch(e){}return s},
  /* ---------------- كود الربط: AR1.<base64url(JSON)> — بيتولد من شيت المشرف ---------------- */
  decode(code){
    code=String(code||"").trim();const m=code.match(/AR1\.([A-Za-z0-9_-]{20,})/);
    if(!m)throw new Error("ده مش كود ربط AR — الكود بيبدأ بـ AR1. وبيوصلك من المشرف.");
    let b=m[1].replace(/-/g,"+").replace(/_/g,"/");while(b.length%4)b+="=";
    let o;try{o=JSON.parse(new TextDecoder().decode(U.b64dec(b)))}catch(e){throw new Error("الكود ناقص أو اتغيّر أثناء النسخ — انسخه تاني كامل.")}
    if(!o||!this.transport.URL_RE.test(String(o.u||""))||String(o.t||"").length<20)throw new Error("الكود ناقص أو مش من AR Live Sync — اطلب كود جديد من المشرف.");
    return {url:String(o.u),token:String(o.t),centerId:String(o.c&&o.c.id||""),centerName:String(o.c&&o.c.n||""),specialist:String(o.s||"").slice(0,80),sheet:String(o.sh||"").slice(0,120),owner:String(o.o||"").slice(0,120),pairingId:String(o.p||"").slice(0,20),code:"AR1."+m[1]};
  },
  async scopeOf(url){return "u"+(await U.sha256(String(url||""))).slice(0,12)},
  async currentPair(cfg){
    const live=(await DB.get("meta","sync"))?.v;
    if(!cfg?.enabled||!live?.enabled||live.url!==cfg.url||live.token!==cfg.token||
       (live.centerId||"")!==(cfg.centerId||"")||this.scope!==await this.scopeOf(cfg.url))
      throw Error("اتغير الربط. اقفل التبويبات القديمة وافتح التطبيق من جديد.");
  },
  // Durable first outbound route, independent of the disposable sync cache.
  // Keep the first scope; a second active destination makes deletion ambiguous.
  async trackRoutes(sessions,u,sheet=null,acks=[],target=null){
    if(!sessions.length)return;
    await DB.tx(["meta","sessions"],"readwrite",(S,t)=>{
      for(const p of sessions){
        const key="route:"+p.id,req=S.meta.get(key),read=S.sessions.get(p.id);
        read.onsuccess=()=>{
          const r=read.result,v=req.result?.v;
          if(sheet===null&&(!r||r.deleteHold||r.deleteLost||!!r.del!==!!p.del||r.rev!==p.rev||r.upd!==p.updatedAt)){
            t.abort();return
          }
          if(p.del){
            if(!this.validRoute(v,u)||p.deleteSheet!==v.sheet||r?.deleteScope!==u||r?.deleteHold){
              t.abort();return
            }
            return
          }else{
            // Only a locally created, never-routed session can establish a first origin.
            const next=v?.virgin===true?{u,sheet:""}:v?.u?{...v}:{ambiguous:true};
            if(target&&next.sheet&&target!==next.sheet){t.abort();return}
            if(target&&!next.sheet)next.sheet=target;
            if(next.u!==u||sheet&&next.sheet&&next.sheet!==sheet)next.ambiguous=true;
            if(sheet&&!next.ambiguous)next.sheet=sheet;
            const a=acks.find(x=>x.id===p.id&&x.rev===p.rev);
            if(sheet&&a?.version&&a.match===true&&["inserted","updated","same"].includes(a.status)&&
               (!next.casRev||next.casRev<p.rev)){next.cas=a.version;next.casRev=p.rev}
            if(U.canon(next)!==U.canon(v||{}))S.meta.put({key,v:next})
          }
        }
      }
    },"strict")
  },
  validRoute(v,u){
    return !!(v&&v.u===u&&!v.ambiguous&&typeof v.sheet==="string"&&/^[a-f0-9]{64}$/.test(v.sheet))
  },
  async readDestination(cfg,query,sheet){
    const body=await this.body("ping",[],query);
    body.challenge=crypto.randomUUID();
    await this.currentPair(cfg);
    if(body.token!==cfg.token)throw Error("pair");
    const nonce=body.challenge,start=performance.now();
    const reply=await this.transport.post(cfg.url,body,this.TIMEOUT);
    await this.currentPair(cfg);
    if(!reply?.ok||reply.cas!==1||reply.challenge!==nonce||reply.destination!==sheet||
       performance.now()-start>=this.TIMEOUT)throw Error("unverified");
    return reply
  },
  async capability(cfg){
    const body=await this.body("ping",[]);
    const nonce=body.challenge=crypto.randomUUID();
    await this.currentPair(cfg);
    const j=await this.transport.post(cfg.url,body,this.TIMEOUT);
    await this.currentPair(cfg);
    return j?.ok&&j.cas===1&&j.challenge===nonce&&/^[a-f0-9]{64}$/.test(j.destination)?j.destination:null
  },
  // A purge confirms an observation, not immunity from manual changes in Sheets.
  async monitorPurges(events){
    const cfg=this.cfg(),scope=this.scope;
    const rows=events||(await DB.getAll("audit")).filter(a=>a.confirmed&&a.action==="purge"&&a.entity==="session"&&a.scope===scope);
    if(!rows.length)return;
    for(let i=0;i<rows.length;i+=this.VERIFY){
      const part=rows.slice(i,i+this.VERIFY);
      let reply;
      try{if(part.some(a=>a.scope!==scope))throw Error("scope");reply=await this.readDestination(cfg,part.map(a=>({id:a.entityId,rev:a.rev,upd:a.upd})),part[0].sheet)}
      catch(_){reply=null}
      for(const a of part){
        const seen=reply?.checks?.filter(c=>c.id===a.entityId)||[],c=seen[0];
        const valid=seen.length===1&&a.digest&&a.sheet===reply.destination&&c.have===a.rev&&c.stored?.deleted&&c.stored.version&&c.stored.deleteDigest===a.digest;
        const key="late:"+a.entityId;
        const previous=(await DB.get("meta",key))?.v;
        if(valid&&previous?.unresolved&&!previous.mismatch)await Meta.set(key,{...previous,unresolved:false});
        if(!valid&&(!previous?.unresolved||reply&&!previous.mismatch)){
          await Meta.set(key,{id:a.entityId,at:U.now(),unresolved:true,mismatch:!!reply});
          UI.toast("في حذف سابق محتاج مراجعة. افتح السلة وافحص الشيت قبل أي تعديل.","warn",10000)
        }
      }
    }
  },
  async deleteHash(r){
    return U.sha256(U.canon({id:r.id,rev:r.rev,upd:r.upd,del:1,childId:r.childId,p:await Codec.dec(r.p)}))
  },
  // Only fresh readback authorizes purge. Never silently forward a tombstone
  // to a replacement sheet. No sheet credentials are persisted with a session.
  async verifyDeletes(rows,cfg){
    if(!rows.length)return new Map();
    await this.currentPair(cfg);
    const scope=await this.scopeOf(cfg.url);
    const expected=new Map(),start=performance.now();
    let sheet;
    for(const r of rows){
      const v=(await DB.get("meta","route:"+r.id))?.v;
      if(!r.del||r.deleteHold||r.deleteLost||r.deleteScope!==scope||!this.validRoute(v,scope)||sheet&&sheet!==v.sheet)throw Error("destination");
      sheet=v.sheet;
      expected.set(r.id,await this.deleteHash(r))
    }
    for(let i=0;i<rows.length;i+=this.VERIFY){
      const part=rows.slice(i,i+this.VERIFY);
      const query=part.map(r=>({id:r.id,rev:r.rev,upd:r.upd}));
      const reply=await this.readDestination(cfg,query,sheet);
      if(!Array.isArray(reply.checks)||performance.now()-start>=this.TIMEOUT)throw Error("unverified");
      for(const r of part){
        const found=reply.checks.filter(c=>c.id===r.id), c=found[0];
        if(found.length!==1||c.have!==r.rev||c.match!==true||c.stored?.deleted!==true||c.stored.rev!==r.rev||
           c.stored.deleteDigest!==expected.get(r.id))throw Error("not deleted")
      }
    }
    return expected;
  },
  async pair(info){
    if(APP.channel!=="release")throw new Error("المزامنة غير متاحة في النسخة التجريبية.");
    const prev=this.cfg(),c={enabled:true,url:info.url,token:info.token,centerId:info.centerId,centerName:info.centerName,specialist:info.specialist,sheet:info.sheet,owner:info.owner,pairingId:info.pairingId,
      pairedAt:U.now(),sendNames:prev&&prev.url===info.url&&prev.sendNames===false?false:true};
    await Meta.set("sync",c);this.scope=await this.scopeOf(c.url);this.fails=0;
    this.setSt({errKind:"",lastError:"",pairedAt:c.pairedAt});
    const s=Meta.settings();if(!s.specialist&&c.specialist)await Meta.set("settings",Object.assign({},Meta.get("settings",{}),{specialist:c.specialist}));await Staff.ensureFromSettings().catch(()=>{});
    await this.loadAcks();this.emit();return c;
  },
  async unpair(){await Meta.set("sync",null);clearTimeout(this.timer);this.pending=0;this.setSt({errKind:"",lastError:""});this.emit()},
  async setNames(on){const c=this.cfg();if(!c)return;await Meta.set("sync",Object.assign({},c,{sendNames:!!on}));},

  /* ---------------- الطابور: الجلسات اللي rev بتاعها أكبر من آخر إيصال (لنفس الشيت) ---------------- */
  async loadAcks(){const m=new Map();(await DB.getAll("sync")).forEach(r=>m.set(r.id,r));this.acks=m;return m},
  /* (1.4.1) عيب 4 و5: قبل كده أي رد من الشيت = «وصلت» (حتى الرفض والحالة المجهولة)، و«نفس رقم المراجعة» من غير إيصال سابق = تعارض
     (حتى لو الرد الأول ضاع، أو الجلسات رجعت بالاستبدال، أو رابط الشيت اتغير). دلوقتي لكل جلسة حالة واحدة واضحة:
       delivered  الشيت عنده النسخة دي          diverged     الشيت عنده نسخة تانية بنفس رقم المراجعة أو أحدث
       rejected   الشيت رفضها (ما بتتبعتش تاني لوحدها لحد ما تتعدل أو الأخصائي يضغط «إعادة المحاولة»)
       unconfirmed  الشيت ما أكدش استلامها بعد MAXMISS محاولات، أو رد بحالة مش مفهومة (برضه ما بتتبعتش لوحدها)
       pending    لسه هتتبعت
     السجل نفسه بيفضل متوافق مع 1.4.0 و1.2.0 لو رجعتوا لهم: rev/u/st/div بيتكتبوا بس للنسخة اللي الشيت عنده؛ الرفض والحالات التانية
     في q، والمحاولة الأخيرة في t (h = بصمة الجلسة المخزنة وقت الإرسال). */
  DELIVERED:new Set(["inserted","updated","same","ok"]),
  norm(a){if(!a)return a;
    /* (C3) سجل «older» كتبه 1.2.0 كأنها وصلت: معناه إن الشيت عنده نسخة تانية أحدث */
    if(a.st==="older"&&!a.div)a=Object.assign({},a,{div:1,sv:a.sv||{why:"newer"}});
    if(!a.st||this.DELIVERED.has(a.st)||a.st==="older"||a.div)return a;
    /* سجل كتبه 1.4.0: رفض أو حالة مجهولة كانت بتتسجل كأنها وصلت — بنقراه على حقيقته */
    const o=Object.assign({},a,{q:a.q&&a.q.rev>=a.rev?a.q:{rev:a.rev,st:a.st==="rejected"?"rejected":"unknown",raw:a.st,u:a.u,at:a.at}});delete o.rev;delete o.st;delete o.h;return o},
  stateOf(id,rev){const a=this.norm(this.acks.get(id));if(!a)return "pending";
    if(a.u===this.scope&&a.rev>=rev)return a.div?"diverged":"delivered";
    const q=a.q;if(q&&q.u===this.scope&&q.rev>=rev){if(q.st==="rejected")return "rejected";if(q.st==="unknown"||q.st==="unverified"||(q.st==="noack"&&q.miss>=this.MAXMISS))return "unconfirmed"}
    return "pending"},
  acked(id,rev){const s=this.stateOf(id,rev);return s==="delivered"||s==="diverged"},
  async dirty(all){
    const revs=new Map();
    await DB.tx(["sessions"],"readonly",S=>{const c=S.sessions.index("rev").openKeyCursor();c.onsuccess=()=>{const cur=c.result;if(!cur)return;revs.set(cur.primaryKey,cur.key);cur.continue()}});
    for(const id of await Repo.legacyConflictIds())revs.delete(id);
    this.revs=revs;this.revsLoaded=true; /* (C3.1) نفس الأرقام اللي الشاشات بتحسب منها */
    await this.loadAcks();const out=[],iss={rejected:0,unconfirmed:0};
    /* (C3) جلسة اتعلّمت «محتاج تأكيد» وقت ما الشيت ما كانش بيحكم: بتتبعت تاني مرة واحدة أول ما الشيت يبقى بيحكم (api ≥ 2) */
    const api=+(this.st().api||1);
    let np=0;revs.forEach((rev,id)=>{const s=this.stateOf(id,rev);if(s==="rejected"||s==="unconfirmed")iss[s]++;if(s==="pending")np++;
      const q=s==="unconfirmed"?((this.acks.get(id)||{}).q||{}):null,reck=!!q&&q.st==="unverified"&&q.why!=="missing"&&q.why!=="unsupported"&&api>=2&&(+q.api||1)<2;
      if(s==="pending"||reck||(all&&(s==="rejected"||s==="unconfirmed")))out.push(id)});
    this.issues=iss;this.pendingN=np;
    /* تنظيف إيصالات جلسات اتحذفت نهائياً من الجهاز */
    const stale=[...this.acks.keys()].filter(id=>!revs.has(id));
    if(stale.length>20)DB.tx(["sync"],"readwrite",S=>stale.forEach(id=>S.sync.delete(id))).catch(()=>{});
    return out;
  },
  async record(list){if(!list.length)return;await DB.tx(["sync"],"readwrite",S=>{list.forEach(r=>S.sync.put(r))},"strict");list.forEach(r=>this.acks.set(r.id,r));
    Bus.emit({type:"sync"})}, /* (C3.1) التبويبات التانية بتعيد قراية الحالة */
  /* (C3) قرار «same» و«older»:
     • الشيت بيحكم (match): true = نسختك بالظبط ← وصلت · false = نسخة تانية ← تعارض. الأدلة المحلية ما بتتحسبش هنا.
     • «older» = الشيت عنده مراجعة أحدث ← «نسخة تانية أحدث».
     • مفيش حكم (شيت 1.0.0، أو صف من غير بصمة): «وصلت» بس لو فيه دليل إن شيت أكد النسخة دي بالظبط قبل كده
       (الجهاز ده سلّمها قبل كده لأي رابط، أو وصلت له من غير تعديل بنسخة احتياطية). لو الدليل الوحيد محاولة سابقة ردها ضاع ← «محتاج تأكيد»
       (unverified) — مش «وصلت» ومش «تعارض». ومن غير أي دليل ← تعارض زي 1.4.1. */
  async decide(a,prev,pp){if(a.status==="older")return {state:"diverged",why:"newer"};if(a.status!=="same")return {state:"delivered"};
    pp=pp||{};
    if(a.match===true)return {state:"delivered",how:pp.tried?"lost-reply":"confirmed"};
    if(a.match===false)return {state:"diverged",why:"other"};
    prev=this.norm(prev||this.acks.get(a.id))||{};
    if(prev.rev>=a.rev&&!prev.div&&this.DELIVERED.has(prev.st||"ok")&&(!prev.h||!pp.h||prev.h===pp.h))return {state:"delivered",how:"earlier-ack"};
    const recv=(Meta.get("syncRecv",{})||{})[a.id];if(recv&&recv.rev===a.rev&&pp.h&&recv.h===pp.h)return {state:"delivered",how:"restored"};
    if(pp.tried)return {state:"unverified"};
    return {state:"diverged",why:"other"}},
  async divergent(a,prev,pp){return (await this.decide(a,prev,pp)).state==="diverged"},
  /* (C3) الاستعادة بالاستبدال ممكن ترجّع جلسة لنسخة أقدم، أو لنسخة تانية بنفس الرقم: إيصالها القديم ما يتحسبش «وصلت».
     بيتشال، فالجلسة بتتبعت تاني والشيت يحكم (أو قاعدة الدليل لو الشيت قديم). */
  async dropStale(recs){if(!recs||!recs.length)return 0;await this.loadAcks();const del=[];
    for(const r of recs){const a=this.acks.get(r.id);if(!a)continue;if(a.rev==null){if(a.q&&a.q.rev>=r.rev)del.push(r.id);continue}
      const same=a.rev===r.rev&&(a.pu?String(a.pu)===String(r.upd||""):(a.h?a.h===await U.sha256(U.canon(r.p)):false));
      if(a.rev>r.rev||(a.rev===r.rev&&!same))del.push(r.id)}
    if(del.length){await DB.tx(["sync"],"readwrite",S=>del.forEach(id=>S.sync.delete(id)));del.forEach(id=>this.acks.delete(id));Bus.emit({type:"sync"})}
    return del.length},
  /* (C3) فحص للقراية بس مع الـping: الجلسات اللي «وصلت» أو «نسخة تانية» واتفحصت من أطول وقت، لحد VERIFY.
     بيتبعت دايماً (الشيت القديم بيتجاهله) — علشان أول ping بعد تحديث الشيت يفحص على طول من غير ما يستنى الدورة اللي بعدها. */
  async verifyList(){
    const c=[...this.acks.values()].filter(a=>a&&a.u===this.scope&&a.rev!=null&&!(a.q&&a.q.u===this.scope&&a.q.rev>=a.rev)&&!(a.t&&a.t.rev>a.rev)).sort((x,y)=>String(x.vt||"").localeCompare(String(y.vt||""))).slice(0,this.VERIFY*2);
    const out=[];for(const a of c){if(out.length>=this.VERIFY)break;const r=await DB.get("sessions",a.id);if(!r||r.deleteHold||r.deleteLost||r.del&&r.deleteScope!==this.scope||await Repo.isQuarantined(r))continue;const s=this.stateOf(a.id,r.rev);
      if(s==="delivered"||s==="diverged")out.push({id:a.id,rev:r.rev,upd:r.upd||"",version:a.version||"unverified"})}
    return out.length?out:null},
  async applyChecks(checks,list,api){if(!Array.isArray(checks)||!list)return 0;const want=new Map(list.map(v=>[v.id,v])),u=this.scope,now=U.now(),out=[];
    for(const c of checks){const v=c&&want.get(String(c.id));if(!v)continue;const o=Object.assign({},this.acks.get(v.id)||{id:v.id});o.vt=now;
      if(o.rev!==v.rev||o.u!==u||o.version&&o.version!==v.version)continue;
      const have=+c.have||0,sv=this.svOf(c.stored);
      o.remote=c.stored?.version||"";o.remoteDeleted=!!c.stored?.deleted;
      if(have!==v.rev||c.match===false)delete o.deleteAck;
      if(!have||have<v.rev&&!o.div){["rev","st","h","pu","div","srv","sv","how"].forEach(k=>delete o[k]);o.q={rev:v.rev,st:"unverified",why:have?"behind":"missing",u,at:now,api}}
      else if(have>v.rev){Object.assign(o,{st:"older",div:1,srv:have,sv:Object.assign({why:"newer"},sv||{})});delete o.how}
      else if(c.match===false){Object.assign(o,{st:"same",div:1,srv:have,sv:Object.assign({why:"other"},sv||{})});delete o.how}
      else if(c.match===true&&o.version&&o.version===c.stored?.version){delete o.div;delete o.srv;delete o.sv}
      out.push(o)}
    await this.record(out);return out.length},
  svOf(x){return x&&typeof x==="object"?{rev:+x.rev||0,upd:String(x.upd||"").slice(0,40),at:String(x.at||"").slice(0,40),mine:x.mine===true?true:x.mine===false?false:null}:null},
  diverged(){return [...this.acks.values()].map(a=>this.norm(a)).filter(a=>a&&a.div&&a.u===this.scope)},
  /* «ابعت نسختي كأحدث»: مراجعة جديدة أعلى من اللي على الشيت، بموافقة الأخصائي، وبتتسجل */
  async force(id,observed){const cur=await Repo.session(id),a=this.acks.get(id);
    if(!cur||cur._del||!a?.remote||a.remoteDeleted||a.remote!==observed||!a.div||a.rev!==cur._rev||a.u!==this.scope)return false;

    await Repo.saveSession(Object.assign({},cur),{expectRev:cur._rev,forceRev:Math.max(cur._rev,+a.srv||0)+1,decision:{base:observed,u:this.scope},note:"إرسال نسخة الجهاز ده كأحدث بعد اختلاف مع الشيت (بموافقة الأخصائي)"});
    this.kick(200);return true},

  /* ---------------- تجهيز الجلسة للإرسال ---------------- */
  code(id){id=String(id||"");const m=id.match(/^ar:([^:]+):(.+)$/);
    if(m)return ({nextstep:"NS",mustafa:"MU"}[m[1]]||m[1].replace(/[^A-Za-z]/g,"").slice(0,2).toUpperCase()||"AR")+"-"+m[2].replace(/[^A-Za-z0-9]/g,"").slice(-5).toUpperCase();
    return "CH-"+id.replace(/^ch-/,"").replace(/[^A-Za-z0-9]/g,"").slice(0,5).toUpperCase()},
  centerOf(c,plan){const cfg=this.cfg()||{},sc=c&&c.source&&c.source.center||plan&&plan.source&&plan.source.center||null;
    return sc&&sc.id?{id:String(sc.id),name:String(sc.name||sc.id)}:{id:cfg.centerId||"",name:cfg.centerName||c&&c.label||""}},
  phaseOf(s,plan){if(s.phase&&s.phase.title)return (s.phase.order?s.phase.order+" · ":"")+s.phase.title;
    if(s.source&&s.source.stage){const ph=((Domains.byId["sensory-integration"]||{}).phases||[]).find(p=>p.order===+s.source.stage);return ph?ph.order+" · "+ph.title:"مرحلة "+s.source.stage}
    const cur=plan?UTP.currentPhase(plan):null;return cur?(cur.order?cur.order+" · ":"")+cur.title:""},
  async payload(id){
    const s=await Repo.session(id);if(!s)return null;
    const cfg=this.cfg()||{},c=Repo.children.get(s.childId)||Repo.findChild(s.childId)||{id:s.childId,name:""},ap=Repo.activePlan.get(s.childId),plan=ap?ap.plan:null;
    const D=Domains.of(plan||{domain:s.domain}),cen=this.centerOf(c,plan),code=this.code(s.childId),names=cfg.sendNames!==false;
    /* (1.4.1) رقم التمرين من إصدار الخطة اللي الجلسة اتسجلت عليه (Ident.act)، مش من الخطة الحالية — النشاط ممكن يكون اتشال ومعرّفه رجع لنشاط تاني */
    let ix=this.ixRun&&this.ixRun.get(s.childId);if(!ix){ix=await Ident.ensure(s.childId);if(this.ixRun)this.ixRun.set(s.childId,ix)}
    const acts=(s.activities||[]).map(a=>{const pa=Ident.act(s,a,ix),r=D.response.find(x=>x.v===a.response),as=D.assist.find(x=>x.v===a.assist);
      return {ref:pa&&pa.ref&&pa.ref.id!=null?String(pa.ref.id):"",title:String(a.title||"").slice(0,300),response:typeof a.response==="number"?a.response:null,respLabel:r?r.t:"",respSym:r?r.s:"",assistLabel:as?as.t:"",note:String(a.notes||"").slice(0,300)}});
    const tags=(t,x)=>[(t||[]).join("، "),x||""].filter(Boolean).join(" — ");
    return {id:s.id,rev:s._rev,del:s._del?1:0,childId:s.childId,childCode:code,childName:names?String(c.name||""):code,centerId:cen.id,centerName:cen.name,
      /* (1.4.0) اسم الأخصائي اللي سجّل الجلسة نفسها، مش اسم الجهاز دلوقتي. القديمة من التطبيق الأول ما بتتنسبش لحد.
         الجلسات اللي قبل 1.4.0 ومن غير اسم: زي الأول (اسم الجهاز المربوط)، إلا لو وصلت للجهاز ده بالدمج من جهاز تاني فبتتبعت «غير محدد». */
      specialist:s.by&&s.by.name?String(s.by.name):(s.source&&s.source.type==="ar-assessment-legacy")?"سجل قديم (التطبيق الأول)":(Meta.get("syncRecv",{})||{})[s.id]?"غير محدد (وصلت من جهاز تاني)":(Meta.settings().specialist||cfg.specialist||(plan&&plan.specialist&&plan.specialist.name)||""),
      date:s.date,time:s.time||"",durationMin:s.durationMin==null?"":s.durationMin,attendance:s.attendance||"present",phase:this.phaseOf(s,plan),
      perWeek:plan&&plan.schedule&&plan.schedule.sessionsPerWeek||"",domain:D.id,domainLabel:D.label,scaleMax:D.response.length-1,
      activities:s.attendance==="present"?acts:[],notes:String(s.notes||"").slice(0,2000),behavior:tags(s.behaviorTags,s.behavior).slice(0,1000),difficulties:tags(s.difficultyTags,s.difficulties).slice(0,1000),
      next:String(s.next||"").slice(0,1000),flag:!!s.flag,legacy:!!(s.source&&s.source.type==="ar-assessment-legacy"),createdAt:s.createdAt||"",updatedAt:s._upd||s.updatedAt||"",appVersion:APP.version};
  },
  async stats(){let persisted=null;try{persisted=navigator.storage&&navigator.storage.persisted?await navigator.storage.persisted():null}catch(e){}
    return {pending:this.pending,sessionsToday:(await Repo.sessions({date:U.today()})).length,lastExternalAt:(Meta.get("backup",{})||{}).lastExternalAt||"",children:Repo.childList().length,standalone:UI.isStandalone(),persisted}},
  async body(kind,sessions,verify){const cfg=this.cfg(),st=Meta.settings();
    const b={format:this.FORMAT,v:this.V,kind,token:cfg.token,app:{name:APP.name,version:APP.version,build:APP.build},
      device:{id:Meta.get("device",""),specialist:st.specialist||cfg.specialist||"",centerId:cfg.centerId||"",centerName:cfg.centerName||""},sentAt:U.now(),stats:await this.stats(),sessions};
    if(verify)b.verify=verify;return b},

  /* ---------------- التشغيل ---------------- */
  async init(){
    if(!this._inited){this._inited=true; /* المستمعات مرة واحدة بس */
      addEventListener("online",()=>{this.fails=0;this.kick(300)});
      document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="visible")this.kick(600)});
      setInterval(()=>{if(this.on()&&!this.running&&document.visibilityState==="visible"&&(this.pending>this.bad.size||Date.now()-this.lastPing>this.HEARTBEAT)&&!this.timer)this.kick(0)},60e3)}
    if(!this.on()){this.ready=true;this.emit();return}
    /* (C3.1 r4) ready = أول تحميل بعد الفتح خلص (نجح أو فشل): تذكير النسخ الاحتياطي بيستناه، فما بيطلّعش 🛡️ ولا ☁️ قبل ما الحالة تبان */
    try{this.scope=await this.scopeOf(this.cfg().url);await this.loadAcks();await this.loadRevs();this.seen=this.issueKeys(this.tally())}finally{this.ready=true;this.emit()}this.kick(1500); /* (C3.1 r2) خط الأساس = المشاكل المعروفة لحظة الفتح، فأي مشكلة جديدة يلاقيها أول فحص بعد الفتح بتطلع لها رسالة */
  },
  kick(ms){if(!this.on())return;clearTimeout(this.timer);this.timer=setTimeout(()=>{this.timer=null;this.run()},ms==null?1200:ms)},
  async run(manual){
    if(!this.on())return;
    if(Sec.locked){this.emit();return}
    if(this.running){this.again=true;return}
    if(!manual&&this.st().errKind==="auth"){this.emit();return} /* كود ملغي: مفيش محاولات تلقائية لحد ما المستخدم يعيد الربط أو يضغط «إرسال الآن» */
    this.running=true;clearTimeout(this.timer);this.timer=null;let err=null;
    const job=async()=>{
      /* (1.4.1) كل جلسة بتتبعت مرة واحدة بالكتير في التشغيلة: لو الشيت ما ردّش عليها أو رفضها ما بتلفش 40 مرة وتقفل الطابور على الباقي.
         اللي ما اتبعتتش قبل كده بتتبعت الأول. «إرسال الآن» بيعيد محاولة المرفوضة واللي محتاجة تأكيد مرة. */
      let blockedRoute=false;const skip=new Set(),tAt=id=>{const a=this.acks.get(id);return a&&a.t&&a.t.at?Date.parse(a.t.at)||1:0};this.ixRun=new Map();
      for(let round=0;round<40;round++){
        const ids=await this.dirty(manual);this.pending=this.pendingN;this.emit();
        const todo=ids.filter(id=>!this.bad.has(id)&&!skip.has(id)).sort((a,b)=>tAt(a)-tAt(b)); /* جلسة اتعذّر تجهيزها (نادر جداً) ما توقفش الباقي */
        if(!todo.length){
          if(manual||Date.now()-this.lastPing>this.HEARTBEAT){
            const list=await this.verifyList();
            if(list||!blockedRoute)await this.send("ping",[],list)
          }
          break
        }
        const ps=[];for(const id of todo.slice(0,this.BATCH)){try{
          const row=await DB.get("sessions",id);
          if(row?.deleteHold||row?.deleteLost||row?.del&&(row.deleteScope!==this.scope||
            !this.validRoute((await DB.get("meta","route:"+id))?.v,this.scope))){blockedRoute=true;skip.add(id);continue}
          const p=await this.payload(id);if(p)ps.push(p);else this.bad.add(id)}catch(e){this.bad.add(id);console.warn("sync payload",id,e)}}
        if(!ps.length)continue;
        await this.send("sessions",ps);
        ps.forEach(p=>{if(!this.acked(p.id,p.rev))skip.add(p.id)});
      }
      await this.monitorPurges();
      this.pending=(await this.dirty()).length;this.ixRun=null;
    };
    try{if(navigator.locks&&navigator.locks.request)await navigator.locks.request("ar-session-sync",{ifAvailable:true},async l=>{if(!l){this.again=true;return}await job()});else await job()}
    catch(e){err=e}
    this.running=false;
    if(err)this.onError(err);else this.fails=0;
    this.emit();this.notify();
    if(this.again){this.again=false;this.kick(1500);return}
    if(err&&err.kind==="auth")return;
    if(this.pending>this.bad.size)this.kick(err?(err.retryAfter?err.retryAfter*1000:this.BACKOFF[Math.min(this.fails-1,this.BACKOFF.length-1)]*1000):5000);
  },
  async send(kind,sessions,verify){
    if(APP.channel!=="release")throw new Error("المزامنة غير متاحة في النسخة التجريبية.");
    const cfg=this.cfg();
    await this.currentPair(cfg);
    const requestScope=await this.scopeOf(cfg.url);
    this.setSt({lastTryAt:U.now()});
    /* (1.4.1) قبل الإرسال: بصمة كل جلسة زي ما هي متخزنة، وهل الجهاز بعت نفس النسخة دي قبل كده (علشان لو الرد ضاع) */
    const pre=new Map(),oldT=new Map();
    const target=sessions.length?await this.capability(cfg):null;
    if(sessions.length&&!target){
      await this.record(sessions.map(p=>({id:p.id,q:{rev:p.rev,st:/^[\w:~.\-@]{3,160}$/.test(p.id)?"unverified":"rejected",why:"unsupported",u:requestScope,api:1}})));
      return
    }
    if(sessions.length){const recs=[];for(const p of sessions){const r=await DB.get("sessions",p.id),h=r?await U.sha256(U.canon(r.p)):"",o=Object.assign({},this.acks.get(p.id)||{id:p.id});
        if(!r||r.rev!==p.rev||r.upd!==p.updatedAt||!!r.del!==!!p.del)throw Error("stale local row");
        const pin=(await DB.get("meta","route:"+p.id))?.v;
        if(pin?.u&&pin.u!==requestScope||pin?.sheet&&pin.sheet!==target)throw Error("وجهة مختلفة. راجع الربط الأصلي.");
        const value=await Codec.dec(r.p);
        p.sourceKey=await U.sha256(U.canon(value));
        if(p.legacy&&Repo.legacyDigest)p.legacyKey=await Repo.legacyDigest(value);
        const choice=(await DB.get("meta","decision:"+p.id))?.v;
        p.base=choice&&choice.rev===r.rev&&choice.upd===r.upd&&choice.u===requestScope&&!r.del?choice.base:
          o.u===requestScope&&o.version?o.version:pin?.cas||"";
        if(p.del){
          const route=(await DB.get("meta","route:"+p.id))?.v;
          if(!r?.del||r.deleteHold||r.rev!==p.rev||r.upd!==p.updatedAt||r.deleteScope!==requestScope||!this.validRoute(route,requestScope))
            throw Error("الحذف معلّق. أعد ربط الشيت الأصلي وجرّب تاني.");
          p.deleteSheet=route.sheet;
          p.deleteDigest=await this.deleteHash(r)
        }
        pre.set(p.id,{h,upd:r&&r.upd||"",tried:!!(o.t&&o.t.rev===p.rev&&h&&o.t.h===h)});oldT.set(p.id,o.t||null);o.t={rev:p.rev,h,at:U.now()};recs.push(o)}
      await this.record(recs)}
    let j;try{
      const destination=sessions.find(p=>p.del)?.deleteSheet;
      if(destination){
        if(sessions.some(p=>p.del&&p.deleteSheet!==destination))throw Error("destination");
        await this.readDestination(cfg,[],destination)
      }
      const body=await this.body(kind,sessions,verify);
      if(target){body.requireDestination=target;body.challenge=crypto.randomUUID()}
      await this.trackRoutes(sessions,requestScope,null,[],target);
      await this.currentPair(cfg);
      if(body.token!==cfg.token)throw Error("الربط اتغير");
      j=await this.transport.post(cfg.url,body,this.TIMEOUT);
      await this.currentPair(cfg);
      if(target&&(j.cas!==1||j.destination!==target||j.challenge!==body.challenge))throw Error("destination");
      if(j.ok&&typeof j.destination==="string"&&/^[a-f0-9]{64}$/.test(j.destination))
        await this.trackRoutes(sessions,requestScope,j.destination,j.acks||[])
    }
    catch(e){/* الطلب ما وصلش للشيت أكيد (الجهاز أوفلاين، أو الشيت رفض الطلب كله قبل ما يسجل) = مش «محاولة سابقة يمكن تكون وصلت».
                غير كده (انقطاع بعد الإرسال أو تأخير) الطلب ممكن يكون اتسجل، فبنفتكره علشان رد «نفس رقم المراجعة» بعدين ما يتحسبش تعارض */
      const never=(typeof navigator!=="undefined"&&navigator.onLine===false)||e.kind==="auth"||e.kind==="busy"||(e.kind==="server"&&e.code&&e.code!=="SERVER"&&e.code!=="HTTP");
      if(never&&sessions.length)await this.record(sessions.map(p=>{const o=Object.assign({},this.acks.get(p.id)||{id:p.id}),ot=oldT.get(p.id);if(ot)o.t=ot;else delete o.t;return o}));
      throw e}
    if(kind==="ping")this.lastPing=Date.now();
    const u=this.scope,now=U.now(),got=new Map(),api=+(j.sync&&j.sync.api)||1;(j.acks||[]).forEach(a=>{if(a&&a.id!=null&&!got.has(String(a.id)))got.set(String(a.id),a)});
    const out=[],rej=[];let ok=0;
    for(const p of sessions){const a=got.get(String(p.id)),rev=p.rev,pp0=pre.get(p.id)||{},o=Object.assign({},this.acks.get(p.id)||{id:p.id});
      /* (C3 مراجعة) «الرد ضاع» بس لو المحاولة السابقة للنسخة دي ما اتسجلهاش أي نتيجة (مش إعادة إرسال لرابط جديد بعد ما وصلت) */
      const pp=Object.assign({},pp0,{tried:!!pp0.tried&&!(o.rev!=null&&o.rev>=rev)});
      if(a&&["updated","inserted","same"].includes(a.status)&&a.match===true&&
         (a.rev!==rev||!/^[a-f0-9]{64}$/.test(a.version||"")))throw Error("incomplete receipt");
      if(a?.status==="conflict"){
        Object.assign(o,{rev,u,at:now,st:"same",div:1,srv:a.serverRev||0,sv:{why:"other"}});
        delete o.q;delete o.deleteAck;
      }
      const acceptedDelete=!!(p.del&&a&&a.rev===rev&&requestScope===u&&pp.upd===p.updatedAt&&
        (a.status==="inserted"||a.status==="updated"||
           (a.status==="same"&&a.match===true&&a.stored?.deleted===true&&a.stored.rev===rev&&
             !!p.deleteDigest&&a.stored.deleteDigest===p.deleteDigest))&&a.match!==false);
      if(a?.status==="conflict"){ /* retained both sides */ }else if(p.del&&a&&!acceptedDelete&&
          (a.status==="inserted"||a.status==="updated"||(a.status==="same"&&a.match!==false))){
        // The current server cannot prove a tombstone from a same-second timestamp.
        o.q={rev,st:"unverified",why:"deletion",u,at:now,api}
      }else if(acceptedDelete){
        Object.assign(o,{rev,u,at:now,st:a.status,h:pp.h,pu:pp.upd,vt:now,how:"sent"});
        delete o.div;delete o.srv;delete o.sv;delete o.q;ok++
      }else if(!a){/* الشيت ما ردّش على الجلسة دي (مثلاً معرّفها اتقص) */const q=o.q&&o.q.u===u&&o.q.rev===rev&&o.q.st==="noack"?o.q:null;o.q={rev,st:"noack",miss:(q?q.miss:0)+1,u,at:now}}
      else{const st=a.status;
        if(st==="inserted"||st==="updated"){Object.assign(o,{rev,u,at:now,st,h:pp.h,pu:pp.upd,vt:now,how:pp.tried?"retry":"sent"});delete o.div;delete o.srv;delete o.sv;delete o.q;ok++}
        else if(st==="same"||st==="older"){const d=await this.decide({id:p.id,rev,status:st,serverRev:a.serverRev,match:a.match},o,pp);
          if(d.state==="unverified")o.q={rev,st:"unverified",u,at:now,api}; /* rev/st للنسخة اللي اتأكدت قبل كده بيفضلوا زي ما هم */
          else{Object.assign(o,{rev,u,at:now,st,h:pp.h,pu:pp.upd,vt:now});
            if(d.state==="diverged"){o.div=1;o.srv=a.serverRev||rev;o.sv=Object.assign({why:d.why},this.svOf(a.stored)||{});delete o.how}else{delete o.div;delete o.srv;delete o.sv;o.how=d.how||"sent"}
            delete o.q}}
        else if(st==="rejected"){o.q={rev,st:"rejected",u,at:now,why:String(a.reason||a.message||a.error||"").slice(0,200)};rej.push(p.id)}
        else o.q={rev,st:"unknown",raw:String(st==null?"(فاضي)":st).slice(0,40),u,at:now}}
      // Only a write receipt for this exact tombstone proves acceptance.
      // "same" on the existing server compares timestamps rounded to seconds.
      if(a?.stored){o.remote=a.stored.version||"";o.remoteDeleted=!!a.stored.deleted}
      if(a?.version&&a.match===true&&!o.div&&!o.q)o.version=a.version;
      if(acceptedDelete){
        o.deleteAck={u,rev,upd:pp.upd,digest:p.deleteDigest,sheet:p.deleteSheet}
      }else if(!p.del||o.div||o.q)delete o.deleteAck;
      out.push(o)}
    await this.record(out);
    if(verify&&j.checks)await this.applyChecks(j.checks,verify,api);
    const prev=this.st();this.setSt({lastOkAt:U.now(),errKind:"",lastError:"",serverSheet:j.sheet||prev.serverSheet||"",pairing:j.pairing||prev.pairing||null,sentTotal:(prev.sentTotal||0)+ok,api});
    if(rej.length)console.warn("sync: الشيت رفض جلسات",rej);
    /* (C3.1) رسالة «الجلسة وصلت» اتنقلت لـ notify(): كانت بتعتبر «نسخة تانية» وصلت */
    this.paint();return j;
  },
  onError(e){
    const kind=e.kind||"server";this.fails++;
    const msg=kind==="auth"?(e.message||"كود الربط غير صالح"):kind==="network"?"مفيش اتصال بالإنترنت (أو الخادم مش متاح)":kind==="timeout"?"الخادم اتأخر في الرد":kind==="busy"?"الخادم مشغول":(e.detail||e.message||"خطأ من الخادم");
    this.setSt({errKind:kind,lastError:msg,lastErrAt:U.now()});
    if(kind==="auth"&&this.fails===1)UI.toast("⚠️ الإرسال للمشرف اتوقف: "+msg,"bad",8000);
  },
  /* (C3.1) «إرسال الآن»: بيستنى أي لفة شغالة، يلف بنفسه، يعيد قراية الحالة المتخزنة (ممكن تبويب تاني يكون بعت)، ويقول نفس اللي السطر بيقوله */
  async now(){this.fails=0;this.setSt({errKind:""});const t0=Date.now();while(this.running&&Date.now()-t0<60e3)await new Promise(r=>setTimeout(r,200));
    this.quiet=true;try{await this.run(true)}finally{this.quiet=false}
    try{await this.loadAcks();await this.loadRevs()}catch(e){}this.emit();const s=this.state();this.seen=this.issueKeys(this.tally());
    UI.toast(this.summary(s,false),s.k==="ok"||s.k==="busy"?"ok":s.k==="auth"?"bad":"warn",s.k==="ok"?3200:8000)},

  /* ---------------- الواجهة ---------------- */
  fmtT(iso){if(!iso)return "";const d=new Date(iso);if(isNaN(d))return "";const t=U.pad(d.getHours())+":"+U.pad(d.getMinutes());return U.daysAgo(iso.slice(0,10))===0?t:U.fmtDate(iso.slice(0,10),{day:"numeric",month:"short"})+" "+t},
  /* ---------------- (C3.1) مصدر واحد لحالة المزامنة ----------------
     الشارة والسطر العام والإعدادات والرسايل بيقروا من نفس الدالة (stateOf) على نفس الأرقام (رقم المراجعة الحالي لكل جلسة).
     pending وissues بتوع حلقة الإرسال بيفضلوا للجدولة وللتقرير للشيت بس — مفيش شاشة بتقراهم. */
  async loadRevs(){const m=new Map(),w=new Map();
    await DB.tx(["sessions"],"readonly",S=>{const c=S.sessions.index("rev").openKeyCursor();c.onsuccess=()=>{const cur=c.result;if(!cur)return;m.set(cur.primaryKey,cur.key);cur.continue()};
      const d=S.sessions.index("child_date").openKeyCursor();d.onsuccess=()=>{const cur=d.result;if(!cur)return;w.set(cur.primaryKey,cur.key);cur.continue()}});
    for(const id of await Repo.legacyConflictIds()){m.delete(id);w.delete(id)}
    this.revs=m;this.where=w;this.revsLoaded=true;return m},
  tally(){const c={delivered:0,diverged:0,unconfirmed:0,rejected:0,pending:0,total:0,ids:{diverged:[],unconfirmed:[],rejected:[]}};
    this.revs.forEach((rev,id)=>{const s=this.stateOf(id,rev);c[s]++;c.total++;if(c.ids[s])c.ids[s].push(id)});return c},
  /* الحفظ من الشاشة: رقم المراجعة الجديد بيدخل الحساب فوراً (من غير ما نستنى لفة الإرسال)، فالسطر ما يقولش «كل الجلسات وصلت» لحظة الحفظ */
  noteSaved(id,rev){this.lastSaved={id,rev};this.revs.set(id,rev);this.emit()},
  soon(){clearTimeout(this._soonT);this._soonT=setTimeout(()=>this.refresh(),250)},
  async refresh(){try{if(!this.running)await this.loadAcks();await this.loadRevs()}catch(e){}this.emit();this.notify()},
  lateCount(){return Object.keys(Meta.cache).filter(k=>k.startsWith("late:")&&Meta.cache[k]?.unresolved).length},
  state(){if(!this.on())return {k:"off"};if(Sec.locked)return {k:"lock"};if(!this.revsLoaded)return {k:"load"};
    const st=this.st(),c=this.tally(),iss=c.diverged+c.unconfirmed+c.rejected+this.lateCount(),o={c,iss,n:c.pending,at:st.lastOkAt,msg:st.lastError||"",err:st.errKind||""};
    if(st.errKind==="auth")return Object.assign(o,{k:"auth"});
    if(iss)return Object.assign(o,{k:"issues"});                       /* أي مشكلة معروفة بتبان، مهما كان فيه جلسات بتتبعت أو خطأ اتصال */
    if(c.pending)return Object.assign(o,{k:st.errKind?"wait":"busy"});
    if(st.errKind)return Object.assign(o,{k:"err"});
    return Object.assign(o,{k:"ok"})},                                   /* كل جلسة على الجهاز وصلت، وآخر اتصال نجح */
  allDelivered(){return this.state().k==="ok"},
  pendingExpired(){
    // Pending is harmless for a short write. Age each revision independently.
    const now=Date.now(),pending=new Map();
    let wait=Infinity;
    for(const [id,rev] of this.revs){
      if(this.stateOf(id,rev)!=="pending")continue;
      const prev=this.pendingAge?.get(id),since=prev?.rev===rev?prev.since:now;
      pending.set(id,{rev,since});
      wait=Math.min(wait,this.HEARTBEAT-(now-since))
    }
    this.pendingAge=pending;
    clearTimeout(this.ageTimer);
    if(wait>0&&Number.isFinite(wait))this.ageTimer=setTimeout(()=>this.emit(),wait+10);
    return wait<=0
  },
  healthy(){if(this.lateCount()||!this.on()||!this.revsLoaded||this.st().errKind||this.pendingExpired())return false; /* (C3.1 r3) قبل ما الإيصالات تتحمّل مفيش «سليم» */const c=this.tally();return !(c.diverged+c.unconfirmed+c.rejected)},
  cnt(n){return n+" "+(n===1?"جلسة":"جلسات")},
  issueText(c){const p=[];if(this.lateCount())p.push("حذف سابق محتاج مراجعة في السلة: "+this.lateCount());if(c.diverged)p.push("عليها نسخة تانية في الشيت: "+c.diverged);if(c.unconfirmed)p.push("الشيت ما أكدش استلامها: "+c.unconfirmed);
    if(c.rejected)p.push("الشيت رفضها: "+c.rejected);return p.join(" · ")},
  /* نص واحد للسطر والإعدادات والرسايل (html = للشاشة، من غير html = للرسالة) */
  summary(s,html){const c=s.c||{},T=x=>html?E(x):x,at=s.at&&html?' <small class="muted">· آخر اتصال بالشيت '+E(this.fmtT(s.at))+'</small>':"";
    const tail=(c.pending&&s.k!=="busy"&&s.k!=="wait"?" لسه هتتبعت: "+c.pending+".":"")+(s.err&&s.k==="issues"?" (آخر محاولة اتصال فشلت: "+T(s.msg)+")":"");
    if(s.k==="ok")return c.total?"☁️ كل الجلسات وصلت للمشرف."+(html?at:""):"☁️ متصل بالمشرف — مفيش جلسات لسه.";
    if(s.k==="busy")return "⏳ "+this.cnt(s.n)+" بتتبعت للمشرف…";
    if(s.k==="wait")return "⏳ "+this.cnt(s.n)+" محفوظة على الجهاز وهتتبعت تلقائياً أول ما النت يرجع. ("+T(s.msg)+")";
    if(s.k==="err")return "⚠️ آخر محاولة اتصال فشلت: "+T(s.msg)+". الجلسات محفوظة على الجهاز.";
    if(s.k==="auth")return "⛔ الإرسال للمشرف متوقف: "+T(s.msg)+" الجلسات محفوظة على الجهاز."+(s.iss?" "+this.issueText(c)+".":"")+(c.pending?" لسه هتتبعت: "+c.pending+".":"");
    if(s.k==="issues"&&this.lateCount())return "⚠️ "+this.issueText(c)+". راجع الشيت ولقطة الأمان قبل أي تعديل.";
    if(s.k==="issues")return "⚠️ "+this.cnt(s.iss)+" محتاجة مراجعة — "+this.issueText(c)+"."+tail+" كل الجلسات محفوظة على الجهاز.";
    return ""},
  issueList(c,max){const all=[];["diverged","unconfirmed","rejected"].forEach(k=>(c.ids[k]||[]).forEach(id=>all.push([id,k])));
    const w=this.where||new Map(),L={diverged:"⚠️ نسخة تانية في الشيت",unconfirmed:"⚠️ محتاجة تأكيد",rejected:"⛔ مرفوضة"};
    all.sort((a,b)=>String((w.get(b[0])||[])[1]||"").localeCompare(String((w.get(a[0])||[])[1]||"")));
    return all.slice(0,max||10).map(([id,k])=>{const cd=w.get(id)||[],ch=Repo.children.get(cd[0]);
      return '<li><a href="#/session/view/'+encodeURIComponent(id)+'">'+E((ch&&ch.name)||"جلسة")+(cd[1]?' — '+E(U.fmtDate(cd[1],{day:"numeric",month:"short"})):'')+'</a> · '+L[k]+'</li>'}).join("")},
  line(){const s=this.state();if(s.k==="off"||s.k==="lock"||s.k==="load")return "";
    const cls={ok:"ok",busy:"busy",wait:"wait",err:"wait",auth:"bad",issues:"bad"}[s.k]||"wait",retry='<button class="btn sm ghost" data-a="syncNow">إعادة المحاولة</button>';
    const one=s.k==="issues"&&s.iss===1?[].concat(s.c.ids.diverged,s.c.ids.unconfirmed,s.c.ids.rejected)[0]:null;
    const go=s.k==="issues"?(one?' <a href="#/session/view/'+encodeURIComponent(one)+'">افتح الجلسة</a>':' <a href="#/settings">التفاصيل في الإعدادات</a>'):"";
    const btn=s.k==="auth"?'<a class="btn sm" href="#/settings">الإعدادات</a>':s.k==="ok"||s.k==="busy"?"":retry;
    return '<div class="syncl '+cls+'"><span>'+this.summary(s,true)+go+'</span>'+btn+'</div>'},
  /* (C3.1) التنبيهات بعد كل لفة: نتيجة الجلسة اللي لسه متحفظة (☁️ بس لو وصلت فعلاً)، وأي مشكلة جديدة ظهرت في لفة ما بدأهاش المستخدم
     (الفحص الدوري، إعادة محاولة تلقائية، تبويب تاني) — مرة واحدة لكل مشكلة. مش أول ما التطبيق يفتح (السطر بيعرضها)، ومش جوه «إرسال الآن» (ليه رسالته). */
  issueKeys(c){const k=new Set();["diverged","unconfirmed","rejected"].forEach(x=>(c.ids[x]||[]).forEach(id=>k.add(x+":"+id)));return k},
  notify(){if(!this.on()||Sec.locked||!this.revsLoaded)return;const c=this.tally(),keys=this.issueKeys(c),prev=this.seen,ls=this.lastSaved;this.seen=keys;let own=null;
    if(ls){const s=this.stateOf(ls.id,ls.rev);if(s!=="pending"){this.lastSaved=null;own={id:ls.id,s}}}
    if(this.quiet)return;
    if(own){const T={delivered:["☁️ الجلسة وصلت للمشرف.","ok",2600],diverged:["⚠️ الجلسة اتحفظت على الجهاز، بس الشيت عنده نسخة تانية منها — المشرف مش شايف النسخة دي. افتح الجلسة للتفاصيل.","warn",9000],
        unconfirmed:["⚠️ الجلسة اتحفظت على الجهاز، والإرسال محتاج تأكيد (الشيت ما أكدش استلامها). افتح الجلسة للتفاصيل.","warn",9000],rejected:["⛔ الشيت رفض الجلسة — محفوظة على الجهاز. افتح الجلسة للتفاصيل.","bad",9000]}[own.s];
      if(T)UI.toast(T[0],T[1],T[2])}
    if(!prev)return;
    const fresh=[...keys].filter(k=>!prev.has(k)&&!(own&&k.slice(k.indexOf(":")+1)===own.id));
    if(fresh.length){const n={diverged:0,unconfirmed:0,rejected:0};fresh.forEach(k=>n[k.slice(0,k.indexOf(":"))]++);
      UI.toast("⚠️ فيه "+this.cnt(fresh.length)+" محتاجة مراجعة دلوقتي — "+this.issueText(n)+". "+(fresh.length===1?"افتح الجلسة من الصفحة الرئيسية للتفاصيل.":"التفاصيل في الإعدادات."),"warn",10000)}},
  /* (1.4.1) علامة كل جلسة حسب حالتها (قبل كده: ☁️ لأي رد حتى الرفض والتعارض) */
  BADGE:{delivered:["ok","☁️","وصلت للمشرف"],diverged:["wait","⚠️","الشيت عنده نسخة تانية من الجلسة دي"],rejected:["wait","⛔","الشيت رفض الجلسة دي — محفوظة على الجهاز"],
    unconfirmed:["wait","⚠️","الإرسال محتاج تأكيد — محفوظة على الجهاز"],pending:["wait","⏳","محفوظة على الجهاز — هتتبعت تلقائياً"]},
  badge(s){if(!this.on()||!s||!s.id)return "";const b=this.BADGE[this.stateOf(s.id,s._rev||1)];
    return '<span class="cl '+b[0]+'" data-sid="'+E(s.id)+'" data-rev="'+E(s._rev||1)+'" title="'+b[2]+'" aria-label="'+b[2]+'">'+b[1]+'</span>'},
  paint(){document.querySelectorAll(".cl[data-sid]").forEach(el=>{const b=this.BADGE[this.stateOf(el.dataset.sid,+el.dataset.rev||1)];el.className="cl "+b[0];
      el.textContent=b[1];el.title=b[2];el.setAttribute("aria-label",el.title)});
    document.querySelectorAll("[data-syncs]").forEach(el=>{const id=el.dataset.syncs,s=this.stateOf(id,+el.dataset.rev||1),a=this.norm(this.acks.get(id))||{},q=a.q||{};
      const retry=' <button class="btn sm ghost" data-a="syncNow">إعادة المحاولة</button>';
      if(s==="diverged"){const sv=a.sv||{},newer=sv.why==="newer"||a.st==="older",who=sv.mine===true?"من الجهاز ده":sv.mine===false?"من جهاز تاني":"",when=sv.at?this.fmtT(String(sv.at).replace(" ","T")):"";
        /* (C3) مفيش «من جهاز تاني» غير لو الشيت قال كده — النسخة اللي في الشيت ممكن تكون من الجهاز ده نفسه (بعد استعادة نسخة أقدم) */
        el.innerHTML='⚠️ <b>'+(newer?'الشيت عنده نسخة تانية أحدث من الجلسة دي':'الشيت عنده نسخة تانية من الجلسة دي')+'</b> <span class="muted">('
          +(newer?'رقم المراجعة في الشيت '+E(a.srv||"؟")+'، واللي هنا '+E(+el.dataset.rev||a.rev):'نفس رقم المراجعة '+E(a.srv||a.rev))+(who?' — وصلت الشيت '+who:'')+(when?' '+E(when):'')
          +'). المشرف مش شايف النسخة اللي هنا.</span> <button class="btn sm" data-a="syncForce" data-id="'+E(id)+'">ابعت نسختي كأحدث</button>';el.className="syncs warn";return}
      if(s==="rejected"){el.innerHTML='⛔ <b>الشيت رفض الجلسة دي</b> <span class="muted">— محفوظة على الجهاز، ومش هتتبعت تاني لوحدها إلا لو اتعدّلت'+(q.why?' (السبب: '+E(q.why)+')':'')+'.</span>'+retry;el.className="syncs warn";return}
      if(s==="unconfirmed"){el.innerHTML='⚠️ <b>الإرسال محتاج تأكيد</b> <span class="muted">— '+(q.st==="unverified"?(q.why==="missing"||q.why==="behind"?'الشيت مش لاقي النسخة دي من الجلسة (ممكن تكون اتمسحت من الشيت)':'الشيت عنده نفس رقم المراجعة، والشيت ده مش بيقدر يأكد إنها نسختك (محتاج يتحدّث)')
          :q.st==="unknown"?'رد الشيت على الجلسة دي مش مفهوم («'+E(q.raw||"")+'»)':'الشيت ما ردّش على الجلسة دي بعد '+E(q.miss||this.MAXMISS)+' محاولات')+'. محفوظة على الجهاز.</span>'+retry;el.className="syncs warn";return}
      const ok=s==="delivered";el.innerHTML=ok?'☁️ <b>وصلت للمشرف</b>'+(a&&a.at?' <span class="muted">'+E(this.fmtT(a.at))+'</span>':'')+(a&&a.how==="lost-reply"?' <span class="muted">· الرد الأول ضاع، والشيت أكد بعدها إن عنده نسختك</span>':''):'⏳ <b>محفوظة على الجهاز</b> <span class="muted">— هتتبعت للمشرف تلقائياً</span>';el.className="syncs "+(ok?"ok":"wait")})},
  emit(){const el=document.getElementById("syncLine");if(el)el.innerHTML=this.line();
    /* (C3.1 r2) كارت الإعدادات: لو التركيز جواه (زي زرار «إرسال الآن» بعد الضغط) بنحدّث جزء الحالة بس، فالتركيز ما يضيعش والحالة ما تفضلش قديمة */
    const c=document.getElementById("syncCard");if(c){const cf=this.cfg(),form=!cf||!cf.enabled,drawn=!!c.querySelector("#syncCode");
      /* (C3.1 r4) الكارت كله بيترسم تاني لما نوعه يتغير (شاشة الربط ↔ كارت متصل) أو والتركيز برّه كارت متصل. شاشة الربط اللي على الشاشة ما بتترسمش تاني
         (مفيهاش حاجة بتتغير مع الحالة)، فالكود اللي بيتلصق ما يضيعش لو تبويب تاني حفظ جلسة */
      if(form!==drawn||(!form&&!c.contains(document.activeElement)))c.outerHTML=this.settingsCard();else if(!form){const p=document.getElementById("syncCardState");if(p)p.innerHTML=this.cardState()}}
    /* (C3.1 r2) ملحوظة التذكير وبانر النسخ الاحتياطي بيتحدّثوا في مكانهم لما الحالة تتغير، من غير ما يستنوا رسم الصفحة */
    const nt=document.getElementById("syncNote");if(nt){if(this.on())nt.innerHTML=this.noteText();else nt.remove()} /* (C3.1 r4) من غير ربط مفيش ملحوظة، زي رسم الصفحة */
    const ok=(this.ready?"r":"")+(this.healthy()?"h":"");if(ok!==this._bannerOk){ /* (C3.1 r3/r4) البانر بيتبع healthy()، وبيستنى أول تحميل (ready) */this._bannerOk=ok;if(typeof UI!=="undefined"&&UI.banner)Promise.resolve().then(()=>UI.banner()).catch(()=>{})}
    this.paint()},
  /* (C3.1 r2) نص ملحوظة التذكير في الإعدادات (ui2.js) */
  noteText(){if(!this.revsLoaded)return "⏳ بنراجع حالة الجلسات على الجهاز، ومعاد التذكير بيتحدد أول ما نخلص."; /* (C3.1 r4) مش فشل */return this.healthy()?"☁️ طول ما الجلسات بتوصل للمشرف من غير مشاكل، التذكير بيبقى كل 7 أيام أو 50 تغيير على الأقل."
    :"⚠️ فيه جلسات مش واصلة للمشرف أو الاتصال بالشيت فاشل دلوقتي، فالتذكير ماشي على الإعداد اللي هنا. أول ما ده يتحل، بيبقى كل 7 أيام أو 50 تغيير على الأقل."},
  settingsCard(){
    if(APP.channel!=="release")return '<div class="card"><p>نسخة تجريبية معزولة. الربط بالمشرف غير متاح.</p></div>';
    const c=this.cfg();
    if(!c||!c.enabled)return '<div class="card" id="syncCard"><h2>☁️ الربط مع المشرف (متابعة لحظية)</h2>'
      +'<p class="muted">لما الجهاز يتربط، كل جلسة بتتحفظ هنا الأول وبعدين بتتبعت تلقائياً لشيت المشرف — والمشرف يشوفها لحظياً في المركزين. لو النت قاطع، الجلسات بتستنى على الجهاز وتتبعت لوحدها.</p>'
      +'<label class="f">الصق «كود الربط» اللي بعتهولك المشرف<textarea id="syncCode" rows="3" dir="ltr" placeholder="AR1.xxxxxxxx…" autocomplete="off" spellcheck="false"></textarea></label>'
      +'<button class="btn" data-a="syncPair">🔗 ربط الجهاز</button></div>';
    return '<div class="card" id="syncCard"><h2>☁️ الربط مع المشرف (متابعة لحظية)</h2><div id="syncCardState">'+this.cardState()+'</div>'
      +'<label class="chk"><input type="checkbox" id="syncNames"'+(c.sendNames!==false?" checked":"")+'> إرسال أسماء الأطفال للشيت (لو اتشالت العلامة بيتبعت الرمز بس، مثل <code dir="ltr">'+E(this.code("ar:nextstep:abc12"))+'</code>)</label>'
      +'<div class="row"><button class="btn" data-a="syncNow">⟳ إرسال الآن</button><button class="btn ghost danger" data-a="syncUnpair">إلغاء الربط</button></div>'
      +'<p class="muted small">إلغاء الربط بيوقف الإرسال بس — الجلسات على الجهاز ما بتتأثرش. وكود جديد من المشرف بيربط الجهاز بشيت تاني.</p></div>'},
  /* (C3.1 r2) جزء الحالة في الكارت (الجدول وقائمة المراجعة)، علشان emit يقدر يحدّثه لوحده */
  cardState(){const c=this.cfg(),st=this.st(),s=this.state();if(!c||!c.enabled)return ""; /* (C3.1 r3) */
    const row=(k,v)=>'<tr><td>'+k+'</td><td>'+v+'</td></tr>';
    /* (C3.1) نفس نص السطر العام، ومعاه عدد كل حالة والجلسات اللي محتاجة مراجعة */
    const stat=s.k==="ok"?'<span class="okc">✓ متصل — '+(s.c.total?"كل الجلسات وصلت":"مفيش جلسات لسه")+'</span>':s.k==="lock"?"🔒 مقفول":s.k==="load"?"⏳ …":'<span class="'+(s.k==="issues"||s.k==="auth"?"err":"")+'">'+this.summary(s,true)+'</span>';
    const n=s.c||{},parts=s.c?[["وصلت",n.delivered],["بتتبعت",n.pending],["نسخة تانية",n.diverged],["محتاجة تأكيد",n.unconfirmed],["مرفوضة",n.rejected]].filter((x,i)=>i===0||x[1]).map(x=>x[0]+" "+x[1]).join(" · "):"";
    const list=s.c&&s.iss?'<p class="small"><b>محتاجة مراجعة:</b></p><ul class="syncIss small">'+this.issueList(s.c,10)+'</ul>'+(s.iss>10?'<p class="muted small">وغيرهم '+(s.iss-10)+'.</p>':''):"";
    return '<table class="t kv">'
      +row("الحالة",stat)+row("شيت المشرف",E(st.serverSheet||c.sheet||"—")+(c.owner?' <small class="muted" dir="ltr">'+E(c.owner)+'</small>':''))+row("المركز",E(c.centerName||"—"))+row("الأخصائي",E(Meta.settings().specialist||c.specialist||"—"))
      +row("آخر إرسال ناجح",E(st.lastOkAt?U.fmtDT(st.lastOkAt):"لسه"))+row("تنتظر الإرسال",String(s.c?s.c.pending:this.pending))+(parts?row("الجلسات",parts):"")+'</table>'+list
},
};

/* ---------------- شاشة الربط (#/pair/<الكود>) — من رابط أو QR أو لصق الكود ---------------- */
Views.pair=async(v,[code])=>{
  if(APP.channel!=="release"){
    history.replaceState(null,"","#/settings");
    UI.toast("الربط غير متاح في النسخة التجريبية.","warn");
    return UI.render()
  }
  let info;try{info=Sync.decode(code||"")}catch(e){v.innerHTML='<div class="card"><h1>🔗 ربط بالمشرف</h1><p class="err">'+E(e.message)+'</p><a class="btn" href="#/settings">الإعدادات</a></div>';return}
  const cur=Sync.cfg(),same=cur&&cur.enabled&&cur.url===info.url&&cur.token===info.token;
  v.innerHTML='<div class="card pairc"><h1>🔗 ربط الجهاز بالمشرف</h1><p>بعد الربط، كل جلسة بتسجلها هتتحفظ على الجهاز الأول وبعدين تتبعت تلقائياً لشيت المشرف.</p>'
    +'<table class="t kv"><tr><td>شيت المشرف</td><td><b>'+E(info.sheet||"—")+'</b></td></tr>'+(info.owner?'<tr><td>صاحب الشيت</td><td dir="ltr">'+E(info.owner)+'</td></tr>':'')
    +'<tr><td>المركز</td><td>'+E(info.centerName||"—")+'</td></tr><tr><td>الأخصائي</td><td>'+E(info.specialist||"—")+'</td></tr></table>'
    +(cur&&cur.enabled&&!same?'<div class="bn warn"><span>الجهاز ده مربوط حالياً بـ «'+E(cur.sheet||"شيت تاني")+'». الربط الجديد هيبعت كل الجلسات للشيت الجديد (والقديم مش هيستقبل تاني).</span></div>':'')
    +(same?'<p class="okc">✓ الجهاز مربوط بالفعل بالكود ده.</p>':'')
    +'<p class="muted small">اتأكد إن اسم الشيت وصاحبه صح قبل الربط — الجلسات (بأسماء الأطفال) هتتبعت له.</p>'
    +'<div class="row"><button class="btn big" id="pairGo">✓ ربط الجهاز</button><a class="btn ghost" href="#/settings">إلغاء</a></div><p class="err" id="pairErr"></p></div>';
  UI.$("#pairGo").onclick=async()=>{const b=UI.$("#pairGo");b.disabled=true;b.textContent="⏳ جارٍ الربط والاختبار…";
    try{await Sync.pair(info);await Sync.run(true);const st=Sync.st();
      history.replaceState(null,"",location.pathname+location.search+"#/settings"); /* الكود ما يفضلش في سجل المتصفح */
      if(st.errKind==="auth"){UI.$("#pairErr").textContent="⛔ "+st.lastError;b.disabled=false;b.textContent="✓ ربط الجهاز";return}
      UI.toast(st.errKind?"✓ اتربط الجهاز. مفيش اتصال دلوقتي — الجلسات هتتبعت أول ما النت يرجع.":"✓ اتربط الجهاز واتأكدنا من الاتصال بشيت المشرف.","ok",6000);
      await Sync.init();UI.render()}
    catch(e){UI.$("#pairErr").textContent=e.message||String(e);b.disabled=false;b.textContent="✓ ربط الجهاز"}};
};
Object.assign(Act,{
  async syncForce(el){const id=el.dataset.id,a=Sync.norm(Sync.acks.get(id))||{},sv=a.sv||{},newer=sv.why==="newer"||a.st==="older";
    const msg=(newer?"الشيت عنده نسخة تانية أحدث من الجلسة دي":"الشيت عنده نسخة تانية من الجلسة دي")+(sv.mine===false?" جت من جهاز تاني":sv.mine===true?" جت من الجهاز ده قبل كده":"")
      +". إرسال نسختك كأحدث هيخلي المشرف يشوف نسختك بدل التانية (والتانية بتفضل في سجل الشيت كنسخة قديمة). نكمّل؟";
    if(!(await UI.confirm(msg,"ابعت نسختي","رجوع")))return;
    if(!await Sync.force(id,a.remote)){UI.toast("تعذر تأكيد النسخة. صدّر نسخة احتياطية وراجع اختلاف الشيت.","warn");return}UI.toast("⏳ نسختك هتتبعت كأحدث.");UI.render()},
  syncPair(){const t=(UI.$("#syncCode")||{}).value||"";try{const i=Sync.decode(t);UI.go("#/pair/"+i.code)}catch(e){UI.toast(e.message,"bad",6000)}},
  async syncNow(el){if(el)el.disabled=true;try{await Sync.now()}finally{if(el&&el.isConnected)el.disabled=false}},
  async syncUnpair(){if(!(await UI.confirm("إلغاء الربط مع المشرف؟ الإرسال هيقف، والجلسات على الجهاز ما بتتأثرش.","إلغاء الربط","رجوع")))return;await Sync.unpair();UI.toast("اتلغى الربط.");UI.keepScroll=true;UI.render()}
});
document.addEventListener("change",e=>{if(e.target&&e.target.id==="syncNames"){Sync.setNames(e.target.checked).then(()=>UI.toast(e.target.checked?"✓ هيتبعت اسم الطفل.":"✓ هيتبعت رمز الطفل بس."))}});
Bus.on((m,remote)=>{const ses=m.type==="changed"&&(!m.stores||!m.stores.length||m.stores.includes("sessions"));
  if(!remote){if(ses){Sync.kick(400);Sync.soon()}return}
  if(ses||m.type==="sync")Sync.soon()}); /* (C3.1) تبويب تاني حفظ أو بعت: نعيد قراية الحالة ونرسم من غير ما نبعت */
window.ARST.Sync=Sync;window.ARST.Transport=Transport;

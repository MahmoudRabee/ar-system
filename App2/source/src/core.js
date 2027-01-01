"use strict";
/* =====================================================================================
   AR Session Tracker — النواة (Core)
   Designed & Developed by Ahmed Rabie · Intellectual Property © Ahmed Rabie
   الطبقات: أدوات ← تشفير اختياري ← IndexedDB (معاملات ذرية + تحقق بعد الكتابة) ← المستودع (Repo)
            ← التخصصات (Domains) ← المستوردات (Importers) ← النسخ الاحتياطي (Backup)
   كل سجل مخزن: {id, ws, del, rev, createdAt, upd, …فهارس…, p}
     ws  = مساحة العمل (جاهزة لتعدد المستخدمين/المراكز مستقبلاً — حالياً "local")
     p   = المحتوى: كائن عادي، أو نص مشفّر AES-256-GCM لو اتفعّلت كلمة السر
   ===================================================================================== */
const APP={name:"AR Session Tracker",version:"1.4.1-c3.1",build:"AR-ST-2026-v1.4.1-c3.1-r5-childfile1-fix1-dev",updated:"2027-01-02",dataSchema:1,channel:"release",
  sig:"Designed & Developed by Ahmed Rabie",ip:"Intellectual Property © Ahmed Rabie"};
const WS="local";

/* ------------------------------------------------------------------ أدوات */
const U={
  LOC:"ar-EG-u-nu-latn", /* عربي بأرقام لاتينية — نفس أرقام بقية الواجهة والتقارير */
  uuid(){if(crypto.randomUUID)return crypto.randomUUID();const b=crypto.getRandomValues(new Uint8Array(16));b[6]=b[6]&15|64;b[8]=b[8]&63|128;const h=[...b].map(x=>x.toString(16).padStart(2,"0")).join("");return h.slice(0,8)+"-"+h.slice(8,12)+"-"+h.slice(12,16)+"-"+h.slice(16,20)+"-"+h.slice(20)},
  now:()=>new Date().toISOString(),
  pad:n=>String(n).padStart(2,"0"),
  today(){const d=new Date();return d.getFullYear()+"-"+U.pad(d.getMonth()+1)+"-"+U.pad(d.getDate())},
  hhmm(){const d=new Date();return U.pad(d.getHours())+":"+U.pad(d.getMinutes())},
  esc:s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])),
  canon(v){if(Array.isArray(v))return "["+v.map(U.canon).join(",")+"]";if(v&&typeof v==="object")return "{"+Object.keys(v).sort().filter(k=>v[k]!==undefined).map(k=>JSON.stringify(k)+":"+U.canon(v[k])).join(",")+"}";return JSON.stringify(v===undefined?null:v)},
  async sha256(str){const b=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(str));return Array.from(new Uint8Array(b),x=>x.toString(16).padStart(2,"0")).join("")},
  b64enc(u8){let s="";for(let i=0;i<u8.length;i+=8192)s+=String.fromCharCode.apply(null,u8.subarray(i,i+8192));return btoa(s)},
  b64dec:s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)),
  norm:s=>String(s||"").trim().replace(/\s+/g," ").replace(/[أإآ]/g,"ا").replace(/ة(?=\s|$)/g,"ه").replace(/ى(?=\s|$)/g,"ي").toLowerCase(),
  /* 1.3.0 (ت-أ): مفتاح الاسم للمطابقة والبحث بس — بيشيل التشكيل والتطويل، ويوحّد أ/إ/آ/ٱ وؤ وئ وة/ه وى/ي في أي مكان، والأرقام والمسافات والرموز،
     ويلزّق «عبد …» و«ابو …» بالكلمة اللي بعدها، وبيشيل علامات الاتجاه المخفية. الهمزة اللي لوحدها (ء) بتفضل علشان «علاء» و«علا» اسمين مختلفين. */
  nameKey(s){s=String(s||"");if(typeof s.normalize==="function")s=s.normalize("NFKC");return s.replace(U.NK.strip,"")
    .replace(/[أإآٱ]/g,"ا").replace(/ؤ/g,"و").replace(/[ئی]/g,"ي").replace(/ة/g,"ه").replace(/ى/g,"ي").replace(/ک/g,"ك").replace(/ھ/g,"ه")
    .replace(/[٠-٩]/g,d=>d.charCodeAt(0)-1632).replace(/[۰-۹]/g,d=>d.charCodeAt(0)-1776).toLowerCase()
    .replace(U.NK.sep," ").trim().replace(/(^| )(عبد|ابو) (?=\S)/g,"$1$2")},
  /* التعبيرات بتتبني وقت التشغيل: المتصفح اللي ما بيدعمش \p{…} بياخد بديل للحروف العربي واللاتيني بدل ما التطبيق كله يقف */
  NK:(()=>{try{return {strip:new RegExp("[\\p{M}\\p{Cf}\\u0640]","gu"),sep:new RegExp("[^\\p{L}\\p{N}]+","gu")}}
    catch(e){return {strip:/[\u0300-\u036F\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u08D3-\u08FF\u0640\u200B-\u200F\u202A-\u202E\u2060-\u2069\uFEFF]/g,
      sep:/[^0-9A-Za-z\u00C0-\u024F\u0621-\u063A\u0641-\u064A\u0660-\u0669\u066E-\u06D3\u06D5\u06EE-\u06FF\u0750-\u077F\u08A0-\u08C9]+/g}}})(),
  /* درجتين: «strong» = نفس المفتاح ونفس الميلاد (الاتنين موجودين). «possible» = نفس المفتاح والميلاد ناقص أو مختلف، أو اسم أطول بيبدأ بنفس الاسمين والميلاد مش متعارض.
     اسم أول مختلف = مش متشابهين (التوأم والإخوات). */
  nameSim(a,b){const ka=U.nameKey(a&&a.name),kb=U.nameKey(b&&b.name);if(!ka||!kb)return null;const da=a.dob||"",db=b.dob||"";
    if(ka===kb)return da&&db&&da===db?{tier:"strong",why:"نفس الاسم (بعد توحيد الكتابة) ونفس تاريخ الميلاد"}
      :{tier:"possible",why:!da||!db?"نفس الاسم (بعد توحيد الكتابة)، وتاريخ الميلاد ناقص عند واحد منهم":"نفس الاسم (بعد توحيد الكتابة) بس تاريخ الميلاد مختلف"};
    const ta=ka.split(" "),tb=kb.split(" ");
    if(ta.length>=2&&tb.length>=2&&ta.length!==tb.length&&ta[0]===tb[0]&&ta[1]===tb[1]&&(!da||!db||da===db))return {tier:"possible",why:"اسم أطول من التاني وبيبدأ بنفس الاسمين"};
    return null},
  /* نفس رقم الملف المختصر اللي بيوصل الشيت (نسخة طبق الأصل من Sync.code في sync.js — الملف ده ما اتلمسش) */
  shortCode(id){id=String(id||"");const m=id.match(/^ar:([^:]+):(.+)$/);
    if(m)return ({nextstep:"NS",mustafa:"MU"}[m[1]]||m[1].replace(/[^A-Za-z]/g,"").slice(0,2).toUpperCase()||"AR")+"-"+m[2].replace(/[^A-Za-z0-9]/g,"").slice(-5).toUpperCase();
    return "CH-"+id.replace(/^ch-/,"").replace(/[^A-Za-z0-9]/g,"").slice(0,5).toUpperCase()},
  cnt(n,f){n=+n||0;return (n===0?f[0]:n===1?f[1]:n===2?f[2]:n<=10?f[3]:f[4]).replace("{n}",n)},
  lines:v=>String(v||"").split(/\n+/).map(x=>x.trim()).filter(Boolean),
  fmtDate(d,o){if(!d)return "—";const x=new Date(String(d).length===10?d+"T00:00:00":d);return isNaN(x)?String(d):x.toLocaleDateString(U.LOC,o||{day:"numeric",month:"long",year:"numeric"})},
  fmtDay:d=>U.fmtDate(d,{weekday:"long",day:"numeric",month:"long"}),
  fmtDT(d){if(!d)return "—";const x=new Date(d);return isNaN(x)?String(d):x.toLocaleString(U.LOC,{day:"numeric",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit"})},
  fmtYM(ym){const [y,m]=String(ym).split("-");const d=new Date(+y,+m-1,1);return isNaN(d)?ym:d.toLocaleDateString(U.LOC,{month:"long",year:"numeric"})},
  ymOf:d=>String(d||"").slice(0,7),
  lastDay(ym){const [y,m]=ym.split("-").map(Number);return ym+"-"+U.pad(new Date(y,m,0).getDate())},
  shiftYM(ym,k){const [y,m]=ym.split("-").map(Number);const d=new Date(y,m-1+k,1);return d.getFullYear()+"-"+U.pad(d.getMonth()+1)},
  daysAgo(d){if(!d)return null;const a=new Date(U.today()+"T00:00:00"),b=new Date(String(d).slice(0,10)+"T00:00:00");return Math.round((a-b)/864e5)},
  rel(d){const n=U.daysAgo(d);if(n===null)return "لا توجد جلسات";if(n===0)return "اليوم";if(n===1)return "أمس";if(n<0)return U.fmtDate(d);if(n<=10)return "منذ "+n+" أيام";return U.fmtDate(d)},
  age(dob){if(!dob)return "";const b=new Date(dob),n=new Date();if(isNaN(b)||b>n)return "";let y=n.getFullYear()-b.getFullYear(),m=n.getMonth()-b.getMonth();if(n.getDate()<b.getDate())m--;if(m<0){y--;m+=12}
    const Y=y===1?"سنة":y===2?"سنتان":y>=3&&y<=10?y+" سنوات":y+" سنة",M=m===1?"شهر":m===2?"شهران":m>=3&&m<=10?m+" أشهر":m+" شهراً";return y&&m?Y+" و"+M:y?Y:M},
  debounce(fn,ms){let t;const f=(...a)=>{clearTimeout(t);t=setTimeout(()=>fn(...a),ms)};f.flush=(...a)=>{clearTimeout(t);return fn(...a)};f.cancel=()=>clearTimeout(t);return f},
  safeName:s=>String(s||"").trim().replace(/[\\/:*?"<>|]+/g,"-").slice(0,60)||"file",
  download(name,blob){const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),120000)},
  csv(rows,cols){const q=v=>{v=String(v==null?"":v);return /[",\n\r]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};return "﻿"+cols.join(",")+"\r\n"+rows.map(r=>cols.map(k=>q(r[k])).join(",")).join("\r\n")+"\r\n"},
  parseCSV(text,sep){const rows=[];let row=[],f="",q=false;sep=sep||",";text=String(text).replace(/^﻿/,"");
    for(let i=0;i<text.length;i++){const c=text[i];if(q){if(c==='"'){if(text[i+1]==='"'){f+='"';i++}else q=false}else f+=c}
      else if(c==='"')q=true;else if(c===sep){row.push(f);f=""}else if(c==="\n"||c==="\r"){if(c==="\r"&&text[i+1]==="\n")i++;row.push(f);f="";if(row.some(x=>x!==""))rows.push(row);row=[]}else f+=c}
    row.push(f);if(row.some(x=>x!==""))rows.push(row);return rows}
};

/* ------------------------------------------------------------------ التشفير (اختياري) — نفس خوارزمية التطبيق الأول بالظبط
   enc2.<salt>.<iv>.<data> = AES-256-GCM بمفتاح PBKDF2-SHA256 (600 ألف دورة). plain.<b64> = غير مشفّر. */
const Codec={
  enabled:false,pass:null,salt:null,ITER:{enc1:100000,enc2:600000},cache:new Map(),
  async key(pass,salt,iter){const ck=iter+"|"+salt,h=this.cache.get(ck);if(h&&h.pass===pass)return h.key;
    const base=await crypto.subtle.importKey("raw",new TextEncoder().encode(pass),"PBKDF2",false,["deriveKey"]);
    const key=await crypto.subtle.deriveKey({name:"PBKDF2",salt:U.b64dec(salt),iterations:iter,hash:"SHA-256"},base,{name:"AES-GCM",length:256},false,["encrypt","decrypt"]);
    this.cache.set(ck,{pass,key});return key},
  async encWith(obj,pass,salt){const iv=crypto.getRandomValues(new Uint8Array(12)),key=await this.key(pass,salt,600000);
    const data=await crypto.subtle.encrypt({name:"AES-GCM",iv},key,new TextEncoder().encode(JSON.stringify(obj)));
    return "enc2."+salt+"."+U.b64enc(iv)+"."+U.b64enc(new Uint8Array(data))},
  async decWith(str,pass){const p=String(str).split(".");
    if(p[0]==="plain")return JSON.parse(new TextDecoder().decode(U.b64dec(p[1])));
    const iter=this.ITER[p[0]];if(!iter||p.length!==4)throw new Error("FORMAT");
    const key=await this.key(pass||"",p[1],iter);
    const out=await crypto.subtle.decrypt({name:"AES-GCM",iv:U.b64dec(p[2])},key,U.b64dec(p[3]));
    return JSON.parse(new TextDecoder().decode(out))},
  newSalt:()=>U.b64enc(crypto.getRandomValues(new Uint8Array(16))),
  async enc(obj){return this.enabled?this.encWith(obj,this.pass,this.salt):obj},
  async dec(v){return typeof v==="string"?this.decWith(v,this.pass):v},
  isEnc:v=>typeof v==="string"&&/^enc[12]\./.test(v)
};

/* ------------------------------------------------------------------ IndexedDB */
const DATA_STORES=["children","plans","sessions","audit"];
const DB={
  name:"ar_session_tracker",version:2,db:null,
  /* ترقيات البنية مستقبلاً: أضف عنصر {v:2, up(db,tx){…}} — البيانات القديمة لا تُمس */
  MIG:[{v:1,up(db){
    db.createObjectStore("meta",{keyPath:"key"});
    const ch=db.createObjectStore("children",{keyPath:"id"});ch.createIndex("ws","ws");ch.createIndex("del","del");
    const pl=db.createObjectStore("plans",{keyPath:"id"});pl.createIndex("childId","childId");pl.createIndex("child_status",["childId","status"]);pl.createIndex("planId","planId");
    const se=db.createObjectStore("sessions",{keyPath:"id"});se.createIndex("childId","childId");se.createIndex("date","date");se.createIndex("child_del",["childId","del"]);se.createIndex("child_date",["childId","date"]);
    db.createObjectStore("drafts",{keyPath:"key"});
    const au=db.createObjectStore("audit",{keyPath:"id",autoIncrement:true});au.createIndex("entityId","entityId");au.createIndex("at","at");au.createIndex("uid","uid");
    const sn=db.createObjectStore("snapshots",{keyPath:"id"});sn.createIndex("at","at");
  }},
  /* v2 (1.2.0): المزامنة مع المشرف — إيصالات الإرسال (بيانات جهاز بس: معرّف + rev، مش داخلة في النسخ) + فهرس rev للمقارنة السريعة. لا شيء قديم يتغير. */
  {v:2,up(db,tx){if(!db.objectStoreNames.contains("sync"))db.createObjectStore("sync",{keyPath:"id"});const se=tx.objectStore("sessions");if(!se.indexNames.contains("rev"))se.createIndex("rev","rev")}}],
  open(){return new Promise((res,rej)=>{
    if(!window.indexedDB){rej(new Error("NO_IDB"));return}
    const r=indexedDB.open(this.name,this.version);
    r.onupgradeneeded=e=>{const db=r.result,tx=r.transaction;this.MIG.filter(m=>m.v>e.oldVersion&&m.v<=this.version).forEach(m=>m.up(db,tx))};
    r.onsuccess=()=>{this.db=r.result;this.db.onversionchange=()=>{this.db.close();if(typeof UI!=="undefined")UI.toast("التطبيق اتحدّث في تبويب تاني — أعد تحميل الصفحة","warn",8000)};res(this.db)};
    r.onerror=()=>rej(r.error||new Error("IDB_OPEN"));r.onblocked=()=>rej(new Error("IDB_BLOCKED"))})},
  /* معاملة: fn بتنفّذ الطلبات بشكل متزامن (أو داخل callbacks الطلبات) — الوعد بيتحل بعد ما المعاملة تتسجل فعلاً (complete) */
  tx(names,mode,fn,durability){return new Promise((res,rej)=>{
    let t;try{t=this.db.transaction(names,mode,durability?{durability}:undefined)}catch(e){try{t=this.db.transaction(names,mode)}catch(e2){rej(e2);return}}
    const S={};names.forEach(n=>S[n]=t.objectStore(n));let out;
    t.oncomplete=()=>res(out);t.onerror=()=>rej(t.error||new Error("TX_ERROR"));t.onabort=()=>rej(t.error||new Error("TX_ABORT"));
    try{out=fn(S,t)}catch(e){try{t.abort()}catch(_){}rej(e)}})},
  get(store,key){return this.tx([store],"readonly",S=>{const o={};const r=S[store].get(key);r.onsuccess=()=>o.v=r.result;return o}).then(o=>o.v)},
  getAll(store,index,range){return this.tx([store],"readonly",S=>{const o={};const src=index?S[store].index(index):S[store];const r=src.getAll(range);r.onsuccess=()=>o.v=r.result;return o}).then(o=>o.v||[])},
  count(store,index,range){return this.tx([store],"readonly",S=>{const o={};const src=index?S[store].index(index):S[store];const r=src.count(range);r.onsuccess=()=>o.v=r.result;return o}).then(o=>o.v||0)}
};
const KEYPATH={children:"id",plans:"id",sessions:"id",drafts:"key",audit:"id",snapshots:"id",meta:"key",sync:"id"};

/* كتابة ذرية + فحص داخل المعاملة (guard) + تحقق بالقراءة بعد التسجيل.
   الحفظ لا يُعتبر ناجحاً إلا بعد قراءة السجل من القاعدة ومطابقته حرفياً للمكتوب. */
const Store={
  changes:0,
  /* epoch = رقم إصدار إعداد التشفير. لو تبويب تاني غيّر كلمة السر، أي كتابة من تبويب قديم بتترفض (EPOCH) بدل ما تكتب بمفتاح قديم */
  async commit({puts=[],adds=[],deletes=[],guard=null,durability="strict",verify=true,skipEpoch=false}){
    let conflict=null;
    const names=[...new Set([...puts,...adds].map(x=>x.store).concat(deletes.map(x=>x.store),guard?[guard.store,...(guard.stores||[])]:[],skipEpoch?[]:["meta"]))];
    try{
      await DB.tx(names,"readwrite",(S,t)=>{
        const abort=c=>{conflict=c;try{t.abort()}catch(_){}};
        const run=()=>{puts.forEach(x=>S[x.store].put(x.rec));adds.forEach(x=>S[x.store].add(x.rec));deletes.forEach(x=>S[x.store].delete(x.key))};
        const next=()=>{if(!guard){run();return}
          const g=S[guard.store].get(guard.id);
          g.onsuccess=()=>{const r=guard.check(g.result);if(r!==true){abort(r||"GUARD");return}
            if(guard.beforeWrite)guard.beforeWrite(S,run,abort);else run()}};
        if(skipEpoch){next();return}
        const m=S.meta.get("crypto");m.onsuccess=()=>{if(Sec.epochOf(m.result)!==Codec.epoch){abort("EPOCH");return}next()};
      },durability);
    }catch(e){if(conflict){const err=new Error("CONFLICT:"+conflict);err.code=conflict;throw err}throw e}
    if(verify)for(const x of puts){const k=x.rec[KEYPATH[x.store]],back=await DB.get(x.store,k);
      if(!back||U.canon(back)!==U.canon(x.rec)){const err=new Error("VERIFY_FAILED:"+x.store);err.code="VERIFY";throw err}}
    if(puts.length||adds.length||deletes.length){this.changes++;Bus.emit({type:"changed",stores:names.filter(n=>n!=="meta")})}
    return true;
  }
};

/* إشعار التبويبات التانية بأي تغيير (BroadcastChannel) */
const Bus={ch:null,fns:[],init(){try{this.ch=new BroadcastChannel("ar-session-tracker");this.ch.onmessage=e=>this.fns.forEach(f=>f(e.data,true))}catch(e){}},
  emit(m){this.fns.forEach(f=>f(m,false));try{this.ch&&this.ch.postMessage(m)}catch(e){}},on(f){this.fns.push(f)}};

/* ------------------------------------------------------------------ الإعدادات والحالة (meta — غير مشفّرة، بدون بيانات أطفال) */
const Meta={
  cache:{},
  async load(){(await DB.getAll("meta")).forEach(r=>this.cache[r.key]=r.v);return this.cache},
  get(k,d){return this.cache[k]===undefined?d:this.cache[k]},
  async set(k,v){this.cache[k]=v;await Store.commit({puts:[{store:"meta",rec:{key:k,v}}],verify:false,durability:"relaxed",skipEpoch:true})},
  settings(){return Object.assign({specialist:"",duration:45,reminderDays:1,reminderChanges:3,autoLock:15,theme:"auto"},this.get("settings",{}))}
};

/* ------------------------------------------------------------------ (1.4.0) الأخصائيين على الجهاز
   هوية مستقلة لكل أخصائي (معرّف ثابت + اسم + دور). اللي شغّال دلوقتي هو اللي بيتسجل على الجلسة الجديدة وعلى سجل التعديلات.
   الجلسة بتحتفظ بالاسم وقت التسجيل (لقطة)، فتغيير الاسم بعد كده ما بيغيّرش الجلسات القديمة.
   ملحوظة: ده تنظيم على جهاز واحد من غير حسابات أو كلمات سر لكل أخصائي — مش صلاحيات محمية؛ أي حد ماسك الجهاز يقدر يبدّل الأخصائي. */
const Staff={
  KEY:"staff",
  st(){const v=Meta.get(this.KEY,null);return v&&Array.isArray(v.list)?v:{v:1,list:[],cur:""}},
  all(){return this.st().list},live(){return this.all().filter(x=>!x.off)},
  get(id){return this.all().find(x=>x.id===id)||null},
  current(){const c=this.get(this.st().cur);return c&&!c.off?c:null},
  stamp(){const c=this.current();return c?{id:c.id,name:c.name}:null},
  isSupervisor(){const c=this.current();return !!(c&&c.role==="supervisor")},
  async put(list,cur){const v={v:1,list,cur:cur||""};Meta.cache[this.KEY]=v;await Store.commit({puts:[{store:"meta",rec:{key:this.KEY,v}}],skipEpoch:true})},
  async add(name,role,makeCurrent){name=String(name||"").trim().slice(0,80);if(!name)throw new Error("اكتب اسم الأخصائي.");
    const list=this.all().slice();if(list.some(x=>!x.off&&x.name===name))throw new Error("الاسم ده موجود بالفعل.");
    const o={id:"sp-"+U.uuid(),name,role:role==="supervisor"?"supervisor":"specialist",createdAt:U.now()};list.push(o);
    await this.put(list,makeCurrent||!this.current()?o.id:this.st().cur);return o},
  async setCurrent(id){if(!this.get(id))return;await this.put(this.all(),id)},
  async update(id,patch){const list=this.all().map(x=>x.id===id?Object.assign({},x,patch,{upd:U.now()}):x);await this.put(list,this.st().cur)},
  /* أول تشغيل بعد التحديث، أو لما اسم الجهاز يتغيّر من الإعدادات/الربط: اسم الإعدادات بيبقى الأخصائي الحالي */
  async ensureFromSettings(){const n=String((Meta.settings()||{}).specialist||"").trim();if(!n)return;const cur=this.current();
    if(!cur){const ex=this.live().find(x=>x.name===n);if(ex)await this.setCurrent(ex.id);else await this.add(n,"specialist",true);return}
    if(cur.name!==n&&!this.live().some(x=>x.name===n))await this.update(cur.id,{name:n,prev:(cur.prev||[]).concat(cur.name)})}
};

/* ------------------------------------------------------------------ المستودع: الأطفال، الخطط، الجلسات، المسودات، سجل التعديلات */
const Repo={
  // Only the App1 reference identifies an exercise. Old imports that lost
  // that information must go to review, even when their labels match.
  async legacyDigest(s){
    const src=s?.source, original=src?.original;
    const valid=x=>Number.isSafeInteger(x)||typeof x==="string"&&!!x.trim();
    if(src?.type!=="ar-assessment-legacy"||s.nonce!=="legacy"||s.conflictOf||
       !valid(src.childId)||!valid(original?.id)||!valid(s.childId)||
       s.id!==ImportApply.legacyId(s.childId,original.id)||!s.date||
       !Array.isArray(s.activities)||!Array.isArray(original.items)||
       original.items.length!==s.activities.length)return null;
    const {planRef,createdAt,updatedAt,_upd,_rev,_del,source,activities,...content}=s;
    const items=[];
    for(const [index,a] of activities.entries()){
      const raw=original.items[index],ref=raw?.ref;
      if(!a||!valid(ref?.id)||typeof ref.library!=="string"||!ref.library.trim()||
         ![undefined,null,0,1,2].includes(raw.response))return null;
      const {k,activityId,notes,assist,response,...rest}=a;
      items.push({...rest,ref,notes:notes??"",assist:assist??null,response:response??null,
        originalResponse:raw.response??null,originalNote:raw.note??""})
    }
    return U.sha256(U.canon({v:1,content,items,child:src.childId,center:src.center?.id??null,
      session:original.id,stage:src.stage??null,saved:original.savedAt||null,
      originalDate:original.date,originalAbsent:original.absent??false,originalNote:original.note??""}))
  },
  async sameLegacyRow(a,b){
    if(!a||!b||a.rev!==1||b.rev!==1||a.del||b.del)return false;
    const {p:x,createdAt:cx,upd:ux,...left}=a,{p:y,createdAt:cy,upd:uy,...right}=b;
    if(U.canon(left)!==U.canon(right))return false;
    const h=await this.legacyDigest(x);
    return !!h&&h===await this.legacyDigest(y)
  },
  children:new Map(), /* id -> payload (مفكوك) — للعرض والبحث */
  activePlan:new Map(), /* childId -> {rec, plan} */
  stats:new Map(), /* childId -> {count, last, month} — من فهارس الجلسات بدون فك تشفير */
  async loadChildren(){
    const recs=await DB.getAll("children");this.children.clear();
    for(const r of recs){try{const c=await Codec.dec(r.p);c._del=r.del;c._rev=r.rev;this.children.set(r.id,c)}catch(e){console.warn("child decode",r.id,e)}}
  },
  async loadPlans(){
    const recs=await DB.getAll("plans");this.activePlan.clear();
    for(const r of recs.filter(x=>x.status==="active"&&!x.del)){try{this.activePlan.set(r.childId,{rec:r,plan:await Codec.dec(r.p)})}catch(e){}}
  },
  // Old merge copies may also be encrypted. Never send an unreadable copy.
  async isQuarantined(record){
    if(!record)return false;
    const value=await Codec.dec(record.p);
    return !!value?.conflictOf
  },
  async legacyConflictIds(){
    const ids=new Set();
    for(const r of await DB.getAll("sessions"))if(await this.isQuarantined(r))ids.add(r.id);
    return ids
  },
  async loadStats(){
    const conflicts=await this.legacyConflictIds();
    const ym=U.today().slice(0,7),st=new Map();
    await DB.tx(["sessions"],"readonly",S=>{const c=S.sessions.openCursor();c.onsuccess=()=>{const cur=c.result;if(!cur)return;const r=cur.value;
      if(!r.del&&!conflicts.has(r.id)){const o=st.get(r.childId)||{count:0,last:"",month:0};o.count++;if(r.date>o.last)o.last=r.date;if(r.date&&r.date.slice(0,7)===ym)o.month++;st.set(r.childId,o)}cur.continue()}});
    this.stats=st;
  },
  async reload(){await this.loadChildren();await this.loadPlans();await this.loadStats();await Ident.loadAll()},
  childList(includeDeleted){return [...this.children.values()].filter(c=>includeDeleted||!c._del).sort((a,b)=>String(a.name).localeCompare(String(b.name),"ar"))},
  findChild(id){if(this.children.has(id))return this.children.get(id);for(const c of this.children.values())if((c.aliases||[]).includes(id))return c;return null},
  audit(entity,id,action,rev,before,after,note){const o={uid:U.uuid(),ws:WS,at:U.now(),entity,entityId:id,action,rev,p:{before:before===undefined?null:before,after:after===undefined?null:after,note:note||""}};
    if(["delete","restore","purge","delete-pending","delete-hold","delete-resume"].includes(action))o.device=Meta.get("device","");
    const by=typeof Staff!=="undefined"?Staff.stamp():null;if(by)o.by=by; /* (1.4.0) مين عمل التعديل */
    return o},

  /* ---- الأطفال ---- */
  async saveChild(c,{expectRev=null,isNew=false,action}={}){
    const now=U.now();c=Object.assign({},c);delete c._del;delete c._rev;
    c.updatedAt=now;if(isNew){c.createdAt=c.createdAt||now;c.rev=1}else c.rev=(expectRev||0)+1;
    const p=await Codec.enc(c),rec={id:c.id,ws:WS,del:0,rev:c.rev,createdAt:c.createdAt,upd:now,p};
    const au=this.audit("child",c.id,action||(isNew?"create":"update"),c.rev,null,p);
    await Store.commit({puts:[{store:"children",rec}],adds:[{store:"audit",rec:au}],guard:{store:"children",id:c.id,check:cur=>{
      if(isNew)return cur?"EXISTS":true;if(!cur)return "MISSING";if(cur.rev!==expectRev)return "REV";au.p.before=cur.p;return true}}});
    c._del=0;c._rev=c.rev;this.children.set(c.id,c);return c;
  },
  async setDeleted(store,id,del,entity,expectedLink){
    const route=store==="sessions"&&del&&APP.channel==="release"?(await DB.get("meta","sync"))?.v:null;
    const scope=route?.enabled?await Sync.scopeOf(route.url):null;
    const now=U.now();let out=null,blocked=false;
    await DB.tx([store,"audit","meta","sync"],"readwrite",S=>{const g=S[store].get(id);g.onsuccess=()=>{const cur=g.result;if(!cur||cur.del===(del?1:0))return;
      if(store==="sessions"&&!del&&cur.deleteLost){blocked=true;return}
      const rec=Object.assign({},cur,{del:del?1:0,rev:cur.rev+1,upd:now,delAt:del?now:null});
      const event=this.audit(entity,id,del?"delete":"restore",rec.rev,null,null);
      if(store==="sessions"&&APP.channel==="release"&&!del){
        const cfg=S.meta.get("sync");
        cfg.onsuccess=()=>{
          if(expectedLink!==undefined&&U.canon(cfg.result?.v||null)!==U.canon(expectedLink)){
            S[store].transaction.abort()
          }
        };
        event.scope=cur.deleteScope||"";
        event.from=cur.deleteHold?"hold":"pending"
      }
      if(store==="sessions"&&APP.channel==="release"&&del){
        const cfg=S.meta.get("sync");
        cfg.onsuccess=()=>{
          const v=cfg.result?.v;
          if((v?.enabled?v.url:null)!==(route?.enabled?route.url:null)){
            S[store].transaction.abort();return
          }
          // A current pairing is not evidence of where this record was sent.
          const pin=S.meta.get("route:"+id);
          pin.onsuccess=()=>{
            const origin=pin.result?.v;
            rec.awaitDeleteAck=true;
            rec.deleteScope=origin&&!origin.ambiguous&&typeof origin.u==="string"&&origin.sheet?origin.u:"";
            event.scope=rec.deleteScope;
            event.sheet=rec.deleteScope?origin.sheet:"";
            S.audit.add(event);
            S[store].put(rec)
          }
        }
      }else{delete rec.awaitDeleteAck;delete rec.deleteScope;delete rec.deleteHold;delete rec.deleteLost;S[store].put(rec);S.audit.add(event)}
      out=rec}},"strict");
    if(blocked)throw Error("DELETE_ARCHIVED");
    if(out){const back=await DB.get(store,id);if(!back||back.del!==out.del)throw new Error("VERIFY_FAILED")}
    Store.changes++;Bus.emit({type:"changed",stores:[store]});return !!out;
  },
  async holdDelete(id,hold,decision=null){
    const row=await DB.get("sessions",id);
    if(!row?.del||typeof hold!=="boolean")throw Error("NOT_IN_TRASH");
    // Archiving changes local policy only. Keep the same revision, payload and route.
    const lost=decision==="lost",reopen=decision==="reopen";
    if(decision!==null&&(!hold||(!lost&&!reopen)||!row.deleteHold||reopen!==!!row.deleteLost))
      throw Error("INVALID_ARCHIVE_TRANSITION");
    if(!decision&&row.deleteLost)throw Error("DELETE_ARCHIVED");
    if(!decision&&!!row.deleteHold===hold)return false;
    const cfg=(await DB.get("meta","sync"))?.v;
    const scope=!hold&&cfg?.enabled?await Sync.scopeOf(cfg.url):null;
    const audit=this.audit("session",id,lost?"delete-lost":reopen?"delete-reopen":hold?"delete-hold":"delete-resume",row.rev);
    audit.device=Meta.get("device","");
    const rec={...row,deleteHold:hold};
    if(lost)rec.deleteLost=true;
    if(reopen)delete rec.deleteLost;
    audit.scope=row.deleteScope||"";
    await Store.commit({puts:[{store:"sessions",rec}],
      adds:[{store:"audit",rec:audit}],guard:{store:"sessions",id,
        check:r=>U.canon(r)===U.canon(row)||"DELETE_NOT_CONFIRMED",
        beforeWrite(S,write,abort){
          const m=S.meta.get("sync"),pin=S.meta.get("route:"+id);
          pin.onsuccess=()=>{
            const v=pin.result?.v;
            audit.sheet=v?.u===row.deleteScope&&!v.ambiguous?v.sheet||"":"";
            if(hold)return write();
            if(!scope||scope!==row.deleteScope||v?.u!==scope||!v.sheet||v.ambiguous||
              U.canon(m.result?.v)!==U.canon(cfg))return abort("DELETE_NOT_CONFIRMED");
            write()
          }
        }}});
    return true
  },
  // Check the durable pairing, receipts and current trash records in the same
  // write transaction as the purge. Never trust a rendered badge or stale cache.
  async purgeGate(ids,childId=null,plans=[],drafts=[],safety=null,events=[]){
    if(APP.channel!=="release")return {};
    const cfg=(await DB.get("meta","sync"))?.v;
    const url=cfg?.enabled?cfg.url:null;
    const scope=url?await Sync.scopeOf(url):null;
    const rows=await Promise.all(ids.map(id=>DB.get("sessions",id)));
    const deny=()=>{throw Object.assign(Error("DELETE_NOT_CONFIRMED"),{code:"DELETE_NOT_CONFIRMED"})};
    const byId=new Map(events.map(a=>[a.entityId,a]));
    if(drafts.length||rows.some(r=>!r?.del||!scope||r.deleteHold||r.deleteLost||r.deleteScope!==scope||!r.awaitDeleteAck))deny();
    const saved=new Map((safety?.p?.data?.sessions||[]).map(r=>[r.id,U.canon(r)]));
    if(rows.some(r=>saved.get(r.id)!==U.canon(r)))deny();
    const snapshots=new Map(rows.filter(Boolean).map(r=>[r.id,U.canon(r)]));
    let confirmed;const started=performance.now();
    if(url&&rows.length){
      try{confirmed=await Sync.verifyDeletes(rows,cfg)}
      catch(_){const e=Error("DELETE_NOT_CONFIRMED");e.code=e.message;throw e}
    }
    return {stores:["sessions","sync","plans","drafts","snapshots"],beforeWrite(S,write,abort){
      const stop=()=>abort("DELETE_NOT_CONFIRMED");
      const safe=S.snapshots.get(safety.id);
      const m=S.meta.get("sync");
      m.onsuccess=()=>{
        const live=m.result?.v;
        if(U.canon(safe.result)!==U.canon(safety)||U.canon(live)!==U.canon(cfg))return stop();
        const checkRows=rows=>{
          if(!rows.length)return write();
          let remaining=rows.length;
          for(const r of rows){
            if(U.canon(r)!==snapshots.get(r.id))return stop();
            const req=S.sync.get(r.id),pin=S.meta.get("route:"+r.id);
            pin.onsuccess=()=>{
              const a=req.result,proof=a?.deleteAck,v=pin.result?.v;
              if(!scope||!v||v.ambiguous||v.u!==scope||!v.sheet||proof?.sheet!==v.sheet||
                 !proof||a.div||a.q||a.rev!==r.rev||proof.rev!==r.rev||
                 proof.digest!==confirmed.get(r.id)||proof.upd!==r.upd||proof.u!==a.u||proof.u!==scope)return stop();
              const event=byId.get(r.id);
              if(!event||event.rev!==r.rev)return stop();
              event.sheet=proof.sheet;
              event.digest=proof.digest;
              if(!--remaining){if(performance.now()-started>=Sync.TIMEOUT)return stop();write()}
            }
          }
        };
        if(childId!==null){
          const q=S.sessions.index("childId").getAll(IDBKeyRange.only(childId));
          q.onsuccess=()=>{
            const expected=new Set(ids);
            if(q.result.length!==expected.size||q.result.some(r=>!expected.has(r.id)))return stop();
            const p=S.plans.index("childId").getAll(IDBKeyRange.only(childId));
            p.onsuccess=()=>{
              if(U.canon(p.result)!==U.canon(plans))return stop();
              const d=S.drafts.getAll();
              d.onsuccess=()=>{
                if(U.canon(d.result.filter(x=>x.childId===childId))!==U.canon(drafts))return stop();
                checkRows(q.result)
              }
            }
          }
        }else{
          const q=S.sessions.get(ids[0]);
          q.onsuccess=()=>q.result?checkRows([q.result]):stop()
        }
      }
    }}
  },
  /* لا نحذف جلسات طفل مرتبط ضمنيًا بدون تأكيد. */
  async recordPending(entity,id,rev,e){
    if(e.code==="DELETE_NOT_CONFIRMED"){
      await DB.tx(["audit"],"readwrite",s=>s.audit.add(
        this.audit(entity,id,"delete-pending",rev,null,null,"تعذر تأكيد الحذف النهائي")),"strict");
    }
    throw e
  },
  async purgeChild(id){
    const c=await DB.get("children",id);if(!c||!c.del)throw new Error("NOT_IN_TRASH");
    const safety=await Backup.verifiedSnapshot("قبل الحذف النهائي لطفل",await Backup.stateForRestore());
    const plans=await DB.getAll("plans","childId",IDBKeyRange.only(id)),sess=await DB.getAll("sessions","childId",IDBKeyRange.only(id)),drafts=(await DB.getAll("drafts")).filter(d=>d.childId===id);
    if(drafts.length||U.canon(safety.p.data.plans.filter(r=>r.childId===id))!==U.canon(plans)||
       U.canon(safety.p.data.children.find(r=>r.id===id))!==U.canon(c))
      return this.recordPending("child",id,c.rev,Object.assign(Error("DELETE_NOT_CONFIRMED"),{code:"DELETE_NOT_CONFIRMED"}));
    const events=sess.map(r=>this.purgeAudit(r,safety));
    try{await Store.commit({deletes:[{store:"children",key:id}].concat(plans.map(r=>({store:"plans",key:r.id})),sess.map(r=>({store:"sessions",key:r.id})),drafts.map(r=>({store:"drafts",key:r.key}))),
      adds:[{store:"audit",rec:this.audit("child",id,"purge",c.rev,null,null,"حذف نهائي: "+plans.length+" خطة، "+sess.length+" جلسة")},...events.map(rec=>({store:"audit",rec}))],
      guard:{store:"children",id,check:cur=>cur&&cur.del&&U.canon(cur)===U.canon(c)?true:"MISSING",...await this.purgeGate(sess.map(r=>r.id),id,plans,drafts,safety,events)},verify:false})}catch(e){return this.recordPending("child",id,c.rev,e)}
    if(events.length&&APP.channel==="release")await Sync.monitorPurges(events).catch(()=>UI.toast("راجع حالة الحذف في السلة","warn"));
    this.children.delete(id);this.activePlan.delete(id);this.stats.delete(id);return {plans:plans.length,sessions:sess.length}
  },
  /* حذف نهائي — من سلة المحذوفات فقط، وبعد نسخة أمان */
  purgeAudit(row,safety){
    const event=this.audit("session",row.id,"purge",row.rev,row.p,null,"حذف محلي بعد الفحص");
    return {...event,upd:row.upd,confirmed:APP.channel==="release",scope:row.deleteScope||"",snapshot:safety.id}
  },
  async purge(store,id,entity){
    if(store==="children")return this.purgeChild(id);
    if(store==="sessions"){
      const row=await DB.get(store,id);
      if(!row?.del)throw new Error("NOT_IN_TRASH");
      const safety=await Backup.verifiedSnapshot("قبل حذف جلسة",await Backup.stateForRestore());
      const event=this.purgeAudit(row,safety);
      try{await Store.commit({
        deletes:[{store,key:id}],
        adds:[{store:"audit",rec:event}],
        guard:{store,id,check:cur=>cur?.del&&cur.rev===row.rev&&cur.upd===row.upd?true:"MISSING",
          ...await this.purgeGate([id],null,[],[],safety,[event])}})}catch(e){return this.recordPending(entity,id,row.rev,e)}
      if(APP.channel==="release")await Sync.monitorPurges([event]).catch(()=>UI.toast("راجع حالة الحذف في السلة","warn"));
      return true
    }
    await DB.tx([store,"audit"],"readwrite",S=>{const g=S[store].get(id);g.onsuccess=()=>{const cur=g.result;if(!cur||!cur.del)return;S[store].delete(id);S.audit.add(this.audit(entity,id,"purge",cur.rev,null,null,"حذف نهائي من سلة المحذوفات"))}},"strict");
    Store.changes++;Bus.emit({type:"changed",stores:[store]});
  },

  /* ---- الخطط: كل إصدار سجل مستقل (planId@localRev) — لا شيء يُكتب فوقه ---- */
  async planVersions(childId){const recs=await DB.getAll("plans","childId",IDBKeyRange.only(childId));const out=[];for(const r of recs){try{out.push({rec:r,plan:await Codec.dec(r.p)})}catch(e){}}return out.sort((a,b)=>b.rec.localRev-a.rec.localRev||String(b.rec.upd).localeCompare(a.rec.upd))},
  async addPlanVersion(childId,plan,{status="active",source,note}={}){
    /* (1.4.1) قبل الحفظ: كل معرّف هدف أو نشاط يفضل له معنى واحد عند الطفل ده (شوف Ident.guard). الملف الأصلي ما بيتغيرش، والتغيير بيتسجل في الخطة وفي سجل التعديل */
    let idNote="";try{const g=Ident.guard(await this.planVersions(childId),plan);if(g.changed){plan=g.plan;idNote=g.note}}catch(e){console.warn("ident guard",e)}
    const now=U.now(),versions=await DB.getAll("plans","childId",IDBKeyRange.only(childId));
    const localRev=versions.reduce((m,r)=>Math.max(m,r.localRev||0),0)+1;
    plan=Object.assign({},plan,{localRev,appliedAt:status==="active"?now:null,receivedAt:now});
    if(source)plan.importedFrom=source;
    const p=await Codec.enc(plan),id=plan.id+"@"+localRev;
    const rec={id,ws:WS,del:0,rev:1,createdAt:now,upd:now,childId,planId:plan.id,localRev,status,hash:plan.contentHash||"",p};
    const puts=[{store:"plans",rec}],adds=[{store:"audit",rec:this.audit("plan",id,status==="active"?"activate":"receive",1,null,null,(note||"")+(idNote?" — "+idNote:""))}];
    if(status==="active")versions.filter(r=>r.status==="active").forEach(r=>puts.push({store:"plans",rec:Object.assign({},r,{status:"superseded",rev:r.rev+1,upd:now})}));
    await Store.commit({puts,adds,guard:{store:"plans",id,check:cur=>cur?"EXISTS":true}});
    if(status==="active")this.activePlan.set(childId,{rec,plan});
    await Ident.ensure(childId);
    return rec;
  },
  async activatePlan(recId){
    const r=await DB.get("plans",recId);if(!r)throw new Error("MISSING");const now=U.now();
    const versions=await DB.getAll("plans","childId",IDBKeyRange.only(r.childId));
    const puts=versions.filter(x=>x.status==="active"&&x.id!==recId).map(x=>({store:"plans",rec:Object.assign({},x,{status:"superseded",rev:x.rev+1,upd:now})}));
    puts.push({store:"plans",rec:Object.assign({},r,{status:"active",rev:r.rev+1,upd:now})});
    await Store.commit({puts,adds:[{store:"audit",rec:this.audit("plan",recId,"activate",r.rev+1)}]});
    await this.loadPlans();await Ident.ensure(r.childId);
  },

  /* ---- الجلسات ---- */
  async sessions({childId,from,to,date,includeDeleted=false}={}){
    let recs;
    if(childId&&(from||to||date))recs=await DB.getAll("sessions","child_date",IDBKeyRange.bound([childId,date||from||""],[childId,date||to||"9999"]));
    else if(childId)recs=await DB.getAll("sessions","childId",IDBKeyRange.only(childId));
    else if(date||from||to)recs=await DB.getAll("sessions","date",IDBKeyRange.bound(date||from||"",date||to||"9999"));
    else recs=await DB.getAll("sessions");
    const out=[];for(const r of recs){if(r.del&&!includeDeleted)continue;try{const s=await Codec.dec(r.p);if(s.conflictOf)continue;s._del=r.del;s._rev=r.rev;s._upd=r.upd;out.push(s)}catch(e){console.warn("session decode",r.id)}}
    return out.sort((a,b)=>(b.date+(b.time||"")).localeCompare(a.date+(a.time||""))||String(b.createdAt).localeCompare(a.createdAt));
  },
  async session(id){const r=await DB.get("sessions",id);if(!r)return null;const s=await Codec.dec(r.p);if(s.conflictOf)return null;s._del=r.del;s._rev=r.rev;s._upd=r.upd;return s},
  /* حفظ جلسة: جديدة = سجل جديد دائماً (لا يُكتب فوق جلسة أخرى)، تعديل = يتحقق من rev (يكشف تعارض تبويبين).
     نفس النموذج لو اتحفظ مرتين (نفس nonce) = نجاح بدون تكرار. المسودة بتتمسح في نفس المعاملة. */
  async saveSession(s,{isNew,expectRev=null,draftKey,note,forceRev,decision}={}){
    const now=U.now();s=Object.assign({},s);delete s._del;delete s._rev;delete s._upd;
    s.updatedAt=now;if(isNew){s.createdAt=s.createdAt||now;s.rev=1}else s.rev=Math.max((expectRev||0)+1,+forceRev||0);
    const p=await Codec.enc(s),rec={id:s.id,ws:WS,del:0,rev:s.rev,createdAt:s.createdAt,upd:now,childId:s.childId,date:s.date,nonce:s.nonce||"",p};
    const au=this.audit("session",s.id,isNew?"create":"update",s.rev,null,p,note);
    let already=false;
    try{
      await Store.commit({puts:[{store:"sessions",rec}],adds:[{store:"audit",rec:au}],deletes:draftKey?[{store:"drafts",key:draftKey}]:[],
        guard:{store:"sessions",id:s.id,beforeWrite(S,write){
            if(decision&&APP.channel==="release"){
              S.meta.put({key:"decision:"+s.id,v:{...decision,rev:rec.rev,upd:rec.upd}});
            }
            if(!isNew||APP.channel!=="release")return write();
            const key="route:"+s.id,prior=S.meta.get(key);
            prior.onsuccess=()=>{
              S.meta.put({key,v:prior.result?{ambiguous:true}:{virgin:true}});
              write()
            }
          },check:cur=>{
          if(isNew){if(cur){if(cur.nonce&&cur.nonce===rec.nonce){already=true;return "ALREADY"}return "EXISTS"}return true}
          if(!cur)return "MISSING";if(cur.del||cur.rev!==expectRev)return "REV";au.p.before=cur.p;return true}}});
    }catch(e){if(already){if(draftKey)await this.dropDraft(draftKey);return {ok:true,already:true}}throw e}
    const o=this.stats.get(s.childId)||{count:0,last:"",month:0};if(isNew){o.count++;if(s.date>o.last)o.last=s.date;if(U.ymOf(s.date)===U.today().slice(0,7))o.month++}this.stats.set(s.childId,o);
    return {ok:true,rev:s.rev};
  },
  /* (1.4.0) الجلسات اللي ملهاش أخصائي مسجّل (قبل 1.4.0، مش القديمة من التطبيق الأول): الأخصائي الحالي ينسبها لنفسه بموافقة صريحة، وده بيتسجل */
  async unclaimed(){return (await this.sessions()).filter(s=>!s.by&&!(s.source&&s.source.type==="ar-assessment-legacy")&&!s.conflictOf)},
  async claim(ids){const me=Staff.stamp();if(!me)throw new Error("اختار الأخصائي الحالي الأول من الإعدادات.");let n=0;
    await Backup.snapshot("قبل نسب جلسات قديمة لأخصائي");
    for(const id of ids){const cur=await this.session(id);if(!cur||cur.by||(cur.source&&cur.source.type==="ar-assessment-legacy"))continue;
      await this.saveSession(Object.assign({},cur,{by:Object.assign({},me,{claimedAt:U.now()})}),{expectRev:cur._rev,note:"الأخصائي «"+me.name+"» نسب الجلسة دي لنفسه (جلسة قبل 1.4.0 من غير اسم)"});n++}
    return n},
  async review(id){const me=Staff.stamp();if(!me||!Staff.isSupervisor())throw new Error("المراجعة للمشرف بس.");const cur=await this.session(id);if(!cur)throw new Error("الجلسة مش موجودة.");
    return this.saveSession(Object.assign({},cur,{reviewedBy:Object.assign({},me,{at:U.now()})}),{expectRev:cur._rev,note:"مراجعة المشرف «"+me.name+"»"})},
  /* (1.4.0) ربط أنشطة الجلسات السابقة بالأهداف حسب ربط الخطة الحالية: نفس معرّف النشاط ونفس اسمه بس، ومن غير ما يتغيّر أي ربط موجود */
  async linkPreview(childId){const ap=this.activePlan.get(childId);if(!ap)return {list:[],acts:0,left:0};
    const pa=new Map(ap.plan.activities.filter(a=>(a.goalIds||[]).length).map(a=>[a.id,a]));
    const ss=(await this.sessions({childId})).filter(s=>s.attendance==="present"&&Progress.counts(s));let acts=0,left=0;const list=[];
    for(const s of ss){const ch=[];(s.activities||[]).forEach(a=>{if(a.goalId)return;const m=a.activityId&&pa.get(a.activityId);
        if(m&&String(m.title).trim()===String(a.title).trim())ch.push({k:a.k,goalId:String(m.goalIds[0])});else left++});
      if(ch.length){list.push({s,ch});acts+=ch.length}}
    return {list,acts,left}},
  async linkApply(prev){let n=0;await Backup.snapshot("قبل ربط الجلسات السابقة بالأهداف");
    for(const {s,ch} of prev.list){const cur=await this.session(s.id);if(!cur||cur._rev!==s._rev)continue;const m=new Map(ch.map(x=>[x.k,x.goalId]));
      /* (1.4.1) الهدف اللي بيتربط هنا هو هدف الخطة الحالية (بموافقة الأخصائي): بيتحفظ نصه معاه، علشان الجلسة القديمة ما تتقريش بمعنى خطتها القديمة */
      const ap=this.activePlan.get(cur.childId),gx=id=>{const g=ap&&(ap.plan.goals||[]).find(x=>String(x.id)===String(id));return g?{id:String(g.id),text:String(g.text||""),term:g.term==="long"?"long":"short"}:null};
      const upd=Object.assign({},cur,{activities:(cur.activities||[]).map(a=>{if(a.goalId||!m.has(a.k))return a;const g=gx(m.get(a.k)),o=Object.assign({},a,{goalId:m.get(a.k)});if(g)o.goal=g;return o})});
      await this.saveSession(upd,{expectRev:cur._rev,note:"ربط الأنشطة بالأهداف حسب ربط الخطة (بموافقة الأخصائي)"});n++}
    return n},
  async history(entityId){const recs=await DB.getAll("audit","entityId",IDBKeyRange.only(entityId));const out=[];
    for(const r of recs){const o={at:r.at,action:r.action,rev:r.rev,note:r.p&&r.p.note||"",by:r.by||null};try{o.before=r.p&&r.p.before?await Codec.dec(r.p.before):null;o.after=r.p&&r.p.after?await Codec.dec(r.p.after):null}catch(e){}out.push(o)}
    return out.sort((a,b)=>String(a.at).localeCompare(b.at))},

  /* ---- المسودات (حفظ تلقائي أثناء الكتابة) + نسخة احتياطية فورية في localStorage ---- */
  async putDraft(key,data){const p=await Codec.enc(data),rec={key,ws:WS,upd:U.now(),childId:data.childId||"",p};
    try{localStorage.setItem("arst_draft_mirror",JSON.stringify(rec))}catch(e){}
    await Store.commit({puts:[{store:"drafts",rec}],durability:"relaxed",verify:true});return rec.upd},
  async getDraft(key){const r=await DB.get("drafts",key);if(!r)return null;try{const d=await Codec.dec(r.p);d._upd=r.upd;return d}catch(e){return null}},
  async drafts(){const out=[];for(const r of await DB.getAll("drafts")){if(r.del)continue;try{const d=await Codec.dec(r.p);d._key=r.key;d._upd=r.upd;out.push(d)}catch(e){}}return out},
  async dropDraft(key,{toTrash=false}={}){
    if(toTrash){const r=await DB.get("drafts",key);if(r){const t=Object.assign({},r,{key:"trash:"+key+":"+Date.now(),del:1,delAt:U.now()});await Store.commit({puts:[{store:"drafts",rec:t}],deletes:[{store:"drafts",key}]})}}
    else await Store.commit({deletes:[{store:"drafts",key}],verify:false});
    try{const m=JSON.parse(localStorage.getItem("arst_draft_mirror")||"null");if(m&&m.key===key)localStorage.removeItem("arst_draft_mirror")}catch(e){}
  },
  /* لو الصفحة اتقفلت قبل ما المسودة توصل لـ IndexedDB: نرجّعها من localStorage */
  async recoverMirror(){try{const m=JSON.parse(localStorage.getItem("arst_draft_mirror")||"null");if(!m||!m.key)return false;
    const cur=await DB.get("drafts",m.key);if(!cur||String(cur.upd)<String(m.upd)){await Store.commit({puts:[{store:"drafts",rec:m}],durability:"strict"});return true}}catch(e){}return false}
};

/* ------------------------------------------------------------------ التخصصات (Modules) — بنية قابلة للتوسع */
const Domains={
  list:[],byId:{},
  register(d){d.status=d.status||"ready";this.list.push(d);this.byId[d.id]=d;return d},
  of(plan){const d=this.byId[plan&&plan.domain];return d&&d.status==="ready"?d:this.byId["generic"]},
  ready(){return this.list.filter(d=>d.status==="ready")}
};
const ASSIST=[{v:"ind",t:"مستقل"},{v:"cue",t:"تلميح / إيماء"},{v:"part",t:"مساعدة جزئية"},{v:"full",t:"مساعدة كاملة"}];
/* الوحدة 1: التكامل الحسي — المكتبة والمراحل نفس التطبيق الأول (نفس أرقام التمارين) */
Domains.register({
  id:"sensory-integration",label:"التكامل الحسي",short:"حسي",
  response:[{v:0,t:"رفض / لا استجابة",s:"⊘"},{v:1,t:"ضعيفة",s:"✗"},{v:2,t:"متوسطة",s:"○"},{v:3,t:"جيدة",s:"✓"}],
  assist:ASSIST,
  behaviorTags:["هادئ","متعاون","مشتت الانتباه","قلق","متعب","نشاط زائد","بحث حسي","تجنب حسي","بكاء / رفض","نوبة غضب"],
  difficultyTags:["رفض النشاط","صعوبة الانتباه","حساسية لمس","حساسية أصوات","صعوبة توازن","صعوبة تخطيط حركي","إرهاق","تأخر الحضور"],
  phases:SENSORY.STAGES.map(s=>({id:"st"+s.id,order:s.id,title:s.n})),
  library:{id:"ar.sensory.exlib",items:SENSORY.EXLIB.map(x=>{const st=SENSORY.STAGES.filter(s=>s.id===4||s.t.some(i=>x[2].includes(i))).map(s=>"st"+s.id);return {id:x[0],title:x[1],tags:x[2].filter(i=>i!==8).map(i=>SENSORY.EX_TAGS[i]),phases:st}})},
  legacyResponse:r=>r===0||r===1||r===2?r+1:null /* التطبيق الأول: ضعيفة/متوسطة/جيدة (0..2) ← (1..3) هنا */
});
/* الوحدة 2: عام — يصلح لأي خطة علاجية (أهداف وأنشطة حرة) */
Domains.register({
  id:"generic",label:"عام (أي تخصص)",short:"عام",
  response:[{v:0,t:"لم يحقق",s:"⊘"},{v:1,t:"بداية",s:"✗"},{v:2,t:"تقدم",s:"○"},{v:3,t:"حقق الهدف",s:"✓"}],
  assist:ASSIST,
  behaviorTags:["هادئ","متعاون","مشتت الانتباه","قلق","متعب","نشاط زائد","بكاء / رفض"],
  difficultyTags:["رفض النشاط","صعوبة الانتباه","إرهاق","تأخر الحضور"],
  phases:[],library:null
});
/* تخصصات جاهزة البنية — تتضاف لاحقاً بتعريف مقياس الاستجابة والمكتبة الخاصة بها بدون تغيير النواة */
[["occupational-therapy","العلاج الوظيفي"],["motor-skills","تنمية المهارات الحركية"],["behavior","تعديل السلوك"],["language","تنمية المهارات اللغوية"],["cognitive","تنمية المهارات المعرفية"]]
  .forEach(([id,label])=>Domains.register({id,label,status:"planned"}));

/* ------------------------------------------------------------------ Universal Treatment Plan (ar.utp v1) */
const UTP={
  /* (1.4.0) لما توصل خطة جديدة (استيراد من التطبيق الأول مثلاً)، ربط النشاط بالهدف بيتنقل من الخطة الحالية بس لو النشاط بنفس المعرّف والاسم
     والهدف موجود بنفس المعرّف والنص في الخطة الجديدة. غير كده النشاط بيوصل من غير ربط، والأخصائي يربطه. contentHash بيفضل بصمة الملف زي ما هو. */
  carryLinks(prev,next){if(!prev||!next)return 0;let n=0;const T=x=>String(x||"").trim(),pg=new Map((prev.goals||[]).map(g=>[g.id,T(g.text)])),ng=new Map((next.goals||[]).map(g=>[g.id,T(g.text)]));
    const pa=new Map((prev.activities||[]).map(a=>[a.id,a]));
    next.activities=(next.activities||[]).map(a=>{if((a.goalIds||[]).length)return a;const o=pa.get(a.id);if(!o||T(o.title)!==T(a.title))return a;
      const ids=(o.goalIds||[]).filter(g=>pg.has(g)&&ng.has(g)&&ng.get(g)===pg.get(g));if(!ids.length)return a;n++;return Object.assign({},a,{goalIds:ids})});return n},
  arr:v=>Array.isArray(v)?v:[],
  /* تطبيع أي خطة واردة لنفس البنية — الحقول المجهولة بتتحفظ في ext/raw ولا تُرمى */
  normalize(p,fallbackSource){
    p=p&&typeof p==="object"?p:{};
    const known=["schema","schemaVersion","id","version","contentHash","domain","title","createdAt","updatedAt","source","child","specialist","assessment","goals","activities","phases","schedule","recommendations","notes","ext","status"];
    const extra={};Object.keys(p).forEach(k=>{if(!known.includes(k))extra[k]=p[k]});
    const goals=this.arr(p.goals).map((g,i)=>typeof g==="string"?{id:"g"+(i+1),term:"short",text:g}:Object.assign({},g,{id:String(g.id||"g"+(i+1)),term:g.term==="long"?"long":"short",text:String(g.text||g.title||"")})).filter(g=>g.text);
    const activities=this.arr(p.activities).map((a,i)=>typeof a==="string"?{id:"a"+(i+1),title:a}:Object.assign({},a,{id:String(a.id||"a"+(i+1)),title:String(a.title||a.text||""),tags:this.arr(a.tags)})).filter(a=>a.title);
    const phases=this.arr(p.phases).map((ph,i)=>Object.assign({},ph,{id:String(ph.id||"ph"+(i+1)),order:ph.order||i+1,title:String(ph.title||""),current:!!ph.current,activityIds:this.arr(ph.activityIds).map(String)}));
    const out={schema:"ar.utp",schemaVersion:1,id:String(p.id||"pl-"+U.uuid()),version:parseInt(p.version,10)||1,contentHash:p.contentHash||"",
      domain:Domains.byId[p.domain]&&Domains.byId[p.domain].status==="ready"?p.domain:(p.domain&&Domains.byId[p.domain]?p.domain:"generic"),
      title:String(p.title||"خطة علاجية"),createdAt:p.createdAt||U.now(),updatedAt:p.updatedAt||p.createdAt||U.now(),
      source:Object.assign({type:"external"},fallbackSource||{},p.source||{}),
      child:p.child||null,specialist:p.specialist||{name:""},assessment:p.assessment||null,goals,activities,phases,
      schedule:Object.assign({sessionsPerWeek:null,sessionMinutes:null},p.schedule||{}),
      recommendations:this.arr(p.recommendations).map((r,i)=>typeof r==="string"?{id:"r"+(i+1),type:"general",text:r}:Object.assign({},r,{id:String(r.id||"r"+(i+1)),text:String(r.text||"")})).filter(r=>r.text),
      notes:String(p.notes||""),ext:Object.assign({},p.ext||{})};
    if(Object.keys(extra).length)out.ext.raw=extra;
    return out;
  },
  async hash(p){return "sha256:"+await U.sha256(U.canon({domain:p.domain,goals:p.goals,activities:p.activities,phases:p.phases,schedule:p.schedule,recommendations:p.recommendations,specialist:p.specialist,notes:p.notes,assessment:p.assessment&&{date:p.assessment.date,results:p.assessment.results}}))},
  currentPhase(p){return (p.phases||[]).find(x=>x.current)||null},
  phaseActivities(p,phase){if(!phase)return p.activities||[];const ids=new Set(phase.activityIds||[]);return (p.activities||[]).filter(a=>ids.has(a.id)||a.phaseId===phase.id)},
  empty(domain,child){const D=Domains.byId[domain]||Domains.byId.generic;return {schema:"ar.utp",schemaVersion:1,id:"pl-"+U.uuid(),version:1,domain:D.id,title:domain==="sensory-integration"?"خطة التدخل العلاجي بالتكامل الحسي":"خطة علاجية",
    createdAt:U.now(),updatedAt:U.now(),source:{type:"manual",app:APP.name,appVersion:APP.version},child:child?{id:child.id,name:child.name,dob:child.dob||"",sex:child.sex||""}:null,
    specialist:{name:Meta.settings().specialist||""},assessment:null,goals:[],activities:[],phases:(D.phases||[]).map((ph,i)=>Object.assign({},ph,{current:i===0,activityIds:[]})),
    schedule:{sessionsPerWeek:3,sessionMinutes:Meta.settings().duration||45},recommendations:[],notes:"",ext:{}}}
};

/* ------------------------------------------------------------------ المستوردات (Importers) — كل صيغة وحدة مستقلة */
const Importers={
  list:[],register(x){this.list.push(x);return x},
  async read(file,askPassword){
    if(file.size>20*1024*1024)throw new Error("الملف أكبر من المعقول (أكتر من 20 ميجا).");
    const name=file.name||"file",text=await file.text();
    if(/\.csv$/i.test(name)||/^﻿?[^{\[]/.test(text.trim().slice(0,1))&&text.includes(",")){const csv=this.list.find(x=>x.id==="csv");return csv.readText(text,name)}
    let obj;try{obj=JSON.parse(text)}catch(e){throw new Error("الملف مش JSON صالح ولا CSV.")}
    const imp=this.list.find(x=>x.test&&x.test(obj));if(!imp)throw new Error("صيغة الملف غير مدعومة.");
    const r=await imp.read(obj,name,askPassword);
    if(r&&r.kind==="plans"){ /* حماية من ملفات فاسدة أو مبالغ فيها */
      if(!r.items||!r.items.length)throw new Error("الملف مفيهوش أي طفل أو خطة.");
      for(const it of r.items){const nm=String(it&&it.child&&it.child.name||"");if(nm.length>150)throw new Error("في اسم طفل أطول من 150 حرف — الملف غير سليم.")}
    }
    return r;
  }
};
async function decryptEnvelope(o,askPassword,label){
  for(let i=0;i<3;i++){const pass=await askPassword(label,i>0);if(pass===null)throw new Error("CANCEL");
    try{return await Codec.decWith(o.payload,pass)}catch(e){}}
  throw new Error("كلمة السر غير صحيحة.");
}
Importers.register({id:"ar-plans",label:"خطط من AR Sensory Assessment (.arplan)",test:o=>o&&o.format==="ar.treatment-plans",
  async read(o,name,ask){
    const env=o.encrypted?await decryptEnvelope(o,ask,"الملف «"+name+"» مشفّر بكلمة سر التطبيق الأول (كلمة سر المركز)."):o;
    if(env.formatVersion>1)if(typeof UI!=="undefined")UI.toast("الملف من إصدار أحدث — هيتقرأ بالحقول المعروفة، والباقي بيتحفظ كما هو.","warn");
    let integrity=env.integrity==null?"missing":"empty";if(env.integrity&&typeof env.integrity.hash==="string"&&env.integrity.hash.trim()){integrity=(await U.sha256(JSON.stringify(env.items)))===env.integrity.hash?"ok":"mismatch"}
    const src={type:"ar-assessment",app:env.generator&&env.generator.app||"AR Sensory Assessment",appVersion:env.generator&&env.generator.version||"",center:env.source&&env.source.center||null,file:name,exportedAt:env.exportedAt||""};
    return {kind:"plans",format:"ar-plans",integrity,source:src,items:UTP.arr(env.items).map(it=>({child:it.child||it.plan&&it.plan.child,plan:it.plan?UTP.normalize(it.plan,src):null,legacy:UTP.arr(it.legacySessions)}))};
  }});
Importers.register({id:"utp",label:"خطة بصيغة موحدة (UTP JSON)",test:o=>o&&(o.schema==="ar.utp"||Array.isArray(o)&&o.length&&o[0]&&o[0].schema==="ar.utp"||Array.isArray(o.plans)),
  async read(o,name){const list=Array.isArray(o)?o:Array.isArray(o.plans)?o.plans:[o];const src={type:"external",file:name};
    return {kind:"plans",format:"utp",integrity:"none",source:src,items:list.map(p=>({child:p.child,plan:UTP.normalize(p,src),legacy:[]}))}}});
Importers.register({id:"legacy",label:"سجلات جلسات قديمة (AR Legacy)",test:o=>o&&o.format==="ar.legacy-sessions",
  async read(o,name,ask){const d=o.encrypted?await decryptEnvelope(o,ask,"ملف السجلات القديمة مشفّر بكلمة سر التطبيق الأول."):o;
    const src={type:"ar-assessment-legacy",file:name,center:d.source&&d.source.center||null};
    return {kind:"plans",format:"legacy",integrity:"none",source:src,items:UTP.arr(d.children).map(c=>({child:{id:c.childId,name:c.name},plan:null,
      legacy:UTP.arr(c.sessions).map(s=>({raw:s,id:s.id,date:s.d,stage:s.stage,absent:!!s.abs,note:s.note||"",savedAt:s.saved||"",items:UTP.arr(s.items).map(i=>({ref:{library:typeof i.e==="number"?"ar.sensory.exlib":"ar.sensory.custom",id:i.e},title:(Domains.byId["sensory-integration"].library.items.find(x=>x.id===i.e)||{}).title||("تمرين "+i.e),response:i.r,note:i.n||""}))}))}))}}});
Importers.register({id:"backup",label:"نسخة احتياطية (.arbak)",test:o=>o&&(o.format==="ar.session-tracker.backup"||o.format==="ar.session-tracker.trial-backup"),async read(o,name){return {kind:"backup",name,data:o}}});
/* CSV: سطر لكل عنصر: child_id,child_name,dob,sex,type,term,text,phase,tags,notes
   1.3.0 (ت-ب): الملف يا يتقري كله صح، يا يترفض كله برسالة واضحة قبل أي تغيير — مفيش قراءة جزئية.
   الطفل اللي ملوش هدف ولا نشاط ولا توصية بيدخل من غير خطة. والتوصيات اللي من غير أهداف ولا أنشطة بتدخل «خطة توصيات بس»
   وبتتحفظ إصدار وارد غير مفعّل (قرار 2026-12-03) — ما بتضيعش وما بتتفعّلش لوحدها. والمعرّف إلزامي وثابت (ar:المركز:الرقم). */
Importers.register({id:"csv",label:"قالب CSV (قائمة أطفال أو خطط)",
  ID_RE:/^ar:[a-z0-9][a-z0-9_-]*:[a-z0-9][a-z0-9_-]*$/i,
  template:"child_id,child_name,dob,sex,type,term,text,phase,tags,notes\r\nar:nextstep:r0001,اسم الطفل,2020-01-31,m,goal,long,هدف طويل المدى,,,\r\nar:nextstep:r0001,اسم الطفل,2020-01-31,m,goal,short,هدف قصير المدى,,,\r\nar:nextstep:r0001,اسم الطفل,2020-01-31,m,activity,,نشاط أو تمرين,,سمعية;بصرية,\r\nar:nextstep:r0001,اسم الطفل,2020-01-31,m,recommendation,,توصية للأسرة,,,\r\nar:nextstep:r0002,اسم طفل تاني من غير خطة,2019-05-10,f,,,,,,مكان تقرير التقييم القديم (Word) والمتابعات الورقية\r\n",
  readText(text,name){
    const bad=m=>{const e=new Error(m+"\n\nما اتغيّرش أي حاجة على الجهاز.");e.code="CSV_REJECT";throw e};
    text=String(text);
    if(/\u0000/.test(text))bad("الملف متحفوظ بترميز Unicode / UTF-16، والتطبيق بيقرا CSV بترميز UTF-8 بس.\nالحل: من Excel اختار «حفظ باسم» ← «CSV UTF-8 (Comma delimited)».");
    if(/�/.test(text))bad("الحروف العربي في الملف مش مقروءة — الملف غالبًا متحفوظ من Excel بالترميز العادي (ANSI / Windows-1256) مش UTF-8.\nالحل: من Excel اختار «حفظ باسم» ← «CSV UTF-8 (Comma delimited)» وجرّب تاني.");
    const first=text.replace(/^﻿/,"").split(/\r?\n/)[0]||"",sep=first.includes(",")?",":first.includes(";")?";":first.includes("؛")?"؛":first.includes("\t")?"\t":","; /* «؛» = فاصل القوائم في بعض إعدادات ويندوز العربي */
    const rows=U.parseCSV(text,sep);if(rows.length<2)bad("ملف CSV فاضي.");
    const h=rows[0].map(x=>String(x).trim().toLowerCase().replace(/^﻿/,"")),ix=k=>h.indexOf(k);
    if(ix("child_name")<0||ix("child_id")<0)bad("أعمدة CSV المطلوبة: child_id و child_name (والباقي اختياري: dob, sex, type, term, text, phase, tags, notes).\nحمّل القالب من شاشة الاستيراد.");
    /* Excel على ويندوز بلغة غير عربي بيحفظ «CSV العادي» بترميز مش بيدعم العربي، فالحروف بتتحوّل لعلامات استفهام والملف يبان سليم */
    {const nIx=ix("child_name");if(rows.slice(1).some(r=>nIx>=0&&String(r[nIx]||"").includes("?")||r.some(c=>String(c||"").includes("??"))))
      bad("الحروف العربي في الملف اتحوّلت لعلامات استفهام (؟؟؟) — Excel حفظه بترميز ما بيدعمش العربي (CSV العادي).\nالحل: من Excel اختار «حفظ باسم» ← «CSV UTF-8 (Comma delimited)» وجرّب تاني.")}
    const errs=[],by=new Map(),src={type:"external-csv",file:name},hint=new Set(),grp=new Map(),err=(n,m)=>{errs.push("سطر "+n+": "+m)},
      many=(k,n,label,ex)=>{const o=grp.get(k)||{label,rows:[],ex:[]};o.rows.push(n);if(ex&&o.ex.length<2&&!o.ex.includes(ex))o.ex.push(ex);grp.set(k,o)};
    const dateOk=d=>{if(!/^\d{4}-\d{2}-\d{2}$/.test(d))return false;const [y,m,dd]=d.split("-").map(Number),x=new Date(Date.UTC(y,m-1,dd));return x.getUTCFullYear()===y&&x.getUTCMonth()===m-1&&x.getUTCDate()===dd&&y>=1990&&d<=U.today()};
    rows.slice(1).forEach((r,k)=>{const n=k+2,g=c=>ix(c)>=0?String(r[ix(c)]==null?"":r[ix(c)]).trim():"";
      const nm=g("child_name"),id=g("child_id"),dob=g("dob"),sx=g("sex").toLowerCase(),t=g("type").toLowerCase(),tx=g("text"),nt=g("notes");
      if(!nm&&!id&&!tx&&!dob)return; /* سطر فاضي (Excel بيزوّد فواصل فاضية) */
      if(!nm){many("noname",n,"اسم الطفل فاضي");return}
      if(nm.length>150){many("long",n,"اسم الطفل أطول من 150 حرف");return}
      if(!id){many("noid",n,"child_id فاضي");hint.add("id");return}
      if(!this.ID_RE.test(id)&&!Repo.findChild(id)){many("badid",n,"المعرّف مش بالشكل ar:المركز:الرقم ومش موجود على الجهاز",id);hint.add("id");return}
      if(dob&&!dateOk(dob)){if(/^\d{4}-\d{2}-\d{2}$/.test(dob))many("baddate",n,"تاريخ ميلاد مش منطقي (في المستقبل أو قبل 1990 أو يوم مش موجود)",dob);else many("dob",n,"تاريخ الميلاد مش بالشكل 2019-05-10 (سنة-شهر-يوم)",dob);hint.add("dob")}
      if(sx&&sx!=="m"&&sx!=="f")many("sex",n,"النوع لازم يبقى m أو f",g("sex"));
      if(tx&&!["goal","activity","recommendation"].includes(t))many("type",n,"العمود type لازم يبقى goal أو activity أو recommendation",t||"فاضي والنص مكتوب");
      let o=by.get(id);
      if(!o){o={row:n,child:{id,name:nm,dob,sex:sx,notes:nt},goals:[],activities:[],recs:[]};by.set(id,o)}
      else{if(U.nameKey(o.child.name)!==U.nameKey(nm))err(n,"نفس المعرّف «"+id+"» متكتب باسمين مختلفين: «"+o.child.name+"» (سطر "+o.row+") و«"+nm+"». المعرّف الواحد لطفل واحد بس.");
        if(dob&&o.child.dob&&dob!==o.child.dob)err(n,"نفس المعرّف «"+id+"» بتاريخين ميلاد مختلفين.");
        if(sx&&o.child.sex&&sx!==o.child.sex)err(n,"نفس المعرّف «"+id+"» بنوعين مختلفين.");
        if(!o.child.dob&&dob)o.child.dob=dob;if(!o.child.sex&&sx)o.child.sex=sx;if(!o.child.notes&&nt)o.child.notes=nt}
      if(!tx)return;
      if(t==="goal")o.goals.push({term:g("term")==="long"?"long":"short",text:tx});
      else if(t==="activity")o.activities.push({title:tx,tags:g("tags").split(/[;،]/).map(x=>x.trim()).filter(Boolean),phaseId:g("phase")||undefined});
      else if(t==="recommendation")o.recs.push({type:"general",text:tx})});
    const lines=[...grp.values()].map(o=>o.label+" — "+(o.rows.length===1?"سطر "+o.rows[0]:U.cnt(o.rows.length,["","سطر","سطرين","{n} سطور","{n} سطر"])+" ("+o.rows.slice(0,6).join("، ")+(o.rows.length>6?"، …":"")+")")+(o.ex.length?" — مثال: «"+o.ex.join("»، «")+"»":"")).concat(errs.slice(0,8));
    if(lines.length)bad("الملف اترفض"+(lines.length===1?":":" لأسباب ("+lines.length+"):")+"\n• "+lines.join("\n• ")+(errs.length>8?"\n• و"+(errs.length-8)+" مشاكل تانية من نفس النوع.":"")
      +(hint.has("dob")?"\n\nعن التاريخ: Excel بيغيّر شكله لـ يوم/شهر/سنة، والتطبيق ما بيحوّلوش لوحده لأن 10/05 ممكن تبقى مايو أو أكتوبر. الحل في Excel: حدّد عمود dob ← «تنسيق الخلايا» ← «مخصص» واكتب yyyy-mm-dd، وبعدين احفظ «CSV UTF-8».":"")
      +(hint.has("id")?"\n\nعن المعرّف: كل طفل لازم يبقى له معرّف ثابت في عمود child_id بالشكل ar:nextstep:r0001 (المركز ثم رقم الملف)، علشان ياخد نفس المعرّف على كل الأجهزة.":""));
    if(!by.size)bad("الملف مفيهوش أي طفل.");
    return {kind:"plans",format:"csv",integrity:"none",source:src,items:[...by.values()].map(o=>({child:o.child,legacy:[],
      plan:o.goals.length||o.activities.length||o.recs.length?UTP.normalize({domain:"generic",title:o.goals.length||o.activities.length?"خطة علاجية (CSV)":"توصيات واردة للمراجعة (CSV)",goals:o.goals,activities:o.activities,recommendations:o.recs,child:o.child},src):null}))}}});

/* ------------------------------------------------------------------ تطبيق الاستيراد (بعد مراجعة الأخصائي)
   1.3.0 (ت-ب، ت-ج): الاختيار الافتراضي محافظ. تغيير اسم أو ميلاد أو نوع طفل موجود، أو تفعيل خطة أضعف من الحالية،
   أو استيراد الجلسات القديمة، ما بيحصلش غير بعلامة صريحة من الأخصائي — والضمانات دي جوه apply نفسها مش في الشاشة بس.
   ومفيش أي تغيير لمعرّف طفل موجود: المعرّفات المرتبطة بتزيد بس. */
const ImportApply={
  /* ---- مطابقة الأسماء (ت-أ بيوسّعها) ---- */
  sameKid(a,b){return U.nameKey(a)===U.nameKey(b)},
  first:s=>U.nameKey(s).split(" ")[0]||"",
  related(a,b){return this.sameKid(a,b)||!!this.first(a)&&this.first(a)===this.first(b)}, /* نفس المعرّف: الاسم «مرتبط» لو نفس الاسم الأول (تصحيح أو اسم أطول) */
  sim(a,b){if(!a||!b||!a.name||!b.name)return null;return U.nameSim(a,b)},
  bestMatch(inc,list){let best=null;for(const c of list){const s=this.sim(inc,c);if(!s)continue;if(!best||(s.tier==="strong"&&best.tier!=="strong"))best=Object.assign({c},s);if(best.tier==="strong")break}return best},
  /* ---- مقارنة الخطط: «أضعف» = أنشطة أقل، أو أهداف أقل، أو الحالية فيها ملخص تقييم والجاية لأ ---- */
  planWeight:p=>({a:UTP.arr(p&&p.activities).length,g:UTP.arr(p&&p.goals).length,as:!!(p&&p.assessment)}),
  weaker(inc,cur){const a=this.planWeight(inc),b=this.planWeight(cur);return a.a<b.a||a.g<b.g||(b.as&&!a.as)},
  recsOnly(p){const w=this.planWeight(p);return !!p&&!w.a&&!w.g&&UTP.arr(p.recommendations).length>0},
  stateVs(plan,cur){return !plan?"none":!cur?"new":cur.contentHash&&cur.contentHash===plan.contentHash?"same":this.weaker(plan,cur)?"weaker":"changed"},
  target(r){const a=String(r.childAction||"");return a==="existing"?r.child:a==="link"?r.cand:null},
  defaultChild(r){if(r.match==="id")return "existing";if(r.match==="trash"||r.match==="idname")return "skip";
    if(r.match==="similar")return "skip"; /* قرار 2026-12-03: التشابه (حتى «نفس الطفل غالبًا») محتاج قرار ربط صريح */
    if(r.sameRow!=null)return "row:"+r.sameRow; /* نفس المعرّف في سطر قبله = نفس الطفل (مش تخمين) */
    if(r.dupOf!=null)return "skip"; /* شبه سطر تاني في نفس الملف بمعرّف مختلف: القرار للأخصائي */
    return "new"},
  defaultPlan(r){const a=String(r.childAction||""),st=r.planState;if(!r.it.plan||a==="skip"||st==="same"||st==="none")return "skip";
    if(st==="weaker"||this.recsOnly(r.it.plan))return "inbox"; /* ما بتتفعّلش، وما بتضيعش: إصدار وارد للمراجعة */
    return "activate"},
  diff(r,t){const inc=r.it.child||{},d={},def={};if(t){
      if(inc.name&&String(inc.name).trim()!==String(t.name||"").trim())d.name=[t.name||"",inc.name];
      if(inc.dob&&inc.dob!==(t.dob||""))d.dob=[t.dob||"",inc.dob];
      if(inc.sex&&inc.sex!==(t.sex||""))d.sex=[t.sex||"",inc.sex];
      if(inc.notes&&!t.notes)d.notes=["",inc.notes];
      Object.keys(d).forEach(k=>def[k]=k==="notes"); /* الاسم والميلاد والنوع ما بيتغيّروش ولا بيتكمّلوا غير بعلامة صريحة — الملاحظات بتتكمّل لو فاضية بس */
    }return {d,def}},
  /* بتتنادى أول مرة ومع كل تغيير لاختيار الطفل: حالة الخطة والاختلافات بتتحسب على الطفل المختار */
  retarget(r,rows){const t=this.target(r),a=String(r.childAction||"");let cur=t?Repo.activePlan.get(t.id)||null:null,curPlan=cur?cur.plan:null;
    if(a.startsWith("row:")){const pj=rows&&rows[+a.slice(4)];curPlan=pj&&pj.it.plan||null;cur=null}
    r.cur=cur;r.planState=a==="new"?(r.it.plan?"new":"none"):this.stateVs(r.it.plan,curPlan);
    if(!r.planTouched)r.planAction=this.defaultPlan(r);
    const df=this.diff(r,t);r.diff=df.d;if(!r.updTouched)r.upd=Object.assign({},df.def)},
  async analyze(res){
    const out=[],items=res.items;
    for(let i=0;i<items.length;i++){
      const it=items[i],inc=it.child||{};let child=null,via="";
      if(inc.id){child=Repo.findChild(inc.id);if(child)via=child.id===inc.id?"id":"alias"}
      if(!child)for(const a of UTP.arr(inc.aliases)){const c=a&&Repo.findChild(a);if(c){child=c;via="alias";break}}
      let match="new",cand=null,tier="",why="",dupOf=null,dupTier="",dupWhy="",sameRow=null;
      if(child)match=child._del?"trash":inc.name&&!this.related(inc.name,child.name)?"idname":"id";
      else{const s=this.bestMatch(inc,Repo.childList());if(s){match="similar";cand=s.c;tier=s.tier;why=s.why}}
      for(let j=0;j<i;j++){const pj=items[j].child||{};
        if(inc.id&&(pj.id===inc.id||UTP.arr(pj.aliases).includes(inc.id))){sameRow=j;break}
        const s=dupOf==null&&this.sim(inc,pj);if(s){dupOf=j;dupTier=s.tier;dupWhy=s.why}}
      if(it.plan&&!it.plan.contentHash)it.plan.contentHash=await UTP.hash(it.plan);
      const tgt=child||cand,existingIds=new Set();
      if(tgt&&it.legacy.length)(await DB.getAll("sessions","childId",IDBKeyRange.only(tgt.id))).forEach(x=>existingIds.add(x.id));
      const legacyNew=it.legacy.filter(l=>!existingIds.has(this.legacyId(tgt?tgt.id:(inc.id||""),l.id))).length;
      const r={it,i,child,via,cand,match,tier,why,dupOf,dupTier,dupWhy,sameRow,legacyNew,withLegacy:false,planTouched:false,updTouched:false};
      r.childAction=this.defaultChild(r);this.retarget(r,out);out.push(r);
    }
    return out},
  legacyId:(childId,id)=>"lg:"+childId+":"+id,
  legacySession(childId,l,plan,src,sourceChild=childId){
    const D=Domains.byId["sensory-integration"],acts=plan&&plan.activities||[];
    return {id:this.legacyId(childId,l.id),nonce:"legacy",childId,planRef:plan?plan.id:null,date:String(l.date||"").slice(0,10),time:"",durationMin:null,
      attendance:l.absent?"absent":"present",goals:[],
      activities:UTP.arr(l.items).map(i=>{const a=acts.find(x=>x.ref&&i.ref&&x.ref.library===i.ref.library&&x.ref.id===i.ref.id);return {k:U.uuid(),activityId:a?a.id:null,title:i.title||"",response:D.legacyResponse(i.response),assist:null,notes:i.note||""}}),
      behaviorTags:[],behavior:"",notes:l.note||"",difficultyTags:[],difficulties:"",next:"",
      source:{type:"ar-assessment-legacy",childId:sourceChild,center:src?.center||null,original:l,importedAt:U.now(),stage:l.stage??null,file:src&&src.file||""},createdAt:l.savedAt||U.now()};
  },
  async apply(rows,res){
    await Backup.snapshot("قبل الاستيراد");
    const sum={childrenNew:0,childrenUpdated:0,linked:0,plansActivated:0,plansInbox:0,plansSame:0,plansKept:0,legacy:0,skipped:[],keptData:[],refused:[]};
    const resolved=new Map(),LBL={name:"الاسم",dob:"تاريخ الميلاد",sex:"النوع"};
    for(const r of rows){
      const inc=r.it.child||{},nm=inc.name||"بدون اسم",act=String(r.childAction||"skip");let childId=null,isNew=false;
      if(act==="skip"){sum.skipped.push(nm);continue}
      if(act.startsWith("row:")){childId=resolved.get(+act.slice(4))||null;if(!childId){sum.refused.push(nm+" (السطر "+(+act.slice(4)+1)+" اللي اخترت إنه نفس الطفل اتخطّى)");continue}}
      else if(act==="link")childId=r.cand&&r.cand.id||null;
      else if(act==="existing")childId=r.child&&r.child.id||null;
      else if(act==="new"){
        const id=inc.id||("ch-"+U.uuid());
        if(Repo.findChild(id)){sum.refused.push(nm+" (المعرّف «"+id+"» موجود بالفعل على الجهاز)");continue} /* مفيش تغيير معرّف بصمت */
        const al=[...new Set(UTP.arr(inc.aliases).filter(a=>a&&a!==id&&!Repo.findChild(a)))];
        const cen=inc.center||res.source&&res.source.center||null;
        const c={id,name:inc.name||"بدون اسم",dob:inc.dob||"",sex:inc.sex||"",photo:"",notes:inc.notes||"",label:inc.label||cen&&cen.name||"",aliases:al,
          source:{type:res.source.type,center:cen,app:res.source.app||"",importedAt:U.now()}};
        await Repo.saveChild(c,{isNew:true,action:"import"});childId=id;isNew=true;sum.childrenNew++}
      if(!childId){sum.skipped.push(nm);continue}
      if(!isNew){
        let cur=Repo.children.get(childId);if(!cur){sum.skipped.push(nm);continue}
        if(cur._del){await Repo.setDeleted("children",childId,false,"child");await Repo.loadChildren();cur=Repo.children.get(childId)} /* اختيار صريح: استرجاع من السلة */
        const c=Object.assign({},cur),u=r.upd||{};let ch=false;
        const add=[inc.id].concat(UTP.arr(inc.aliases)).filter((a,k,arr)=>a&&a!==c.id&&!(c.aliases||[]).includes(a)&&arr.indexOf(a)===k);
        const ok=add.filter(a=>{const o=Repo.findChild(a);return !o||o.id===c.id});
        if(ok.length<add.length)sum.refused.push(nm+" (معرّف مرتبط بطفل تاني: "+add.filter(a=>!ok.includes(a)).join("، ")+")");
        if(ok.length){c.aliases=(c.aliases||[]).concat(ok);ch=true;sum.linked++}
        ["name","dob","sex"].forEach(k=>{if(inc[k]&&String(inc[k]).trim()!==String(c[k]||"").trim()){if(u[k]){c[k]=inc[k];ch=true}else sum.keptData.push((cur.name||nm)+": "+LBL[k])}});
        if(inc.notes&&!c.notes&&u.notes){c.notes=inc.notes;ch=true}
        if(ch){await Repo.saveChild(c,{expectRev:cur._rev,action:"import"});sum.childrenUpdated++}
      }
      resolved.set(r.i,childId);
      if(r.it.plan){
        const ap=Repo.activePlan.get(childId),st=this.stateVs(r.it.plan,ap?ap.plan:null);let pa=r.planAction||"skip";
        if((st==="weaker"||this.recsOnly(r.it.plan))&&pa==="activate"&&(!r.planTouched||this.recsOnly(r.it.plan)&&st!=="same"))pa="inbox"; /* خطة أقل ما تتفعّلش من غير اختيار صريح، والتوصيات بس ما تتفعّلش من الاستيراد حتى لو «تفعيل» اتختار (1.3.2 ت3) — بتتحفظ واردة */
        let saved=false;
        if(st!=="same"&&pa==="inbox"){const h=r.it.plan.contentHash;saved=!!h&&(await Repo.planVersions(childId)).some(v=>v.plan&&v.plan.contentHash===h)} /* نفس المحتوى محفوظ قبل كده: ما يتكررش */
        if(st==="same")sum.plansSame++;
        else if(saved)sum.plansAlreadySaved=(sum.plansAlreadySaved||0)+1;
        else if(pa!=="skip"){const plan=Object.assign({},r.it.plan,{child:{id:childId,name:inc.name||"",dob:inc.dob||"",sex:inc.sex||""}});
          const carried=UTP.carryLinks(ap&&ap.plan,plan);if(carried)sum.linksCarried=(sum.linksCarried||0)+carried;
          await Repo.addPlanVersion(childId,plan,{status:pa==="activate"?"active":"inbox",source:res.source,note:"استيراد من "+(res.source.file||"ملف")});
          pa==="activate"?sum.plansActivated++:sum.plansInbox++}
        else if(ap)sum.plansKept++;
      }
      if(r.withLegacy===true&&r.it.legacy.length){
        const ap=Repo.activePlan.get(childId),plan=ap?ap.plan:r.it.plan;
        const existing=new Map(),adds=[];
        let held;
        const holdKey=x=>U.canon([x.id,x.source.childId,x.source.center,x.source.original]);
        for(const l of r.it.legacy){
          const s=this.legacySession(childId,l,plan,res.source,inc.id??null);
          s.updatedAt=U.now();s.rev=1;
          const rec={id:s.id,ws:WS,del:0,rev:1,createdAt:s.createdAt,upd:s.updatedAt,childId,date:s.date,nonce:"legacy",p:s};
          const prior=existing.get(s.id)||await DB.get("sessions",s.id);
          if(prior||!await Repo.legacyDigest(s)){
            if(prior&&await Repo.sameLegacyRow({...prior,p:await Codec.dec(prior.p)},rec))continue;
            if(!held)held=new Set((await Backup.quarantine())
              .filter(q=>q.store==="sessions"&&q.record.p?.source?.original)
              .map(q=>holdKey(q.record.p)));
            const key=holdKey(s);
            if(!held.has(key)){
              held.add(key);
              sum.refused.push(nm+" (جلسة سابقة مختلفة أو ناقصة الهوية محفوظة للمراجعة)");
              const audit=Repo.audit("quarantine",s.id,"hold",1,null,await Codec.enc({store:"sessions",record:rec}));
              audit.uid="hold-"+await U.sha256(U.canon(["sessions",rec]));
              adds.push({store:"audit",rec:audit})
            }
            continue
          }
          const row={...rec,p:await Codec.enc(s)};
          existing.set(s.id,row);
          // add is insert-only: a concurrent import cannot overwrite a row.
          adds.push({store:"sessions",rec:row},{store:"audit",rec:Repo.audit("session",s.id,"import",1,null,null,"جلسة سابقة من التطبيق الأول")})
        }
        if(adds.length){await Store.commit({adds});sum.legacy+=existing.size}
      }
    }
    await Repo.reload();return sum;
  }
};

/* ------------------------------------------------------------------ النسخ الاحتياطي والاستعادة */
/* ------------------------------------------------------------------ 1.3.0 (ت-د): ملف الأطفال الرئيسي
   الأطفال المختارين بمعرّفهم الأساسي والمعرّفات المرتبطة والخطة الفعّالة — من غير جلسات ولا صور — ومشفّر بكلمة سر يختارها صاحبه.
   الصيغة «ar.children-master» (مش ar.treatment-plans) علشان 1.2.0 يرفضه بدل ما يعمل خطط فاضية للأطفال اللي من غير خطة. */
const MasterFile={
  FORMAT:"ar.children-master",
  clean(p){const o=Object.assign({},p);["localRev","appliedAt","receivedAt","importedFrom"].forEach(k=>delete o[k]);return o},
  async build(ids,pass){if(!pass||String(pass).length<6)throw new Error("كلمة سر الملف لازم 6 حروف على الأقل.");
    const sel=ids?new Set(ids):null,items=[];
    for(const c of Repo.childList()){if(sel&&!sel.has(c.id))continue;const ap=Repo.activePlan.get(c.id);
      items.push({child:{id:c.id,name:c.name||"",dob:c.dob||"",sex:c.sex||"",notes:c.notes||"",aliases:(c.aliases||[]).slice(),label:c.label||"",center:c.source&&c.source.center||null},plan:ap?this.clean(ap.plan):null})}
    if(!items.length)throw new Error("مفيش أطفال مختارين.");
    const now=U.now(),counts={children:items.length,plans:items.filter(x=>x.plan).length,sessions:0};
    const env={format:this.FORMAT,formatVersion:1,generator:{app:APP.name,version:APP.version,build:APP.build,kind:"master-roster"},exportedAt:now,counts,items,
      integrity:{alg:"SHA-256",of:"items",hash:await U.sha256(JSON.stringify(items))}};
    return {format:this.FORMAT,formatVersion:1,encrypted:true,generator:{app:APP.name,version:APP.version,kind:"master-roster"},exportedAt:now,counts,payload:await Codec.encWith(env,String(pass),Codec.newSalt())}},
  async exportFile(ids,pass){const body=await this.build(ids,pass),name="AR-children-master-"+U.today()+".arplan";
    U.download(name,new Blob([JSON.stringify(body)],{type:"application/json"}));return {name,children:body.counts.children,plans:body.counts.plans}}
};
Importers.register({id:"master",label:"ملف الأطفال الرئيسي (.arplan من AR Session Tracker 1.3)",test:o=>o&&o.format==="ar.children-master",
  async read(o,name,ask){if(!o.encrypted||!o.payload)throw new Error("ملف الأطفال الرئيسي لازم يكون مشفّر — الملف ده مش سليم.");
    const env=await decryptEnvelope(o,ask,"ملف الأطفال الرئيسي «"+name+"» مشفّر بكلمة السر اللي اتحطّت وقت التصدير.");
    if(!env||env.format!==MasterFile.FORMAT)throw new Error("محتوى الملف مش ملف أطفال رئيسي.");
    const integrity=env.integrity&&typeof env.integrity.hash==="string"&&env.integrity.hash.trim()?((await U.sha256(JSON.stringify(env.items)))===env.integrity.hash?"ok":"mismatch"):(env.integrity==null?"missing":"empty");
    const src={type:"ar-master",app:env.generator&&env.generator.app||"AR Session Tracker",appVersion:env.generator&&env.generator.version||"",center:null,file:name,exportedAt:env.exportedAt||""};
    return {kind:"plans",format:"master",integrity,source:src,items:UTP.arr(env.items).map(it=>({child:it.child||{},plan:it.plan?UTP.normalize(it.plan,src):null,legacy:[]}))}}});
/* 1.3.0 (ت-أ): أزواج الأسماء المتشابهة على الجهاز — للمراجعة ولرقم الملف المختصر بس، مفيش دمج */
const Dups={_sig:null,_pairs:[],
  pairs(){const kids=Repo.childList(),sig=kids.map(c=>c.id+"|"+c.name+"|"+(c.dob||"")).join("\n");if(sig===this._sig)return this._pairs;
    const out=[];for(let i=0;i<kids.length;i++)for(let j=i+1;j<kids.length;j++){const s=U.nameSim(kids[i],kids[j]);if(s)out.push({a:kids[i],b:kids[j],tier:s.tier,why:s.why})}
    out.sort((x,y)=>(x.tier==="strong"?0:1)-(y.tier==="strong"?0:1));this._sig=sig;this._pairs=out;return out},
  similarIds(){const s=new Set();this.pairs().forEach(p=>{s.add(p.a.id);s.add(p.b.id)});return s}};
const Backup={
  KEEP:15,
  async dump(){const data={};await DB.tx(DATA_STORES,"readonly",S=>{DATA_STORES.forEach(n=>{const r=S[n].getAll();r.onsuccess=()=>data[n]=r.result})});
    data.meta=[{key:"settings",v:Meta.get("settings",{})}];if(Library.all().length)data.meta.push({key:Library.KEY,v:{v:1,items:Library.all()}});
    const counts={};DATA_STORES.forEach(n=>counts[n]=(data[n]||[]).length);return {data,counts}},
  async snapshot(reason){
    try{const {data,counts}=await this.dump(),now=U.now(),id="snap-"+now.replace(/[:.]/g,"-")+"-"+U.uuid();
      const body={format:"ar.session-tracker.snapshot",formatVersion:1,app:{name:APP.name,version:APP.version,channel:APP.channel},createdAt:now,reason,counts,data};
      const bytes=JSON.stringify(body).length;
      await Store.commit({puts:[{store:"snapshots",rec:{id,ws:WS,at:now,reason,counts,bytes,p:body}}],verify:true});
      const all=(await DB.getAll("snapshots")).sort((a,b)=>String(b.at).localeCompare(a.at));
      if(all.length>this.KEEP)await Store.commit({deletes:all.slice(this.KEEP).map(s=>({store:"snapshots",key:s.id})),verify:false});
      await Meta.set("backup",Object.assign({},Meta.get("backup",{}),{lastSnapshotAt:now,changesSinceSnapshot:0}));
      return id}catch(e){console.warn("snapshot failed",e);return null}},
  async maybeAuto(){const b=Meta.get("backup",{}),last=b.lastSnapshotAt?Date.parse(b.lastSnapshotAt):0;
    if(Date.now()-last>12*36e5&&(Repo.children.size||Repo.stats.size))await this.snapshot("تلقائية (كل 12 ساعة)")},
  async noteChange(){const b=Object.assign({},Meta.get("backup",{}));b.changesSinceSnapshot=(b.changesSinceSnapshot||0)+1;b.changesSinceExternal=(b.changesSinceExternal||0)+1;
    await Meta.set("backup",b);if(b.changesSinceSnapshot>=10)await this.snapshot("تلقائية (كل 10 تغييرات)")},
  /* (1.4.1) عيب 1: الملف كان بيعدّي لو علامة القناة ناقصة، واللقطة الداخلية ما كانش فيها علامة أصلاً. دلوقتي:
     - النسخة الحقيقية: نفس الصيغة القديمة بالظبط (الإصدارات الأقدم بتقراها) + العلامة + «bind» = بصمة العلامة مربوطة ببصمة البيانات
     - النسخة التجريبية: صيغة تانية (trial-backup) الإصدارات الأقدم ما بتعرفهاش فبترفضها، وأسماء ملفات ومجلد مختلفين
     - عند الاستعادة: الصيغة والعلامة لازم يطابقوا القناة؛ والعلامة الناقصة مقبولة بس من ملفات قبل 1.4.0 (وقتها مكانش فيه تجريبي) */
  FMT:"ar.session-tracker.backup",FMT_TRIAL:"ar.session-tracker.trial-backup",
  real(){return APP.channel==="release"},
  fmt(){return this.real()?this.FMT:this.FMT_TRIAL},
  pfx(){return this.real()?"AR-Session-Tracker-":"AR-Session-Tracker-"+String(APP.channel).toUpperCase()+"-"},
  folderRe(){return new RegExp("^"+this.pfx()+"\\d{4}-\\d{2}-\\d{2}\\.arbak$")},
  async bind(ch,hash){return U.sha256("ar.channel:"+ch+":"+hash)},
  async seal(body){const h=await U.sha256(U.canon(body.data));body.integrity={alg:"SHA-256",of:"data",hash:h,bind:await this.bind(APP.channel,h)};return body},
  async fileBody(){
    const {data,counts}=await this.dump(),now=U.now();
    const body={format:this.fmt(),formatVersion:1,app:{name:APP.name,version:APP.version,build:APP.build,channel:APP.channel},createdAt:now,device:Meta.get("device",""),ws:WS,
      encrypted:Codec.enabled,crypto:Codec.enabled?{salt:Codec.salt,check:Meta.get("crypto",{}).check}:null,counts,data,legal:{signature:APP.sig,ip:APP.ip}};
    return this.seal(body)},
  /* لقطة داخلية بتتنزل كملف: بتاخد علامة قناة الجهاز ده (اللقطة جزء من قاعدة القناة دي) */
  async snapFile(s){const body={format:this.fmt(),formatVersion:1,app:{name:APP.name,version:(s.p&&s.p.app&&s.p.app.version)||APP.version,build:APP.build,channel:APP.channel},createdAt:s.at,fromSnapshot:true,
      device:Meta.get("device",""),ws:WS,encrypted:Codec.enabled,crypto:Codec.enabled?{salt:Codec.salt,check:Meta.get("crypto",{}).check}:null,counts:s.counts,data:s.p.data,legal:{signature:APP.sig,ip:APP.ip}};
    return this.seal(body)},
  vnum(v){return String(v||"0").split(".").map(x=>parseInt(x,10)||0)},
  older(v,than){const a=this.vnum(v),b=this.vnum(than);for(let i=0;i<3;i++){if((a[i]||0)!==(b[i]||0))return (a[i]||0)<(b[i]||0)}return false},
  /* قناة الملف: "release" / "trial" / null (مش معروف) / "tampered" (العلامة اتغيرت بعد ما الملف اتعمل) */
  async channelOf(body,opt){
    if(opt&&opt.internal)return APP.channel;
    const lab=body.app&&body.app.channel,ig=body.integrity||{},nonReal=body.format===this.FMT_TRIAL;
    // External channel-labelled backups since 1.4.1 must have their original binding.
    // Legacy unlabeled files keep the existing compatibility rules below.
    if((lab||nonReal||body.app?.version)&&!this.older(body.app?.version||"1.4.1","1.4.1")&&(!ig.bind||!ig.hash))return "tampered";
    if(lab){if(ig.bind&&ig.hash&&ig.bind!==await this.bind(lab,ig.hash))return "tampered";if(nonReal&&lab==="release")return "tampered";return String(lab)}
    if(ig.bind&&ig.hash){for(const c of new Set(["release","trial",APP.channel]))if(ig.bind===await this.bind(c,ig.hash))return nonReal&&c==="release"?"tampered":c;return "tampered"}
    if(nonReal)return "trial";
    const v=body.app&&body.app.version;if(!v||this.older(v,"1.4.0"))return "release";
    if(body.device&&body.device===Meta.get("device",""))return APP.channel; /* لقطة 1.4.0 اتنزلت من قاعدة الجهاز ده نفسه */
    return null},
  async exportFile(){const body=await this.fileBody(),name=this.pfx()+"backup-"+U.today()+"-"+U.hhmm().replace(":","")+".arbak";
    U.download(name,new Blob([JSON.stringify(body)],{type:"application/json"}));
    await this.markExternal("download");return name},
  /* مشاركة النسخة من قائمة الموبايل (Drive / واتساب / إيميل): الملف .txt لأن المتصفحات بتسمح بمشاركة أنواع محددة فقط */
  canShareFiles(){try{if(!(navigator.share&&navigator.canShare&&window.isSecureContext))return false;return navigator.canShare({files:[new File(["x"],"t.txt",{type:"text/plain"})]})}catch(e){return false}},
  async prepareShare(){const body=await this.fileBody(),name=(this.real()?"AR-backup-":"AR-"+String(APP.channel).toUpperCase()+"-backup-")+U.today()+"-"+U.hhmm().replace(":","")+".txt";
    return {file:new File([JSON.stringify(body)],name,{type:"text/plain"}),counts:body.counts,encrypted:body.encrypted}},
  async markExternal(method){await Meta.set("backup",Object.assign({},Meta.get("backup",{}),{lastExternalAt:U.now(),changesSinceExternal:0,lastExternalMethod:method||"download"}))},
  /* مجلد نسخ تلقائي (Chrome/Edge على الكمبيوتر) */
  fsSupported:()=>"showDirectoryPicker" in window,
  async pickFolder(){const h=await window.showDirectoryPicker({id:this.real()?"ar-session-tracker-backups":"ar-session-tracker-backups-"+APP.channel,mode:"readwrite"});await Store.commit({puts:[{store:"meta",rec:{key:"backupDir",v:h}}],verify:false,skipEpoch:true});Meta.cache.backupDir=h;await this.writeFolder(true);return h.name},
  async folderState(){const h=Meta.get("backupDir",null);if(!h)return "none";try{return await h.queryPermission({mode:"readwrite"})}catch(e){return "none"}},
  async writeFolder(force){
    const h=Meta.get("backupDir",null);if(!h)return false;const b=Meta.get("backup",{});
    if(!force&&b.lastFolderAt&&Date.now()-Date.parse(b.lastFolderAt)<20*36e5&&(b.changesSinceFolder||0)<20)return false;
    try{if((await h.queryPermission({mode:"readwrite"}))!=="granted"){if(!force)return false;if((await h.requestPermission({mode:"readwrite"}))!=="granted")return false}
      const body=await this.fileBody(),fn=this.pfx()+U.today()+".arbak",fh=await h.getFileHandle(fn,{create:true}),w=await fh.createWritable();
      await w.write(JSON.stringify(body));await w.close();
      const re=this.folderRe(),names=[];for await(const [n,e] of h.entries())if(e.kind==="file"&&re.test(n))names.push(n);
      names.sort().reverse().slice(14).forEach(n=>h.removeEntry(n).catch(()=>{}));
      await Meta.set("backup",Object.assign({},Meta.get("backup",{}),{lastFolderAt:U.now(),changesSinceFolder:0,lastExternalAt:U.now(),changesSinceExternal:0}));return true}
    catch(e){console.warn("folder backup",e);return false}},
  async snapshots(){return (await DB.getAll("snapshots")).sort((a,b)=>String(b.at).localeCompare(a.at))},
  /* إعادة ترميز السجلات لو النسخة مشفّرة بكلمة سر مختلفة عن الجهاز */
  async recode(data,srcPass){
    const conv=async v=>{if(v==null)return v;let o=v;if(typeof v==="string"){o=await Codec.decWith(v,srcPass)}return Codec.enc(o)};
    for(const n of ["children","plans","sessions"])for(const r of data[n]||[])r.p=await conv(r.p);
    for(const r of data.audit||[])if(r.p){r.p.before=r.p.before?await conv(r.p.before):r.p.before;r.p.after=r.p.after?await conv(r.p.after):r.p.after}
  },
  /* (1.4.0) فحص الملف قبل أي استعادة، ومفيش تخطّي صامت للبصمة:
     ok = بصمة SHA-256 مطابقة · internal = لقطة داخلية من قاعدة الجهاز نفسه (مش ملف) · أي حالة تانية = الملف مش موثوق ومش هيتسترجع.
     كل إصدارات التطبيق من 1.0.0 بتكتب البصمة في أي ملف .arbak، فالملف الخارجي اللي من غير بصمة أو ببصمة فاضية مش طالع من التطبيق زي ما هو.
     حدود البصمة: بتكشف التلف والتعديل العادي، لكن مش تعديل متعمد اتحسبت بصمته من جديد. */
  async verify(body,opt){const o=opt||{};
    if(!body||typeof body!=="object"||(body.format!==this.FMT&&body.format!==this.FMT_TRIAL&&body.format!=="ar.session-tracker.snapshot"))return {status:"notbackup"};
    if(typeof body.formatVersion!=="number"||!(body.formatVersion>=1))return {status:"malformed",why:"formatVersion"};
    if(body.formatVersion>1)return {status:"future",v:body.formatVersion};
    if(!body.data||typeof body.data!=="object"||Array.isArray(body.data))return {status:"malformed",why:"data"};
    if(o.internal&&body.format==="ar.session-tracker.snapshot"&&!body.integrity)return {status:"internal"};
    const ig=body.integrity;if(ig==null)return {status:"missing"};
    if(typeof ig!=="object"||typeof ig.hash!=="string"||!ig.hash.trim())return {status:"empty"};
    if(ig.alg!=="SHA-256"||ig.of!=="data"||!/^[0-9a-f]{64}$/.test(ig.hash))return {status:"malformed",why:"integrity"};
    return (await U.sha256(U.canon(body.data)))===ig.hash?{status:"ok"}:{status:"mismatch"}},
  /* بنية السجلات قبل الكتابة: معرّف نصي، ورقم مراجعة، ومحتوى (كائن أو نص مشفّر)، ومن غير تكرار جوه نفس المخزن */
  checkStructure(data){const probs=[],okP=p=>(p&&typeof p==="object"&&!Array.isArray(p))||Codec.isEnc(p);
    for(const n of DATA_STORES.concat("meta")){const v=data[n];if(v==null)continue;if(!Array.isArray(v)){probs.push(n+": مش قائمة");continue}
      const seen=new Set();v.forEach((r,i)=>{const at=n+"["+i+"]";if(!r||typeof r!=="object"){probs.push(at+": سجل مش كائن");return}
        if(n==="meta"){if(typeof r.key!=="string")probs.push(at+": مفتاح ناقص");return}
        if(n==="audit"){if(typeof r.entity!=="string"||!("p" in r))probs.push(at+": سجل تعديل ناقص");return}
        if(typeof r.id!=="string"||!r.id){probs.push(at+": معرّف ناقص");return}
        if(seen.has(r.id))probs.push(at+": معرّف مكرر "+r.id);seen.add(r.id);
        if(typeof r.rev!=="number"||!(r.rev>=0))probs.push(at+": رقم مراجعة ناقص");
        if(!okP(r.p))probs.push(at+": محتوى ناقص");
        if((n==="plans"||n==="sessions")&&typeof r.childId!=="string")probs.push(at+": مش مربوط بطفل");
        if(n==="sessions"&&!/^\d{4}-\d{2}-\d{2}$/.test(String(r.date||"")))probs.push(at+": تاريخ مش سليم")})}
    return probs},
  TRUST:{notbackup:"ده مش ملف نسخة احتياطية لـ AR Session Tracker.",
    malformed:"صيغة الملف مش سليمة (بيانات أساسية ناقصة أو مكتوبة غلط).",
    future:"النسخة دي معمولة بإصدار أحدث من التطبيق (صيغة رقم {v}). حدّث التطبيق الأول وبعدين استرجعها.",
    missing:"الملف ده مالوش بصمة سلامة (SHA-256). كل نسخة بيعملها التطبيق فيها بصمة، فالملف ده يا اتعمل برّه التطبيق يا اتشالت بصمته.",
    empty:"بصمة السلامة في الملف فاضية. التطبيق عمره ما بيكتب بصمة فاضية، فالملف ده اتعدّل.",
    mismatch:"الملف اتغيّر أو اتلف بعد ما اتعمل (بصمة SHA-256 مش مطابقة).",
    badstructure:"بعض السجلات جوه الملف ناقصة أو مكررة:"},
  async validate(body,askPassword,opt){
    const v=await this.verify(body,opt);
    if(v.status!=="ok"&&v.status!=="internal"){const e=new Error(this.TRUST[v.status].replace("{v}",String(v.v||"")));e.code="UNTRUSTED";e.status=v.status;throw e}
    /* (1.4.0) النسخة الحقيقية ما بتستقبلش بيانات نسخة تجريبية، والتجريبية ما بتستقبلش بيانات حقيقية */
    /* (1.4.1) القناة: الصيغة + العلامة + ربطها بالبصمة. العلامة الناقصة = نسخة حقيقية بس لو الملف من إصدار قبل 1.4.0 */
    const ch=await this.channelOf(body,opt);if(ch!==APP.channel){const e=new Error(
      ch==="tampered"?"علامة القناة في الملف ده اتغيرت بعد ما اتعمل (مش متطابقة مع بصمة البيانات) — مش معروف هو من النسخة الحقيقية ولا التجريبية، فمش هيتسترجع.":
      ch===null?"الملف ده من إصدار "+String(body.app&&body.app.version||"")+" ومفيهوش علامة بتقول هو من النسخة الحقيقية ولا التجريبية — علشان ما تختلطش بيانات تجريبية بالحقيقية مش هيتسترجع. استرجع من نسخة اتعملت بزر «نسخة احتياطية» أو من «اللقطات الداخلية».":
      APP.channel==="release"?"النسخة دي معمولة من نسخة تجريبية («"+ch+"») — بياناتها تجريبية ومش هتدخل النسخة الحقيقية.":"النسخة دي من النسخة الحقيقية للتطبيق — النسخة التجريبية دي ما بتستقبلش بيانات حقيقية.");e.code="UNTRUSTED";e.status="channel";throw e}
    const probs=this.checkStructure(body.data);
    if(probs.length){const e=new Error(this.TRUST.badstructure+"\n• "+probs.slice(0,8).join("\n• ")+(probs.length>8?"\n… و"+(probs.length-8)+" غيرهم":""));e.code="UNTRUSTED";e.status="badstructure";throw e}
    const data=JSON.parse(JSON.stringify(body.data||{}));
    const sample=["children","plans","sessions"].flatMap(n=>(data[n]||[]).map(r=>r.p))
      .concat((data.audit||[]).flatMap(a=>[a.p?.before,a.p?.after])).find(v=>Codec.isEnc(v));
    const needs=!!sample;
    if(needs){const same=body.crypto&&Codec.enabled&&body.crypto.salt===Codec.salt;let pass=Codec.pass;
      if(!same){pass=null;for(let i=0;i<3&&pass===null;i++){const p=await askPassword("النسخة مشفّرة. اكتب كلمة السر اللي اتعملت بيها النسخة.",i>0);if(p===null)throw new Error("CANCEL");
        try{await Codec.decWith(sample,p);pass=p}catch(e){}}
        if(pass===null)throw new Error("كلمة السر غير صحيحة.")}
      await this.recode(data,pass)}
    else if(Codec.enabled)await this.recode(data,null);
    return data},
  // Quarantined values stay outside all live domain stores. Using audit.after
  // also keeps the existing backup/password migration path intact.
  async quarantine(){
    const list=[];
    for(const a of await DB.getAll("audit")){
      if(a.entity!=="quarantine"||a.action!=="hold")continue;
      const value=await Codec.dec(a.p.after);
      list.push({id:a.uid,store:value.store,record:value.record})
    }
    return list
  },
  fail(code,text){return Object.assign(new Error(text),{code})},
  previewError(){return this.fail("PREVIEW_STALE","البيانات أو الربط أو النسخة اتغيرت. افتح المعاينة من جديد.")},
  readSet(S,done){
    const rows={},meta=["sync","crypto","syncRecv","settings",Library.KEY];
    let remaining=DATA_STORES.length+2+meta.length;
    const take=(name,req)=>{req.onsuccess=()=>{rows[name]=req.result;if(!--remaining)done(rows)}};
    for(const k of [...DATA_STORES,"sync"])take(k,S[k].getAll());
    take("routes",S.meta.getAll(IDBKeyRange.bound("route:","route;",false,true)));
    for(const k of meta)take("meta:"+k,S.meta.get(k))
  },
  async stateForRestore(){
    let rows;
    await DB.tx([...DATA_STORES,"sync","meta"],"readonly",S=>this.readSet(S,x=>{rows=x}));
    if(Sec.epochOf(rows["meta:crypto"])!==Codec.epoch)throw this.previewError();
    return rows
  },
  async verifiedSnapshot(reason,state){
    try{
      const id=await this.snapshot(reason);
      if(!id)throw Error();
      const rec=await DB.get("snapshots",id);
      if(!rec||rec.id!==id||rec.reason!==reason||rec.p?.reason!==reason||
          DATA_STORES.some(k=>U.canon(rec.p.data[k])!==U.canon(state[k])))throw Error();
      const meta=rec.p.data.meta||[];
      if(U.canon(meta.find(m=>m.key==="settings")?.v)!==U.canon(state["meta:settings"]?.v||{})||
          U.canon(meta.find(m=>m.key===Library.KEY)?.v?.items||[])!==U.canon(state["meta:"+Library.KEY]?.v?.items||[]))throw Error();
      return rec
    }catch(_){throw this.fail("SNAPSHOT_FAILED","تعذّر حفظ لقطة الأمان أو التحقق منها. العملية توقفت. صدّر نسخة خارجية وافحصها، أو وفّر مساحة وأعد المحاولة.")}
  },
  async wipe(){
    await this.verifiedSnapshot("قبل المسح",await this.stateForRestore());
    throw this.fail("WIPE_REQUIRES_EXTERNAL","المسح الكامل موقوف لأن المسح يزيل اللقطات المحلية أيضًا. صدّر نسخة وافحص استعادتها على جهاز معزول.")
  },
  // Single-use capability. A caller cannot swap the file, operation or prevalidated
  // rows after user review. Keep decrypted data out of the public preview object.
  tickets:new WeakMap(),
  async preview(body,mode="merge",askPassword,source="نسخة",opt={}){
    if(!["replace","merge"].includes(mode))throw this.previewError();
    const file=await U.sha256(U.canon(body));
    const epoch=Codec.epoch;
    const data=await this.validate(body,askPassword,opt);
    if(file!==await U.sha256(U.canon(body)))throw this.previewError();
    const state=await this.stateForRestore(),replace=mode==="replace";
    if(epoch!==Codec.epoch)throw this.previewError();
    const expected=U.canon(state),link=state["meta:sync"]?.v;
    const ack=new Map(state.sync.map(x=>[x.id,x])),routes=new Set(state.routes.filter(x=>!x.v?.virgin).map(x=>x.key.slice(6)));
    const scope=link?.enabled?await Sync.scopeOf(link.url):null;
    const removed=[],conflicts=[],puts=[],holds=[],seen=new Set(state.audit.map(a=>a.uid));
    const sum={mode,added:0,updated:0,kept:0,conflicts:0};
    const plain=async row=>({...row,p:await Codec.dec(row.p)});
    const hold=async(store,record)=>{
      const id="hold-"+await U.sha256(U.canon([store,record]));
      conflicts.push({store,id:record.id});
      if(seen.has(id))return;
      const after=await Codec.enc({store,record});
      const audit=Repo.audit("quarantine",record.id,"hold",record.rev,null,after);
      audit.uid=id;holds.push(audit);seen.add(id);sum.conflicts++
    };
    const watch=r=>{
      const a=ack.get(r.id);
      const state=scope?Sync.stateOf.call({norm:Sync.norm,DELIVERED:Sync.DELIVERED,MAXMISS:Sync.MAXMISS,acks:ack,scope},r.id,r.rev)
        :a||r.deleteScope||r.awaitDeleteAck?"other-destination":"local";
      removed.push({id:r.id,date:r.date,state,protected:!!(link?.enabled||a||routes.has(r.id)||r.deleteHold||r.deleteScope||r.awaitDeleteAck)})
    };
    const ambiguous=new Set();
    for(const k of ["children","plans","sessions"]){
      const local=new Map(state[k].map(r=>[r.id,r])),included=new Set();
      const active=new Map();
      if(!replace&&k==="plans")for(const r of state.plans)if(!r.del&&r.status==="active")active.set(r.childId,r.id);
      for(const r of data[k]||[]){
        const inc=await plain(r),old=local.get(r.id);
        if(k==="sessions"&&inc.p?.conflictOf){
          if(!replace&&old&&U.canon(await plain(old))===U.canon(inc)){sum.kept++;continue}
          await hold(k,inc);continue
        }
        if(replace&&k==="sessions"&&!old&&(ack.has(r.id)||routes.has(r.id)))watch(r)
        const activePlan=k==="plans"&&!r.del&&r.status==="active";
        if(activePlan&&active.has(r.childId)&&active.get(r.childId)!==r.id){
          if(replace)throw this.fail("AMBIGUOUS_PLAN","فيه خطتين نشطتين لنفس الطفل. راجع الملف.");
          ambiguous.add(r.childId);await hold(k,inc);continue
        }
        const previous=old&&await plain(old);
        const same=old&&(U.canon(previous)===U.canon(inc)||
          !replace&&k==="sessions"&&await Repo.sameLegacyRow(previous,inc));
        if(!replace&&(old&&!same||!old&&k!=="children"&&ambiguous.has(r.childId)||!old&&k==="sessions"&&(ack.has(r.id)||routes.has(r.id)))){
          if(k==="children")ambiguous.add(r.id);
          if(k==="plans")ambiguous.add(r.childId);
          await hold(k,inc);continue
        }
        if(activePlan)active.set(r.childId,r.id);
        included.add(r.id);
        if(same){sum.kept++;if(replace)puts.push([k,old]);continue}
        if(old){
          if(k==="sessions")watch(old);
          await hold(k,await plain(old));
          sum.updated++
        }else sum.added++;
        puts.push([k,r])
      }
      if(replace)for(const r of state[k])if(!included.has(r.id)){
        if(k==="sessions")watch(r);
        const old=await plain(r);
        if(k==="sessions"&&old.p?.conflictOf)await hold(k,old)
      }
    }
    for(const a of data.audit||[]){
      if(a.entity==="quarantine"){
        const {store,record}=await Codec.dec(a.p.after);
        if(!["children","plans","sessions"].includes(store)||!record?.id)throw this.previewError();
        await hold(store,record);continue
      }
      if(typeof a.uid==="string"&&a.uid.startsWith("hold-"))throw this.previewError();
      if(a.uid&&seen.has(a.uid))continue;
      const copy={...a};delete copy.id;
      if(!copy.uid)copy.uid="legacy-"+await U.sha256(U.canon({...a,p:{...a.p,before:await Codec.dec(a.p?.before),after:await Codec.dec(a.p?.after)}}));
      if(!seen.has(copy.uid)){holds.push(copy);seen.add(copy.uid)}
    }
    const recv={...state["meta:syncRecv"]?.v};
    const originalRows=new Set(state.sessions);
    for(const [k,r] of puts)if(k==="sessions"&&!originalRows.has(r)&&!ack.has(r.id))recv[r.id]={rev:r.rev,h:await U.sha256(U.canon(r.p))};
    const lib=data.meta?.find(m=>m.key===Library.KEY&&Array.isArray(m.v?.items))?.v?.items;
    const library=lib&&(replace?lib:Library.merge(state["meta:"+Library.KEY]?.v?.items||[],lib));
    const digest=await U.sha256(U.canon({file,mode,source,expected}));
    const preview=Object.freeze({source,mode,digest,removed,conflicts:conflicts.length,
      blocked:removed.some(x=>x.protected),added:sum.added,updated:sum.updated});
    this.tickets.set(preview,{expected,state,file,mode,puts,holds,recv,library,sum});
    return preview
  },
  async restore(body,mode,askPassword,pre,opt={}){
    const preview=opt?.preview, ticket=this.tickets.get(preview);
    if(!ticket)throw this.fail("PREVIEW_REQUIRED","اعرض معاينة الاستعادة أولًا.");
    this.tickets.delete(preview);
    const {expected,state,file,puts,holds,recv,library,sum}=ticket;
    if(ticket.mode!==mode||file!==await U.sha256(U.canon(body))||expected!==U.canon(await this.stateForRestore()))throw this.previewError();
    if(preview.blocked)throw this.fail("LINKED_REMOVAL","تغيير جلسات مرتبطة قد يترك صفوفًا نشطة عند المشرف. اختَر الدمج المحجور.");
    const safety=await this.verifiedSnapshot("قبل الاستعادة "+mode,state);
    let failure;
    try{
      await DB.tx([...DATA_STORES,"meta","sync","snapshots"],"readwrite",(S,t)=>{
        this.readSet(S,now=>{
          if(U.canon(now)!==expected){failure=this.previewError();t.abort();return}
          const q=S.snapshots.get(safety.id);
          q.onsuccess=()=>{
            if(U.canon(q.result)!==U.canon(safety)){failure=this.fail("SNAPSHOT_FAILED","لقطة الأمان اتغيرت.");t.abort();return}
            if(mode==="replace")for(const k of ["children","plans","sessions"])S[k].clear();
            for(const [k,r] of puts)S[k].put(r);
            for(const a of holds)S.audit.add(a);
            S.meta.put({key:"syncRecv",v:recv});
            if(library)S.meta.put({key:Library.KEY,v:{v:1,items:library}})
          }
        })
      },"strict")
    }catch(e){throw failure||e}
    sum.safety=safety.id;Store.changes++;
    try{
      Meta.cache.syncRecv=recv;
      if(library)Library.cacheSet(library);
      await Repo.reload();
      Bus.emit({type:"changed",stores:DATA_STORES});
      return sum
    }catch(e){
      throw Object.assign(this.fail("RELOAD_FAILED","اتحفظت البيانات لكن تحديث الفهارس فشل. أعد فتح التطبيق ولا تكرر الاستعادة."),{committed:true,safety:safety.id})
    }
  },
  async restoreSnapshot(id,mode,ask,preview){
    const s=await DB.get("snapshots",id);if(!s)throw new Error("النسخة مش موجودة.");
    return this.restore(s.p,mode,ask,null,{preview})
  }

};

/* ------------------------------------------------------------------ (1.4.0) مكتبة التمارين
   مكتبة AR الأساسية = اللي جاية من التطبيق الأول (للقراءة بس، مش بتتعدّل هنا).
   مكتبة المركز = تمارين المركز بالهدف والأدوات والخطوات والتدرج والاحتياطات، بتتضاف وتتعدّل وتتصنّف ويتدوّر فيها.
   مخزنة في meta بالمفتاح "library" (من غير تغيير رقم قاعدة البيانات، علشان الرجوع لـ 1.2.0 يفضل ممكن).
   الجلسة بتحتفظ بلقطة من التمرين وقت تسجيلها، فتعديل المكتبة بعد كده ما بيغيّرش الجلسات القديمة. */
const Library={
  KEY:"library",FIELDS:["title","cat","goal","tools","steps","progression","precautions"],
  LABELS:{title:"اسم التمرين",cat:"التصنيف",goal:"الهدف من التمرين",tools:"الأدوات",steps:"الخطوات",progression:"التدرج",precautions:"الاحتياطات"},
  all(){const v=Meta.get(this.KEY,null);return v&&Array.isArray(v.items)?v.items:[]},
  live(){return this.all().filter(x=>!x.del)},
  get(id){return this.all().find(x=>x.id===id)||null},
  cats(){return [...new Set(this.live().map(x=>x.cat).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"ar"))},
  clean(x){const o={};this.FIELDS.forEach(k=>o[k]=String(x[k]||"").trim().slice(0,k==="title"||k==="cat"?160:4000));return o},
  async put(items){this.cacheSet(items);await Store.commit({puts:[{store:"meta",rec:{key:this.KEY,v:{v:1,items}}}],skipEpoch:true})},
  cacheSet(items){Meta.cache[this.KEY]={v:1,items}},
  async save(x){const items=this.all().slice(),now=U.now(),c=this.clean(x);if(!c.title)throw new Error("اكتب اسم التمرين.");
    const i=x.id?items.findIndex(y=>y.id===x.id):-1;let out;
    if(i>=0){out=items[i]=Object.assign({},items[i],c,{rev:(items[i].rev||1)+1,upd:now})}
    else{out=Object.assign({id:"cl-"+U.uuid(),createdAt:now,upd:now,rev:1,del:0,basedOn:x.basedOn||null},c);items.push(out)}
    await this.put(items);return out},
  async setDel(id,del){const items=this.all().map(y=>y.id===id?Object.assign({},y,{del:del?1:0,rev:(y.rev||1)+1,upd:U.now()}):y);await this.put(items)},
  /* لقطة التمرين اللي بتتحفظ جوه نشاط الجلسة */
  snap(ref){if(!ref||!ref.library)return null;
    if(ref.library==="center"){const x=this.get(ref.id);if(!x)return null;const o={lib:"center",id:x.id,rev:x.rev||1};this.FIELDS.forEach(k=>{if(x[k])o[k]=x[k]});return o}
    const D=Object.values(Domains.byId).find(d=>d.library&&d.library.id===ref.library),x=D&&D.library.items.find(y=>String(y.id)===String(ref.id));
    return x?{lib:ref.library,id:x.id,title:x.title,cat:(x.tags||[]).join("، ")}:null},
  /* دمج مكتبتين بالمعرّف: المراجعة الأحدث تكسب، واللي موجود هنا بس بيفضل */
  merge(local,incoming){const m=new Map((local||[]).map(x=>[x.id,x]));
    (incoming||[]).forEach(x=>{if(!x||typeof x.id!=="string")return;const c=m.get(x.id);if(!c||(x.rev||0)>(c.rev||0)||((x.rev||0)===(c.rev||0)&&String(x.upd||"")>String(c.upd||"")))m.set(x.id,x)});
    return [...m.values()]}
};

/* ------------------------------------------------------------------ التقدم (مؤشرات مختصرة) */
/* (1.4.0) نوع تنفيذ النشاط — معلومة للأخصائي، والتكرار مش خطأ */
const ACT_MODES=[{v:"continue",t:"استكمال"},{v:"progress",t:"تدرج"},{v:"repeat",t:"تكرار مقصود"},{v:"modify",t:"تعديل"},{v:"move",t:"انتقال"}];
const SessInfo={
  mode(m){const x=ACT_MODES.find(o=>o.v===m);return x?x.t:""},
  /* مصدر الجلسة ومين سجّلها — من غير ما ننسب لجلسة قديمة أخصائي مالوش دليل */
  source(s){const t=s.source&&s.source.type;return t==="ar-assessment-legacy"?"قديمة من التطبيق الأول (مش داخلة في التقدم)":s.conflictOf?"نسخة تعارض (محتاجة مراجعة)":"اتسجلت في التطبيق"+(s.source&&s.source.version?" "+s.source.version:"")},
  by(s){return s.by&&s.by.name?String(s.by.name):""}
};
/* ------------------------------------------------------------------ (1.4.1) هوية الأهداف والأنشطة عبر إصدارات الخطة
   المشكلة (عيب 2 و3): الجلسة بتحفظ معرّف الهدف بس (goalId)، والعرض والتقدم كانوا بيجيبوا معناه من الخطة الحالية. فلو صياغة الهدف
   اتغيرت، أو المعرّف رجع لهدف جديد بعد حذف القديم، السجلات القديمة كانت بتتعرض وتتحسب على المعنى الجديد.
   الحل من غير أي ترحيل للبيانات: إصدارات الخطة محفوظة كلها ومبتتغيرش، وكل جلسة شايلة الإصدار اللي اتسجلت عليه (planRef). فـ:
   - معنى الهدف وقت الجلسة = لقطة الجلسة (من 1.4.1) ← الإصدار اللي اتسجلت عليه ← الخطة الحالية (لو مفيش غيرها).
   - «هوية» ثابتة لكل هدف/نشاط عبر الإصدارات: نفس الصياغة أو نفس التمرين = نفس الهوية حتى لو المعرّف اتغير، ونفس المعرّف في
     الإصدار اللي بعده مباشرة من نفس الخطة = تعديل صياغة، ومعرّف رجع بمعنى تاني بعد ما اختفى = هوية جديدة.
   - حد معروف في بيانات قبل 1.4.1: معرّف اتشال واتضاف لهدف تاني في نفس مرة التعديل ما ينفعش يتفرق عن تعديل صياغة؛ الجلسات القديمة
     بتتعرض بصياغتها وقتها، والتقرير بيقول إن الصياغة اتغيرت. من 1.4.1 المحرر بيدي معرّفات عشوائية والحارس بيمنع إعادة الاستخدام. */
const Ident={
  ix:new Map(),
  T(x){return U.norm(String(x==null?"":x))},
  R(r){return r&&r.id!=null&&r.id!==""?String(r.library||"")+":"+String(r.id):""},
  drop(childId){if(childId)this.ix.delete(childId);else this.ix.clear()},
  get(childId){return this.ix.get(childId)||null},
  /* الفهرس بيتبني من قاعدة البيانات نفسها: بعد أي إصدار خطة جديد أو تفعيل (Repo) وبعد كل تحميل (Repo.reload)، فاللي بيقراه من غير ما يستنى بيلاقيه محدّث */
  async ensure(childId){if(!childId)return null;let vs=[];try{vs=await Repo.planVersions(childId)}catch(e){}const ix=this.build(vs);this.ix.set(childId,ix);return ix},
  async ensureMany(ids){const m=new Map();for(const id of new Set(ids))if(id)m.set(id,await this.ensure(id));return m},
  async loadAll(){const by=new Map();try{for(const r of await DB.getAll("plans")){try{const plan=await Codec.dec(r.p);(by.get(r.childId)||by.set(r.childId,[]).get(r.childId)).push({rec:r,plan})}catch(e){}}}catch(e){return}
    const ix=new Map();by.forEach((vs,id)=>ix.set(id,this.build(vs)));this.ix=ix},
  /* إصدارات اتفعّلت قبل كده بس (الجلسات بتتسجل على الخطة المفعّلة). ملف مستني في «الوارد» ما يقطعش سلسلة تعديلات الخطة المفعّلة */
  lineage(vs){return vs.filter(v=>v&&v.rec&&v.rec.status!=="inbox").sort((a,b)=>(a.rec.localRev||0)-(b.rec.localRev||0))},
  build(vs){
    const list=this.lineage(vs),ix={byRec:new Map(),byPlan:new Map(),keys:new Map(),active:null,n:0};
    const S={g:{prev:new Map(),byT:new Map(),byR:new Map()},a:{prev:new Map(),byT:new Map(),byR:new Map()}};let lastPlan=null;
    list.forEach(v=>{const plan=v.plan||{},same=lastPlan!==null&&lastPlan===plan.id,rev=v.rec.localRev||0;
      ix.byRec.set(v.rec.id,{plan,goals:this.step(ix,S.g,"g",plan.goals||[],same,rev),acts:this.step(ix,S.a,"a",plan.activities||[],same,rev)});
      const bp=ix.byPlan.get(plan.id)||[];bp.push(v.rec.id);ix.byPlan.set(plan.id,bp);if(v.rec.status==="active")ix.active=v.rec.id;lastPlan=plan.id});
    return ix},
  step(ix,S,kind,items,same,rev){
    const txt=x=>this.T(kind==="g"?x.text:x.title),ref=x=>kind==="a"?this.R(x.ref):"",ok=(o,r)=>!r||!o.r||o.r===r,cur=new Map(),taken=new Set();
    const pT=new Map(),pR=new Map();S.prev.forEach(o=>{if(!pT.has(o.t))pT.set(o.t,o.key);if(o.r&&!pR.has(o.r))pR.set(o.r,o.key)});
    /* 1) نفس المعنى (نفس التمرين أو نفس الصياغة) في الإصدار اللي قبله أو في أي إصدار أقدم */
    items.forEach(x=>{const id=String(x.id),t=txt(x),r=ref(x),p=S.prev.get(id);
      const k=p&&p.t===t&&ok(p,r)?p.key:((r&&pR.get(r))||pT.get(t)||(r&&S.byR.get(r))||S.byT.get(t)||null);
      if(k&&!taken.has(k)){cur.set(id,{key:k,t,r});taken.add(k)}});
    /* 2) نفس المعرّف في الإصدار اللي قبله مباشرة ومن نفس الخطة، وصياغته القديمة ما راحتش لعنصر تاني = تعديل صياغة؛ غير كده هوية جديدة */
    items.forEach(x=>{const id=String(x.id);if(cur.has(id))return;const t=txt(x),r=ref(x),p=S.prev.get(id);
      const k=p&&same&&!taken.has(p.key)&&ok(p,r)?p.key:kind+(++ix.n);cur.set(id,{key:k,t,r});taken.add(k)});
    cur.forEach((o,id)=>{const x=items.find(y=>String(y.id)===id)||{},text=String((kind==="g"?x.text:x.title)||""),K=ix.keys.get(o.key)||{kind,texts:[],first:rev};
      K.id=id;K.text=text;K.term=kind==="g"?(x.term==="long"?"long":"short"):"";K.last=rev;if(text&&!K.texts.includes(text))K.texts.push(text);ix.keys.set(o.key,K);
      S.byT.set(o.t,o.key);if(o.r)S.byR.set(o.r,o.key)});
    S.prev=cur;return cur},
  verOf(ix,s){if(!ix||!s||!s.planRef)return null;const pr=String(s.planRef);if(ix.byRec.has(pr))return ix.byRec.get(pr);const l=ix.byPlan.get(pr);return l&&l.length?ix.byRec.get(l[l.length-1]):null},
  activeOf(ix,childId){const ap=Repo.activePlan.get(childId);return ix&&ap?ix.byRec.get(ap.rec.id)||null:null},
  keyOfText(ix,kind,text){if(!ix)return null;const t=this.T(text);let k=null;ix.keys.forEach((K,key)=>{if(K.kind===kind&&K.texts.some(x=>this.T(x)===t))k=key});return k},
  /* الهدف زي ما كان وقت الجلسة: {id,text,term,key,src}. a = النشاط (عشان لقطته)، أو null لأهداف الجلسة نفسها */
  goal(s,gid,a,ix){if(gid==null||gid==="")return null;gid=String(gid);ix=ix||this.get(s.childId);
    const snap=a&&a.goal&&String(a.goal.id)===gid?a.goal:(!a?(s.goalsAt||[]).find(g=>g&&String(g.id)===gid):null),v=this.verOf(ix,s),o=v&&v.goals.get(gid);
    if(snap)return {id:gid,text:String(snap.text||""),term:snap.term==="long"?"long":"short",key:o&&o.t===this.T(snap.text)?o.key:(this.keyOfText(ix,"g",snap.text)||"snap:"+this.T(snap.text)),src:"snapshot"};
    if(o){const g=(v.plan.goals||[]).find(x=>String(x.id)===gid)||{};return {id:gid,text:String(g.text||""),term:g.term==="long"?"long":"short",key:o.key,src:"version"}}
    const ap=Repo.activePlan.get(s.childId),g=ap&&(ap.plan.goals||[]).find(x=>String(x.id)===gid);
    if(g){const e=this.activeOf(ix,s.childId),co=e&&e.goals.get(gid);return {id:gid,text:String(g.text||""),term:g.term==="long"?"long":"short",key:co?co.key:"cur:"+gid,src:"current"}}
    return {id:gid,text:"",term:"",key:"unk:"+gid,src:"unknown"}},
  /* النشاط زي ما كان وقت الجلسة: الهوية والتمرين (ref) من الإصدار اللي اتسجلت عليه. الجلسة شايلة اسم النشاط وقتها دايمًا */
  act(s,a,ix){ix=ix||this.get(s.childId);const id=a&&a.activityId!=null?String(a.activityId):"",v=this.verOf(ix,s),o=id&&v&&v.acts.get(id);
    if(o){const x=(v.plan.activities||[]).find(y=>String(y.id)===id)||{};return {id,key:o.key,ref:x.ref||null,src:"version"}}
    const e=this.activeOf(ix,s.childId),co=id&&e&&e.acts.get(id);
    if(co&&co.t===this.T(a.title)){const ap=Repo.activePlan.get(s.childId),x=(ap.plan.activities||[]).find(y=>String(y.id)===id)||{};return {id,key:co.key,ref:x.ref||null,src:"current"}}
    const k=this.keyOfText(ix,"a",a&&a.title);return {id,key:k||"t:"+this.T(a&&a.title),ref:null,src:k?"title":"unknown"}},
  /* الهدف في الخطة الحالية لنفس الهوية (لو لسه موجود) — للعرض: «صياغته الحالية» */
  current(s,key,ix){ix=ix||this.get(s.childId);const e=this.activeOf(ix,s.childId);if(!e||!key)return null;let id=null;e.goals.forEach((o,gid)=>{if(o.key===key)id=gid});
    return id?(e.plan.goals||[]).find(g=>String(g.id)===id)||null:null},
  /* (1.4.1) حارس المعرّفات قبل حفظ إصدار جديد (Repo.addPlanVersion) بنفس قواعد الهوية:
     1) معنى موجود قبل كده (نفس التمرين أو نفس الصياغة) بمعرّف تاني ← ياخد المعرّف القديم (ملف جديد رقّم الأهداف من الأول)
     2) المعرّف نفسه كان بمعنى تاني قبل كده ← معرّف جديد، إلا لو ده تعديل صياغة (نفس المعرّف في الإصدار اللي قبله مباشرة ومن نفس
        الخطة، وصياغته القديمة ما راحتش لعنصر تاني)
     الربط بين الأنشطة والأهداف والمراحل بيتعدل بنفس الخريطة، وبصمة الملف (contentHash) بتفضل زي ما هي. */
  guard(vs,plan){
    const list=this.lineage(vs);if(!list.length||!plan)return {changed:false,plan};
    /* «الإصدار اللي قبله» = الخطة المفعّلة دلوقتي (منها المحرر بيبدأ)، مش آخر رقم محفوظ (ممكن يكون ملف في الوارد أو خطة تانية) */
    const act=list.filter(v=>v.rec.status==="active").pop(),last=(act||list[list.length-1]).plan||{},out=JSON.parse(JSON.stringify(plan)),same=last.id===out.id,maps={goals:{},activities:{}};
    const fresh=k=>(k==="goals"?"g-":"a-")+U.uuid().replace(/-/g,"").slice(0,8);
    ["goals","activities"].forEach(key=>{const items=out[key]||[];if(!items.length)return;
      const txt=x=>this.T(key==="goals"?x.text:x.title),ref=x=>key==="activities"?this.R(x.ref):"",ok=(h,r)=>!r||!h.r||h.r===r;
      const idM=new Map(),tI=new Map(),rI=new Map();list.forEach(v=>((v.plan||{})[key]||[]).forEach(x=>{const id=String(x.id),t=txt(x),r=ref(x);idM.set(id,{t,r});tI.set(t,id);if(r)rI.set(r,id)}));
      const prev=new Map((last[key]||[]).map(x=>[String(x.id),{t:txt(x),r:ref(x)}])),used=new Set(),fin=items.map(()=>null);
      items.forEach((x,i)=>{const id=String(x.id),t=txt(x),r=ref(x),h=idM.get(id);
        if(h&&h.t===t&&ok(h,r)){if(!used.has(id)){fin[i]=id;used.add(id)}return}
        const old=(r&&rI.get(r))||tI.get(t);
        if(old&&!used.has(old)&&!items.some((y,j)=>j!==i&&String(y.id)===old&&txt(y)===idM.get(old).t)){fin[i]=old;used.add(old)}});
      items.forEach((x,i)=>{if(fin[i])return;const id=String(x.id),r=ref(x),h=idM.get(id),p=prev.get(id);
        if(!used.has(id)&&(!h||(p&&same&&ok(p,r)))){fin[i]=id;used.add(id);return}
        let n=fresh(key);while(used.has(n)||idM.has(n))n=fresh(key);fin[i]=n;used.add(n)});
      items.forEach((x,i)=>{const id=String(x.id);if(fin[i]!==id){maps[key][id]=fin[i];x.id=fin[i]}})});
    const gm=maps.goals,am=maps.activities;if(!Object.keys(gm).length&&!Object.keys(am).length)return {changed:false,plan};
    (out.activities||[]).forEach(a=>{if(Array.isArray(a.goalIds))a.goalIds=a.goalIds.map(g=>gm[String(g)]||g)});
    (out.phases||[]).forEach(ph=>{if(Array.isArray(ph.activityIds))ph.activityIds=ph.activityIds.map(x=>am[String(x)]||x)});
    out.idMap={goals:gm,activities:am,at:U.now()};
    return {changed:true,plan:out,note:"معرّفات اتعدّلت علشان كل معرّف يفضل بمعنى واحد: "+Object.entries(gm).concat(Object.entries(am)).map(([a,b])=>a+" ← "+b).join("، ")}}
};

const Progress={
  /* (1.4.0) التقدم:
     - تقدم كل هدف بيتحسب من استجابات الأنشطة المربوطة بالهدف ده بس (activity.goalId)، مش من متوسط كل أنشطة الجلسة.
     - الجلسات القديمة من التطبيق الأول ونسخ التعارض ما بتدخلش في التقدم، وبتتعد في «جودة البيانات».
     - النشاط من غير هدف ما بيتحسبش لأي هدف. والتكرار مش خطأ: نوع التنفيذ (استكمال، تدرج، تكرار مقصود، تعديل، انتقال) معلومة بس.
     - مفيش اتجاه (تحسن أو تراجع) من غير بيانات كافية: MIN_TREND جلسات فيها بيانات للهدف في كل نص من الفترة،
       ومفيش متوسط للهدف من غير MIN_AVG جلسات. */
  MIN_AVG:2,MIN_TREND:3,
  avg(arr){const v=arr.filter(x=>typeof x==="number");return v.length?v.reduce((a,b)=>a+b,0)/v.length:null},
  sessionAvg(s){return this.avg((s.activities||[]).map(a=>a.response))},
  pct(v,max){return v==null?null:Math.round(v/max*100)},
  counts(s){return !(s.source&&s.source.type==="ar-assessment-legacy")&&!s.conflictOf},
  goalVal(s,gid){return this.avg((s.activities||[]).filter(a=>a.goalId===gid).map(a=>a.response))},
  /* متوسط وصفي لكل الاستجابات (بيخلط أهداف مختلفة، فمش مقياس تقدم) — من الجلسات اللي بتتحسب بس */
  meanOf(sessions){return this.avg(sessions.filter(s=>s.attendance==="present"&&this.counts(s)).map(s=>this.sessionAvg(s)))},
  /* (1.4.0) الالتزام بالخطة: وصف لمطابقة الجلسات للخطة (مش حكم على الأخصائي أو الطفل) */
  adherence(sessions,plan,from,to,ixIn){const pres=sessions.filter(s=>s.attendance==="present"&&this.counts(s)),today=U.today();
    const cid=(plan&&plan.child&&plan.child.id)||((sessions.find(s=>s&&s.childId)||{}).childId)||null,ix=ixIn===undefined?(cid?Ident.get(cid):null):ixIn;
    const ap=ix&&cid?Repo.activePlan.get(cid):null,ent=ix&&ap&&ap.plan===plan?ix.byRec.get(ap.rec.id):null;
    /* (1.4.1) نشاط في جلسة قديمة بيتحسب «من الخطة» بس لو هو نفس نشاط الخطة الحالية (نفس الهوية)، مش لو معرّفه اتستخدم تاني */
    const aKey=new Map(ent?[...ent.acts].map(([id,o])=>[o.key,id]):[]),idOf=(s,a)=>{if(!ent)return a.activityId;const r=Ident.act(s,a,ix);return aKey.get(r.key)||null};
    const spw=plan&&plan.schedule&&+plan.schedule.sessionsPerWeek||0,d0=from||(pres.length?pres.map(s=>s.date).sort()[0]:""),d1=!to||to>today?today:to;
    const days=d0&&d1>=d0?Math.round((Date.parse(d1+"T00:00:00Z")-Date.parse(d0+"T00:00:00Z"))/864e5)+1:0,planned=spw&&days?Math.round(spw*days/7):null;
    const pIds=new Set((plan&&plan.activities||[]).map(a=>a.id));let fromPlan=0,other=0;const done=new Set();
    pres.forEach(s=>(s.activities||[]).forEach(a=>{const id=a.activityId?idOf(s,a):null;if(id&&pIds.has(id)){fromPlan++;done.add(id)}else other++}));
    const cur=plan?UTP.currentPhase(plan):null,phaseActs=plan?UTP.phaseActivities(plan,cur):[];
    return {present:pres.length,planned,spw,days,fromPlan,other,phase:cur?cur.title:"",phaseTotal:phaseActs.length,phaseCovered:phaseActs.filter(a=>done.has(a.id)).length,
      phaseMissing:phaseActs.filter(a=>!done.has(a.id)).map(a=>a.title)}},
  /* تغيّر هدف واحد بين فترتين: بس لما كل فترة فيها MIN_TREND جلسات فيها بيانات للهدف */
  delta(a,b){return a&&b&&a.count>=this.MIN_TREND&&b.count>=this.MIN_TREND&&a.mean!=null&&b.mean!=null?b.mean-a.mean:null},
  quality(sessions){const pres=sessions.filter(s=>s.attendance==="present"),use=pres.filter(s=>this.counts(s));
    return {legacy:pres.filter(s=>s.source&&s.source.type==="ar-assessment-legacy").length,conflicts:sessions.filter(s=>s.conflictOf).length,
      unlinkedSessions:use.filter(s=>(s.activities||[]).some(a=>!a.goalId)).length,unlinkedActs:use.reduce((n,s)=>n+(s.activities||[]).filter(a=>!a.goalId).length,0),
      noResponse:use.reduce((n,s)=>n+(s.activities||[]).filter(a=>typeof a.response!=="number").length,0),noActivities:use.filter(s=>!(s.activities||[]).length).length}},
  summary(sessions,plan,ixIn){
    const D=Domains.of(plan),max=D.response.length-1,pres=sessions.filter(s=>s.attendance==="present"),abs=sessions.filter(s=>s.attendance!=="present");
    const chrono=pres.filter(s=>this.counts(s)).sort((a,b)=>(a.date+(a.time||"")).localeCompare(b.date+(b.time||"")));
    const lv=chrono.map(s=>this.sessionAvg(s)).filter(v=>v!=null),last5=lv.slice(-5),prev5=lv.slice(-10,-5);
    const a1=last5.length?this.avg(last5):null,a0=prev5.length?this.avg(prev5):null,enoughAll=last5.length>=this.MIN_TREND&&prev5.length>=this.MIN_TREND;
    /* (1.4.1) لو هوية الأهداف متحمّلة (Ident.ensure): كل استجابة بتتحسب للهدف اللي كان مقصود وقت الجلسة، مش لأي هدف شايل نفس المعرّف دلوقتي.
       الأهداف اللي اتشالت أو اتبدلت بتظهر في «earlier» بصياغتها. من غير الهوية: نفس حساب 1.4.0 بالظبط */
    const cid=(plan&&plan.child&&plan.child.id)||((sessions.find(s=>s&&s.childId)||{}).childId)||null,ix0=ixIn===undefined?(cid?Ident.get(cid):null):ixIn;
    const ap=ix0&&cid?Repo.activePlan.get(cid):null,ent=ix0?((ap&&ap.plan===plan&&ix0.byRec.get(ap.rec.id))||(plan&&ix0.byRec.get(plan.id+"@"+plan.localRev))||null):null;
    const ix=ix0&&(ent||!plan)?ix0:null; /* هوية قديمة مش شايفة الخطة دي (اتحمّلت قبل آخر إصدار) = نرجع لحساب 1.4.0 بدل أرقام غلط */
    const SK=new Map();if(ix)chrono.forEach(s=>SK.set(s,{acts:(s.activities||[]).map(a=>a.goalId==null||a.goalId===""?null:Ident.goal(s,a.goalId,a,ix)),goals:(s.goals||[]).map(g=>Ident.goal(s,g,null,ix))}));
    const keyOf=g=>{if(!ix)return null;const o=ent&&ent.goals.get(String(g.id));return o?o.key:"cur:"+g.id};
    const val=(s,g,k)=>ix?this.avg((s.activities||[]).filter((a,i)=>{const r=SK.get(s).acts[i];return r&&r.key===k}).map(a=>a.response)):this.goalVal(s,g.id);
    const hit=(s,g,k)=>ix?(SK.get(s).goals.some(r=>r&&r.key===k)||SK.get(s).acts.some(r=>r&&r.key===k)):((s.goals||[]).includes(g.id)||(s.activities||[]).some(a=>a.goalId===g.id));
    const one=(g,kk)=>{const k=kk!==undefined?kk:keyOf(g),pts=chrono.map(s=>({date:s.date,v:val(s,g,k)})).filter(x=>x.v!=null);
      const worked=chrono.filter(s=>hit(s,g,k)).length;
      const half=Math.floor(pts.length/2),A=pts.slice(0,half),B=pts.slice(half),enough=A.length>=this.MIN_TREND&&B.length>=this.MIN_TREND;
      const first=enough?this.avg(A.map(x=>x.v)):null,second=enough?this.avg(B.map(x=>x.v)):null;
      const mean=pts.length?this.avg(pts.map(x=>x.v)):null,K=ix&&k?ix.keys.get(k):null;
      return {goal:g,key:k,wording:K?K.texts.slice():[],count:pts.length,worked,mean,avg:pts.length>=this.MIN_AVG?mean:null,first,second,trend:enough?second-first:null,
        insufficient:!enough,last:pts.length?pts[pts.length-1].date:""}};
    const goals=(plan&&plan.goals||[]).map(g=>one(g));
    const curK=new Set(goals.map(x=>x.key)),old=new Map();
    if(ix)chrono.forEach(s=>SK.get(s).acts.concat(SK.get(s).goals).forEach(r=>{if(r&&!curK.has(r.key)&&!old.has(r.key))old.set(r.key,r)}));
    const earlier=[...old.values()].map(r=>{const K=ix.keys.get(r.key),g={id:r.id,text:(K&&K.text)||r.text||"",term:(K&&K.term)||r.term||"short",earlier:true};
      const o=one(g,r.key);return Object.assign(o,{key:r.key,wording:K?K.texts.slice():[r.text].filter(Boolean)})}).filter(x=>x.count||x.worked);
    earlier.forEach(x=>{x.goal.key=x.key});
    const acts={};chrono.forEach(s=>(s.activities||[]).forEach(a=>{const k=ix?Ident.act(s,a,ix).key:(a.activityId||a.title);const o=acts[k]||(acts[k]={title:a.title,n:0,vals:[]});o.n++;if(typeof a.response==="number")o.vals.push(a.response)}));
    return {max,total:sessions.length,present:pres.length,absent:abs.length,attendance:sessions.length?Math.round(pres.length/sessions.length*100):null,counted:chrono.length,
      recentAvg:a1,prevAvg:a0,trend:enoughAll?a1-a0:null,overallInsufficient:!enoughAll,goals,earlier,
      last:pres.reduce((m,s)=>s.date>m?s.date:m,""), /* آخر جلسة حضور فعلًا (أي مصدر) — زي 1.3.2؛ التقدم نفسه من الجلسات اللي بتتحسب بس */
      lastCounted:chrono.length?chrono[chrono.length-1].date:"",
      goalsData:goals.filter(g=>g.count).length,goalsTrend:goals.filter(g=>!g.insufficient).length,
      activities:Object.values(acts).map(o=>({title:o.title,n:o.n,avg:this.avg(o.vals)})).sort((a,b)=>b.n-a.n),quality:Object.assign(this.quality(sessions),{earlierGoals:earlier.length})}
  }
};

/* ------------------------------------------------------------------ الحماية بكلمة سر (اختيارية)
   التفعيل/التغيير/الإلغاء = إعادة ترميز كل السجلات (الأطفال، الخطط، الجلسات، المسودات، سجل التعديلات، اللقطات الداخلية)
   في معاملة واحدة: يا كله يتكتب يا ولا حاجة. قبلها بنتأكد إن مفيش تبويب كتب حاجة أثناء التحضير (بصمة السجلات). */
const Sec={
  locked:false,STORES:["children","plans","sessions","drafts","audit","snapshots"],
  epochOf:m=>(m&&m.v&&m.v.epoch)||0,
  state(){return Meta.get("crypto",null)||{enabled:false,epoch:0}},
  load(){const c=this.state();Codec.epoch=c.epoch||0;Codec.enabled=!!c.enabled;Codec.salt=c.enabled?c.salt:null;if(!c.enabled)Codec.pass=null;return c},
  async unlock(pass){const c=this.state();if(!c.enabled)return true;
    try{const o=await Codec.decWith(c.check,pass);if(o&&o.ok==="ar-session-tracker"){Codec.enabled=true;Codec.pass=pass;Codec.salt=c.salt;Codec.epoch=c.epoch||0;this.locked=false;return true}}catch(e){}
    return false},
  lock(){if(!Codec.enabled)return false;Codec.pass=null;Codec.cache.clear();Repo.children.clear();Repo.activePlan.clear();this.locked=true;return true},
  fp:(n,rows)=>rows.map(r=>String(n==="drafts"?r.key:r.id)+"|"+(r.rev||"")+"|"+(r.upd||r.at||"")).join(","),
  async migrate(next){
    /* next = {enabled:true, pass} أو {enabled:false} */
    const salt=next.enabled?Codec.newSalt():null,skipped={n:0};
    const dec=async v=>{if(typeof v!=="string")return v;try{return await Codec.decWith(v,Codec.pass)}catch(e){skipped.n++;return {__undecodable:v}}};
    const enc=async o=>{if(o&&o.__undecodable)return o.__undecodable;return next.enabled?Codec.encWith(o,next.pass,salt):o};
    const conv=async v=>v==null?v:enc(await dec(v));
    for(let attempt=0;attempt<3;attempt++){
      const raw={};await DB.tx(this.STORES,"readonly",S=>{this.STORES.forEach(n=>{const r=S[n].getAll();r.onsuccess=()=>raw[n]=r.result})});
      const fps={};this.STORES.forEach(n=>fps[n]=this.fp(n,raw[n]));skipped.n=0;
      const out={};
      for(const n of ["children","plans","sessions","drafts"]){out[n]=[];for(const r of raw[n])out[n].push(Object.assign({},r,{p:await conv(r.p)}))}
      out.audit=[];for(const r of raw.audit){if(!r.p){out.audit.push(r);continue}out.audit.push(Object.assign({},r,{p:Object.assign({},r.p,{before:r.p.before?await conv(r.p.before):r.p.before,after:r.p.after?await conv(r.p.after):r.p.after})}))}
      out.snapshots=[];for(const sn of raw.snapshots){const b=JSON.parse(JSON.stringify(sn.p||{}));const d=b.data||{};
        for(const n of ["children","plans","sessions"])for(const r of d[n]||[])r.p=await conv(r.p);
        for(const r of d.audit||[])if(r.p){r.p.before=r.p.before?await conv(r.p.before):r.p.before;r.p.after=r.p.after?await conv(r.p.after):r.p.after}
        out.snapshots.push(Object.assign({},sn,{p:b}))}
      const v={enabled:!!next.enabled,salt,check:next.enabled?await Codec.encWith({ok:"ar-session-tracker"},next.pass,salt):null,epoch:(Codec.epoch||0)+1,changedAt:U.now(),kind:next.enabled?(next.kind==="pin"?"pin":"pass"):""};
      let conflict=false;
      try{await DB.tx(this.STORES.concat("meta"),"readwrite",(S,t)=>{let pending=this.STORES.length+1;const now={};let ep=null;
        const done=()=>{if(--pending)return;
          if(ep!==(Codec.epoch||0)||this.STORES.some(n=>this.fp(n,now[n])!==fps[n])){conflict=true;try{t.abort()}catch(_){}return}
          this.STORES.forEach(n=>out[n].forEach(r=>S[n].put(r)));S.meta.put({key:"crypto",v})};
        this.STORES.forEach(n=>{const r=S[n].getAll();r.onsuccess=()=>{now[n]=r.result;done()}});
        const m=S.meta.get("crypto");m.onsuccess=()=>{ep=this.epochOf(m.result);done()};
      },"strict")}catch(e){if(conflict)continue;throw e}
      /* تحقق: القيم المكتوبة مطابقة حرفياً، وعينة من كل نوع بتتفك بالمفتاح الجديد */
      for(const n of ["children","plans","sessions"]){const back=await DB.getAll(n);const want=new Map(out[n].map(r=>[r.id,U.canon(r)]));
        if(back.some(r=>want.get(r.id)!==U.canon(r)))throw new Error("VERIFY_FAILED:"+n);
        const smp=back.find(r=>typeof r.p==="string");if(smp&&next.enabled)await Codec.decWith(smp.p,next.pass)}
      Codec.enabled=!!next.enabled;Codec.pass=next.enabled?next.pass:null;Codec.salt=salt;Codec.epoch=v.epoch;Codec.cache.clear();Meta.cache.crypto=v;this.locked=false;
      try{localStorage.removeItem("arst_draft_mirror")}catch(e){}
      Store.changes++;Bus.emit({type:"crypto",epoch:v.epoch});
      return {ok:true,skipped:skipped.n,counts:Object.fromEntries(this.STORES.map(n=>[n,out[n].length]))};
    }
    throw new Error("CONFLICT: بيانات اتغيرت أثناء العملية — جرّب تاني بعد قفل التبويبات التانية.");
  }
};

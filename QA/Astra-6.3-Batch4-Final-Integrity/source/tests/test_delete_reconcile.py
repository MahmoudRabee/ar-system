"""P0 deletion contract, Chrome IndexedDB and the repo's local Apps Script emulator only."""
import sys
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from observe_sync import observe

SCENARIO = """async ([code,mode])=>{
 const {Repo:R,DB,Sync:S,Meta:M,U}=ARST;
 S.kick=()=>{};
 const info=S.decode(code);
 await S.pair(info);
 let lost=false,writes=0,pings=0,stale=false;
 const id='p0-001',childId='ar:fake:001';
 S.transport={...S.transport,post:async(_,body)=>{
   const reply=await window.mockPost(body);
   if(body.kind==='ping'){
     pings++;
     if(mode==='concurrent'&&stale){
       const row=await DB.get('sessions',id);
       row.p.notes='concurrent';
       await DB.tx(['sessions'],'readwrite',s=>s.sessions.put(row))
     }
   }
   if(body.sessions.some(x=>x.del)){
     writes++;
     if(mode==='lost'&&!lost){lost=true;throw Error('synthetic dropped response')}
   }
   return reply
 }};
 await R.saveChild({id:childId,name:'وهمي'},{isNew:true});
 await R.saveSession({id,childId,nonce:'unique',date:U.today(),activities:[],notes:'وهمي'},{isNew:true});
 await S.run(true);
 const before=await mockPost(null);
 if(before.active!==1)throw Error('initial delivery');
 if(mode==='unlink-first')await S.unpair();
 await R.setDeleted('sessions',id,true,'session');
 if(mode==='unlink-first')await S.pair({...info,url:info.url+'changed'});
 if(['relink','different','stale-tab'].includes(mode)){
   if(mode==='stale-tab'){
     const cfg=S.cfg();
     await DB.tx(['meta'],'readwrite',s=>s.meta.put({key:'sync',v:{...cfg,url:info.url+'changed'}}))
   }else{
     await S.unpair();
     await S.pair(mode==='different'?{...info,url:info.url+'changed'}:info)
   }
 }
 await S.run(true);
 const mid=await mockPost(null);
 if(mode==='lost')await S.run(true);
 if(mode==='remote-edit'){
   const payload={...await S.payload(id),rev:3,del:0,notes:'other device'};
   const body=await S.body('sessions',[payload]);
   body.device.id='device-B';
   const attempted=await mockPost(body);
   if(attempted.acks[0]?.status!=="conflict")throw Error("late overwrite not rejected")
 }
 if(mode==='changed-content'){
   const row=await DB.get('sessions',id);
   row.p.notes='different';
   await DB.tx(['sessions'],'readwrite',s=>s.sessions.put(row))
 }
 if(mode==='old-receipt'){
   const ack=await DB.get('sync',id);
   ack.deleteAck.digest='different';
   await S.record([ack])
 }
 if(mode==='offline')S.transport.post=async()=>{throw Error('offline')};
 const startPings=pings;
 stale=true;
 let error='';
 try{await R.purge('sessions',id,'session')}catch(e){error=e.code||e.message}
 const kept=!!await DB.get('sessions',id);
 const after=await mockPost(null);
 const log=(await DB.getAll('audit')).filter(a=>a.entityId===id).map(a=>a.action);
 return {mode,log,before,mid,after,kept,writes,lost,pings:pings-startPings,error};
}"""


def main():
    app=Path(sys.argv[1]).read_bytes()
    print(json.dumps({'app':hashlib.sha256(app).hexdigest(),
                      'gas':hashlib.sha256(Path('App3/apps-script-c3/Code.gs').read_bytes()).hexdigest()}))
    failures=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        for mode in ('lost','remote-edit','relink','different','stale-tab','changed-content','offline','concurrent','old-receipt','unlink-first'):
            r=observe(browser,app,mode,SCENARIO)
            held=mode not in ('lost','relink','remote-edit')
            active=int(mode in ('different','stale-tab','unlink-first'))
            ok=(r['after']==dict(rows=1,active=active) and r['kept']==held
                and r['error']==('DELETE_NOT_CONFIRMED' if held else '')
                and (mode!='lost' or (r['lost'] and r['mid']['active']==0))
                and (held or r['pings']>=1)
                and ('delete-pending' if held else 'purge') in r['log'])
            print(json.dumps(dict(actual=r,expected=dict(held=held,active=active,rows=1),ok=ok)),flush=True)
            if not ok:
                failures.append(mode)
        browser.close()
    if failures:
        sys.exit(str(failures))


if __name__=='__main__':
    main()

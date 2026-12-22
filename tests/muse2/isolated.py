"""Only synthetic state in disposable CI profiles. Fail closed on any mismatch."""
from paths import *
import subprocess
import tempfile
from observe_sync import NODE


def gate(key, ok):
    print("PASS" if ok else "STOP", key, flush=True)
    if not ok:
        raise AssertionError(key)


def records(x):
    return {k:x["data"][k] for k in ("children","sessions","plans")}


def rotation(browser):
    p=fresh(browser)
    seed(p)
    backup(p)
    early=records(body(p))
    with p.expect_download() as d:
        p.locator('[data-a="downloadBackup"]').first.click()
    with tempfile.TemporaryDirectory() as out:
        external=Path(out)/"synthetic.arbak"
        d.value.save_as(external)
        raw=external.read_bytes()
        gate("external.copy", raw==d.value.path().read_bytes() and records(json.loads(raw))==early)
        print("EXPORT_SHA256",hashlib.sha256(raw).hexdigest(),flush=True)
        saved={}
        for i in range(18):
            if i:
                edit(p,"synthetic rotation "+str(i))
            before=records(body(p))
            key=p.evaluate("i=>ARST.Backup.snapshot('synthetic-'+i)",i)
            gate("snapshot.write."+str(i),key and key not in saved)
            saved[key]=before
            snaps=p.evaluate("ARST.Backup.snapshots()")
            expected=list(saved)[-15:][::-1]
            gate("snapshot.window."+str(i),[s["id"] for s in snaps]==expected and
                 all(records(s["p"])==saved[s["id"]] for s in snaps) and records(body(p))==before)
        p.reload()
        backup(p)
        oldest=expected[-1]
        gate("rotation.evicted",len(expected)==15 and list(saved)[0] not in expected)
        p.locator(f'[data-a="snapRestore"][data-id="{oldest}"]').click()
        replace(p)
        gate("rotation.oldest-restored",records(body(p))==saved[oldest])
        q=fresh(browser)
        backup(q)
        merge(q,json.loads(external.read_bytes()))
        gate("rotation.external-restored",records(body(q))==early and raw==external.read_bytes())


def pair(browser):
    lab=NODE[:NODE.index("console.log")] + """
console.log(JSON.stringify(['SynthA','SynthB'].map(specialist=>
 ctx.createPairing({specialist,centerId:'nextstep'}).code)));
""" + NODE[NODE.index("require('readline')"):].replace("rows:rows.length,", "data:rows,headers:sheetDump(ctx)['الجلسات'][0],history:(sheetDump(ctx)['تاريخ المراجعات']||[]).slice(1),rows:rows.length,")
    with subprocess.Popen(["node","-e",lab],stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,encoding="utf8") as proc:
        try:
            codes=json.loads(proc.stdout.readline())
            def post(data):
                proc.stdin.write(json.dumps(data)+"\n")
                proc.stdin.flush()
                return json.loads(proc.stdout.readline())
            def install(p,code):
                p.wait_for_function("()=>window.ARST?.Sync.ready && document.querySelector('#view')?.textContent.trim()")
                p.evaluate("""async code=>{
                  const S=ARST.Sync;
                  clearTimeout(S.timer); S.kick=()=>{};
                  window.log=[];window.faults=0;window.off=false;
                  S.transport.post=async(_,b)=>{
                    if(window.off){window.faults++;throw Error('offline')}
                    if(window.gate && b.sessions?.length)
                      await new Promise(resolve=>window.release=resolve);
                    const r=await mockPost(b);
                    if(b.sessions?.length){
                      window.lastBody=b;
                      window.log.push(...r.acks.map(a=>a.status))
                    }
                    return r
                  };
                  if(code)await S.pair(S.decode(code))
                }""",code)
            errors=[]
            pages=[fresh(browser,errors),fresh(browser,errors)]
            for p,code,tag in zip(pages,codes,"AB"):
                p.expose_function("mockPost",post)
                install(p,code)
                p.evaluate("""async tag=>{
                  const {Repo:R,U}=ARST,childId='synthetic-child-'+tag;
                  await R.saveChild({id:childId,name:'Synthetic '+tag},{isNew:true});
                  await R.saveSession({id:'m2-'+tag,childId,date:U.today(),
                    nonce:'nonce-'+tag,source:{type:'app'},attendance:'present',
                    notes:'note-'+tag,activities:[]},{isNew:true})
                }""",tag)
            a,b=pages
            b.evaluate("async()=>{window.off=true;await ARST.Sync.run(true)}")
            gate("pair.offline", b.evaluate("faults>0 && !ARST.Sync.allDelivered()") and post(None)["rows"]==0)
            b.reload()
            install(b,None)
            gate("pair.reload",len(live(b))==1 and live(b)[0]["p"]["notes"]=="note-B")
            def overlap():
                for p in pages:
                    p.evaluate("()=>{window.release=null;window.gate=true;window.job=ARST.Sync.run(true)}")
                for p in pages:
                    p.wait_for_function("()=>typeof window.release==='function'")
                for p in pages:
                    p.evaluate("()=>{window.gate=false;window.release()}")
                for p in pages:
                    p.evaluate("()=>window.job")
            overlap()
            gate("pair.devices",a.evaluate("lastBody.device.id")!=b.evaluate("lastBody.device.id"))
            for p,tag in zip(pages,"AB"):
                gate("pair.delivered."+tag,p.evaluate("ARST.Sync.allDelivered() && log.includes('inserted')"))
                retry=post(p.evaluate("lastBody"))["acks"][0]
                if tag=="A":
                    stale=p.evaluate("lastBody.sessions[0]")
                    stale.update(base=retry["version"],rev=9,notes="synthetic stale")
                gate("pair.retry."+tag,retry["status"]=="same" and retry["match"])
                p.evaluate("""async tag=>{
                  const R=ARST.Repo,s=await R.session('m2-'+tag)
                  await R.saveSession({...s,notes:'updated-'+tag},{expectRev:s._rev})
                }""",tag)
            overlap()
            remote=post(None)
            gate("pair.dedup",remote["active"]==remote["rows"]==2)
            for p,tag in zip(pages,"AB"):
                gate("pair.sequence."+tag,p.evaluate("log.join(',')==='inserted,updated' && ARST.Sync.allDelivered()") and live(p)[0]["rev"]==2)
                gate("pair.author-child."+tag,any(all(v in row for v in
                    ("m2-"+tag,"updated-"+tag,"Synth"+tag,"synthetic-child-"+tag)) for row in remote["data"]))
            def toggle(flag):
                a.evaluate("flag=>ARST.Repo.setDeleted('sessions','m2-A',flag,'session')",flag)
                a.evaluate("ARST.Sync.run(true)")
                r=post(None)
                print("TOGGLE",flag,r["rows"],r["active"],live(a)[0]["rev"],a.evaluate("({ack:log,state:ARST.Sync.state().k,running:ARST.Sync.running,delivered:ARST.Sync.allDelivered()})"),flush=True)
                gate("pair.delete" if flag else "pair.undo",r["rows"]==2 and r["active"]==(1 if flag else 2) and
                     any("m2-B" in row and "updated-B" in row and "نشطة" in row for row in r["data"]) and
                     live(a)[0]["rev"]==(3 if flag else 4) and a.evaluate("ARST.Sync.allDelivered()"))
            def indexed(response,key="data"):
                return [dict(zip(response["headers"],row)) for row in response[key]]
            def row(response,tag):
                matches=[r for r in indexed(response) if r["معرف الجلسة"]=="m2-"+tag]
                gate("pair.unique."+tag,len(matches)==1)
                return matches[0]
            for p,tag in zip(pages,"AB"):
                current=row(remote,tag)
                gate("pair.columns."+tag,all(current[k]==v for k,v in {
                     "معرف الطفل":"synthetic-child-"+tag,"ملاحظة الجلسة":"updated-"+tag,
                     "الأخصائي":"Synth"+tag,"الجهاز":p.evaluate("lastBody.device.id")[:40],
                     "الإصدار":2,"الحالة":"نشطة"}.items()))
            gate("pair.base-control",bool(stale["base"]) and a.evaluate("!!lastBody.requireDestination && lastBody.requireDestination.length>0") and
                 a.evaluate("lastBody.sessions[0].base")==stale["base"])
            late=b.evaluate("""async old=>{
                const S=ARST.Sync, msg=await S.body('sessions',[old])
                msg.requireDestination=lastBody.requireDestination
                const res=await mockPost(msg)
                return res.acks[0].status
            }""",stale)
            gate("pair.stale-refused",late=="conflict" and post(None)==remote)
            control=a.evaluate("""async old=>{
                const msg=structuredClone(lastBody)
                msg.sessions=[old]
                return (await mockPost(msg)).acks[0].status
            }""",stale)
            gate("pair.stale-same-device",control=="conflict" and post(None)==remote)
            # Device B reverses its own soft delete before dispatch.
            b.evaluate("""async()=>{
                const R=ARST.Repo
                await R.setDeleted('sessions','m2-B',true,'session')
                await R.setDeleted('sessions','m2-B',false,'session')
                await ARST.Sync.run(true)
            }""")
            gate("pair.early-undo",live(b)[0]["rev"]==4 and not live(b)[0]["del"] and
                 b.evaluate("ARST.Sync.allDelivered()") and post(None)["active"]==2)
            reverted=row(post(None),"B")
            gate("pair.undo-remote",reverted["الإصدار"]==4 and reverted["الحالة"]=="نشطة" and
                 reverted["ملاحظة الجلسة"]=="updated-B" and b.evaluate("log.at(-1)==='updated'"))
            toggle(True)
            if sys.argv[1]=="revive-probe":
                # Keep the original, incompatible revival probe available verbatim.
                toggle(False)
                return
            # Batch 4 deliberately forbids reviving a confirmed tombstone.
            tomb=post(None)
            a.evaluate("""async()=>{
              await ARST.Repo.setDeleted('sessions','m2-A',false,'session')
              await ARST.Sync.run(true)
            }""")
            gate("pair.protected-tombstone",post(None)==tomb and live(a)[0]["rev"]==4 and not live(a)[0]["del"]
                 and live(a)[0]["p"]["notes"]=="updated-A" and
                 a.evaluate("log.at(-1)==='conflict' && !ARST.Sync.allDelivered() && ARST.Sync.stateOf('m2-A',4)==='diverged'"))
            gate("pair.audit-sequence",all([r["الإصدار"] for r in indexed(tomb,"history")
                if r["معرف الجلسة"]=="m2-"+tag]==[1,2] for tag in "AB"))
            a.reload()
            install(a,None)
            gate("pair.conflict-reload",a.evaluate("ARST.Sync.stateOf('m2-A',4)==='diverged'") and
                 live(a)[0]["p"]["notes"]=="updated-A" and post(None)==tomb)
            print("CONSOLE",errors,flush=True)
            print("HIST Z-profile","UNMET" if any(x in errors for x in ("exception","error")) else "PASS")
            gate("pair.no-exceptions","exception" not in errors)
        finally:
            proc.terminate()


def faults(browser):
    for mode in ("late","storeerr"):
        with subprocess.Popen(["node","-e",NODE],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,encoding="utf8") as proc:
            try:
                def post(data):
                    proc.stdin.write(json.dumps(data)+"\n")
                    proc.stdin.flush()
                    return json.loads(proc.stdout.readline())
                code=json.loads(proc.stdout.readline())
                p=fresh(browser)
                p.expose_function("mockPost",post)
                seed(p)
                p.evaluate("""async ([code,mode])=>{
                    const S=ARST.Sync
                    await S.pair(S.decode(code))
                    window.sent=[]
                    S.transport.post=async(_,b)=>{
                        sent.push(b.kind)
                        if(b.sessions?.length && !window.captured){
                            window.captured=structuredClone(b)
                            if(mode==='late')throw Error('synthetic timeout')
                            await mockPost(b)
                            return {ok:false,error:'SERVER',message:'synthetic store error'}
                        }
                        return await mockPost(b)
                    }
                    await S.run(true)
                }""",[code,mode])
                gate(mode+".preflight",p.evaluate("sent[0]==='ping' && sent.includes('sessions') && !ARST.Sync.allDelivered()"))
                if mode=="late":
                    gate(mode+".pending",post(None)["rows"]==0)
                    gate(mode+".delayed-write",post(p.evaluate("captured"))["acks"][0]["status"]=="inserted")
                gate(mode+".stored",post(None)=={"rows":1,"active":1})
                p.evaluate("ARST.Sync.run(true)")
                gate(mode+".retry",post(None)=={"rows":1,"active":1} and p.evaluate("ARST.Sync.allDelivered()"))
                old=body(p)
                edit(p,"Synthetic current revision")
                p.evaluate("ARST.Sync.run(true)")
                gate(mode+".updated",p.evaluate("ARST.Sync.allDelivered()") and live(p)[0]["rev"]==2)
                backup(p)
                now=state(p)
                upload(p,old)
                title(p,"معاينة الاستعادة")
                button(p,1)
                title(p,"معاينة الاستبدال الكامل")
                expect(p.locator("#modal")).to_contain_text("الاستبدال موقوف")
                gate(mode+".rollback-blocked",state(p)==now and p.locator("#modal .mbtns button").count()==1)
                button(p,0)
                p.evaluate("""async code=>{
                    const S=ARST.Sync
                    await S.unpair()
                    const info=S.decode(code)
                    await S.pair({...info,url:info.url.replace('TEST_ONLY','OTHER_TEST')})
                    window.sent=[]
                    await S.run(true)
                }""",code)
                gate(mode+".route-blocked",p.evaluate("!sent.includes('sessions') && !ARST.Sync.allDelivered()") and
                     live(p)[0]["rev"]==2 and post(None)=={"rows":1,"active":1})
            finally:
                proc.terminate()


def dialogs(browser):
    p=fresh(browser)
    p.evaluate("()=>{Object.defineProperty(navigator,'share',{value:undefined});Object.defineProperty(navigator,'canShare',{value:undefined})}")
    seed(p)
    backup(p)
    names=p.locator('#view [data-a=shareBackup], #view [data-a=downloadBackup]').evaluate_all("els=>els.map(e=>e.dataset.a)")
    print("HIST share10","PASS" if names==["downloadBackup"] else "UNMET",names,flush=True)
    gate("unsupported.no-share", "shareBackup" not in names and "downloadBackup" in names)
    import paths
    paths.HTML=Path("site/index.html").read_bytes()
    t=fresh(browser)
    seed(t)
    initial=records(body(t))
    key=t.evaluate("ARST.Backup.snapshot('synthetic trial')")
    t.evaluate("""async()=>ARST.Repo.saveSession({id:'trial-extra',childId:'m2',date:ARST.U.today(),
      nonce:'synthetic-trial-extra',notes:'Synthetic D1b',activities:[]},{isNew:true})""")
    gate("trial.extra",len(live(t))==2)
    backup(t)
    t.locator(f'[data-a="snapRestore"][data-id="{key}"]').click()
    replace(t)
    gate("trial.restore",records(body(t))==initial)


if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",args=["--disable-background-networking"])
        try:
            test={"rotation":rotation,"pair":pair,"faults":faults,"revive-probe":pair,"dialogs":dialogs}[sys.argv[1]]
            test(browser)
            print("COMPLETE",test.__name__)
        except Exception as e:
            print("INCOMPLETE",type(e).__name__,[x.lineno for x in traceback.extract_tb(e.__traceback__) if x.filename==__file__])
            sys.exit(1)
        finally:
            browser.close()

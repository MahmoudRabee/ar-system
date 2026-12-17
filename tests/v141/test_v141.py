"""1.4.1 defect suite — expectations: tests/expectations/v141.md (frozen before this file first ran).
Fake data only: every child name ends in «(وهمي)». Runs inside a run folder made by tests/run_all.sh (AR_LAB).
Env: AR_TRIAL  trial-channel html of the SAME build as site/app2 (D1 rows; without it they are skipped)
     AR_V140   dist folder of the frozen 1.4.0 build (D1g, D2e, D5c; without it they are skipped)
Each row records what was observed and two verdicts:
  defect = the bad value named in the expectations table was observed (None = not applicable to this build)
  fixed  = the fixed criterion holds;  passed = fixed and not defect.
Writes OUT/results-v141.json. Usage: AR_LAB=<run> AR_TRIAL=<file> AR_V140=<dir> python3 -B test_v141.py [D1 D2a ...]"""
import os, sys, re, json, time, copy, shutil, base64, datetime, traceback, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lab", "harness"))
from lab import *
from playwright.sync_api import sync_playwright

ARGS = [a for a in sys.argv[1:] if a.startswith("D")] or os.environ.get("V141_ONLY", "").split()
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "build": BASE2}
G = OUT + "/v141"; os.makedirs(G, exist_ok=True)
ORIGIN = BASE2.split("/app2/")[0]
TRIAL = os.environ.get("AR_TRIAL", ""); V140 = os.environ.get("AR_V140", ""); OLDFILES = os.environ.get("V141_OLDFILES", "")
TURL = BASE140 = None
if TRIAL:
    td = SITE + "/v141-trial"; shutil.rmtree(td, ignore_errors=True); os.makedirs(td); shutil.copy(TRIAL, td)
    TURL = ORIGIN + "/v141-trial/" + os.path.basename(TRIAL)
if V140:
    vd = SITE + "/app2v140"; shutil.rmtree(vd, ignore_errors=True); shutil.copytree(V140, vd); BASE140 = ORIGIN + "/app2v140/index.html"

def want(k): return not ARGS or any(k.startswith(a) for a in ARGS)
def res(k, defect, fixed, **info):
    R[k] = dict(defect=defect, fixed=bool(fixed), passed=bool(fixed) and defect is not True, **info)
    log(("  ✓ " if R[k]["passed"] else "  ✗ ") + k, "defect=" + str(defect), "fixed=" + str(bool(fixed)), json.dumps(info, ensure_ascii=False)[:600])
    save_json("results-v141.json", R)
def info(k, **o):
    R[k] = dict(info=True, passed=None, **o); log("  ℹ " + k, json.dumps(o, ensure_ascii=False)[:600]); save_json("results-v141.json", R)
def skip(k, why):
    R[k] = {"skipped": why}; log("  - " + k, "skipped:", why); save_json("results-v141.json", R)
def guard(k, fn, need=()):
    if not want(k): return
    for n, v in need:
        if not v: skip(k, n + " not given"); return
    try: fn()
    except Exception as e:
        R[k] = {"error": repr(e)[:400], "trace": traceback.format_exc()[-1800:], "passed": False}; log("  ✗ " + k, "ERROR", repr(e)[:300]); save_json("results-v141.json", R)

# ------------------------------------------------------------------ helpers (same steps as the p2/p3 suites)
def boot(pg, url):
    pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 500); clear_modals(pg)
def today(pg): return ev(pg, "ARST.U.today()")
def day(pg, n):
    t = datetime.date.fromisoformat(today(pg)); return (t - datetime.timedelta(days=n)).isoformat()
def plan_file(name, kid, goals, acts, pid=None, version=1):
    p = {"schema": "ar.utp", "schemaVersion": 1, "id": pid or "v141-plan-" + kid[0].split(":")[-1], "version": version, "domain": "generic",
         "title": "خطة اختبار 1.4.1 (وهمي)", "schedule": {"sessionsPerWeek": 2, "sessionMinutes": 45},
         "child": {"id": kid[0], "name": kid[1], "dob": "2020-03-03", "sex": "f"}, "goals": goals, "activities": acts}
    path = G + "/" + name; json.dump([p], open(path, "w", encoding="utf-8"), ensure_ascii=False); return path
def imp(pg, path, activate=False):
    rows = import_file(pg, path)
    for i, r_ in enumerate((rows or {}).get("rows") or []):
        if activate and "تفعيل" in " ".join(r_.get("planOptions") or []):
            opt = next(o for o in r_["planOptions"] if "تفعيل" in o); pg.select_option(f'.imp-plan[data-i="{i}"]', label=opt); W(pg, 200)
    pg.click("[data-a=impApply]"); W(pg, 800)
    for _ in range(3):
        if modal_open(pg):
            btns = ev(pg, "()=>[...document.querySelectorAll('#modal [data-mv]')].map(b=>b.innerText)")
            j = next((x for x, t in enumerate(btns) if "استيراد" in t or "تفعيل" in t), 0); modal_btn(pg, j); W(pg, 500)
    pg.wait_for_selector(".ok-card", timeout=30000); W(pg, 400)
def sids(pg, cid): return ev(pg, "async id=>(await ARST.Repo.sessions({childId:id})).map(s=>s.id)", cid)
def session(pg, cid, date, resps, note=None):
    """records a session through the form (one response per activity, by position); returns the new session id"""
    before = set(sids(pg, cid))
    go(pg, "#/session/new/" + cid, 700); clear_modals(pg)
    ev(pg, "()=>{const d=document.querySelector('details.when');if(d)d.open=true}"); pg.fill('[data-f="date"]', date); pg.dispatch_event('[data-f="date"]', "change"); W(pg, 150)
    acts = pg.locator(".act"); n = acts.count()
    for i in range(n):
        if i < len(resps) and resps[i] is not None: acts.nth(i).locator(f".rb.r{resps[i]}").click(); W(pg, 40)
    if note: pg.fill('[data-f="notes"]:not([data-alt])', note)
    W(pg, 150); pg.click("#saveBtn"); W(pg, 500); clear_modals(pg)
    pg.wait_for_function("()=>!ARST.UI.form", timeout=15000); W(pg, 250)
    new = [x for x in sids(pg, cid) if x not in before]; return new[0] if new else None
def sess(pg, sid):
    return ev(pg, "async id=>{const s=await ARST.Repo.session(id);return s?{id:s.id,rev:s._rev,date:s.date,planRef:s.planRef||null,goals:s.goals||[],acts:(s.activities||[]).map(a=>({aid:a.activityId,g:a.goalId,r:a.response,t:a.title,snap:a.goal||null}))}:null}", sid)
def view_text(pg, sid):
    go(pg, "#/session/view/" + sid, 900); clear_modals(pg); return pg.inner_text("#view")
def rpt_text(pg, js, args):
    html = ev(pg, js, args); return ev(pg, "h=>new DOMParser().parseFromString(h,'text/html').body.innerText", html)
def prog(pg, cid):
    return ev(pg, """async id=>{const ap=ARST.Repo.activePlan.get(id),ss=await ARST.Repo.sessions({childId:id});
      if(ARST.Ident&&ARST.Ident.ensure)await ARST.Ident.ensure(id);
      const P=ARST.Progress.summary(ss,ap&&ap.plan);
      return {goals:P.goals.map(g=>({id:g.goal.id,text:g.goal.text,count:g.count,mean:g.mean,avg:g.avg})),
              earlier:(P.earlier||[]).map(g=>({id:g.goal.id,text:g.goal.text,count:g.count,avg:g.avg})),
              activities:(P.activities||[]).map(a=>({title:a.title,n:a.n,avg:a.avg}))}}""", cid)
def versions(pg, cid):
    return ev(pg, """async id=>(await ARST.DB.getAll('plans')).filter(r=>r.childId===id).sort((a,b)=>a.localRev-b.localRev)
      .map(r=>({v:r.localRev,status:r.status,goals:r.p.goals.map(g=>g.id+'='+g.text),acts:r.p.activities.map(a=>a.id+'='+a.title)}))""", cid)
# plan editor
def ed_open(pg, cid): go(pg, "#/plan/" + cid, 900); clear_modals(pg)
def ed_goals(pg): return ev(pg, "()=>ARST.PE.st.plan.goals.map(g=>g.id)")
def ed_acts(pg): return ev(pg, "()=>ARST.PE.st.plan.activities.map(a=>a.id)")
def ed_add_goal(pg, text):
    b = ed_goals(pg); pg.click('[data-a="peAddGoal"][data-t="short"]'); W(pg, 300)
    nid = [x for x in ed_goals(pg) if x not in b][0]; pg.fill(f'textarea[data-pg="text"][data-id="{nid}"]', text); W(pg, 150); return nid
def ed_link(pg, aid, gid):
    # 1.4.0's editor lists a goal in the activity menus only after the editor redraws (a goal typed just now is not there yet);
    # a user gets the redraw by saving and reopening or by adding another item. The test asks for the same redraw.
    if not ev(pg, "([a,g])=>!!document.querySelector('select[data-pa=\"goal\"][data-id=\"'+a+'\"] option[value=\"'+g+'\"]')", [aid, gid]):
        ev(pg, "()=>{ARST.PE.render(ARST.UI.$('#view'));return 1}"); W(pg, 300)
    pg.select_option(f'select[data-pa="goal"][data-id="{aid}"]', gid); W(pg, 150)
def ed_rm_goal(pg, gid): pg.click(f'[data-a="peRmGoal"][data-id="{gid}"]'); W(pg, 300)
def ed_rm_act(pg, aid): pg.click(f'[data-a="peRmAct"][data-id="{aid}"]'); W(pg, 300)
def ed_add_free(pg, title):
    b = ed_acts(pg); pg.fill("#peFree", title); pg.click('[data-a="peAddFree"]'); W(pg, 300); return [x for x in ed_acts(pg) if x not in b][0]
def ed_reword(pg, gid, text): pg.fill(f'textarea[data-pg="text"][data-id="{gid}"]', text); W(pg, 150)
def ed_save(pg): pg.click('[data-a="peSave"]'); W(pg, 1300); clear_modals(pg)
# backups
def download_backup(pg, name):
    go(pg, "#/backup", 600)
    with pg.expect_download() as d: pg.click('[data-a="downloadBackup"]')
    p = G + "/" + name; d.value.save_as(p); W(pg, 300); clear_modals(pg); return p
def finish_restore(pg, mode, out):
    txt = modal_text(pg)
    if "دمج (موصى به)" in txt and "استبدال كامل" in txt:
        out["choice"] = True
        if mode == "merge": modal_btn(pg, 0)
        else:
            modal_btn(pg, 1); pg.wait_for_selector("#mIn", timeout=10000); pg.fill("#mIn", "استبدال"); W(pg, 100); pg.click('#modal [data-mv="0"]')
        for _ in range(80):
            t = modal_text(pg)
            if "تمت الاستعادة" in t or "فشل" in t: break
            W(pg, 250)
        out["done"] = modal_text(pg); clear_modals(pg)
    else:
        out["refused"] = txt; clear_modals(pg)
    return out
def wait_modal(pg):
    for _ in range(60):
        if modal_open(pg): return True
        W(pg, 250)
    return False
def restore(pg, path, mode="merge"):
    go(pg, "#/backup", 600); clear_modals(pg); pg.set_input_files("#rstFile", path); W(pg, 900); wait_modal(pg)
    return finish_restore(pg, mode, {"choice": False, "refused": None, "done": None})
def kid_ids(pg): return [c["id"] for c in children(pg)]
# sync
def acks_of(pg, sid):
    return ev(pg, "id=>{const a=ARST.Sync.acks.get(id);return a?{rev:a.rev,st:a.st||null,div:!!a.div,u:a.u===ARST.Sync.scope,state:a.state||null}:null}", sid)
def sync_state(pg, sid):
    """version-independent view: what the build says about one session"""
    return ev(pg, """async id=>{const s=await ARST.Repo.session(id),S=ARST.Sync,rev=s?s._rev:0,a=S.acks.get(id);
      return {rev,acked:S.acked(id,rev),div:S.diverged?S.diverged().some(x=>x.id===id):false,st:a?(a.st||(a.q&&(a.q.raw||a.q.st))||null):null,
              state:S.stateOf?S.stateOf(id,rev):null,pending:(await S.dirty()).includes(id)}}""", sid)
def sheet_rows(sid): return [x for x in sheet("الجلسات") if x["معرف الجلسة"] == sid]
def syncs_text(pg, sid):
    go(pg, "#/session/view/" + sid, 900); clear_modals(pg); W(pg, 300)
    return ev(pg, "()=>{const e=document.querySelector('[data-syncs]');return e?e.innerText:''}")
def new_code(specialist="أخصائي تجريبي 1.4.1 (وهمي)"): return admin("pair", form={"specialist": specialist, "centerId": "nextstep"})["code"]
def recode(code, new_url):
    b = code.split("AR1.", 1)[1]; b += "=" * (-len(b) % 4); o = json.loads(base64.urlsafe_b64decode(b).decode("utf-8"))
    o["u"] = new_url; return "AR1." + base64.urlsafe_b64encode(json.dumps(o, ensure_ascii=False).encode("utf-8")).decode().rstrip("=")
def count_posts(dev, needle):
    box = {"n": 0}
    def on_req(rq):
        if rq.method == "POST" and "script.google.com" in rq.url and needle in (rq.post_data or ""): box["n"] += 1
    dev.pg.on("request", on_req); return box
def raw_db(pg, name):
    return ev(pg, """async n=>{const db=await new Promise((res,rej)=>{const q=indexedDB.open(n);q.onsuccess=()=>res(q.result);q.onerror=()=>rej(String(q.error))});
      const out={};for(const s of ['children','plans','sessions']){if(!db.objectStoreNames.contains(s))continue;
        out[s]=await new Promise(res=>{const t=db.transaction(s,'readonly').objectStore(s).getAll();t.onsuccess=()=>res(t.result.map(r=>JSON.stringify(r)).sort())})}
      db.close();return out}""", name)

def session_old(pg, cid, date, resps, goal_ids=(), note=None):
    """1.2.0 form: goals are ticked as chips for the whole session (no per-activity goal); returns the new session id"""
    before = set(sids(pg, cid))
    go(pg, "#/session/new/" + cid, 700); clear_modals(pg)
    ev(pg, "()=>{document.querySelectorAll('details').forEach(d=>d.open=true);return 1}"); pg.fill('[data-f="date"]', date); pg.dispatch_event('[data-f="date"]', "change"); W(pg, 150)
    acts = pg.locator(".act"); n = acts.count()
    for i in range(n):
        if i < len(resps) and resps[i] is not None: acts.nth(i).locator(f".rb.r{resps[i]}").click(); W(pg, 40)
    for g in goal_ids:
        ok_ = ev(pg, "g=>{const b=document.querySelector('button.chip.goal[data-v=\"'+g+'\"]');if(b){b.click();return true}return false}", g); W(pg, 120)
        if not ok_: raise RuntimeError("goal chip not found: " + g)
    if note: pg.fill('[data-f="notes"]:not([data-alt])', note)
    W(pg, 150); pg.click("#saveBtn"); W(pg, 500); clear_modals(pg)
    pg.wait_for_function("()=>!ARST.UI.form", timeout=15000); W(pg, 250)
    new = [x for x in sids(pg, cid) if x not in before]; return new[0] if new else None
def goal_list_text(pg, sid):
    vt = view_text(pg, sid); m = re.search(r"الأهداف التي تم العمل عليها\n(.*?)\n(?:🧩|$)", vt, re.S); return (m.group(1) if m else ""), vt
def errs_of(name): return [e for e in ERRS if e[0] == name and e[1] == "pageerror"]

G1 = [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}]
def seed_basic(pg, kid, note, n=3):
    imp(pg, plan_file("seed-%s.utp.json" % kid[0].split(":")[-1], kid, G1, [{"id": "a1", "title": "نشاط (وهمي)", "goalIds": ["g1"]}]))
    return session(pg, kid[0], day(pg, n), [2], note=note)

with sync_playwright() as pw:
    serve(); gas_start()
    probe = Device(pw, "v141-probe", mobile=False); boot(probe.pg, BASE2)
    R["version"] = ev(probe.pg, "ARST.APP.version"); R["channel"] = ev(probe.pg, "ARST.APP.channel||'release'"); probe.close()
    if TURL:
        tp = Device(pw, "v141-probe-t", mobile=False); boot(tp.pg, TURL)
        R["trial"] = {"file": os.path.basename(TRIAL), "version": ev(tp.pg, "ARST.APP.version"), "channel": ev(tp.pg, "ARST.APP.channel||''")}; tp.close()
    log("build", R["version"], R["channel"], "trial", R.get("trial"))

    # ============================================================== D1 — trial / real channel separation
    KT = ("ar:v141:t0001", "تجريبي عزل القنوات (وهمي)"); KR = ("ar:v141:r0001", "حقيقي عزل القنوات (وهمي)")
    TD = {}
    def trial_dev():
        if "dev" not in TD:
            TD["dev"] = Device(pw, "v141-T", mobile=False); boot(TD["dev"].pg, TURL); seed_basic(TD["dev"].pg, KT, "جلسة في النسخة التجريبية (وهمي)")
        return TD["dev"].pg
    def release_dev(name):
        d = Device(pw, name, mobile=False); boot(d.pg, BASE2); seed_basic(d.pg, KR, "جلسة في النسخة الحقيقية (وهمي)"); return d

    def d1a():
        t = trial_dev(); sid = ev(t, "async()=>await ARST.Backup.snapshot('v141 D1a')")
        with t.expect_download() as dl: ev(t, "id=>{ARST.Act.snapDownload({dataset:{id}});return 1}", sid)
        f = G + "/d1a-trial-snapshot.arbak"; dl.value.save_as(f); body = json.load(open(f, encoding="utf-8"))
        Rd = release_dev("v141-R1"); r = Rd.pg; fp0 = fingerprint(r); out = restore(r, f); inside = KT[0] in kid_ids(r); fp1 = fingerprint(r); Rd.close()
        res("D1a", bool(out["choice"] and inside), (not out["choice"]) and "تجريبي" in (out["refused"] or "") and fp1[0] == fp0[0] and not inside,
            file_format=body.get("format"), file_app=body.get("app"), accepted=out["choice"], refusal=(out["refused"] or "")[:260], trial_child_in_release=inside, release_unchanged=fp1[0] == fp0[0])
    guard("D1a", d1a, [("AR_TRIAL", TURL)])

    def d1b():
        t = trial_dev(); n0 = counts(t)["live"]; sid = ev(t, "async()=>await ARST.Backup.snapshot('v141 D1b')")
        session(t, KT[0], day(t, 1), [1], note="جلسة بعد اللقطة (وهمي)"); n1 = counts(t)["live"]
        ev(t, "id=>{ARST.Act.snapRestore({dataset:{id}});return 1}", sid); wait_modal(t)
        out = finish_restore(t, "replace", {"choice": False, "refused": None, "done": None}); n2 = counts(t)["live"]
        res("D1b", (not out["choice"]) and "حقيقي" in (out["refused"] or ""), out["choice"] and n2 == n0,
            sessions_at_snapshot=n0, after_extra_session=n1, after_restore=n2, accepted=out["choice"], refusal=(out["refused"] or "")[:260], done=(out["done"] or "")[:200])
    guard("D1b", d1b, [("AR_TRIAL", TURL)])

    def d1c():
        t = trial_dev(); f0 = download_backup(t, "d1c-trial.arbak"); b = json.load(open(f0, encoding="utf-8"))
        removed = (b.get("app") or {}).pop("channel", None); f = G + "/d1c-trial-no-label.arbak"; json.dump(b, open(f, "w", encoding="utf-8"), ensure_ascii=False)
        Rd = release_dev("v141-R2"); r = Rd.pg; fp0 = fingerprint(r); out = restore(r, f); inside = KT[0] in kid_ids(r); fp1 = fingerprint(r); Rd.close()
        res("D1c", bool(out["choice"] and inside), (not out["choice"]) and fp1[0] == fp0[0] and not inside,
            file_format=b.get("format"), label_removed=removed, file_app=b.get("app"), accepted=out["choice"], refusal=(out["refused"] or "")[:260], trial_child_in_release=inside)
    guard("D1c", d1c, [("AR_TRIAL", TURL)])

    def d1d():
        t = trial_dev(); f = download_backup(t, "d1d-trial.arbak")
        O = Device(pw, "v141-O1", mobile=False); o = O.pg; boot(o, BASE2OLD); v = ev(o, "ARST.APP.version")
        fp0 = fingerprint(o); out = restore(o, f); inside = KT[0] in kid_ids(o); fp1 = fingerprint(o); O.close()
        res("D1d", bool(out["choice"] and inside), (not out["choice"]) and fp1[0] == fp0[0] and not inside,
            old_version=v, accepted=out["choice"], refusal=(out["refused"] or "")[:260], trial_child_in_120=inside)
    guard("D1d", d1d, [("AR_TRIAL", TURL)])

    FAKE_DIR = """()=>{const fs=window.__fs=new Map();
      class FFile{constructor(n){this.kind="file";this.name=n}
        async createWritable(){const n=this.name;let b="";return {write:async x=>{b+=typeof x==="string"?x:await new Response(x).text()},close:async()=>{fs.set(n,b)}}}
        async getFile(){return new File([fs.get(this.name)||""],this.name)}}
      class FDir{constructor(){this.kind="directory";this.name="AR-backups-v141"}
        async queryPermission(){return "granted"} async requestPermission(){return "granted"}
        async getFileHandle(n,o){if(!fs.has(n)){if(!(o&&o.create))throw new DOMException("missing","NotFoundError");fs.set(n,"")}return new FFile(n)}
        async removeEntry(n){fs.delete(n)}
        async *entries(){for(const n of [...fs.keys()])yield [n,new FFile(n)]}
        async *values(){for(const n of [...fs.keys()])yield new FFile(n)}
        async *keys(){for(const n of [...fs.keys()])yield n}}
      window.showDirectoryPicker=async o=>{window.__pick=o||{};return new FDir()};return 1}"""
    def folder_run(pg, names):
        ev(pg, FAKE_DIR); ev(pg, "ns=>{ns.forEach(n=>window.__fs.set(n,'OTHER:'+n));return 1}", names)
        r_ = ev(pg, "async()=>{try{return await ARST.Backup.pickFolder()}catch(e){return 'ERR:'+e}}"); W(pg, 500)
        after = ev(pg, "()=>Object.fromEntries([...window.__fs].map(([k,v])=>[k,v.slice(0,12)]))")
        return r_, after, ev(pg, "()=>window.__pick&&window.__pick.id||null")
    REL_RE = re.compile(r"^AR-Session-Tracker-\d{4}-\d{2}-\d{2}\.arbak$")
    def d1e():
        t = trial_dev(); td_ = datetime.date.fromisoformat(today(t))
        rel = ["AR-Session-Tracker-%s.arbak" % (td_ - datetime.timedelta(days=i)).isoformat() for i in range(15)]
        r_, after, pick = folder_run(t, rel)
        over = [n for n in rel if n in after and not after[n].startswith("OTHER:")]; gone = [n for n in rel if n not in after]; mine = [n for n in after if n not in rel]
        # the real build in a folder that already holds that trial file + 3 of its own
        Rd = Device(pw, "v141-R3", mobile=False); r = Rd.pg; boot(r, BASE2)
        r2, after2, pick2 = folder_run(r, mine + rel[1:4]); Rd.close()
        trial_kept = all(after2.get(n, "").startswith("OTHER:") for n in mine)
        rel_new = [n for n in after2 if n not in mine + rel[1:4]]
        res("D1e", bool(over or gone),
            not over and not gone and len(mine) == 1 and not REL_RE.match(mine[0]) and pick != pick2 and trial_kept and len(rel_new) == 1 and bool(REL_RE.match(rel_new[0])),
            trial_pick=r_, trial_picker_id=pick, release_files_overwritten=over, release_files_deleted=gone, trial_file=mine,
            release_picker_id=pick2, release_new_file=rel_new, release_kept_trial_file=trial_kept)
    guard("D1e", d1e, [("AR_TRIAL", TURL)])

    def d1f():
        Rd = Device(pw, "v141-R4", mobile=False); r = Rd.pg; boot(r, BASE2); seed_basic(r, KR, "جلسة قبل وسم القناة (وهمي)")
        tag0 = ev(r, "()=>ARST.Meta.get('channel',null)")
        ev(r, "async()=>{await ARST.Meta.set('channel','trial');return 1}"); before = raw_db(r, "ar_session_tracker")
        r.goto(BASE2); W(r, 4000)
        st = ev(r, "()=>({block:!!document.querySelector('#chanBlock'),text:(document.querySelector('#chanBlock')||{}).innerText||'',booting:document.body.classList.contains('booting')})")
        after = raw_db(r, "ar_session_tracker"); Rd.close()
        res("D1f", None, st["block"] and before == after, tag_on_first_open=tag0, blocked=st["block"], block_text=st["text"][:240], db_unchanged=before == after)
    guard("D1f", d1f)

    def d1g():
        Rd = Device(pw, "v141-R5", mobile=False); r = Rd.pg; boot(r, BASE2); seed_basic(r, ("ar:v141:r0005", "حقيقي رجوع لإصدار أقدم (وهمي)"), "جلسة (وهمي)")
        f = download_backup(r, "d1g-release.arbak"); fpR = fingerprint(r); Rd.close()
        out = {}
        for tag, url in (("1.2.0", BASE2OLD), ("1.4.0", BASE140)):
            D_ = Device(pw, "v141-old-" + tag, mobile=False); q = D_.pg; boot(q, url); v = ev(q, "ARST.APP.version"); o_ = restore(q, f); fp = fingerprint(q); D_.close()
            out[tag] = {"version": v, "accepted": o_["choice"], "same": fp[0] == fpR[0], "refusal": (o_["refused"] or "")[:160]}
        res("D1g", None, all(x["accepted"] and x["same"] for x in out.values()), **out)
    guard("D1g", d1g, [("AR_V140", BASE140)])
    def d1h():
        names = ["d1a-trial-snapshot.arbak", "d1c-trial-no-label.arbak", "d1d-trial.arbak"]; out = {}
        Rd = release_dev("v141-R6"); r = Rd.pg; fp0 = fingerprint(r)
        for n in names:
            src = os.path.join(OLDFILES, n); f = G + "/d1h-" + n; shutil.copy(src, f); b = json.load(open(f, encoding="utf-8"))
            o_ = restore(r, f); out[n] = {"format": b.get("format"), "app": b.get("app"), "accepted": o_["choice"], "refusal": (o_["refused"] or "")[:200]}
        inside = KT[0] in kid_ids(r); fp1 = fingerprint(r); Rd.close()
        res("D1h", any(x["accepted"] for x in out.values()) and inside, not any(x["accepted"] for x in out.values()) and fp1[0] == fp0[0] and not inside,
            files=out, trial_child_in_release=inside, release_unchanged=fp1[0] == fp0[0])
    guard("D1h", d1h, [("V141_OLDFILES", OLDFILES)])
    if "dev" in TD: TD["dev"].close()

    # ============================================================== D2 / D3 — ids and wording of goals and activities
    D = Device(pw, "v141-P", mobile=False); pg = D.pg; boot(pg, BASE2)
    K2 = ("ar:v141:g0002", "تجريبي تكرار المعرفات (وهمي)")
    S2 = {}
    def d2a():
        imp(pg, plan_file("d2.utp.json", K2, [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": "هدف قصير أول (وهمي)"}],
                          [{"id": "a1", "title": "نشاط الهدف الطويل (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط الهدف المضاف (وهمي)", "goalIds": ["g2"]},
                           {"id": "a3", "title": "تمرين من مكتبة (وهمي)", "goalIds": ["g2"], "ref": {"library": "v141-lib", "id": "42"}}]))
        ed_open(pg, K2[0]); A = ed_add_goal(pg, "هدف مضاف أول (وهمي)"); ed_link(pg, "a2", A); ed_save(pg)
        S2["old"] = [session(pg, K2[0], day(pg, 9), [3, 3, 3]), session(pg, K2[0], day(pg, 8), [3, 3, 3])]
        ed_open(pg, K2[0]); ed_rm_goal(pg, A); B = ed_add_goal(pg, "هدف مختلف تماماً (وهمي)"); ed_link(pg, "a2", B); ed_save(pg)
        S2["A"], S2["B"] = A, B; vs = versions(pg, K2[0]); earlier = {g.split("=")[0] for v in vs[:-1] for g in v["goals"]}
        res("D2a", B == A, B not in earlier, goal_A=A, goal_B=B, versions=vs)
    guard("D2a", d2a)

    def d2b():
        if "B" not in S2: skip("D2b", "D2a did not run"); return
        S2["new"] = [session(pg, K2[0], day(pg, n), [1, 1, 1]) for n in (6, 5, 4)]
        P = prog(pg, K2[0]); gB = next((g for g in P["goals"] if g["id"] == S2["B"]), None)
        eA = [g for g in P["earlier"] if g["text"] == "هدف مضاف أول (وهمي)"]
        vt = view_text(pg, S2["old"][0])
        res("D2b", bool(gB and gB["count"] > 3) or ("هدف مختلف تماماً (وهمي)" in vt and "هدف مضاف أول (وهمي)" not in vt),
            bool(gB and gB["count"] == 3 and eA and eA[0]["count"] == 2 and "هدف مضاف أول (وهمي)" in vt),
            goal_B=gB, earlier=P["earlier"], old_session_shows_A="هدف مضاف أول (وهمي)" in vt, old_session_shows_B="هدف مختلف تماماً (وهمي)" in vt)
    guard("D2b", d2b)

    def d2c():
        if "old" not in S2: skip("D2c", "D2a did not run"); return
        ed_open(pg, K2[0]); acts0 = ed_acts(pg); ed_rm_act(pg, "a3"); nf = ed_add_free(pg, "نشاط حر جديد (وهمي)"); ed_save(pg)
        session(pg, K2[0], day(pg, 2), [0, 0, 0])
        pl = ev(pg, "async id=>await ARST.Sync.payload(id)", S2["old"][0]); ref = next((a["ref"] for a in pl["activities"] if a["title"] == "تمرين من مكتبة (وهمي)"), None)
        P = prog(pg, K2[0]); rows = {a["title"]: a["n"] for a in P["activities"]}
        merged = rows.get("تمرين من مكتبة (وهمي)") == 6 and "نشاط حر جديد (وهمي)" not in rows
        res("D2c", nf == "a3" and (ref != "42" or merged), nf != "a3" and ref == "42" and rows.get("تمرين من مكتبة (وهمي)") == 5 and rows.get("نشاط حر جديد (وهمي)") == 1,
            activities_before=acts0, new_activity_id=nf, old_session_payload_ref=ref, activity_rows=rows)
    guard("D2c", d2c)

    K4 = ("ar:v141:g0004", "تجريبي إعادة استيراد (وهمي)")
    def d2d():
        GA, GB = "هدف أ يتغير ترتيبه (وهمي)", "هدف ب يتغير ترتيبه (وهمي)"
        f1 = plan_file("d2d-v1.utp.json", K4, [{"id": "lg1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "sg1", "term": "short", "text": GA}, {"id": "sg2", "term": "short", "text": GB}],
                       [{"id": "st1-1", "title": "تمرين أ (وهمي)", "goalIds": ["sg1"]}, {"id": "st1-2", "title": "تمرين ب (وهمي)", "goalIds": ["sg2"]}], pid="v141-shift", version=1)
        imp(pg, f1); old = [session(pg, K4[0], day(pg, n), [3, 1]) for n in (9, 8)]
        f2 = plan_file("d2d-v2.utp.json", K4, [{"id": "lg1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "sg1", "term": "short", "text": GB}],
                       [{"id": "st1-2", "title": "تمرين ب (وهمي)", "goalIds": ["sg1"]}], pid="v141-shift", version=2)
        imp(pg, f2, activate=True); new = session(pg, K4[0], day(pg, 3), [2])
        vt = view_text(pg, old[0]); row_a = re.search(r"تمرين أ \(وهمي\)[^\n]*", vt); row_a = row_a.group(0) if row_a else ""
        P = prog(pg, K4[0]); cur_b = next((g for g in P["goals"] if g["text"] == GB), None); ea = [g for g in P["earlier"] if g["text"] == GA]
        res("D2d", GB in row_a and GA not in row_a, GA in row_a and bool(cur_b and cur_b["count"] == 3 and ea and ea[0]["count"] == 2),
            old_A_row=row_a[:200], current_B=cur_b, earlier=P["earlier"], versions=versions(pg, K4[0]), new_session=sess(pg, new))
    guard("D2d", d2d)

    def d2e():
        K5 = ("ar:v141:g0005", "تجريبي ترقية بمعرف متكرر (وهمي)")
        U_ = Device(pw, "v141-U", mobile=False); q = U_.pg; boot(q, BASE140); v_old = ev(q, "ARST.APP.version")
        imp(q, plan_file("d2e.utp.json", K5, [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": "هدف قصير (وهمي)"}],
                         [{"id": "a1", "title": "نشاط أول (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط تاني (وهمي)", "goalIds": ["g2"]}]))
        ed_open(q, K5[0]); A = ed_add_goal(q, "هدف مؤقت (وهمي)"); ed_link(q, "a2", A); ed_save(q)
        oldA = [session(q, K5[0], day(q, n), [3, 3]) for n in (9, 8)]
        ed_open(q, K5[0]); ed_rm_goal(q, A); ed_save(q)
        ed_open(q, K5[0]); B = ed_add_goal(q, "هدف لاحق (وهمي)"); ed_link(q, "a2", B); ed_save(q)
        [session(q, K5[0], day(q, n), [1, 1]) for n in (4, 3)]
        boot(q, BASE2); v_new = ev(q, "ARST.APP.version")
        P = prog(q, K5[0]); gB = next((g for g in P["goals"] if g["id"] == B), None); eA = [g for g in P["earlier"] if g["text"] == "هدف مؤقت (وهمي)"]
        vt = view_text(q, oldA[0]); vs = versions(q, K5[0]); U_.close()
        res("D2e", bool(gB and gB["count"] > 2) or "هدف لاحق (وهمي)" in vt,
            bool(gB and gB["count"] == 2 and eA and eA[0]["count"] == 2 and "هدف مؤقت (وهمي)" in vt),
            made_with=v_old, opened_with=v_new, goal_A=A, goal_B=B, goal_B_progress=gB, earlier=P["earlier"], old_session_shows_A="هدف مؤقت (وهمي)" in vt, versions=vs)
    guard("D2e", d2e, [("AR_V140", BASE140)])

    def d2f():
        K = ("ar:v141:g0008", "تجريبي إعادة استخدام في 1.2.0 (وهمي)"); GA, GB = "هدف مضاف في 1.2.0 (وهمي)", "هدف بديل في 1.2.0 (وهمي)"
        O_ = Device(pw, "v141-O2", mobile=False); q = O_.pg; boot(q, BASE2OLD); v_old = ev(q, "ARST.APP.version")
        imp(q, plan_file("d2f.utp.json", K, [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": "هدف قصير (وهمي)"}],
                         [{"id": "a1", "title": "نشاط أول (وهمي)"}, {"id": "a2", "title": "نشاط تاني (وهمي)"}]))
        ed_open(q, K[0]); A = ed_add_goal(q, GA); ed_save(q)
        oldA = [session_old(q, K[0], day(q, n), [3, 3], [A]) for n in (9, 8)]
        ed_open(q, K[0]); ed_rm_goal(q, A); B = ed_add_goal(q, GB); ed_save(q)
        nb = session_old(q, K[0], day(q, 3), [1, 1], [B])
        g120, _ = goal_list_text(q, oldA[0])
        boot(q, BASE2); v_new = ev(q, "ARST.APP.version"); gnew, _ = goal_list_text(q, oldA[0])
        P = prog(q, K[0]); gB = next((g for g in P["goals"] if g["id"] == B), None); eA = [g for g in P["earlier"] if g["text"] == GA]
        worked = ev(q, """async([id,b])=>{const ap=ARST.Repo.activePlan.get(id),ss=await ARST.Repo.sessions({childId:id}),ix=ARST.Ident?await ARST.Ident.ensure(id):undefined;
          const P=ARST.Progress.summary(ss,ap.plan,ix);const g=P.goals.find(x=>x.goal.id===b);return {B:g?g.worked:null,earlier:(P.earlier||[]).map(x=>({text:x.goal.text,worked:x.worked}))}}""", [K[0], B])
        O_.close()
        res("D2f", GB in gnew and GA not in gnew, GA in gnew and GB not in gnew and worked["B"] == 1 and any(x["text"] == GA and x["worked"] == 2 for x in worked["earlier"]),
            defect_in_120=GB in g120 and GA not in g120, made_with=v_old, opened_with=v_new, goal_A=A, goal_B=B, old_session_goals_in_120=g120[:160], old_session_goals_in_build=gnew[:160], worked=worked)
    guard("D2f", d2f)

    def d2g():
        K = ("ar:v141:g0009", "تجريبي معرّفات بالترتيب (وهمي)"); GA, GB, GB2 = "هدف أ بالترتيب (وهمي)", "هدف ب بالترتيب (وهمي)", "هدف ب بعد تعديل صياغته (وهمي)"
        imp(pg, plan_file("d2g-v1.utp.json", K, [{"id": "sg1", "term": "short", "text": GA}, {"id": "sg2", "term": "short", "text": GB}],
                          [{"id": "st1-1", "title": "تمرين أ (وهمي)", "goalIds": ["sg1"]}, {"id": "st1-2", "title": "تمرين ب (وهمي)", "goalIds": ["sg2"]}], pid="v141-pos", version=1))
        old = session(pg, K[0], day(pg, 6), [3, 1])
        imp(pg, plan_file("d2g-v2.utp.json", K, [{"id": "sg1", "term": "short", "text": GB2}], [{"id": "st1-2", "title": "تمرين ب (وهمي)", "goalIds": ["sg1"]}], pid="v141-pos", version=2), activate=True)
        session(pg, K[0], day(pg, 2), [2])
        P = prog(pg, K[0]); vt = view_text(pg, old)
        info("D2g", note="App1 numbers goals by position; when an earlier goal is deleted AND the next one is reworded in the same update, the saved versions cannot tell which goal the new wording belongs to",
             current=P["goals"], earlier=P["earlier"], versions=versions(pg, K[0]), old_session_view=re.findall(r"تمرين . \(وهمي\)[^\n]*", vt))
    guard("D2g", d2g)

    K6 = ("ar:v141:g0006", "تجريبي تغيير الصياغة (وهمي)"); S6 = {}
    W_OLD, W_NEW = "يمسك القلم بشكل صحيح (وهمي)", "يكتب اسمه بالقلم (وهمي)"
    def d3a():
        imp(pg, plan_file("d3a.utp.json", K6, [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": W_OLD}],
                          [{"id": "a1", "title": "نشاط أول (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط القلم (وهمي)", "goalIds": ["g2"]}]))
        old = [session(pg, K6[0], day(pg, n), [2, 2]) for n in (7, 6)]
        ed_open(pg, K6[0]); ed_reword(pg, "g2", W_NEW); ed_save(pg)
        S6["new"] = session(pg, K6[0], day(pg, 2), [3, 3])
        vt = view_text(pg, old[0]); rp = rpt_text(pg, "async id=>await ARST.Reports.session(id)", old[0])
        ym = day(pg, 7)[:7]; mo = rpt_text(pg, "async([k,m])=>await ARST.Reports.monthly(k,m)", [K6[0], ym])
        P = prog(pg, K6[0]); g2 = next((g for g in P["goals"] if g["id"] == "g2"), None)
        res("D3a", W_NEW in vt and W_OLD not in vt, W_OLD in vt and W_OLD in rp and bool(g2 and g2["count"] == 3),
            view_old=W_OLD in vt, view_new=W_NEW in vt, report_old=W_OLD in rp, report_new=W_NEW in rp, monthly_old=W_OLD in mo, monthly_new=W_NEW in mo, goal_g2=g2)
    guard("D3a", d3a)

    K7 = ("ar:v141:g0007", "تجريبي هدف محذوف (وهمي)")
    def d3b():
        GONE = "هدف هيتشال من الخطة (وهمي)"
        imp(pg, plan_file("d3b.utp.json", K7, [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": GONE}, {"id": "g3", "term": "short", "text": "هدف باقي (وهمي)"}],
                          [{"id": "a1", "title": "نشاط أول (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط الهدف المحذوف (وهمي)", "goalIds": ["g2"]}, {"id": "a3", "title": "نشاط تالت (وهمي)", "goalIds": ["g3"]}]))
        old = [session(pg, K7[0], day(pg, n), [3, 3, 3]) for n in (7, 6)]
        ed_open(pg, K7[0]); ed_rm_goal(pg, "g2"); ed_save(pg)
        vt = view_text(pg, old[0]); row = re.search(r"نشاط الهدف المحذوف \(وهمي\)[^\n]*", vt); row = row.group(0) if row else ""
        pr = rpt_text(pg, "async([k])=>await ARST.Reports.period(k,'','')", [K7[0]])
        res("D3b", "هدف من خطة سابقة" in row and GONE not in pr, GONE in row and GONE in pr, view_row=row[:200], period_has_goal=GONE in pr)
    guard("D3b", d3b)

    def d3c():
        if "new" not in S6: skip("D3c", "D3a did not run"); return
        sid = S6["new"]; before = sess(pg, sid)
        ev(pg, "async id=>{const s=await ARST.Repo.session(id);const a=s.activities.find(x=>x.goalId==='g2');a.goalId='g1';await ARST.Repo.saveSession(s,{expectRev:s._rev,note:'v141 D3c: تعديل بنسخة أقدم (محاكاة)'});return 1}", sid)
        vt = view_text(pg, sid); row = re.search(r"نشاط القلم \(وهمي\)[^\n]*", vt); row = row.group(0) if row else ""
        res("D3c", None, "هدف طويل (وهمي)" in row and W_NEW not in row, snapshot_before=[a["snap"] for a in before["acts"]], row=row[:200])
    guard("D3c", d3c)
    def d3d():
        K = ("ar:v141:g0010", "تجريبي خطة في الوارد (وهمي)"); W1, W2 = "يرسم دائرة (وهمي)", "يرسم دائرة ومربع (وهمي)"
        imp(pg, plan_file("d3d-main.utp.json", K, [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": W1}],
                          [{"id": "a1", "title": "نشاط أول (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط الرسم (وهمي)", "goalIds": ["g2"]}], pid="v141-main"))
        old = [session(pg, K[0], day(pg, n), [2, 2]) for n in (7, 6)]
        imp(pg, plan_file("d3d-other.utp.json", K, [{"id": "g1", "term": "long", "text": "هدف من ملف تاني (وهمي)"}, {"id": "g2", "term": "short", "text": "هدف قصير من ملف تاني (وهمي)"}],
                          [{"id": "a1", "title": "نشاط من ملف تاني (وهمي)", "goalIds": ["g2"]}], pid="v141-other"))
        st_ = ev(pg, "async id=>(await ARST.DB.getAll('plans')).filter(r=>r.childId===id).map(r=>r.planId+'@'+r.localRev+':'+r.status)", K[0])
        ed_open(pg, K[0]); ed_reword(pg, "g2", W2); ed_save(pg); session(pg, K[0], day(pg, 2), [3, 3])
        P = prog(pg, K[0]); act = ev(pg, "id=>ARST.Repo.activePlan.get(id).plan.goals.map(g=>g.id+'='+g.text)", K[0]); g2 = next((g for g in P["goals"] if g["text"] == W2), None)
        vt = view_text(pg, old[0]); row = re.search(r"نشاط الرسم \(وهمي\)[^\n]*", vt); row = row.group(0) if row else ""
        res("D3d", W2 in row and W1 not in row, W1 in row and bool(g2 and g2["id"] == "g2" and g2["count"] == 3),
            plans=st_, active_goals=act, goal=g2, old_row=row[:200])
    guard("D3d", d3d)

    def d3e():
        K = ("ar:v141:g0011", "تجريبي صياغة اتغيرت في 1.2.0 (وهمي)"); W1, W2 = "يقفز على رجل واحدة (وهمي)", "يقفز على رجل واحدة خمس مرات (وهمي)"
        O_ = Device(pw, "v141-O3", mobile=False); q = O_.pg; boot(q, BASE2OLD); v_old = ev(q, "ARST.APP.version")
        imp(q, plan_file("d3e.utp.json", K, [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": W1}],
                         [{"id": "a1", "title": "نشاط أول (وهمي)"}, {"id": "a2", "title": "نشاط القفز (وهمي)"}]))
        old = [session_old(q, K[0], day(q, n), [2, 2], ["g2"]) for n in (7, 6)]
        ed_open(q, K[0]); ed_reword(q, "g2", W2); ed_save(q)
        g120, _ = goal_list_text(q, old[0])
        boot(q, BASE2); v_new = ev(q, "ARST.APP.version"); gnew, _ = goal_list_text(q, old[0]); O_.close()
        res("D3e", W2 in gnew and W1 not in gnew, W1 in gnew,
            defect_in_120=W2 in g120 and W1 not in g120, made_with=v_old, opened_with=v_new, old_session_goals_in_120=g120[:200], old_session_goals_in_build=gnew[:200])
    guard("D3e", d3e)

    def d3f():
        K = ("ar:v141:g0012", "تجريبي تفعيل إصدار أقدم (وهمي)"); W1, W2, W3 = "يمسك الكرة (وهمي)", "يمسك الكرة بإيد واحدة (وهمي)", "يمسك الكرة ويرميها (وهمي)"
        imp(pg, plan_file("d3f.utp.json", K, [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": W1}],
                          [{"id": "a1", "title": "نشاط أول (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط الكرة (وهمي)", "goalIds": ["g2"]}]))
        s1 = session(pg, K[0], day(pg, 9), [2, 2])
        ed_open(pg, K[0]); ed_reword(pg, "g2", W2); ed_save(pg); s2 = session(pg, K[0], day(pg, 7), [2, 2])
        v1 = ev(pg, "async id=>(await ARST.DB.getAll('plans')).filter(r=>r.childId===id).sort((a,b)=>a.localRev-b.localRev)[0].id", K[0])
        ev(pg, "async r=>{await ARST.Repo.activatePlan(r);await ARST.Repo.reload();return 1}", v1)
        ed_open(pg, K[0]); ed_reword(pg, "g2", W3); ed_save(pg); s3 = session(pg, K[0], day(pg, 3), [3, 3])
        P = prog(pg, K[0]); g2 = next((g for g in P["goals"] if g["text"] == W3), None)
        rows = {}
        for sid, w in ((s1, W1), (s2, W2), (s3, W3)):
            vt = view_text(pg, sid); m = re.search(r"نشاط الكرة \(وهمي\)[^\n]*", vt); rows[w] = (m.group(0) if m else "")[:160]
        res("D3f", None, bool(g2 and g2["count"] == 3) and all(w in r for w, r in rows.items()), goal=g2, earlier=P["earlier"], rows=rows, versions=versions(pg, K[0]))
    guard("D3f", d3f)

    def e1():
        K = ("ar:v141:g0013", "تجريبي مقارنة الحساب (وهمي)")
        imp(pg, plan_file("e1.utp.json", K, [{"id": "g1", "term": "long", "text": "هدف طويل (وهمي)"}, {"id": "g2", "term": "short", "text": "هدف قصير أول (وهمي)"}, {"id": "g3", "term": "short", "text": "هدف قصير تاني (وهمي)"}],
                          [{"id": "a1", "title": "نشاط أ (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط ب (وهمي)", "goalIds": ["g2"]}, {"id": "a3", "title": "نشاط ج (وهمي)", "goalIds": ["g3"]}, {"id": "a4", "title": "نشاط من غير هدف (وهمي)"}]))
        for n, r in zip((20, 17, 14, 11, 8, 5, 3, 1), ([0, 1, 2, 3], [1, 1, 2, None], [2, 2, 3, 1], [3, 1, None, 0], [2, 3, 3, 2], [1, 2, 0, 3], [3, 3, 2, 1], [2, 0, 1, 2])):
            session(pg, K[0], day(pg, n), r)
        cmp_ = ev(pg, """async id=>{const ap=ARST.Repo.activePlan.get(id),ss=await ARST.Repo.sessions({childId:id}),ix=ARST.Ident?await ARST.Ident.ensure(id):null;
          const strip=P=>JSON.parse(JSON.stringify(P,(k,v)=>k==="key"||k==="wording"||k==="earlier"||k==="earlierGoals"?undefined:v));
          const a=strip(ARST.Progress.summary(ss,ap.plan,ix)),b=strip(ARST.Progress.summary(ss,ap.plan,null));
          const c=JSON.stringify(ARST.Progress.adherence(ss,ap.plan,"","",ix)),d=JSON.stringify(ARST.Progress.adherence(ss,ap.plan,"","",null));
          return {same:JSON.stringify(a)===JSON.stringify(b),sameAdh:c===d,goals:a.goals.map(g=>[g.goal.id,g.count,g.worked,g.mean]),acts:a.activities.length,identity:!!ix}}""", K[0])
        res("E1", None, cmp_["same"] and cmp_["sameAdh"], **cmp_)
    guard("E1", e1)
    D.close()

    # ============================================================== D4 / D5 — what the sheet answered
    def paired(name, kid, url=BASE2, code=None):
        d = Device(pw, name, mobile=False); p_ = d.pg; boot(p_, url)
        imp(p_, plan_file("sync-%s.utp.json" % kid[0].split(":")[-1], kid, G1 + [{"id": "g2", "term": "short", "text": "هدف قصير (وهمي)"}],
                          [{"id": "a1", "title": "نشاط أول (وهمي)", "goalIds": ["g1"]}, {"id": "a2", "title": "نشاط تاني (وهمي)", "goalIds": ["g2"]}]))
        pair(p_, code or new_code()); wait_sync(p_); return d, p_

    def d4a():
        admin("reset"); K = ("ar:v141:s0001", "تجريبي ضياع الرد (وهمي)"); A, p_ = paired("v141-S1", K)
        A.offline["drop_reply"] = 1; sid = session(p_, K[0], day(p_, 2), [2, 2], note="جلسة ضاع ردها (وهمي)")
        for _ in range(60):
            if A.offline.get("dropped"): break
            W(p_, 250)
        secs = wait_sync(p_, timeout=120000); st = sync_state(p_, sid); txt = syncs_text(p_, sid); rows = sheet_rows(sid); A.close()
        res("D4a", st["div"] or "نسخة تانية" in txt, (not st["div"]) and st["acked"] and "وصلت" in txt and len(rows) == 1,
            reply_dropped=A.offline.get("dropped"), seconds=secs, state=st, page=txt[:200], sheet_rows=len(rows))
    guard("D4a", d4a)

    def d4b():
        admin("reset"); K = ("ar:v141:s0002", "تجريبي تعارض حقيقي (وهمي)"); code = new_code()
        A, pa = paired("v141-S1", K, code=code); sid = session(pa, K[0], day(pa, 3), [2, 2], note="جلسة مشتركة (وهمي)"); wait_sync(pa)
        bak = download_backup(pa, "d4b-A.arbak")
        B = Device(pw, "v141-S2", mobile=False); pb = B.pg; boot(pb, BASE2); restore(pb, bak); pair(pb, code); wait_sync(pb)
        edit_session(pa, sid, "تعديل من الجهاز الأول (وهمي)"); wait_sync(pa)
        edit_session(pb, sid, "تعديل من الجهاز التاني (وهمي)"); wait_sync(pb)
        sa, sb = sync_state(pa, sid), sync_state(pb, sid); txt = syncs_text(pb, sid); A.close(); B.close()
        res("D4b", None, sb["div"] and "نسخة تانية" in txt and not sa["div"], device_A=sa, device_B=sb, page_B=txt[:200])
    guard("D4b", d4b)

    def d4c():
        admin("reset"); K = ("ar:v141:s0003", "تجريبي استبدال كامل (وهمي)"); code = new_code()
        A, pa = paired("v141-S1", K, code=code); ids = [session(pa, K[0], day(pa, n), [2, 2]) for n in (4, 3)]; wait_sync(pa)
        bak = download_backup(pa, "d4c-A.arbak"); A.close()
        B = Device(pw, "v141-S3", mobile=False); pb = B.pg; boot(pb, BASE2); out = restore(pb, bak, "replace"); pair(pb, code); wait_sync(pb)
        st = {i: sync_state(pb, i) for i in ids}; rows = {i: len(sheet_rows(i)) for i in ids}; B.close()
        res("D4c", all(s["div"] for s in st.values()), all(s["acked"] and not s["div"] for s in st.values()) and all(n == 1 for n in rows.values()),
            replace_done=(out["done"] or "")[:120], states=st, sheet_rows=rows)
    guard("D4c", d4c)

    def d4d():
        admin("reset"); K = ("ar:v141:s0004", "تجريبي رابط جديد لنفس الشيت (وهمي)")
        A, pa = paired("v141-S1", K); ids = [session(pa, K[0], day(pa, n), [2, 2]) for n in (4, 3)]; wait_sync(pa)
        c2 = recode(new_code(), "https://script.google.com/macros/s/AKfycbNEW_DEPLOYMENT_ID_9876543210/exec")
        ev(pa, "async()=>{await ARST.Sync.unpair();return 1}"); W(pa, 500)   # same as «إلغاء الربط» in the settings; the code box shows only when unpaired
        pair(pa, c2); wait_sync(pa)
        url = ev(pa, "()=>ARST.Sync.cfg().url"); st = {i: sync_state(pa, i) for i in ids}; rows = {i: len(sheet_rows(i)) for i in ids}; A.close()
        res("D4d", all(s["div"] for s in st.values()), all(s["acked"] and not s["div"] for s in st.values()) and all(n == 1 for n in rows.values()),
            new_url=url, states=st, sheet_rows=rows)
    guard("D4d", d4d)

    def d4e():
        admin("reset"); K = ("ar:v141:s0009", "تجريبي تعارض بعد أوفلاين (وهمي)"); code = new_code()
        A, pa = paired("v141-S1", K, code=code); sid = session(pa, K[0], day(pa, 3), [2, 2], note="جلسة مشتركة (وهمي)"); wait_sync(pa)
        bak = download_backup(pa, "d4e-A.arbak")
        B = Device(pw, "v141-S2", mobile=False); pb = B.pg; boot(pb, BASE2); restore(pb, bak); pair(pb, code); wait_sync(pb)
        B.set_offline(True); W(pb, 500); edit_session(pb, sid, "تعديل من الجهاز التاني وهو أوفلاين (وهمي)")
        ev(pb, "async()=>{try{await ARST.Sync.run(true)}catch(e){}return 1}"); W(pb, 1500)
        tried_offline = ev(pb, "id=>{const a=ARST.Sync.acks.get(id);return a&&a.t?a.t:null}", sid)
        edit_session(pa, sid, "تعديل من الجهاز الأول (وهمي)"); wait_sync(pa)
        B.set_offline(False); W(pb, 500); ev(pb, "()=>{ARST.Sync.kick(0);return 1}"); wait_sync(pb, timeout=120000)
        sb = sync_state(pb, sid); txt = syncs_text(pb, sid); A.close(); B.close()
        res("D4e", None, sb["div"] and "نسخة تانية" in txt, device_B=sb, attempt_marker_while_offline=tried_offline, page_B=txt[:200])
    guard("D4e", d4e)

    def d4f():
        admin("reset"); K = ("ar:v141:s0011", "تجريبي تعارض مع نت ضعيف (وهمي)"); code = new_code()
        A, pa = paired("v141-S1", K, code=code); sid = session(pa, K[0], day(pa, 3), [2, 2], note="جلسة مشتركة (وهمي)"); wait_sync(pa)
        bak = download_backup(pa, "d4f-A.arbak")
        B = Device(pw, "v141-S2", mobile=False); pb = B.pg; boot(pb, BASE2); restore(pb, bak); pair(pb, code); wait_sync(pb)
        B.offline["on"] = True   # weak signal: requests to the sheet are aborted, the browser still reports «online»
        edit_session(pb, sid, "تعديل من الجهاز التاني والنت ضعيف (وهمي)")
        ev(pb, "async()=>{try{await ARST.Sync.run(true)}catch(e){}return 1}"); W(pb, 1500)
        online = ev(pb, "()=>navigator.onLine"); marker_ = ev(pb, "id=>{const a=ARST.Sync.acks.get(id);return a&&a.t?a.t:null}", sid)
        edit_session(pa, sid, "تعديل من الجهاز الأول (وهمي)"); wait_sync(pa)
        B.offline["on"] = False; ev(pb, "()=>{ARST.Sync.kick(0);return 1}"); wait_sync(pb, timeout=120000)
        sb = sync_state(pb, sid); txt = syncs_text(pb, sid); row = sheet_rows(sid); A.close(); B.close()
        res("D4f", (not sb["div"]) and sb["acked"] and "وصلت" in txt, sb["div"] and "نسخة تانية" in txt,
            device_B=sb, browser_online_during_failure=online, attempt_marker=marker_, page_B=txt[:200],
            sheet_note=(row[0].get("ملاحظات") if row else None))
    guard("D4f", d4f)

    BAD_ID_JS = """async([src,id,note])=>{const s=await ARST.Repo.session(src);const n=Object.assign({},s,{id,nonce:'',notes:note});delete n._rev;delete n._upd;
      await ARST.Repo.saveSession(n,{isNew:true,note:'v141: جلسة بمعرف غير معتاد (محاكاة)'});ARST.Sync.kick(0);return id}"""
    def d5a():
        admin("reset"); K = ("ar:v141:s0005", "تجريبي جلسة مرفوضة (وهمي)"); A, p_ = paired("v141-S1", K)
        ok_id = session(p_, K[0], day(p_, 3), [2, 2]); wait_sync(p_)
        bad = ev(p_, BAD_ID_JS, [ok_id, "s-مرفوضة-" + str(int(time.time())), "جلسة معرفها مش مقبول عند الخادم (وهمي)"])
        cnt = count_posts(A, bad); W(p_, 2500); wait_sync(p_, timeout=60000); n1 = cnt["n"]; W(p_, 12000); n2 = cnt["n"]
        st = sync_state(p_, bad); txt = syncs_text(p_, bad); okst = sync_state(p_, ok_id); rows = sheet_rows(bad); A.close()
        res("D5a", st["st"] == "rejected" and st["acked"] and "وصلت" in txt,
            (not st["acked"]) and not st["pending"] and "رفض" in txt and okst["acked"] and len(rows) == 0 and n2 == n1,
            state=st, page=txt[:220], other_session=okst, sheet_rows=len(rows), sends_first=n1, sends_after_12s=n2)
    guard("D5a", d5a)

    def d5c():
        admin("reset"); K = ("ar:v141:s0006", "تجريبي ترقية مع جلسة مرفوضة (وهمي)"); A, p_ = paired("v141-S1", K, url=BASE140)
        ok_id = session(p_, K[0], day(p_, 3), [2, 2]); wait_sync(p_)
        bad = ev(p_, BAD_ID_JS, [ok_id, "s-مرفوضة-ترقية-" + str(int(time.time())), "جلسة مرفوضة قبل الترقية (وهمي)"]); W(p_, 2500); wait_sync(p_, timeout=60000)
        st0 = sync_state(p_, bad); boot(p_, BASE2); W(p_, 2500); st1 = sync_state(p_, bad); txt = syncs_text(p_, bad); A.close()
        res("D5c", st0["st"] == "rejected" and st1["acked"] and "وصلت" in txt, st0["st"] == "rejected" and (not st1["acked"]) and "رفض" in txt, made_with_140=st0, opened_with_build=st1, page=txt[:220])
    guard("D5c", d5c, [("AR_V140", BASE140)])

    def d5d():
        admin("reset"); K = ("ar:v141:s0007", "تجريبي حالة مجهولة (وهمي)"); A, p_ = paired("v141-S1", K)
        target = {"on": False}   # from the moment the test session is saved, every ack the sheet sends this device gets an unknown status
        def rewrite(route):
            u = route.request.url; path = u.split("script.google.com", 1)[1]
            if A.offline["on"]: route.abort("internetdisconnected"); return
            resp = route.fetch(url=GAS + path, max_redirects=0)
            if resp.status in (301, 302, 303):
                p2 = resp.headers.get("location", "").split("script.googleusercontent.com", 1)[1]
                body = urllib.request.urlopen(GAS + p2, timeout=60).read()
                try:
                    j = json.loads(body)
                    for a in j.get("acks") or []:
                        if target["on"]: a["status"] = "quarantined"
                    body = json.dumps(j, ensure_ascii=False).encode("utf-8")
                except Exception: pass
                route.fulfill(status=200, headers={"access-control-allow-origin": "*", "content-type": "application/json; charset=utf-8"}, body=body)
            else: route.fulfill(response=resp)
        A.ctx.route("https://script.google.com/**", rewrite)
        target["on"] = True; sid = session(p_, K[0], day(p_, 2), [2, 2]); ev(p_, "()=>{ARST.Sync.kick(0);return 1}")
        W(p_, 3000); wait_sync(p_, timeout=60000); st = sync_state(p_, sid); txt = syncs_text(p_, sid); A.close()
        res("D5d", st["st"] == "quarantined" and st["acked"] and "وصلت" in txt, st["st"] == "quarantined" and not st["acked"] and "وصلت" not in txt, state=st, page=txt[:220])
    guard("D5d", d5d)

    def d5e():
        admin("reset"); K = ("ar:v141:s0008", "تجريبي معرف طويل (وهمي)"); A, p_ = paired("v141-S1", K)
        src = session(p_, K[0], day(p_, 3), [2, 2]); wait_sync(p_)
        long_id = "s-" + "x" * 170; cnt = count_posts(A, long_id)
        ev(p_, BAD_ID_JS, [src, long_id, "جلسة معرفها أطول من المسموح (وهمي)"])
        normal = session(p_, K[0], day(p_, 1), [1, 1], note="جلسة عادية جنبها (وهمي)")
        W(p_, 20000); n20 = cnt["n"]
        st = sync_state(p_, long_id); txt = syncs_text(p_, long_id); stn = sync_state(p_, normal)
        rows_trunc = len(sheet_rows(long_id[:160])); A.close()
        res("D5e", n20 >= 10, n20 <= 3 and not st["pending"] and stn["acked"] and "تأكيد" in txt,
            sends_in_20s=n20, state=st, page=txt[:220], normal_session=stn, sheet_rows_with_cut_id=rows_trunc)
    guard("D5e", d5e)

    def d5f():
        admin("reset"); K = ("ar:v141:s0010", "تجريبي رفض في 1.2.0 (وهمي)"); A, p_ = paired("v141-S1", K, url=BASE2OLD); v_old = ev(p_, "ARST.APP.version")
        ok_id = session_old(p_, K[0], day(p_, 3), [2, 2]); wait_sync(p_)
        bad = ev(p_, BAD_ID_JS, [ok_id, "s-مرفوضة-120-" + str(int(time.time())), "جلسة مرفوضة في 1.2.0 (وهمي)"]); W(p_, 2500); wait_sync(p_, timeout=60000)
        st0 = sync_state(p_, bad); boot(p_, BASE2); W(p_, 2500); st1 = sync_state(p_, bad); txt = syncs_text(p_, bad); A.close()
        res("D5f", st0["st"] == "rejected" and st1["acked"], st0["st"] == "rejected" and (not st1["acked"]) and "رفض" in txt, defect_in_120=st0["st"] == "rejected" and st0["acked"], made_with=v_old, state_in_120=st0, opened_with_build=st1, page=txt[:200])
    guard("D5f", d5f)

    def r1():
        admin("reset"); K = ("ar:v141:r0101", "تجريبي الرجوع لإصدار أقدم (وهمي)"); A, p_ = paired("v141-RB", K)
        ed_open(p_, K[0]); ng = ed_add_goal(p_, "هدف مضاف قبل الرجوع (وهمي)"); ed_link(p_, "a2", ng); ed_save(p_)
        ok_id = session(p_, K[0], day(p_, 4), [2, 2]); wait_sync(p_)
        bad = ev(p_, BAD_ID_JS, [ok_id, "s-مرفوضة-رجوع-" + str(int(time.time())), "جلسة مرفوضة قبل الرجوع (وهمي)"]); W(p_, 2500); wait_sync(p_, timeout=60000)
        long_id = "s-" + "y" * 170; ev(p_, BAD_ID_JS, [ok_id, long_id, "جلسة من غير تأكيد قبل الرجوع (وهمي)"]); W(p_, 16000)
        made = {"version": ev(p_, "ARST.APP.version"), "channel_tag": ev(p_, "()=>ARST.Meta.get('channel',null)"), "goal_id": ng, "counts": counts(p_),
                "states": {k: sync_state(p_, i) for k, i in (("delivered", ok_id), ("rejected", bad), ("unconfirmed", long_id))},
                "snapshot": [a["snap"] for a in sess(p_, ok_id)["acts"]]}
        out = {}; A.offline["on"] = True   # the sheet is unreachable from here on (the app itself still loads): the older versions cannot rewrite the sync records
        for tag, url in (("1.4.0", BASE140), ("1.2.0", BASE2OLD)):
            n0 = len(errs_of("v141-RB")); boot(p_, url); W(p_, 1500); v = ev(p_, "ARST.APP.version"); c = counts(p_)
            go(p_, "#/child/" + K[0], 900); child_ok = K[1] in p_.inner_text("#view"); vt = view_text(p_, ok_id)
            st = {k: ev(p_, "async id=>{const s=await ARST.Repo.session(id);return s?ARST.Sync.acked(id,s._rev):null}", i) for k, i in (("delivered", ok_id), ("rejected", bad))}
            out[tag] = {"version": v, "counts": {k: c[k] for k in ("children", "sessions", "live")}, "child_page": child_ok, "session_page": "نشاط" in vt,
                        "acked": st, "page_errors": errs_of("v141-RB")[n0:][:3]}
        A.close()
        ok_all = all(o["counts"]["sessions"] == made["counts"]["sessions"] and o["counts"]["children"] == made["counts"]["children"] and o["child_page"] and o["session_page"]
                     and o["acked"]["delivered"] is True and o["acked"]["rejected"] is False and not o["page_errors"] for o in out.values())
        res("R1", None, ok_all, made=made, opened=out)
    guard("R1", r1, [("AR_V140", BASE140)])

    gas_stop()
R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S"); R["net"] = {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}; R["errors"] = ERRS[:20]
save_json("results-v141.json", R)
rows = {k: v for k, v in R.items() if re.match(r"^[DER]\d", k)}
log("SUMMARY", json.dumps({k: ("skip" if "skipped" in v else "error" if "error" in v else "info" if v.get("info") else {"defect": v["defect"], "fixed": v["fixed"]}) for k, v in rows.items()}, ensure_ascii=False))

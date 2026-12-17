"""lab130 (ط-تطوير 1.3.0) helpers — copied from the ط0 harness; everything runs on COPIES inside /home/claude/lab132, never on the delivered package.
   Fake data only. The "sheet" is the real Code.gs (copy) running in the local Apps Script emulator (gas_mock.js)."""
import os, sys, json, time, hashlib, threading, functools, subprocess, urllib.request, urllib.parse, http.server, socketserver

LAB = os.environ["AR_LAB"]
SITE, OUT, DATA, PROF = LAB + "/site", LAB + "/out", LAB + "/data", LAB + "/profiles"
GEN = DATA + "/gen"
APORT, GPORT = 8781, 8790
BASE2 = f"http://127.0.0.1:{APORT}/app2/index.html"
BASE2OLD = f"http://127.0.0.1:{APORT}/app2old/index.html"
BASE1 = f"http://127.0.0.1:{APORT}/app1/app1.html"
GAS = f"http://127.0.0.1:{GPORT}"
CHROME = "/usr/bin/google-chrome"
FONTS = LAB + "/fonts"
os.makedirs(OUT, exist_ok=True); os.makedirs(GEN, exist_ok=True); os.makedirs(PROF, exist_ok=True)

NET = {"blocked": [], "google_intercepted": 0, "fonts_local": 0, "local": 0}
ERRS = []

# ------------------------------------------------------------------ static server (no chdir)
class _H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map, **{".webmanifest": "application/manifest+json", ".js": "text/javascript"})
_httpd = None
def serve():
    global _httpd
    if _httpd: return _httpd
    socketserver.TCPServer.allow_reuse_address = True
    _httpd = http.server.ThreadingHTTPServer(("127.0.0.1", APORT), functools.partial(_H, directory=SITE))
    threading.Thread(target=_httpd.serve_forever, daemon=True).start()
    return _httpd

# ------------------------------------------------------------------ emulated sheet (real Code.gs copy)
_gas = None
def gas_start():
    global _gas
    if _gas and _gas.poll() is None: return
    _gas = subprocess.Popen(["node", LAB + "/harness/gas_server.js", str(GPORT), LAB + "/gas"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=LAB + "/harness")
    for _ in range(60):
        try: urllib.request.urlopen(GAS + "/__nope", timeout=1)
        except urllib.error.HTTPError: return
        except Exception: time.sleep(0.2)
    raise RuntimeError("gas emulator did not start")
def gas_stop():
    if _gas and _gas.poll() is None: _gas.terminate()
def admin(op, **kw):
    req = urllib.request.Request(GAS + "/__admin", data=json.dumps(dict(op=op, **kw)).encode(), method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=30).read())
def gas_mode(m): return admin("mode", mode=m)   # (C3) ok | down | html | slow | slow1 | storeerr
def swap_code(which):
    """(C3) run another Code.gs under the same sheet data: which = "s1" (archived 1.0.0), "s3" (C3) or "gas" (this run's default)"""
    return admin("swapcode", dir=LAB + ("/gas" if which == "gas" else "/gas-" + which))
def post_raw(body):
    """(C3) one POST to the emulated web app exactly as a device sends it (follows the 302 like the browser); returns the JSON reply"""
    rq = urllib.request.Request(GAS + "/macros/s/AKfycbTEST_DEPLOYMENT_ID_0123456789/exec", data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                headers={"Content-Type": "text/plain;charset=utf-8"}, method="POST")
    class NoRedir(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    try: urllib.request.build_opener(NoRedir).open(rq, timeout=60); raise RuntimeError("expected a 302")
    except urllib.error.HTTPError as e:
        if e.code != 302: raise
        loc = e.headers.get("Location", "").split("script.googleusercontent.com", 1)[1]
    return json.loads(urllib.request.urlopen(GAS + loc, timeout=60).read())
def sheet(name):
    d = admin("state")["sheets"].get(name) or []
    head = d[0] if d else []
    return [dict(zip(head, r)) for r in d[1:]]

# ------------------------------------------------------------------ routes: local only + Google intercepted + fonts from the lab copy
def _font_css(url):
    q = urllib.parse.urlparse(url).query; out = []
    MAP = {"IBM Plex Sans Arabic": "ibm-plex-sans-arabic", "Montserrat": "montserrat", "Cairo": "cairo", "Amiri": "amiri"}
    for f in urllib.parse.parse_qs(q).get("family", []):
        name, _, spec = f.partition(":"); pkg = MAP.get(name.replace("+", " "))
        if not pkg: continue
        ws = spec[5:].split(";") if spec.startswith("wght@") else ["400"]
        for w in ws:
            p = f"{FONTS}/{pkg}/{w}.css"
            if os.path.exists(p): out.append(open(p).read().replace("url(./files/", f"url(https://fonts.gstatic.com/local/{pkg}/files/"))
    return "\n".join(out)

def install_routes(ctx, tag, offline_flag):
    def guard(route):
        u = route.request.url
        if u.startswith("http://127.0.0.1") or u.startswith("data:") or u.startswith("blob:"):
            NET["local"] += 1; route.continue_(); return
        NET["blocked"].append({"ctx": tag, "url": u[:160]}); route.abort()
    ctx.route("**/*", guard)  # registered first → runs last
    def gcss(route):
        NET["fonts_local"] += 1
        route.fulfill(status=200, content_type="text/css", body=_font_css(route.request.url), headers={"access-control-allow-origin": "*"})
    def gfile(route):
        parts = urllib.parse.urlparse(route.request.url).path.split("/")
        p = f"{FONTS}/{parts[2]}/files/{parts[4]}" if len(parts) > 4 else ""
        if p and os.path.exists(p):
            NET["fonts_local"] += 1
            route.fulfill(status=200, body=open(p, "rb").read(), content_type="font/woff2" if p.endswith("2") else "font/woff", headers={"access-control-allow-origin": "*"})
        else:
            NET["blocked"].append({"ctx": tag, "url": route.request.url[:160]}); route.abort()
    ctx.route("https://fonts.googleapis.com/**", gcss)
    ctx.route("https://fonts.gstatic.com/**", gfile)
    def g(route):
        u = route.request.url; path = u.split("script.google.com", 1)[1]
        if offline_flag["on"]: route.abort("internetdisconnected"); return
        NET["google_intercepted"] += 1
        resp = route.fetch(url=GAS + path, max_redirects=0, timeout=120000)   # (C3 test fix 1) the emulator may answer after 40 s (slow1); Playwright's default 30 s gave up first
        if resp.status in (301, 302, 303):
            p2 = resp.headers.get("location", "").split("script.googleusercontent.com", 1)[1]
            body = urllib.request.urlopen(GAS + p2, timeout=60).read()
            if offline_flag.get("drop_reply", 0) > 0 and route.request.method == "POST" and '"kind":"sessions"' in (route.request.post_data or ""):
                # الطلب وصل للشيت واتسجّل، بس الرد ضاع (زي قفل الصفحة أو تحديثها أثناء الإرسال)
                offline_flag["drop_reply"] -= 1; offline_flag.setdefault("dropped", []).append(len(body)); route.abort("connectionreset"); return
            try: route.fulfill(status=200, headers={"access-control-allow-origin": "*", "content-type": "application/json; charset=utf-8"}, body=body)
            except Exception: NET.setdefault("late_replies", 0); NET["late_replies"] += 1   # (C3) the page gave up first (timeout): the reply arrives late and is dropped
        else:
            route.fulfill(response=resp)
    def gu(route):
        if offline_flag["on"]: route.abort("internetdisconnected"); return
        path = route.request.url.split("script.googleusercontent.com", 1)[1]
        route.fulfill(response=route.fetch(url=GAS + path))
    ctx.route("https://script.google.com/**", g)
    ctx.route("https://script.googleusercontent.com/**", gu)

# ------------------------------------------------------------------ devices = separate persistent Chrome profiles
class Device:
    def __init__(self, pw, name, mobile=True, fresh=True):
        self.name, self.offline = name, {"on": False}
        d = PROF + "/" + name
        if fresh and os.path.exists(d): subprocess.run(["rm", "-rf", d], check=True)
        kw = dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True) if mobile else dict(viewport={"width": 1280, "height": 900})
        self.ctx = pw.chromium.launch_persistent_context(d, executable_path=CHROME, args=["--no-sandbox", "--disable-background-networking"],
                                                         locale="ar-EG", timezone_id="Africa/Cairo", accept_downloads=True, **kw)
        install_routes(self.ctx, name, self.offline)
        self.pg = self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
        self.pg.set_default_timeout(30000)
        self.pg.on("pageerror", lambda e: ERRS.append((name, "pageerror", str(e)[:200])))
        self.pg.on("dialog", lambda dl: (ERRS.append((name, "dialog", dl.message[:200])), dl.accept()))
    def set_offline(self, on):
        self.offline["on"] = on; self.ctx.set_offline(on)
    def close(self): self.ctx.close()

# ------------------------------------------------------------------ App2 helpers
W = lambda pg, ms=350: pg.wait_for_timeout(ms)
ev = lambda pg, js, a=None: pg.evaluate(js, a)
def boot2(pg):
    pg.goto(BASE2); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 500)
def go(pg, h, ms=500): ev(pg, "h=>ARST.UI.go(h)", h); W(pg, ms)
def modal_open(pg): return ev(pg, "!!document.querySelector('#modal:not([hidden]) [data-mv]')")
def modal_text(pg): return pg.inner_text("#modal") if modal_open(pg) else ""
def modal_btn(pg, i): pg.click(f'#modal [data-mv="{i}"]'); W(pg, 350)
def clear_modals(pg):
    seen = []
    for _ in range(4):
        if not modal_open(pg): break
        t = pg.inner_text("#modal"); seen.append(t[:200])
        modal_btn(pg, 1 if ("جلسة مسجلة بالفعل" in t or "جلسة لم تُحفظ" in t) else 0)
    return seen

def import_file(pg, path, pw=None):
    """يفتح شاشة الاستيراد ويرفع الملف ويرجّع صفوف شاشة المراجعة زي ما الأخصائي شايفها"""
    go(pg, "#/import", 500)
    if ev(pg, "!!document.querySelector('[data-a=impReset]')"): pg.click("[data-a=impReset]"); W(pg)
    pg.set_input_files("#impFile", path)
    if pw:
        pg.wait_for_selector("#pwIn", timeout=10000); pg.fill("#pwIn", pw); pg.click("#pwOk"); W(pg, 300)
    for _ in range(80):
        if ev(pg, "!!document.querySelector('[data-a=impApply]')"): break
        if modal_open(pg): return {"error": modal_text(pg)}
        W(pg, 250)
    W(pg, 300)
    return review_rows(pg)

def review_rows(pg):
    return ev(pg, """()=>{const st=ARST.UI.imp;if(!st)return null;const cards=[...document.querySelectorAll('.card.imp')];
      return {integrity:st.res.integrity,format:st.res.format,rows:st.rows.map((r,i)=>{const c=cards[i];return {
        name:(r.it.child||{}).name||'',id:(r.it.child||{}).id||'',dob:(r.it.child||{}).dob||'',match:r.match,tag:c?(c.querySelector('.tag')||{}).textContent:'',
        childAction:r.childAction,childOptions:c?[...c.querySelectorAll('.imp-child option')].map(o=>o.textContent):[],cand:r.cand?{id:r.cand.id,name:r.cand.name}:null,
        planState:r.planState,planAction:r.planAction,planOptions:c?[...c.querySelectorAll('.imp-plan option')].map(o=>o.textContent):[],
        legacy:r.it.legacy.length,legacyNew:r.legacyNew,withLegacy:r.withLegacy,legacyBoxChecked:c&&c.querySelector('.imp-leg')?c.querySelector('.imp-leg').checked:null,
        goals:r.it.plan?r.it.plan.goals.length:null,acts:r.it.plan?r.it.plan.activities.length:null,phases:r.it.plan?(r.it.plan.phases||[]).length:null}})}}""")

def set_row(pg, i, child=None, plan=None, legacy=None):
    if child is not None: pg.select_option(f'.imp-child[data-i="{i}"]', child); W(pg, 300)
    if plan is not None: pg.select_option(f'.imp-plan[data-i="{i}"]', plan); W(pg, 200)
    if legacy is not None:
        box = pg.locator(f'.imp-leg[data-i="{i}"]')
        if box.is_checked() != legacy: box.click(); W(pg, 150)

def apply_import(pg):
    pg.click("[data-a=impApply]"); pg.wait_for_selector(".ok-card", timeout=30000); W(pg, 400)
    return ev(pg, "()=>({summary:ARST.UI.imp&&ARST.UI.imp.summary||null,text:document.querySelector('.ok-card').innerText})")

def cancel_import(pg):
    if ev(pg, "!!document.querySelector('[data-a=impReset]')"): pg.click("[data-a=impReset]"); W(pg)

def children(pg, deleted=False):
    return ev(pg, "d=>ARST.Repo.childList(d).map(c=>({id:c.id,name:c.name,dob:c.dob,aliases:c.aliases||[],del:c._del||0,rev:c._rev}))", deleted)

def counts(pg):
    return ev(pg, """async()=>{const A=ARST,g=n=>A.DB.getAll(n);const ss=await A.Repo.sessions({includeDeleted:true});
      const plans=await g('plans');return {children:(await g('children')).filter(r=>!r.del).length,childrenAll:(await g('children')).length,plans:plans.length,
      activePlans:plans.filter(p=>p.status==='active'&&!p.del).length,sessions:ss.length,live:ss.filter(s=>!s._del).length,
      audit:(await g('audit')).length,snapshots:(await g('snapshots')).length}}""")

def fingerprint(pg):
    """بصمة بيانات الجهاز: الأطفال والخطط والجلسات (السجلات نفسها) — مستقلة عن الترتيب"""
    raw = ev(pg, """async()=>{const o={};for(const n of ['children','plans','sessions']){o[n]=(await ARST.DB.getAll(n)).map(r=>JSON.stringify(r)).sort()}return o}""")
    return hashlib.sha256(json.dumps(raw, ensure_ascii=False, sort_keys=True).encode()).hexdigest(), {k: len(v) for k, v in raw.items()}

def plan_of(pg, cid):
    return ev(pg, """id=>{const a=ARST.Repo.activePlan.get(id);if(!a)return null;const p=a.plan;return {title:p.title,domain:p.domain,goals:p.goals.length,acts:p.activities.length,
      phases:(p.phases||[]).length,assessment:!!p.assessment,summary:p.assessment&&p.assessment.summary?p.assessment.summary.slice(0,80):'',version:p.version||null,localRev:a.rec.localRev||null,hash:p.contentHash||''}}""", cid)

def sessions_of(pg, cid):
    return ev(pg, """async id=>(await ARST.Repo.sessions({childId:id})).map(s=>({id:s.id,date:s.date,rev:s._rev,notes:s.notes||'',legacy:!!(s.source&&s.source.type==='ar-assessment-legacy'),
      acts:(s.activities||[]).map(a=>a.response)}))""", cid)

def pair(pg, code):
    go(pg, "#/settings", 600)
    pg.fill("#syncCode", code); pg.click("[data-a=syncPair]"); W(pg, 700)
    pg.click("#pairGo"); pg.wait_for_function("()=>location.hash==='#/settings'", timeout=20000); W(pg, 1500)
    return pg.inner_text("#syncCard")

def wait_sync(pg, timeout=30000):
    """بتستنى لحد ما مفيش جلسات مستنية الإرسال (بتقرا الطابور من قاعدة الجهاز نفسها كل ربع ثانية)"""
    t0 = time.time(); st = None
    while (time.time() - t0) * 1000 < timeout:
        st = ev(pg, "async()=>({on:ARST.Sync.on(),d:(await ARST.Sync.dirty()).length,r:!!ARST.Sync.running})")
        if st["on"] and st["d"] == 0 and not st["r"]:
            W(pg, 300); return round(time.time() - t0, 2)
        W(pg, 250)
    raise TimeoutError("sync not finished: " + json.dumps(st))

def pending(pg): return ev(pg, "async()=>(await ARST.Sync.dirty()).length")

def record(pg, kid, resp=3, note=None, date=None, from_home=True):
    """يسجّل جلسة من الشاشة السريعة زي الأخصائي ويرجّع عدد اللمسات من الرئيسية لحد الحفظ"""
    taps = 0
    if from_home:
        go(pg, "#/", 500)
        sel = f'a[href="#/session/new/{urllib.parse.quote(kid, safe="")}"]'
        if ev(pg, "s=>!!document.querySelector(s)", sel):
            pg.click(sel); taps += 1; W(pg, 700)
        else:
            go(pg, "#/session/new/" + kid, 700)
    else:
        go(pg, "#/session/new/" + kid, 700)
    pre = clear_modals(pg)
    if date:
        ev(pg, "()=>{const d=document.querySelector('details.when');if(d)d.open=true}")
        pg.fill('[data-f="date"]', date); pg.dispatch_event('[data-f="date"]', "change"); W(pg, 150)
    acts = pg.locator(".act"); k = acts.count()
    for i in range(k):
        r = resp if isinstance(resp, int) else resp[i % len(resp)]
        acts.nth(i).locator(f".rb.r{r}").click(); taps += 1; W(pg, 40)
    if note: pg.fill('[data-f="notes"]:not([data-alt])', note)
    W(pg, 150); pg.click("#saveBtn"); taps += 1; W(pg, 400)
    post = clear_modals(pg)
    pg.wait_for_function("()=>!ARST.UI.form", timeout=15000); W(pg, 250)
    return {"taps": taps, "activities": k, "modals": pre + post}

def edit_session(pg, sid, note):
    go(pg, "#/session/edit/" + sid, 800); clear_modals(pg)
    pg.fill('[data-f="notes"]:not([data-alt])', note); W(pg, 150)
    pg.click("#saveBtn"); W(pg, 500); clear_modals(pg)
    pg.wait_for_function("()=>!ARST.UI.form", timeout=15000); W(pg, 300)

def save_json(name, obj):
    with open(OUT + "/" + name, "w", encoding="utf-8") as f: json.dump(obj, f, ensure_ascii=False, indent=1)

def log(*a):
    print(*a, flush=True)

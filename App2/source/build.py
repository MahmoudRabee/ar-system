#!/usr/bin/env python3
"""Build AR Session Tracker as ONE self-contained HTML file (+ optional deploy files for hosting).
   - SENSORY library/stages are copied verbatim from App 1 (same exercise numbers) and evaluated by node to JSON.
   - AR identity images come from the approved assets (patch/assets.json) — not redrawn.
"""
import json, re, subprocess, hashlib, shutil, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
CHANNEL = os.environ.get("AR_CHANNEL", "release")
assert re.fullmatch(r"[a-z]{3,12}", CHANNEL), "AR_CHANNEL must be a short lowercase word"
DIST = os.path.join(ROOT, "dist" if CHANNEL == "release" else "dist-" + CHANNEL)
# (1.4.0) نسخة تجريبية/تطوير معزولة: قاعدة بيانات وتخزين وقناة بأسماء تانية، ومن غير أي اتصال بالشبكة، وشريط واضح.
# كده فتحها في نفس المتصفح أو من نفس المكان ما يقدرش يلمس بيانات النسخة الحقيقية، ونسخها الاحتياطية بتترفض في الحقيقية.
ISOLATE = [('name:"ar_session_tracker",version:2', 'name:"ar_session_tracker__%s",version:2'),
           ('BroadcastChannel("ar-session-tracker")', 'BroadcastChannel("ar-session-tracker__%s")'),
           ('"arst_', '"arst%s_'), ('"ar-session-sync"', '"ar-session-sync__%s"'), ('channel:"release"', 'channel:"%s"')]
APP1_SHA256 = "82c63fa89cabfb058debe2413131fae12b13d300ab5ebb6c93a2389a014fa0af"
APP1 = os.environ.get("AR_APP1") or os.path.join(
    ROOT, "..", "..", "App1-Sensory-Assessment",
    "Sensory-Assessment-Treatment-Planning-v9.1.0.html")
ASSETS = os.path.join(ROOT, "assets.json")
DEPLOY_ICONS = os.path.join(ROOT, "..", "hosting")

def read(p): return open(p, encoding="utf-8").read()

def sensory_json():
    with open(APP1, "rb") as src:
        raw = src.read()
    if hashlib.sha256(raw).hexdigest() != APP1_SHA256:
        raise ValueError("APP1_SHA256_MISMATCH: expected approved App1 9.1.0")
    s = raw.decode("utf-8").replace("\r\n", "\n")
    m1 = re.search(r"const EX_TAGS=(\[.*?\]);\n", s)
    m2 = re.search(r"const EXLIB=(\[\[.*?\]\]);\n", s)
    m3 = re.search(r"const STAGES=(\[[\s\S]*?\]);\n", s)
    assert m1 and m2 and m3, "SENSORY source not found in App 1"
    js = "const EX_TAGS=%s;const EXLIB=%s;const STAGES=%s;process.stdout.write(JSON.stringify({EX_TAGS,EXLIB,STAGES}))" % (m1.group(1), m2.group(1), m3.group(1))
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    assert len(d["EX_TAGS"]) >= 10 and len(d["EXLIB"]) > 50 and len(d["STAGES"]) == 5
    return out, d

def build():
    os.makedirs(DIST, exist_ok=True)
    sens, d = sensory_json()
    a = json.load(open(ASSETS))
    b64 = {k: a["b64"][k] for k in ("icon", "mark", "sig")}
    css = read(os.path.join(SRC, "styles.css"))
    js = [read(os.path.join(SRC, f)) for f in ("core.js", "ui1.js", "childfile.js", "reports.js", "ui2.js", "voice.js", "sync.js")]
    if CHANNEL != "release":
        for pat, sub in ISOLATE:   # (names chosen so they don't shadow the assets dict «a» used by the template)
            n = sum(x.count(pat) for x in js); assert n >= 1, "isolation pattern not found: " + pat
            js = [x.replace(pat, sub % CHANNEL if "%s" in sub else sub) for x in js]
        assert not any('"ar_session_tracker"' in x or 'name:"ar_session_tracker",' in x for x in js)
    app = re.search(r'const APP=\{name:"([^"]+)",version:"([^"]+)",build:"([^"]+)",updated:"([^"]+)"', js[0])
    name, ver, bld, upd = app.groups()
    font_links = '''<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&amp;family=Montserrat:wght@500;600;700&amp;display=swap" rel="stylesheet">
'''
    report_font = font_links.splitlines()[1]
    csp = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
           "font-src 'self' https://fonts.gstatic.com data:; img-src 'self' data: blob:; connect-src 'self' https://script.google.com https://script.googleusercontent.com; worker-src 'self'; "
           "manifest-src 'self'; frame-src 'self' blob: data: about:; object-src 'none'; base-uri 'none'; form-action 'none'")
    if CHANNEL != "release":   # نسخة تجريبية: مفيش أي اتصال بالشبكة (ولا ربط بشيت حقيقي)
        font_links = report_font = ""
        csp = csp.replace(" https://fonts.googleapis.com", "").replace(" https://fonts.gstatic.com", "")
        csp = csp.replace("connect-src 'self' https://script.google.com https://script.googleusercontent.com", "connect-src 'none'")
        assert "connect-src 'none'" in csp
    nav = [("#/", "home", "🏠", "الأطفال"), ("#/day", "day", "📅", "اليوم"), ("#/month", "month", "🗓️", "الشهر"), ("#/records", "records", "🔎", "السجلات"), ("#/more", "more", "☰", "المزيد")]
    html = f'''<!DOCTYPE html>
<!--
  {name} v{ver} ({bld}) — {upd}
  تطبيق مستقل لتسجيل ومتابعة الجلسات العلاجية · يعمل بدون إنترنت · ملف واحد
  Designed & Developed by Ahmed Rabie · Intellectual Property © Ahmed Rabie
-->
<html lang="ar" dir="rtl" data-theme="auto">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<meta name="theme-color" content="#0B2D6B">
<meta name="author" content="Ahmed Rabie">
<meta name="description" content="{name} — تسجيل ومتابعة الجلسات العلاجية. Designed &amp; Developed by Ahmed Rabie">
<meta name="application-name" content="{name}">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="AR Sessions">
<title>{"[" + CHANNEL.upper() + "] " if CHANNEL != "release" else ""}{name} — متابعة الجلسات</title>
<link rel="icon" type="image/png" href="data:image/png;base64,{a["fav"]}">
{font_links}<style>
{css}
</style>
</head>
<body class="booting{" chan-" + CHANNEL if CHANNEL != "release" else ""}">{('<div class="chan-banner" role="status">🧪 نسخة تجريبية («' + CHANNEL + '») — للبيانات الوهمية بس، ومنفصلة تمامًا عن النسخة الحقيقية على الجهاز. ما تدخلش فيها بيانات أطفال حقيقية.</div>') if CHANNEL != "release" else ""}
<header class="top">
  <a class="brand" href="#/" aria-label="{name} — الرئيسية"><img src="data:image/webp;base64,{b64["icon"]}" alt="AR"><span><b>{name}</b><small>متابعة الجلسات · Ahmed Rabie</small></span></a>
  <span class="grow"></span>
  <span id="saveState" class="pill" role="status" aria-live="polite" hidden></span>
</header>
<nav id="nav" aria-label="التنقل الرئيسي">{"".join(f'<a href="{h}" data-r="{r}"><span class="ni" aria-hidden="true">{i}</span><span>{t}</span></a>' for h,r,i,t in nav)}</nav>
<div id="banner"></div>
<main id="view" tabindex="-1" aria-live="polite"></main>
<footer class="foot"><img data-ar="mark" alt="AR — Ahmed Rabie"> Designed &amp; Developed by Ahmed Rabie · Intellectual Property © Ahmed Rabie · {name} v{ver}</footer>
<div id="modal" hidden></div>
<div id="rpv" hidden></div>
<div id="lock" hidden></div>
<div id="toasts" aria-live="polite"></div>
<script>
"use strict";
const AR_REPORT_FONT={json.dumps(report_font)};
const SENSORY=Object.freeze({sens});
const AR_B64=Object.freeze({json.dumps(b64)});
</script>
<script>
{js[0]}
</script>
<script>
{js[1]}
</script>
<script>
{js[2]}
</script>
<script>
{js[3]}
</script>
<script>
{js[4]}
</script>
<script>
{js[5]}
</script>
<script>
{js[6]}
</script>
<script>boot();</script>
</body>
</html>
'''
    out = os.path.join(DIST, "AR-Session-Tracker.html" if CHANNEL == "release" else "AR-Session-Tracker-" + CHANNEL.upper() + ".html")
    if CHANNEL != "release":
        if "fonts.googleapis.com" in html or "fonts.gstatic.com" in html:
            raise ValueError("External font reference in isolated build")
    open(out, "w", encoding="utf-8", newline="\n").write(html)
    if CHANNEL != "release":
        h = hashlib.sha256(open(out, "rb").read()).hexdigest()
        print("built", out, os.path.getsize(out), "bytes sha256", h[:16], "| channel", CHANNEL, "(single file, isolated storage, sheet sync disabled)")
        return out
    # ملفات اختيارية للاستضافة على موقع (تثبيت كتطبيق + عمل بدون إنترنت بعد أول فتح)
    open(os.path.join(DIST, "index.html"), "w", encoding="utf-8").write(html)
    sw = f'''/* {name} v{ver} — Service Worker (اختياري عند الاستضافة على https): الشبكة أولاً، والنسخة المخزنة عند انقطاع الإنترنت */
const C="ar-session-tracker-{ver}";
self.addEventListener("install",e=>{{e.waitUntil(caches.open(C).then(c=>c.addAll(["./","./index.html","./AR-Session-Tracker.html","./manifest.webmanifest"]).catch(()=>{{}})));self.skipWaiting()}});
self.addEventListener("activate",e=>{{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))}});
self.addEventListener("fetch",e=>{{const r=e.request;if(r.method!=="GET"||new URL(r.url).origin!==location.origin)return;
  e.respondWith(fetch(r).then(res=>{{if(res.ok){{const cp=res.clone();caches.open(C).then(c=>c.put(r,cp))}}return res}}).catch(()=>caches.match(r,{{ignoreSearch:true}}).then(m=>m||caches.match("./index.html"))))}});
'''
    open(os.path.join(DIST, "sw.js"), "w", encoding="utf-8").write(sw)
    man = {"name": name, "short_name": "AR Sessions", "description": "تسجيل ومتابعة الجلسات العلاجية — Designed & Developed by Ahmed Rabie",
           "lang": "ar", "dir": "rtl", "start_url": "./index.html", "scope": "./", "display": "standalone",
           "background_color": "#F3F6FA", "theme_color": "#0B2D6B",
           "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
                     {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}
    json.dump(man, open(os.path.join(DIST, "manifest.webmanifest"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for f in ("icon-192.png", "icon-512.png", "apple-touch-icon.png"):
        if os.path.exists(os.path.join(DEPLOY_ICONS, f)): shutil.copy(os.path.join(DEPLOY_ICONS, f), DIST)
    h = hashlib.sha256(open(out, "rb").read()).hexdigest()
    print("built", out, os.path.getsize(out), "bytes sha256", h[:16], "| EXLIB", len(d["EXLIB"]), "| STAGES", len(d["STAGES"]))
    return out

if __name__ == "__main__":
    build()

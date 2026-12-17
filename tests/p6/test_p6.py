"""Phase 6 — packages and channels (expectations: tests/expectations/p6.md, frozen before this file ran). Fake data only.
Needs env: AR_PKG (output dir of package.py), AR_TRIAL (trial channel html). Writes OUT/results-p6.json.
Usage: AR_LAB=<run> AR_PKG=<dir> AR_TRIAL=<file> python3 -B test_p6.py [K1 ...]"""
import os, sys, json, time, shutil, hashlib, struct, traceback, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lab", "harness"))
from lab import *
from playwright.sync_api import sync_playwright

ONLY = set(a for a in sys.argv[1:] if a[:1] == "K")
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S")}
G = OUT + "/p6"; os.makedirs(G, exist_ok=True)
PKG = os.environ["AR_PKG"]; TRIAL = os.environ["AR_TRIAL"]
INFO = json.load(open(PKG + "/packages.json", encoding="utf-8")); FULL = PKG + "/" + INFO["full"]; DESK = PKG + "/" + INFO["desktop"]
def want(k): return not ONLY or k in ONLY
def res(k, passed, **info):
    R[k] = dict(passed=bool(passed), **info); log(("  ✓ " if passed else "  ✗ ") + k, json.dumps(info, ensure_ascii=False)[:500]); save_json("results-p6.json", R)
def guard(k, fn):
    if not want(k): return
    try: fn()
    except Exception as e:
        R[k] = {"passed": False, "error": repr(e)[:400], "trace": traceback.format_exc()[-1500:]}; log("  ✗ " + k, "ERROR", repr(e)[:300]); save_json("results-p6.json", R)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
def allow_files(dev):
    """the lab's network guard (lab.py install_routes) aborts every request that is not http://127.0.0.1, data: or blob:,
       which also blocks file:// pages. K4 and K6 open the desktop file from disk, so only file:// is let through here;
       the guard stays in place for everything else (routes registered later run first)."""
    dev.ctx.route(lambda url: url.startswith("file://"), lambda route: route.continue_())
def boot(pg, url):
    pg.goto(url); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 600); clear_modals(pg)
def utp(name, kid):
    p = G + "/" + name
    json.dump([{"schema": "ar.utp", "schemaVersion": 1, "id": "p6-plan-" + kid[0].split(":")[-1], "version": 1, "domain": "generic", "title": "خطة الحزم (وهمي)",
                "child": {"id": kid[0], "name": kid[1], "dob": "2020-02-02", "sex": "f"}, "goals": [{"id": "g1", "term": "long", "text": "هدف (وهمي)"}],
                "activities": [{"id": "a1", "title": "نشاط (وهمي)", "goalIds": ["g1"]}]}], open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return p
def seed(pg, kid, note):
    import_file(pg, utp("p6-%s.utp.json" % kid[0].split(":")[-1], kid)); apply_import(pg)
    record(pg, kid[0], resp=2, note=note, date="2026-12-10", from_home=False)
def backup(pg, name):
    go(pg, "#/backup", 600)
    with pg.expect_download() as d: pg.click('[data-a="downloadBackup"]')
    p = G + "/" + name; d.value.save_as(p); W(pg, 300); clear_modals(pg); return p
def restore(pg, path):
    """returns (accepted, dialog_or_refusal_text)"""
    go(pg, "#/backup", 600); pg.set_input_files("#rstFile", path); W(pg, 900)
    for _ in range(40):
        if modal_open(pg): break
        W(pg, 250)
    t = modal_text(pg)
    if "دمج (موصى به)" in t:
        modal_btn(pg, 0); W(pg, 2500); clear_modals(pg); return True, t
    clear_modals(pg); return False, t
def png_size(p):
    b = open(p, "rb").read(32); return struct.unpack(">II", b[16:24]) if b[:8] == b"\x89PNG\r\n\x1a\n" else None
def make_update(src_dir, dst_dir, tag="-u"):
    """a 'next release' made from the same files: version string and service-worker cache name changed, nothing else"""
    os.makedirs(dst_dir, exist_ok=True)
    for f in os.listdir(src_dir):
        p = os.path.join(src_dir, f)
        if f.endswith(".html"):
            t = open(p, encoding="utf-8").read(); n = t.replace('version:"' + INFO["version"] + '"', 'version:"' + INFO["version"] + tag + '"', 1)
            assert n != t; open(os.path.join(dst_dir, f), "w", encoding="utf-8").write(n)
        elif f == "sw.js":
            t = open(p, encoding="utf-8").read(); n = t.replace("ar-session-tracker-" + INFO["version"], "ar-session-tracker-" + INFO["version"] + tag)
            assert n != t; open(os.path.join(dst_dir, f), "w", encoding="utf-8").write(n)
        else: shutil.copy(p, dst_dir)
K = ("ar:p6:k0001", "حزمة اختبار (وهمي)")

with sync_playwright() as pw:
    serve()
    HOST = SITE + "/k-full"; shutil.rmtree(HOST, ignore_errors=True); shutil.copytree(FULL + "/hosting", HOST)
    URL = BASE2.replace("/app2/index.html", "/k-full/index.html")

    def k1():
        A = Device(pw, "p6-A", mobile=True); pg = A.pg; boot(pg, URL); boot(pg, URL)   # second load: the service worker controls the page
        ctrl = ev(pg, "()=>!!(navigator.serviceWorker&&navigator.serviceWorker.controller)")
        man = json.load(open(HOST + "/manifest.webmanifest", encoding="utf-8"))
        icons = {i["sizes"]: png_size(HOST + "/" + i["src"]) for i in man["icons"]}
        seed(pg, K, "K1 جلسة (وهمي)"); fp = fingerprint(pg)
        A.set_offline(True); pg.reload(); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')", timeout=30000); W(pg, 800)
        fp_off = fingerprint(pg); A.set_offline(False); R["_fpA"] = fp[0]; A.close()
        res("K1", ctrl and man["start_url"] == "./index.html" and man["display"] == "standalone" and icons.get("192x192") == (192, 192) and icons.get("512x512") == (512, 512)
            and fp_off[0] == fp[0] and fp[1]["sessions"] >= 1, sw_controls=ctrl, manifest={k: man[k] for k in ("name", "start_url", "display", "lang", "dir")}, icons=icons, offline_same_data=fp_off[0] == fp[0])
    guard("K1", k1)

    def k2():
        A = Device(pw, "p6-A", mobile=True, fresh=False); pg = A.pg; boot(pg, URL); v0 = ev(pg, "ARST.APP.version"); fp0 = fingerprint(pg)
        upd = G + "/upd-hosting"; shutil.rmtree(upd, ignore_errors=True); make_update(FULL + "/hosting", upd)
        for f in os.listdir(upd): shutil.copy(os.path.join(upd, f), HOST)
        boot(pg, URL); boot(pg, URL); v1 = ev(pg, "ARST.APP.version"); fp1 = fingerprint(pg); A.close()
        for f in os.listdir(FULL + "/hosting"): shutil.copy(os.path.join(FULL + "/hosting", f), HOST)   # put the real release back
        res("K2", v0 == INFO["version"] and v1 == INFO["version"] + "-u" and fp1[0] == fp0[0], before=v0, after=v1, same_data=fp1[0] == fp0[0], counts=fp1[1])
    guard("K2", k2)

    def k3():
        A = Device(pw, "p6-A", mobile=True, fresh=False); pg = A.pg; boot(pg, URL); bak = backup(pg, "p6-full.arbak"); fpA = fingerprint(pg); A.close()
        B = Device(pw, "p6-B", mobile=True); q = B.pg; boot(q, URL); ok_, t = restore(q, bak); fpB = fingerprint(q); B.close()
        res("K3", ok_ and "✓ البصمة مطابقة (SHA-256)" in t and fpB[0] == fpA[0], accepted=ok_, dialog=t[:240], same_fingerprint=fpB[0] == fpA[0])
    guard("K3", k3)

    def k4():
        dd = G + "/desk"; shutil.rmtree(dd, ignore_errors=True); shutil.copytree(DESK, dd); F = "file://" + dd + "/AR-Session-Tracker.html"
        C = Device(pw, "p6-C", mobile=False); allow_files(C); pg = C.pg; boot(pg, F); v0 = ev(pg, "ARST.APP.version")
        seed(pg, ("ar:p6:k0002", "حزمة الكمبيوتر (وهمي)"), "K4 جلسة (وهمي)"); fp0 = fingerprint(pg); bak = backup(pg, "p6-desk.arbak")
        errs0 = [e for e in ERRS if e[0] == "p6-C" and e[1] == "pageerror"]
        upd = G + "/upd-desk"; shutil.rmtree(upd, ignore_errors=True); make_update(DESK, upd); shutil.copy(upd + "/AR-Session-Tracker.html", dd + "/AR-Session-Tracker.html")
        boot(pg, F); v1 = ev(pg, "ARST.APP.version"); fp1 = fingerprint(pg); C.close()
        D = Device(pw, "p6-D", mobile=False); allow_files(D); q = D.pg; boot(q, "file://" + DESK + "/AR-Session-Tracker.html"); ok_, t = restore(q, bak); fpD = fingerprint(q); D.close()
        res("K4", not errs0 and v0 == INFO["version"] and v1 == INFO["version"] + "-u" and fp1[0] == fp0[0] and ok_ and fpD[0] == fp0[0],
            page_errors=errs0, versions=[v0, v1], same_after_update=fp1[0] == fp0[0], restored_same=fpD[0] == fp0[0], counts=fp0[1])
    guard("K4", k4)

    def isolation(tag, rel_url, trial_url):
        E_ = Device(pw, "p6-" + tag, mobile=False); pg = E_.pg
        if rel_url.startswith("file://"): allow_files(E_)
        boot(pg, rel_url); seed(pg, ("ar:p6:r" + tag[-1] + "001", "حقيقي تجربة العزل (وهمي)"), "جلسة في النسخة الحقيقية (وهمي)"); fpR0 = fingerprint(pg); bakR = backup(pg, "p6-%s-release.arbak" % tag)
        boot(pg, trial_url); seen_by_trial = counts(pg); banner = ev(pg, "()=>(document.querySelector('.chan-banner')||{}).innerText||''")
        csp = ev(pg, "()=>(document.querySelector('meta[http-equiv=Content-Security-Policy]')||{}).content||''")
        seed(pg, ("ar:p6:t" + tag[-1] + "001", "تجريبي تجربة العزل (وهمي)"), "جلسة في النسخة التجريبية (وهمي)"); fpT0 = fingerprint(pg); bakT = backup(pg, "p6-%s-trial.arbak" % tag)
        okT, tT = restore(pg, bakR); fpT1 = fingerprint(pg)
        boot(pg, rel_url); fpR1 = fingerprint(pg); okR, tR = restore(pg, bakT); fpR2 = fingerprint(pg); E_.close()
        return dict(trial_saw=seen_by_trial, banner=banner[:120], csp_none="connect-src 'none'" in csp, release_untouched=fpR1[0] == fpR0[0] == fpR2[0],
                    trial_refused_release=not okT and "حقيقية" in tT and fpT1[0] == fpT0[0], release_refused_trial=not okR and "تجريبية" in tR,
                    refusals=[tT[:160], tR[:160]])
    def k5():
        TD = SITE + "/k-trial"; shutil.rmtree(TD, ignore_errors=True); os.makedirs(TD); shutil.copy(TRIAL, TD)
        r = isolation("E5", URL, BASE2.replace("/app2/index.html", "/k-trial/" + os.path.basename(TRIAL)))
        res("K5", r["trial_saw"]["children"] == 0 and r["trial_saw"]["sessions"] == 0 and "تجريبية" in r["banner"] and r["csp_none"] and r["release_untouched"]
            and r["trial_refused_release"] and r["release_refused_trial"], **r)
    guard("K5", k5)

    def k6():
        dd = G + "/iso"; shutil.rmtree(dd, ignore_errors=True); os.makedirs(dd); shutil.copy(DESK + "/AR-Session-Tracker.html", dd); shutil.copy(TRIAL, dd)
        r = isolation("E6", "file://" + dd + "/AR-Session-Tracker.html", "file://" + dd + "/" + os.path.basename(TRIAL))
        res("K6", r["trial_saw"]["children"] == 0 and r["trial_saw"]["sessions"] == 0 and r["release_untouched"] and r["trial_refused_release"] and r["release_refused_trial"], **r)
    guard("K6", k6)

    def k7():
        a = sha(FULL + "/desktop/AR-Session-Tracker.html"); b = sha(FULL + "/hosting/index.html"); c = sha(DESK + "/AR-Session-Tracker.html")
        def verify(folder):
            bad = []
            for line in open(folder + "/SHA256SUMS.txt", encoding="utf-8").read().splitlines():
                h, f = line.split("  ", 1)
                if sha(folder + "/" + f) != h: bad.append(f)
            return bad
        attr = "Designed & Developed by Ahmed Rabie · Intellectual Property © Ahmed Rabie"
        app_attr = "Ahmed Rabie" in open(DESK + "/AR-Session-Tracker.html", encoding="utf-8").read()
        res("K7", a == b == c == INFO["app_sha256"] and not verify(FULL) and not verify(DESK) and attr in open(FULL + "/README.md", encoding="utf-8").read()
            and attr in open(DESK + "/README.md", encoding="utf-8").read() and app_attr, app_sha256=a, bad_full=verify(FULL), bad_desktop=verify(DESK), app_attribution=app_attr)
    guard("K7", k7)

R.pop("_fpA", None)
R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]; R["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
keys = [k for k in R if k[:1] == "K" and isinstance(R[k], dict) and "passed" in R[k]]
R["summary"] = {"passed": sum(R[k]["passed"] for k in keys), "total": len(keys), "failed": [k for k in keys if not R[k]["passed"]]}
save_json("results-p6.json", R); log("\nRESULT", R["summary"], "page errors:", len(R["page_errors"]))

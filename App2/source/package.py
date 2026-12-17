#!/usr/bin/env python3
"""Make the two delivery packages of AR Session Tracker from ONE build (dist/), so both carry the same app file byte for byte.
   full    = desktop file + hosting folder (install on mobile/tablet/desktop over https, works offline after first open)
   desktop = the single desktop file only (opened directly on a computer; no install, no offline cache needed)
   Usage: python3 package.py <out_dir>      (run build.py first)"""
import os, sys, shutil, hashlib, json, zipfile, re
ROOT = os.path.dirname(os.path.abspath(__file__)); DIST = os.path.join(ROOT, "dist")
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "packages"))
html = open(os.path.join(DIST, "AR-Session-Tracker.html"), encoding="utf-8").read()
ver = re.search(r'const APP=\{name:"[^"]+",version:"([^"]+)"', html).group(1)
assert 'channel:"release"' in html, "packages are made from the release channel only"
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
ATTR = "Designed & Developed by Ahmed Rabie · Intellectual Property © Ahmed Rabie"

README_FULL = f"""# AR Session Tracker {ver} — الحزمة الكاملة (كمبيوتر + موبايل)

> {ATTR}

فيها نفس ملف التطبيق مرتين بنفس البصمة: `desktop/` للكمبيوتر، و`hosting/` للنشر على رابط https علشان التثبيت على الموبايل والتابلت والكمبيوتر.

## التشغيل
- **كمبيوتر من غير نشر:** افتح `desktop/AR-Session-Tracker.html` في Chrome أو Edge.
- **موبايل/تابلت (ويشتغل كمان على الكمبيوتر):** ارفع **كل** ملفات `hosting/` في نفس المجلد على استضافة https، افتح الرابط مرة وانت متصل، وبعدين «تثبيت التطبيق» أو «إضافة إلى الشاشة الرئيسية». بعد كده بيشتغل من غير إنترنت.
- آيفون/آيباد: لازم «إضافة إلى الشاشة الرئيسية» من Safari.

## التحديث لإصدار جديد
- **قبل أي تحديث:** «النسخ الاحتياطي» ← نزّل نسخة خارجية `.arbak` واحتفظ بيها.
- الاستضافة: ارفع ملفات الإصدار الجديد مكان القديمة **على نفس الرابط** (البيانات مرتبطة بالرابط). أول فتح بعد كده بيجيب الجديد، والبيانات على كل جهاز بتفضل زي ما هي.
- الكمبيوتر: حط الملف الجديد مكان القديم بنفس الاسم وفي نفس المكان، وافتحه.

## النسخ الاحتياطي والاسترجاع
- «النسخ الاحتياطي» ← «تنزيل نسخة احتياطية» بيعمل ملف `.arbak` فيه بصمة سلامة SHA-256.
- الاسترجاع من نفس الشاشة: «دمج» (موصى به) أو «استبدال كامل» (بيتعمل قبله لقطة أمان داخلية تقدر ترجع لها).
- الملف اللي بصمته ناقصة أو فاضية أو مش مطابقة، أو معمول بإصدار أحدث، أو جاي من نسخة تجريبية، **بيترفض** والبيانات الحالية ما بتتغيّرش.

## الرجوع لإصدار سابق (لو احتجت)
- اعمل نسخة احتياطية من الإصدار الحالي، وارجع ملفات الإصدار السابق مكان الحالية. 1.2.0 بيقرأ نسخ 1.4.0 الاحتياطية (الأطفال والخطط والجلسات)، لكن مكتبة المركز وإعدادات الإملاء والأخصائيين مش موجودة في 1.2.0 فمش هتظهر هناك (وبتفضل جوه الجلسات نفسها).

## مهم
- البيانات بتتخزن على كل جهاز لوحده. مفيش أي بيانات أطفال بتتبعت لموقع الاستضافة.
- الربط بشيت المشرف اختياري (Live Sync)، والإملاء الصوتي اختياري وبيطلب موافقة قبل أول استخدام.
"""
README_DESK = f"""# AR Session Tracker {ver} — نسخة الكمبيوتر بس

> {ATTR}

ملف واحد `AR-Session-Tracker.html` — نفس التطبيق اللي في الحزمة الكاملة بالظبط (نفس البصمة)، من غير ملفات التثبيت على الموبايل.

- **التشغيل:** افتح الملف في Chrome أو Edge على الكمبيوتر. البيانات بتتخزن في المتصفح ده على الجهاز ده.
- **التحديث:** نزّل نسخة احتياطية `.arbak` الأول، وبعدين حط الملف الجديد مكان القديم بنفس الاسم وفي نفس المكان وافتحه.
- **النسخ الاحتياطي والاسترجاع:** من شاشة «النسخ الاحتياطي» (دمج أو استبدال كامل بلقطة أمان).
- **الرجوع لإصدار سابق:** نسخة احتياطية، وبعدين الملف القديم مكان الجديد (1.2.0 بيقرأ نسخ 1.4.0 الاحتياطية للأطفال والخطط والجلسات).
- للموبايل والتابلت استخدم الحزمة الكاملة.
"""

def write_sums(folder):
    lines = []
    for dp, dn, fn in os.walk(folder):
        for f in sorted(fn):
            if f == "SHA256SUMS.txt": continue
            p = os.path.join(dp, f); lines.append(sha(p) + "  " + os.path.relpath(p, folder).replace(os.sep, "/"))
    open(os.path.join(folder, "SHA256SUMS.txt"), "w", encoding="utf-8").write("\n".join(sorted(lines, key=lambda l: l[66:])) + "\n")

def zipdir(folder):
    z = folder + ".zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for dp, dn, fn in os.walk(folder):
            for f in sorted(fn):
                p = os.path.join(dp, f); zf.write(p, os.path.join(os.path.basename(folder), os.path.relpath(p, folder)))
    return z

os.makedirs(OUT, exist_ok=True)
full = os.path.join(OUT, f"AR-Session-Tracker-{ver}-full"); desk = os.path.join(OUT, f"AR-Session-Tracker-{ver}-desktop")
for d in (full, desk):
    if os.path.exists(d): shutil.rmtree(d)
os.makedirs(os.path.join(full, "desktop")); os.makedirs(os.path.join(full, "hosting")); os.makedirs(desk)
shutil.copy(os.path.join(DIST, "AR-Session-Tracker.html"), os.path.join(full, "desktop"))
for f in ("index.html", "AR-Session-Tracker.html", "sw.js", "manifest.webmanifest", "icon-192.png", "icon-512.png", "apple-touch-icon.png"):
    shutil.copy(os.path.join(DIST, f), os.path.join(full, "hosting"))
open(os.path.join(full, "README.md"), "w", encoding="utf-8").write(README_FULL)
shutil.copy(os.path.join(DIST, "AR-Session-Tracker.html"), desk)
open(os.path.join(desk, "README.md"), "w", encoding="utf-8").write(README_DESK)
for d in (full, desk): write_sums(d)
a = sha(os.path.join(full, "desktop", "AR-Session-Tracker.html")); b = sha(os.path.join(full, "hosting", "index.html")); c = sha(os.path.join(desk, "AR-Session-Tracker.html"))
assert a == b == c, "the app file must be identical in both packages"
zs = [zipdir(full), zipdir(desk)]
info = {"version": ver, "app_sha256": a, "full": os.path.basename(full), "desktop": os.path.basename(desk), "zips": {os.path.basename(z): sha(z) for z in zs}}
json.dump(info, open(os.path.join(OUT, "packages.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(info, ensure_ascii=False, indent=1))

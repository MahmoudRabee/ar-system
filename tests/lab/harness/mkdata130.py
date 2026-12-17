"""بيانات وهمية إضافية لاختبارات 1.3.0 — نفس قواعد ط0: كل اسم آخره «(وهمي)»، والمعرّفات ar:test:r…
   الملفات الأصلية بتاعة ط0 بتتستخدم زي ما هي (data/gen) — الملف ده بيولّد الحالات الجديدة بس في data/gen130."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mkdata import rows_main, csv_text, S, HEAD
G = os.environ["AR_LAB"] + "/data/gen130"
os.makedirs(G, exist_ok=True)

def w(name, data, enc="utf-8-sig"):
    p = os.path.join(G, name)
    if isinstance(data, bytes):
        open(p, "wb").write(data)
    else:
        with open(p, "w", encoding=enc, newline="") as f: f.write(data)
    return p

def main():
    out = {}
    iso = rows_main()
    mdy = lambda d: (str(int(d[5:7])) + "/" + str(int(d[8:10])) + "/" + d[0:4]) if d else d
    out["utf8-nobom-iso.csv"] = w("roster130-utf8-nobom-iso.csv", csv_text(iso), enc="utf-8")
    out["utf8-semicolon-iso.csv"] = w("roster130-utf8-semicolon-iso.csv", csv_text(iso, sep=";"))
    # Excel «Unicode Text»: UTF-16LE + BOM، مفصول بـ Tab
    out["utf16.csv"] = w("roster130-utf16.csv", ("﻿" + csv_text(iso, sep="\t")).encode("utf-16-le"))
    # فواصل زيادة في آخر كل سطر + سطور فاضية في الآخر (زي ما Excel بيسيب أعمدة/صفوف فاضية)
    padded = csv_text(iso).replace("\r\n", ",,,\r\n")
    padded = padded.replace(HEAD + ",,,", HEAD + ",,,") + ",,,,,,,,,,,,\r\n,,,,,,,,,,,,\r\n"
    out["excel-padded.csv"] = w("roster130-excel-padded.csv", padded)
    out["mdy.csv"] = w("roster130-mdy.csv", csv_text(rows_main(mdy)))
    # حماية الخطة: يوسف بخطة أقل، وبخطة من غير أنشطة
    y = ("ar:test:r0001", "يوسف عبد الله" + S, "2019-05-10", "m")
    out["yusuf-smaller.csv"] = w("roster130-yusuf-smaller.csv", csv_text([(*y, "goal", "short", "هدف واحد بس", "", ""), (*y, "activity", "", "نشاط واحد بس", "", "")]))
    out["yusuf-zero.csv"] = w("roster130-yusuf-zero.csv", csv_text([(*y, "goal", "long", "هدف بس من غير أنشطة", "", ""), (*y, "goal", "short", "هدف تاني من غير أنشطة", "", "")]))
    out["yusuf-recs-only.csv"] = w("roster130-yusuf-recs-only.csv", csv_text([(*y, "recommendation", "", "توصية بس", "", "")]))
    # إعادة استيراد بكتابة تانية وميلاد مختلف لنفس المعرّف
    out["rename.csv"] = w("roster130-rename.csv", csv_text([("ar:test:r0002", "مريم أحمد" + S, "2020-02-02", "f", "", "", "", "", "")]))
    # نفس المعرّف باسم مش مرتبط (اسم أول مختلف)
    out["idname.csv"] = w("roster130-idname.csv", csv_text([("ar:test:r0003", "هالة محمود" + S, "2019-09-01", "f", "", "", "", "", "")]))
    # تشابه ضعيف: ميلاد ناقص، ميلاد مختلف، اسم أطول بنفس أول اسمين
    out["weak.csv"] = w("roster130-weak.csv", csv_text([
        ("ar:test:r0021", "مريم احمد" + S, "", "f", "", "", "", "", ""),
        ("ar:test:r0022", "عمر خالد" + S, "2018-04-15", "m", "", "", "", "", ""),
        ("ar:test:r0023", "نور حسن علي" + S, "2019-11-20", "f", "", "", "", "", "")]))
    # تكرار جوه الملف بمعرّفات مختلفة
    out["infile-ids.csv"] = w("roster130-infile-ids.csv", csv_text([
        ("ar:test:r0011", "كريم سامي" + S, "2019-01-01", "m", "activity", "", "نشاط ك1", "", ""),
        ("ar:test:r0012", "كريم  سامي" + S, "2019-01-01", "m", "activity", "", "نشاط ك2", "", ""),
        ("ar:test:r0013", "عبدالرحمن علي" + S, "2019-04-04", "m", "activity", "", "نشاط ع1", "", ""),
        ("ar:test:r0014", "عبد الرحمن علي" + S, "2019-04-04", "m", "activity", "", "نشاط ع2", "", "")]))
    # عمود الملاحظات + طفل من غير خطة
    out["notes.csv"] = w("roster130-notes.csv", (HEAD + ",notes\r\n" +
        "ar:test:r0009,ليلى سمير" + S + ",2018-08-08,f,,,,,,تقرير التقييم القديم (Word) في درج المركز — متابعات ورقية 2025\r\n"))
    # اسم فيه رموز HTML
    out["xss.csv"] = w("roster130-xss.csv", csv_text([
        ("ar:test:r0031", '<img src=x onerror="window.__xss=1">طفل' + S, "2020-03-03", "m", "activity", "", '<b onclick="window.__xss=2">نشاط</b>', "", ""),
        ("ar:test:r0032", '<img src=x onerror="window.__xss=1">طفل' + S, "2020-03-03", "m", "", "", "", "", "")]))
    # معرّف بشكل غلط + تاريخ مستقبل + نوع غلط + type غلط
    out["bad-fields.csv"] = w("roster130-bad-fields.csv", csv_text([
        ("r0041", "طفل معرّف غلط" + S, "2019-01-01", "m", "", "", "", "", ""),
        ("ar:test:r0042", "طفل تاريخ مستقبل" + S, "2031-01-01", "m", "", "", "", "", ""),
        ("ar:test:r0043", "طفل نوع غلط" + S, "2019-01-01", "ذكر", "", "", "", "", ""),
        ("ar:test:r0044", "طفل type غلط" + S, "2019-01-01", "m", "هدف", "", "نص", "", ""),
        ("", "طفل من غير معرّف" + S, "2019-01-01", "m", "", "", "", "", "")]))
    # قرارات 2026-12-03: توصيات بس لطفل جديد، وتشابه قوي بمعرّف مختلف
    out["recs-new-child.csv"] = w("roster130-recs-new-child.csv", csv_text([
        ("ar:test:r0051", "طفل توصيات بس" + S, "2020-05-05", "m", "recommendation", "", "توصية للأسرة رقم 1", "", ""),
        ("ar:test:r0051", "طفل توصيات بس" + S, "2020-05-05", "m", "recommendation", "", "توصية للأسرة رقم 2", "", "")]))
    out["strong-other-id.csv"] = w("roster130-strong-other-id.csv", csv_text([
        ("ar:test:r0061", "نور حسن" + S, "2019-11-20", "f", "", "", "", "", "")]))
    # Excel «CSV العادي» على ويندوز بلغة غير عربي: الحروف العربي بتتحوّل «?» (نفس اللي بيعمله WideCharToMultiByte)
    out["ansi-cp1252-qmarks.csv"] = w("roster130-ansi-cp1252-qmarks.csv", csv_text(iso).encode("cp1252", errors="replace"))
    for k, v in out.items(): print(k, os.path.basename(v), os.path.getsize(v), "bytes")

if __name__ == "__main__":
    main()

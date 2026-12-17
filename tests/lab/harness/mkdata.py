"""بيانات وهمية بالكامل لتجربة ط0 — كل اسم آخره «(وهمي)» بنفس الشكل في كل الصيغ، والمعرّفات ar:test:r….
   مفيش ولا اسم أو ملف أو تاريخ من بيانات حقيقية."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import GEN

S = " (وهمي)"
HEAD = "child_id,child_name,dob,sex,type,term,text,phase,tags"

def rows_main(datefmt=lambda d: d):
    r = []
    y = ("ar:test:r0001", "يوسف عبد الله" + S, "2019-05-10", "m")
    r += [(*y, "goal", "long", "تنظيم حسي يسمح بالمشاركة في الأنشطة", "", ""),
          (*y, "goal", "short", "يتحمل صوت الخلاط 10 ثوانٍ", "", ""),
          (*y, "goal", "short", "يلمس الصلصال دقيقة كاملة", "", ""),
          (*y, "activity", "", "أرجحة خطية 5 دقائق", "", "دهليزية"),
          (*y, "activity", "", "صندوق الحبوب للمس", "", "لمسية"),
          (*y, "activity", "", "ضغط عميق بالكرة", "", "عميقة"),
          (*y, "recommendation", "", "تدليك عميق قبل النوم", "", "")]
    for cid, nm, dob, sx in [("ar:test:r0002", "مريم احمد" + S, "2020-01-01", "f"), ("ar:test:r0003", "سارة محمود" + S, "2019-09-01", "f"),
                             ("ar:test:r0004", "سلمى محمود" + S, "2019-09-01", "f"), ("ar:test:r0005", "عمر خالد" + S, "2018-03-15", "m"),
                             ("ar:test:r0006", "طفل يدوي" + S, "2020-06-01", "m")]:
        r.append((cid, nm, dob, sx, "", "", "", "", ""))   # سطر طفل بس — من غير أهداف ولا أنشطة
    n = ("ar:test:r0008", "نور حسن" + S, "2019-11-20", "f")
    r += [(*n, "goal", "short", "تحسين مدة الانتباه", "", ""),
          (*n, "activity", "", "ممر التوازن", "", "دهليزية"), (*n, "activity", "", "عجين ملون", "", "لمسية"), (*n, "activity", "", "قفز على الترامبولين", "", "عميقة")]
    return [(a, b, datefmt(c), *rest) for (a, b, c, *rest) in r]

def csv_text(rows, sep=","):
    def q(v):
        v = str(v); return '"' + v.replace('"', '""') + '"' if (sep in v or '"' in v) else v
    return HEAD.replace(",", sep) + "\r\n" + "\r\n".join(sep.join(q(x) for x in row) for row in rows) + "\r\n"

def w(name, text, enc="utf-8-sig"):
    p = os.path.join(GEN, name)
    with open(p, "w", encoding=enc, newline="") as f: f.write(text)
    return p

def main():
    out = {}
    out["roster-main.csv"] = w("roster-main.csv", csv_text(rows_main()))
    # نفس المعرّف لطفلين مختلفين
    out["roster-conflict.csv"] = w("roster-conflict.csv", csv_text([
        ("ar:test:r0007", "حسن علي" + S, "2019-02-02", "m", "activity", "", "نشاط تجريبي أ", "", ""),
        ("ar:test:r0007", "حسين علي" + S, "2019-03-03", "m", "activity", "", "نشاط تجريبي ب", "", "")]))
    # تكرار جوه الملف من غير معرّفات
    out["roster-infile.csv"] = w("roster-infile.csv", csv_text([
        ("", "كريم سامي" + S, "2019-01-01", "m", "activity", "", "نشاط ك1", "", ""),
        ("", "كريم  سامي" + S, "2019-01-01", "m", "activity", "", "نشاط ك2", "", ""),
        ("", "عبدالرحمن علي" + S, "2019-04-04", "m", "activity", "", "نشاط ع1", "", ""),
        ("", "عبد الرحمن علي" + S, "2019-04-04", "m", "activity", "", "نشاط ع2", "", "")]))
    # محاكاة Excel: «CSV (Comma delimited)» على ويندوز عربي = ترميز Windows-1256 من غير BOM، والتاريخ يوم/شهر/سنة
    dmy = lambda d: (d[8:10] + "/" + d[5:7] + "/" + d[0:4]) if d else d
    out["roster-excel-ansi.csv"] = w("roster-excel-ansi.csv", csv_text(rows_main(dmy)), enc="cp1256")
    out["roster-excel-ansi-semicolon.csv"] = w("roster-excel-ansi-semicolon.csv", csv_text(rows_main(dmy), sep=";"), enc="cp1256")
    out["roster-excel-utf8-dmy.csv"] = w("roster-excel-utf8-dmy.csv", csv_text(rows_main(dmy)))
    # 10 جلسات قديمة وهمية لـ «نور حسن (وهمي)» بصيغة ar.legacy-sessions (نفس صيغة تصدير التطبيق الأول)
    dates = ["2026-10-05", "2026-10-12", "2026-10-19", "2026-10-26", "2026-11-02", "2026-11-09", "2026-11-16", "2026-11-23", "2026-11-25", "2026-11-27"]
    sess = [{"id": "lgtest%02d" % (i + 1), "d": d, "stage": 1, "abs": False, "note": "جلسة ورقية قديمة (وهمية) %d" % (i + 1), "saved": d + "T10:00:00Z",
             "items": [{"e": e, "r": (0 if i < 6 else 1), "n": ""} for e in (1, 2, 3)]} for i, d in enumerate(dates)]
    leg = {"format": "ar.legacy-sessions", "formatVersion": 1, "exportedAt": "2026-12-01T00:00:00Z",
           "source": {"app": "AR Sensory Assessment & Treatment Planning", "version": "9.1.0", "center": {"id": "test", "name": "مركز تجريبي"}},
           "responseScale": {"0": "ضعيفة", "1": "متوسطة", "2": "جيدة"},
           "children": [{"childId": "ar:test:r0008", "name": "نور حسن" + S, "sessions": sess}]}
    p = os.path.join(GEN, "legacy-r0008.json"); json.dump(leg, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); out["legacy-r0008.json"] = p
    for k, v in out.items(): print(k, os.path.getsize(v), "bytes")

if __name__ == "__main__":
    main()

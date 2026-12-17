"""ق31 — إعادة الحكم بالقواعد الإضافية R1 وR2 وR3 (expect/rehearsal-132-r2.json) فوق rcmp132.py زي ما هو.
   python3 rcmp132_r2.py <step7_rehearsal.json> <new_rehearsal.json> <proof.json> <out.json>"""
import json, sys, os, re, datetime, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cmp132 import flat
from rcmp132 import norm   # التحويلات المقفولة قبل التشغيل (V وT وO وW وD وP) — من غير تعديل
AR_DAYS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
R1_PATH = ("steps", "A1_excel_csv_utf8", "home_hero")
R2_PATHS = [("steps", "G2_backup_name_and_restore_locked", "backup_download_name"),
            ("steps", "X1_wipe_trial_devices", "device1", "backup_name"),
            ("steps", "X1_wipe_trial_devices", "device2", "backup_name")]
R3_PATH = ("steps", "D1_export_master_without_reem", "bytes")
R3 = {"step7": 30967, "v132": 30971,
      "sha_step7": "06a388007516dae573b1a26274103cd8066719f74fcd26140feca0921ba7e5ee", "sha_v132": "12c90b8af3379a64b843963acfc280c3dbedc858ce30cf77fb4fa305c4eb2fbd",
      "file_step7": "/home/claude/dev130/trial/rehearsal/TRIAL-D1-FAKE-AR-children-master-2026-12-03.arplan",
      "file_v132": "/home/claude/dev132/trial/rehearsal/TRIAL-D1-FAKE-AR-children-master-2026-12-04.arplan"}

def get(o, p):
    for k in p: o = o[k]
    return o
def put(o, p, v):
    for k in p[:-1]: o = o[k]
    o[p[-1]] = v
def window(R):
    f = lambda s: datetime.datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")
    return f(R["started"]), f(R["finished"])
def r1_ok(R, raw_value):
    d = window(R)[0]
    return ("اليوم " + AR_DAYS[d.weekday()] + "،") in raw_value
def r2_ok(R, raw_value):
    m = re.search(r"-(\d{4}-\d{2}-\d{2})-(\d{2})(\d{2})\.arbak$", raw_value)
    if not m: return False
    t = datetime.datetime.strptime(m.group(1) + " " + m.group(2) + ":" + m.group(3), "%Y-%m-%d %H:%M")
    s, f = window(R); return s.replace(second=0) <= t <= f
R1_SUB = re.compile(r"اليوم (" + "|".join(AR_DAYS) + r")،")
R2_SUB = re.compile(r"-(\d{2})(\d{2})\.arbak$")

if __name__ == "__main__":
    A0 = json.load(open(sys.argv[1], encoding="utf-8")); B0 = json.load(open(sys.argv[2], encoding="utf-8"))
    proof = json.load(open(sys.argv[3], encoding="utf-8"))
    A = norm(A0); B = {k: v for k, v in B0.items() if k not in ("kit_sha256", "console_errors")}
    B = json.loads(json.dumps(B))
    ce7 = set(norm(e[2]) for e in A0.get("console_errors", [])); new_console = [e[2] for e in B0.get("console_errors", []) if e[2] not in ce7]
    applied = {"R1": None, "R2": {}, "R3": None}
    # R1 — اسم اليوم في الحقل ده بس، بشرط إنه يوم تاريخ تشغيل نفس الملف
    ra, rb = get(A0, R1_PATH), get(B0, R1_PATH)
    if r1_ok(A0, ra) and r1_ok(B0, rb):
        put(A, R1_PATH, R1_SUB.sub("اليوم <يوم>،", get(A, R1_PATH))); put(B, R1_PATH, R1_SUB.sub("اليوم <يوم>،", get(B, R1_PATH))); applied["R1"] = "اتطبقت (الشرط اتحقق في الملفين)"
    else: applied["R1"] = "ما اتطبقتش (الشرط فشل)"
    # R2 — الوقت في آخر اسم النسخة الاحتياطية في التلات حقول دي بس، بشرط إنه جوه نافذة تشغيل نفس الملف
    for p in R2_PATHS:
        ra, rb = get(A0, p), get(B0, p)
        key = "/" + "/".join(p)
        if r2_ok(A0, ra) and r2_ok(B0, rb):
            put(A, p, R2_SUB.sub("-<وقت>.arbak", get(A, p))); put(B, p, R2_SUB.sub("-<وقت>.arbak", get(B, p))); applied["R2"][key] = "اتطبقت"
        else: applied["R2"][key] = "ما اتطبقتش (الشرط فشل)"
    # R3 — استثناء محدد: القيم بالظبط + بصمتين الملفين + كل شروط الإثبات
    va, vb = get(A, R3_PATH), get(B, R3_PATH)
    sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
    conds = {"exact_values": va == R3["step7"] and vb == R3["v132"],
             "file_hashes": sha(R3["file_step7"]) == R3["sha_step7"] and sha(R3["file_v132"]) == R3["sha_v132"],
             "proof_same_files": proof.get("sha256") == {"step7": R3["sha_step7"], "v132": R3["sha_v132"]},
             "proof_all_true": all(proof.get("verdict_inputs", {}).get(k) is True for k in ("same_844_paths", "no_unclassified", "all_times_in_windows", "integrity_explained")),
             "only_build_changes_length": proof.get("verdict_inputs", {}).get("only_nonzero_field") == ["/generator/build"],
             "delta_chain": proof.get("verdict_inputs", {}).get("size_delta_file") == 4 and proof.get("verdict_inputs", {}).get("size_delta_plaintext") == 3 and proof.get("verdict_inputs", {}).get("plaintext_delta_from_fields") == 3}
    if all(conds.values()):
        put(A, R3_PATH, "<R3: 30967 ← 30971 مثبت>"); put(B, R3_PATH, "<R3: 30967 ← 30971 مثبت>"); applied["R3"] = {"status": "اتطبق", "conditions": conds}
    else: applied["R3"] = {"status": "ما اتطبقش", "conditions": conds}
    FA, FB = flat(A), flat(B)
    d = {"applied": applied, "new_console_error_types": new_console,
         "changed": {k: [FA[k], FB[k]] for k in FA if k in FB and FA[k] != FB[k]},
         "only_step7": {k: FA[k] for k in FA if k not in FB}, "only_132": {k: FB[k] for k in FB if k not in FA}}
    d["verdict"] = "ناجح" if not (d["changed"] or d["only_step7"] or d["only_132"] or new_console) else "مش محسوم"
    json.dump(d, open(sys.argv[4], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": d["verdict"], "changed": len(d["changed"]), "only_step7": len(d["only_step7"]), "only_132": len(d["only_132"]), "new_console": len(new_console)}, ensure_ascii=False))
    print(json.dumps(applied, ensure_ascii=False))
    for k, v in d["changed"].items(): print("CHANGED", k, "|", str(v[0])[:120], "=>", str(v[1])[:120])

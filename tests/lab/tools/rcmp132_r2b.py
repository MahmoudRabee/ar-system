"""ق31 — إعادة الحكم بقواعد r2b (expect/rehearsal-132-r2b.json) فوق rcmp132.py زي ما هو.
   R1 وR2: نفس الدوال والمسارات بالظبط، متستوردة من rcmp132_r2.py من غير تعديل.
   R3: أضيق من r2 — قيمتين الحجم بالظبط، وبصمتين الملفين، ومفيش أي فرق غير مفسّر في فحص الملف الرئيسي (مسارات وقيم محددة).
   رقم الإصدار (T5_version) وبصمة السلامة (integrity) ليهم مفاتيح لوحدهم في النتيجة، ومش جزء من شروط R3.
   python3 rcmp132_r2b.py <rules_r2b.json> <master_check_r2b.json> <out.json> [ملف نتايج 1.3.2 بديل — لاختبار الضيق بس]"""
import json, sys, os, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cmp132 import flat
from rcmp132 import norm   # التحويلات المقفولة قبل البروفة (V وT وO وW وD وP) — من غير تعديل
from rcmp132_r2 import get, put, r1_ok, r2_ok, R1_SUB, R2_SUB, R1_PATH, R2_PATHS, R3_PATH   # R1 وR2 زي r2 بالحرف
FREEZE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "expect", "FREEZE-132-r2b.txt")
sha_file = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()


def frozen_hash(suffix):
    for line in open(FREEZE, encoding="utf-8"):
        parts = line.rstrip("\n").split("  ", 1)
        if len(parts) == 2 and len(parts[0]) == 64 and parts[1].endswith(suffix): return parts[0]
    return None


if __name__ == "__main__":
    rules_path, mc_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    rules = json.load(open(rules_path, encoding="utf-8")); mc = json.load(open(mc_path, encoding="utf-8")); J = rules["judged_files"]
    b_path = sys.argv[4] if len(sys.argv) > 4 else J["results_v132"]["path"]
    A0 = json.load(open(J["results_step7"]["path"], encoding="utf-8")); B0 = json.load(open(b_path, encoding="utf-8"))
    A = norm(A0); B = json.loads(json.dumps({k: v for k, v in B0.items() if k not in ("kit_sha256", "console_errors")}))
    ce7 = set(norm(e[2]) for e in A0.get("console_errors", [])); new_console = [e[2] for e in B0.get("console_errors", []) if e[2] not in ce7]
    inputs = {"results_step7": sha_file(J["results_step7"]["path"]), "results_v132": sha_file(b_path),
              "master_step7": sha_file(J["master_step7"]["path"]), "master_v132": sha_file(J["master_v132"]["path"])}
    inputs_are_frozen = all(inputs[k] == J[k]["sha256"] for k in inputs)
    applied = {"R1": None, "R2": {}, "R3": None}
    # R1 — زي r2 بالحرف
    ra, rb = get(A0, R1_PATH), get(B0, R1_PATH)
    if r1_ok(A0, ra) and r1_ok(B0, rb):
        put(A, R1_PATH, R1_SUB.sub("اليوم <يوم>،", get(A, R1_PATH))); put(B, R1_PATH, R1_SUB.sub("اليوم <يوم>،", get(B, R1_PATH))); applied["R1"] = "اتطبقت (الشرط اتحقق في الملفين)"
    else: applied["R1"] = "ما اتطبقتش (الشرط فشل)"
    # R2 — زي r2 بالحرف
    for p in R2_PATHS:
        ra, rb = get(A0, p), get(B0, p); key = "/" + "/".join(p)
        if r2_ok(A0, ra) and r2_ok(B0, rb):
            put(A, p, R2_SUB.sub("-<وقت>.arbak", get(A, p))); put(B, p, R2_SUB.sub("-<وقت>.arbak", get(B, p))); applied["R2"][key] = "اتطبقت"
        else: applied["R2"][key] = "ما اتطبقتش (الشرط فشل)"
    # R3 — أضيق من r2
    R3r = rules["R3"]; vi = mc["verdict_inputs"]; va, vb = get(A, R3_PATH), get(B, R3_PATH)
    conds = {"exact_values": va == R3r["expect_exact"]["step7"] and vb == R3r["expect_exact"]["v132"],
             "master_file_hashes": inputs["master_step7"] == J["master_step7"]["sha256"] and inputs["master_v132"] == J["master_v132"]["sha256"],
             "check_ran_on_same_files": all(mc["inputs"].get(k) == J[k]["sha256"] for k in ("master_step7", "master_v132")),
             "check_used_frozen_rules": mc["rules_sha256"] == sha_file(rules_path) == frozen_hash("rehearsal-132-r2b.json"),
             "checker_is_frozen": mc["checker_sha256"] == frozen_hash("q31_master_check_r2b.py"),
             "same_paths": vi["same_inner_paths_844"] and vi["same_outer_paths_10"],
             "reserialize_exact": vi["reserialize_exact"],
             "no_unexplained_difference": vi["no_unexplained"],
             "only_build_changes_length": vi["only_build_changes_length"],
             "delta_chain": vi["delta_chain"],
             "salt_iv_same_length": vi["salt_iv_same_length"]}
    r3_rows = [{k: r[k] for k in ("scope", "path", "step7", "v132", "bytes_delta", "accounted_by")} for r in mc["rows"] if (r["accounted_by"] or "").startswith("R3")]
    if all(conds.values()):
        put(A, R3_PATH, "<R3: 30967 ← 30971 مثبت>"); put(B, R3_PATH, "<R3: 30967 ← 30971 مثبت>")
        applied["R3"] = {"status": "اتطبق", "conditions": conds, "fields_allowed_by_R3": r3_rows}
    else: applied["R3"] = {"status": "ما اتطبقش", "conditions": conds, "fields_allowed_by_R3": r3_rows, "unexplained": mc["unexplained"]}
    # ت5 — بند مستقل
    t5 = {"status": "اتسجّل كاختلاف متوقع مستقل" if vi["t5_rows_exact"] else "ما اتطبقش", "approval": rules["T5_version"]["approval"],
          "not_part_of_R3": rules["T5_version"]["not_part_of_R3"],
          "rows": [{k: r[k] for k in ("scope", "path", "step7", "v132", "bytes_delta")} for r in mc["t5_version_rows"]]}
    # بصمة السلامة — بتتحقق ومش مستثناة
    integ = dict(mc["integrity"]); integ["status"] = "اتحققت (مش مستثناة)" if vi["integrity_verified"] else "فشل التحقق"
    FA, FB = flat(A), flat(B)
    d = {"inputs": inputs, "inputs_are_the_frozen_files": inputs_are_frozen, "applied": applied, "T5_version": t5, "integrity": integ,
         "new_console_error_types": new_console,
         "changed": {k: [FA[k], FB[k]] for k in FA if k in FB and FA[k] != FB[k]},
         "only_step7": {k: FA[k] for k in FA if k not in FB}, "only_132": {k: FB[k] for k in FB if k not in FA}}
    clean = not (d["changed"] or d["only_step7"] or d["only_132"] or new_console)
    d["comparison_verdict"] = "ناجح" if clean else "مش محسوم"
    d["verdict"] = "ناجح" if (clean and inputs_are_frozen and vi["t5_rows_exact"] and vi["integrity_verified"]) else "مش محسوم"
    json.dump(d, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": d["verdict"], "comparison_verdict": d["comparison_verdict"], "inputs_are_the_frozen_files": inputs_are_frozen,
                      "changed": len(d["changed"]), "only_step7": len(d["only_step7"]), "only_132": len(d["only_132"]), "new_console": len(new_console)}, ensure_ascii=False))
    print(json.dumps(applied["R3"]["conditions"], ensure_ascii=False)); print("T5:", t5["status"], "| integrity:", integ["status"])
    for k, v in d["changed"].items(): print("CHANGED", k, "|", str(v[0])[:120], "=>", str(v[1])[:120])

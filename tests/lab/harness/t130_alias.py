"""1.3.0 — الملف الرئيسي على جهاز عليه الأطفال بمعرّفات القائمة (ar:test:r…) بس: المطابقة لازم تحصل بالمعرّفات المرتبطة اللي جوه الملف.
   المتوقع: يوسف وعمر ومريم «موجود (معرّف مرتبط)» من غير أطفال جداد ليهم، والمعرّف المحلي ما يتغيّرش، والمرتبطة تزيد، وتنبيه المعرّف المحلي يظهر."""
import json, time
from lab130x import *
from playwright.sync_api import sync_playwright
MF = LAB + "/data/gen130/AR-children-master-test.arplan"; MPW = "Master-Pass-2026"
R = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "master_file": MF}
serve()
with sync_playwright() as p:
    d = Device(p, "a-alias"); q = d.pg; boot2(q); R["version"] = ev(q, "ARST.APP.version")
    import_file(q, GEN + "/roster-main.csv"); apply_import(q)
    before = ids_state(q); n0 = counts(q)["children"]
    r = try_import(q, MF, MPW); rows = r["review"]["rows"]
    R["review"] = [{k: x[k] for k in ("name", "id", "match", "tag", "childAction", "planState", "planAction")} | {"localid_warning": any("مختلف عن الملف" in w for w in x["warns"]), "diffs": [(dd["k"], dd["checked"]) for dd in x["diffs"]]} for x in rows]
    R["summary"] = apply_import(q)["summary"]
    after = ids_state(q)
    R["children_before_after"] = [n0, counts(q)["children"]]
    R["local_ids_kept"] = all(k in after for k in before)
    R["aliases_grew"] = {k: [before[k]["aliases"], after[k]["aliases"]] for k in before if before[k]["aliases"] != after[k]["aliases"]}
    R["ids_ok"] = ids_ok(before, after)
    R["new_children"] = sorted(set(after) - set(before))
    R["plans"] = {k: (plan_of(q, k) or {}).get("acts") for k in after}
    R["page_errors"] = [e for e in ERRS if e[1] == "pageerror"]
    d.close()
save_json("results-130-alias.json", R); print(json.dumps(R, ensure_ascii=False, indent=1)[:4000])

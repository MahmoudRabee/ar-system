"""مقارنة بروفة حزمة 1.3.2 ببروفة حزمة الخطوة 7 بعد التحويلات المسموح بيها بس (المقفولة في expect/rehearsal-132.json).
   python3 rcmp132.py <step7_rehearsal.json> <new_rehearsal.json> <out.json>"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cmp132 import flat
from eval132 import OLD_OPT, OLD_W, NEW_W
def norm(o):
    if isinstance(o, dict): return {k: norm(v) for k, v in o.items() if k not in ("kit_sha256", "console_errors")}
    if isinstance(o, list):
        return [norm(v) for v in o if not (v == OLD_OPT or (isinstance(v, list) and len(v) == 2 and v[0] == "activate" and v[1] == OLD_OPT))]
    if isinstance(o, str):
        return (o.replace("1.3.0", "1.3.2").replace("TRIAL_D", "TRIAL132_D").replace(OLD_W, NEW_W)
                 .replace("2026-12-03", "2026-12-04").replace("3 ديسمبر", "4 ديسمبر").replace("/home/claude/dev130/", "/home/claude/dev132/"))
    return o
if __name__ == "__main__":
    a = norm(json.load(open(sys.argv[1], encoding="utf-8")))
    b0 = json.load(open(sys.argv[2], encoding="utf-8")); b = {k: v for k, v in b0.items() if k not in ("kit_sha256", "console_errors")}
    a0 = json.load(open(sys.argv[1], encoding="utf-8"))
    ce7 = set(norm(e[2]) for e in a0.get("console_errors", [])); ce132 = [e[2] for e in b0.get("console_errors", [])]
    new_console = [e for e in ce132 if e not in ce7]
    A, B = flat(a), flat(b)
    d = {"new_console_error_types": new_console, "changed": {k: [A[k], B[k]] for k in A if k in B and A[k] != B[k]}, "only_step7": {k: A[k] for k in A if k not in B}, "only_132": {k: B[k] for k in B if k not in A}}
    json.dump(d, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print({k: len(v) for k, v in d.items()})
    for k, v in list(d["changed"].items())[:40]: print("CHANGED", k, "|", str(v[0])[:140].replace("\n", " "), "=>", str(v[1])[:140].replace("\n", " "))
    for k in list(d["only_step7"])[:20]: print("ONLY_STEP7", k)
    for k in list(d["only_132"])[:20]: print("ONLY_132", k)

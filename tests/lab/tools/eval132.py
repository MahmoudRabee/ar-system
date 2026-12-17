"""الحكم على اختبارات القبول من ملف التوقعات المقفول.
   python3 eval132.py <expectations.json> <control_dir> <candidate_dir> <accept_results.json> <out.json>"""
import json, sys, os, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cmp132 import flat
OLD_OPT = "تفعيلها كخطة حالية"
OLD_W = "الافتراضي: تتحفظ كإصدار وارد غير مفعّل تراجعه من صفحة الطفل"
NEW_W = "هتتحفظ كإصدار وارد غير مفعّل، ومراجعتها وتفعيلها من صفحة الطفل"

def normalize(o):
    """توقعات المرشحة من نتايج المراقبة: V (1.3.0→1.3.2) وO (شيل اختيار التفعيل) وW (نص ت4) بس"""
    if isinstance(o, dict): return {k: normalize(v) for k, v in o.items()}
    if isinstance(o, list):
        out = []
        for v in o:
            if v == OLD_OPT or (isinstance(v, list) and len(v) == 2 and v[0] == "activate" and v[1] == OLD_OPT): continue
            out.append(normalize(v))
        return out
    if isinstance(o, str): return o.replace("1.3.0", "1.3.2").replace(OLD_W, NEW_W)
    return o

def get(o, path):
    """مسار بـ / وممكن [*] — بيرجع قيمة أو قايمة قيم"""
    parts = [p for p in path.split("/") if p]
    vals = [o]
    for p in parts:
        star = p.endswith("[*]"); key = p[:-3] if star else p
        nxt = []
        for v in vals:
            if key:
                if not isinstance(v, dict) or key not in v: raise KeyError(path)
                v = v[key]
            if star:
                nxt += list(v.values()) if isinstance(v, dict) else list(v)
            else: nxt.append(v)
        vals = nxt
    return vals if any(p.endswith("[*]") for p in parts) else vals[0]

def check(res, c):
    path, op, exp = c
    try: got = get(res, path)
    except Exception: return False, "مش موجود في النتايج"
    if op == "==": ok = got == exp
    elif op == ">=": ok = isinstance(got, (int, float)) and got >= exp
    elif op == "all==": ok = isinstance(got, list) and len(got) > 0 and all(g == exp for g in got)
    elif op == "values_nonnull_all==": vs = [v for v in (got or {}).values() if v is not None]; ok = len(vs) > 0 and all(v == exp for v in vs)
    elif op == "==len": ok = got == len(get(res, exp))
    else: return False, "عملية مش معروفة " + op
    return ok, got

def sub(o, keys): return {k: o.get(k, "<<missing>>") for k in keys}

if __name__ == "__main__":
    E = json.load(open(sys.argv[1], encoding="utf-8")); CD, ND = sys.argv[2], sys.argv[3]
    ACC = json.load(open(sys.argv[4], encoding="utf-8")) if os.path.exists(sys.argv[4]) else {}
    suites = ["gate", "new", "master", "compat", "imp", "12", "extra", "more", "alias", "review"]
    ctrl = {s: json.load(open(f"{CD}/results-130-{s}.json", encoding="utf-8")) for s in suites if os.path.exists(f"{CD}/results-130-{s}.json")}
    cand = {s: json.load(open(f"{ND}/results-130-{s}.json", encoding="utf-8")) for s in suites if os.path.exists(f"{ND}/results-130-{s}.json")}
    out = {}
    for q, t in E["tests"].items():
        ty = t["type"]
        if ty == "new":
            r = ACC.get(t["key"])
            if r is None: out[q] = {"status": "غير منفذ", "why": "النتيجة مش موجودة"}; continue
            if "error" in r: out[q] = {"status": "فاشل", "why": "الاختبار وقع: " + r["error"]}; continue
            det = [{"check": c[0], "op": c[1], "expected": c[2], "ok": ok, "got": got} for c in t["checks"] for ok, got in [check(r, c)]]
            out[q] = {"status": "ناجح" if all(d["ok"] for d in det) else "فاشل", "checks": det}
            if "residual_recorded_not_judged" in t: out[q]["residual"] = r.get("same_case")
        elif ty == "existing":
            diffs = {}; missing = []
            for s, keys in t["where"].items():
                if s not in ctrl or s not in cand: missing.append(s); continue
                a = flat(normalize(sub(ctrl[s], keys))); b = flat(sub(cand[s], keys))
                d = {k: [a.get(k, "<<none>>"), b.get(k, "<<none>>")] for k in set(a) | set(b) if a.get(k) != b.get(k)}
                if any("<<missing>>" in str(v) for v in a.values()) or any("<<missing>>" in str(v) for v in b.values()): missing.append(s + ":مفتاح ناقص")
                if d: diffs[s] = d
            out[q] = {"status": "غير منفذ" if missing and not diffs else ("ناجح" if not diffs and not missing else "فاشل"), "diffs": diffs, "missing": missing}
        elif ty == "existing_all":
            diffs = {}
            for s in suites:
                if s not in ctrl or s not in cand: diffs[s] = "ناقص"; continue
                a = flat(normalize(ctrl[s])); b = flat(cand[s])
                d = {k: [a.get(k, "<<none>>"), b.get(k, "<<none>>")] for k in set(a) | set(b) if a.get(k) != b.get(k)}
                if d: diffs[s] = d
            out[q] = {"status": "ناجح" if not diffs else "فاشل", "diffs": diffs}
        elif ty in ("not_run",): out[q] = {"status": "غير منفذ", "why": t["why"]}
        elif ty == "device": out[q] = {"status": "غير منفذ", "why": t["status"]}
        else: out[q] = {"status": "بيتحكم عليه في مكان تاني", "where": t.get("where") or t.get("expect")}
    json.dump(out, open(sys.argv[5], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for q, v in out.items(): print(q, v["status"], "" if v["status"] == "ناجح" else json.dumps({k: v[k] for k in v if k != "status"}, ensure_ascii=False)[:300])

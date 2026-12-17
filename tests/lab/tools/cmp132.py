"""مقارنة نتايج جولتين حقل حقل بعد إخفاء القيم اللي بتتغيّر كل تشغيل (أوقات، معرّفات عشوائية، بصمات حالة الجهاز).
   python3 cmp132.py <dirA> <dirB> <out.json> [suite ...]"""
import json, re, sys, os
TS = [re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?"), re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}(?::\d{2})?(?: [+-]\d{4})?")]
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
DEV = re.compile(r"\bdev-[0-9a-f]{8}\b")
HEX64 = re.compile(r"\b[0-9a-f]{64}\b")
SNAP = re.compile(r"snap-\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}-\d{3}Z")
CHC = re.compile(r"\bCH-[0-9A-Z]{3,6}\b")
CLOCK = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\s?(?:[AP]M|ص|م)?\b")
VOL_KEY = re.compile(r"(^|_)(ms|sec|secs|seconds|took|elapsed|time|t\d?|dur|duration|started|finished|at)$|At$|_at$|^fp$|fingerprint|^sentAt$|^lastPing$|seconds|settle", re.I)
def mask_str(s):
    s = re.sub(r"/home/claude/lab13\d", "<LAB>", s)
    for r in TS: s = r.sub("<TS>", s)
    s = UUID.sub("<UUID>", s); s = DEV.sub("<DEV>", s); s = HEX64.sub("<HEX64>", s); s = SNAP.sub("<SNAP>", s); s = CHC.sub("<CH>", s); s = CLOCK.sub("<CLOCK>", s)
    return s
def flat(o, p="", out=None):
    if out is None: out = {}
    if isinstance(o, dict):
        if not o: out[p or "/"] = {}
        for k, v in o.items():
            q = p + "/" + str(k)
            if VOL_KEY.search(str(k)) and not isinstance(v, (dict, list)): out[q] = "<VOL>"
            else: flat(v, q, out)
    elif isinstance(o, list):
        if not o: out[p or "/"] = []
        for i, v in enumerate(o): flat(v, f"{p}[{i}]", out)
    elif isinstance(o, str): out[p] = mask_str(o)
    else: out[p] = o
    return out
def compare(a, b):
    A, B = flat(a), flat(b)
    return {"changed": {k: [A[k], B[k]] for k in A if k in B and A[k] != B[k]},
            "only_a": {k: A[k] for k in A if k not in B}, "only_b": {k: B[k] for k in B if k not in A}}
if __name__ == "__main__":
    da, db, out = sys.argv[1:4]; suites = sys.argv[4:] or ["gate", "new", "master", "compat", "imp", "12", "extra", "more", "alias", "review"]
    res = {}
    for s in suites:
        fa, fb = f"{da}/results-130-{s}.json", f"{db}/results-130-{s}.json"
        if not (os.path.exists(fa) and os.path.exists(fb)): res[s] = {"missing": [fa if not os.path.exists(fa) else "", fb if not os.path.exists(fb) else ""]}; continue
        res[s] = compare(json.load(open(fa, encoding="utf-8")), json.load(open(fb, encoding="utf-8")))
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for s, r in res.items():
        print(s, "missing" if "missing" in r else {k: len(v) for k, v in r.items()})

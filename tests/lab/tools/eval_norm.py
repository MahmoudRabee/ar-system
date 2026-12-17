"""Normalisation before eval132 (see tests/expectations/run-p2-build.md, correction section).
1) path: each run folder records its own absolute paths (the original lab ran control and candidate in ONE folder,
   so cmp132 only maps /home/claude/lab13x -> <LAB>). Here every run has its own folder, so the run root of the control
   and of the candidate are both replaced by <RUN>.
2) version: optional FROM=TO pairs applied to the candidate only (e.g. 1.4.0=1.3.2).
Copies results-*.json of both dirs to <out>/norm-control and <out>/norm-candidate, prints what the mapping touched,
then runs eval132 on the copies.
Usage: python3 eval_norm.py <expectations.json> <control_out_dir> <candidate_out_dir> <out_dir> [FROM=TO ...]"""
import json, sys, os, glob, subprocess
E, CD, ND, OD = sys.argv[1:5]; maps = [a.split("=", 1) for a in sys.argv[5:]]
touched = {}
def norm(src_dir, dst_dir, extra, tag):
    root = os.path.dirname(os.path.abspath(src_dir.rstrip("/")))   # <run>/out -> <run>
    os.makedirs(dst_dir, exist_ok=True)
    def walk(o, path):
        if isinstance(o, dict): return {k: walk(v, path + "/" + k) for k, v in o.items()}
        if isinstance(o, list): return [walk(v, path + "[%d]" % i) for i, v in enumerate(o)]
        if isinstance(o, str):
            n = o.replace(root + "/", "<RUN>/")
            if n != o: touched.setdefault(tag + ":path", []).append(path)
            m = n
            for a, b in extra: m = m.replace(a, b)
            if m != n: touched.setdefault(tag + ":version", []).append(path)
            return m
        return o
    for f in sorted(glob.glob(src_dir + "/results-*.json")):
        d = json.load(open(f, encoding="utf-8"))
        json.dump(walk(d, os.path.basename(f)), open(os.path.join(dst_dir, os.path.basename(f)), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
NC, NN = os.path.join(OD, "norm-control"), os.path.join(OD, "norm-candidate")
norm(CD, NC, [], "control"); norm(ND, NN, maps, "candidate")
json.dump(touched, open(os.path.join(OD, "normalised-keys.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("version map (candidate only):", maps, "| keys touched:", {k: len(v) for k, v in touched.items()})
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, "-B", os.path.join(here, "eval132.py"), E, NC, NN, os.path.join(NN, "results-132-accept.json"), os.path.join(OD, "eval-132.json")], check=False)

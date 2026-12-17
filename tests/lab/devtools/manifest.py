"""بصمة كل ملف في الحزمة الأصلية (قراءة بس) ومقارنتها بالبصمة اللي اتاخدت قبل البدء."""
import os, sys, json, hashlib, time
ROOT = "/home/claude/final"
def take():
    man, dirs = {}, []
    for d, ds, fs in os.walk(ROOT):
        ds.sort()
        rel = os.path.relpath(d, ROOT)
        if rel != ".": dirs.append(rel)
        for f in sorted(fs):
            p = os.path.join(d, f); st = os.stat(p)
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()
            man[os.path.relpath(p, ROOT)] = {"sha256": h, "size": st.st_size, "mtime": st.st_mtime}
    return {"taken_at": time.strftime("%Y-%m-%d %H:%M:%S %z"), "files": len(man), "dirs": sorted(dirs), "manifest": man}
if __name__ == "__main__":
    before = json.load(open(sys.argv[1], encoding="utf-8")); after = take()
    json.dump(after, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    b, a = before["manifest"], after["manifest"]
    changed = [k for k in b if k in a and (b[k]["sha256"], b[k]["size"], b[k]["mtime"]) != (a[k]["sha256"], a[k]["size"], a[k]["mtime"])]
    print(json.dumps({"files_before": len(b), "files_after": len(a), "added": sorted(set(a) - set(b)), "removed": sorted(set(b) - set(a)),
                      "changed_content_or_mtime": changed, "dirs_same": sorted(before["dirs"]) == after["dirs"]}, ensure_ascii=False))

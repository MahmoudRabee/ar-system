import sys, json
from lab import *
from playwright.sync_api import sync_playwright
serve(); gas_start(); admin("reset")
code = admin("pair", form={"specialist": "أخصائي تجريبي 1", "centerId": "nextstep"})["code"]
with sync_playwright() as p:
    d = Device(p, "smoke")
    pg = d.pg; boot2(pg)
    log("version", ev(pg, "ARST.APP.version"), "children", len(children(pg)))
    rv = import_file(pg, GEN + "/roster-main.csv")
    log(json.dumps(rv, ensure_ascii=False)[:1500])
    s = apply_import(pg); log(s)
    log(counts(pg))
    log(pair(pg, code)[:200])
    kid = "ar:test:r0001"
    r = record(pg, kid, resp=[3, 2, 3], note="جلسة وهمية للاختبار")
    log(r); wait_sync(pg)
    log([ (x["معرف الطفل"], x["الأخصائي"], x["اسم الطفل"], x["المصدر"]) for x in sheet("الجلسات")])
    log("NET", {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}, NET["blocked"][:5])
    log("ERRS", ERRS[:5])
    d.close()
gas_stop()

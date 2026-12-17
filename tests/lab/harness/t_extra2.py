"""ط0 — فحص مكمّل: قائمة Excel (Windows-1256) على جهاز فاضي، زي أول استيراد حقيقي. جهاز 2 اتمسح."""
import json
from lab import *
from playwright.sync_api import sync_playwright
R = {}
serve()
with sync_playwright() as p:
    d = Device(p, "dev2", fresh=True); pg = d.pg; boot2(pg)
    rv = import_file(pg, GEN + "/roster-excel-ansi.csv")
    R["review"] = [{k: r[k] for k in ("name", "id", "dob", "tag", "childAction", "planState", "planAction", "goals", "acts")} for r in rv["rows"]]
    R["integrity"] = rv["integrity"]
    s = apply_import(pg); R["summary"] = s["summary"]
    R["children"] = [[c["name"], c["id"], c["dob"]] for c in children(pg)]
    R["unreadable_names"] = sum("�" in c["name"] for c in children(pg))
    R["plans_acts"] = {c["id"]: (plan_of(pg, c["id"]) or {}).get("acts") for c in children(pg)}
    go(pg, "#/", 600); pg.screenshot(path=OUT + "/X-excel-ansi-empty-device-home.png", full_page=False)
    R["home_first_cards"] = ev(pg, "()=>[...document.querySelectorAll('#kids .kid')].slice(0,3).map(k=>{const a=k.querySelector('.kid-main');return (a?a.innerText:k.innerText).replace(/\\s+/g,' ').slice(0,60)})")
    d.close()
save_json("results-extra2.json", R); print(json.dumps(R, ensure_ascii=False, indent=1)[:3000])
print("NET", {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}, "ERRS", ERRS[:3])

"""ط0 — فحصين مكمّلين: (1) البحث بأسماء مكتوبة بطرق مختلفة على جهاز 1 (نفس حالة اختبارات الملفات)، (2) ضياع الرد بعد ما الشيت سجّل الجلسة."""
import json, time
from lab import *
from playwright.sync_api import sync_playwright
R = {}
serve(); gas_start()
with sync_playwright() as p:
    d = Device(p, "dev1", fresh=False); pg = d.pg; boot2(pg)
    res = {}
    for q in ["يوسف عبدالله", "يوسف عبد الله", "عبد اللة", "مريم احمد", "مريم أحمد", "عمر خالد"]:
        go(pg, "#/", 500); pg.fill("#homeQ", q); pg.dispatch_event("#homeQ", "input"); W(pg, 400)
        res[q] = ev(pg, "()=>[...document.querySelectorAll('#kids .kid')].map(k=>{const a=k.querySelector('.kid-main');return (a?a.getAttribute('aria-label')||a.innerText:k.innerText).replace(/\\s+/g,' ').trim().slice(0,60)})")
    R["search"] = res
    R["children_on_dev1"] = [c["name"] for c in children(pg)]
    d.close()
    admin("reset"); code = admin("pair", form={"specialist": "أخصائي تجريبي 1", "centerId": "nextstep"})["code"]
    d = Device(p, "dev1", fresh=True); pg = d.pg; boot2(pg)
    import_file(pg, GEN + "/roster-main.csv"); apply_import(pg); pair(pg, code)
    d.offline["drop_reply"] = 1
    r = record(pg, "ar:test:r0001", resp=3, note="جلسة وهمية — اختبار ضياع الرد"); W(pg, 3000)
    rows1 = sheet("الجلسات"); pend1 = pending(pg)
    pg.reload(); pg.wait_for_function("()=>window.ARST&&!document.body.classList.contains('booting')"); W(pg, 800)
    pend2 = pending(pg); secs = wait_sync(pg, timeout=360000)
    rows2 = sheet("الجلسات"); LG = [[x.get("النوع"), x.get("العدد"), x.get("النتيجة")] for x in sheet("السجل")]
    R["lost_reply"] = {"dropped": d.offline.get("dropped", []), "sheet_rows_after_drop": len(rows1), "pending_after_drop": pend1, "pending_after_reload": pend2,
                       "seconds_to_settle": secs, "sheet_rows_final": len(rows2), "duplicate_ids": len(rows2) - len(set(x["معرف الجلسة"] for x in rows2)), "server_log": LG}
    d.close()
gas_stop()
save_json("results-extra.json", R); print(json.dumps(R, ensure_ascii=False, indent=1))
print("NET", {k: (len(v) if isinstance(v, list) else v) for k, v in NET.items()}, "ERRS", ERRS[:3])

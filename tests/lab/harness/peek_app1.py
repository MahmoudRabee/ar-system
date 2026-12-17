import json
from lab import *
from playwright.sync_api import sync_playwright
PW="Test-Pass-2026"
with sync_playwright() as p:
    serve(); d=Device(p,"app1-lab",mobile=False,fresh=False); pg=d.pg
    d.ctx.add_init_script("try{localStorage.setItem('nsx_consent_v2','1');sessionStorage.setItem('ar_splash','1')}catch(e){}")
    pg.goto(BASE1,wait_until="load"); pg.wait_for_selector("#lock:not([hidden])"); pg.fill("#passIn",PW); pg.click("#passOk")
    pg.wait_for_function("()=>!document.body.classList.contains('booting')"); W(pg,400)
    A=[ev(pg,"async(t)=>JSON.parse(await decWith(t,'"+PW+"'))",open(GEN+f,encoding='utf-8').read().strip()) for f in ["/app1-archive-before.json","/app1-archive-after.json"]]
    for cid in ["05fd7aa192a5b8c2","8db0650153d9da96","87c7020e08661240"]:
        b=A[0]["archive"]["cases"][cid]; a=A[1]["archive"]["cases"][cid]
        print(cid, "ther before:", json.dumps(b.get("ther"),ensure_ascii=False)[:200])
        print(cid, "ther after :", json.dumps(a.get("ther"),ensure_ascii=False)[:300])
        print(cid, "planx after:", a.get("planx"), "| asm same:", json.dumps(b["asm"],sort_keys=True)==json.dumps(a["asm"],sort_keys=True))
    d.close()

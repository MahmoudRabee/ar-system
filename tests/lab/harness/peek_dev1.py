import json
from lab import *
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    serve(); d=Device(p,"dev1",fresh=False); pg=d.pg; boot2(pg)
    r=ev(pg,"""async()=>{const ps=await ARST.DB.getAll('plans');const by={};ps.forEach(p=>{(by[p.childId]=by[p.childId]||[]).push({id:p.id,status:p.status,del:p.del,localRev:p.localRev,rev:p.rev,upd:p.upd})});
      const act={};for(const [k,v] of ARST.Repo.activePlan)act[k]={id:v.rec.id,localRev:v.rec.localRev};return {by,act}}""")
    for cid in ["ar:test:r0001","ar:test:r0008"]:
        print(cid, json.dumps(r["by"].get(cid),ensure_ascii=False)); print("  active in memory:", r["act"].get(cid))
    print("children incl trash:", [(c["name"],c["del"]) for c in children(pg,True)])
    d.close()

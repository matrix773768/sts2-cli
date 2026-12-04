"""Quick regression over a small, non-formal panel while supervised fitting runs."""
from gate import *
def smoke():
    cfg=MODEL/"actor-stable-256.pt"
    jobs=[q for q,_ in source("gate",4)][:14]
    sc=Scorer(cfg)
    for arm in ("A","B","C","D","S","T","K"):
        total=Counter()
        for i,j2 in enumerate(range(0,len(jobs),4)):
            block=[(q,dict(entry=f["entry"],enc=f["enc"])) for q,f in source("gate",4)[j2:j2+4]]
            battle_block(arm,block,i,"smoke",sc,40 if arm not in ("A","B","K") else 32)
            unit=p.load(RAW/"smoke"/arm/f"{i:04}.json.gz")
            for r in unit["rows"]:total.update(r["cost"])
        print(arm,dict(total),flush=True)
if __name__=="__main__":smoke()

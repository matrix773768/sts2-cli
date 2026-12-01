"""Head activations and derivatives from saved post-smoke on-policy native decisions."""
from accept import grads
from deploy import *
from learning import prior,Rollout,credit
import numpy as np
def run():
    report={}
    for arm in ("R1","R2","R3"):
        cp=torch.load(ENGINEERING/arm/"latest.pt",map_location="cpu",weights_only=False)
        path=WORK/"accept"/f"{arm}-latest"
        db,h=setup(arm,WORK/"head-audit"/arm,cp)
        mask=np.array([r[1] for r in db["rows"]]);rows=[]
        for folder in sorted(path.glob("worker-*")):
            rr=prior.Reader(folder/"rollout.bin")
            for r in read(folder/"episodes.json"):
                if not r.get("valid"):continue
                ep=[rr.frame(mask) for _ in range(r["steps"])]
                credit(ep,r);rows.extend(ep)
        rows=rows[:128];corpus=Rollout([r[1] for r in rows],"B2","cuda",True,False)
        g=torch.tensor([2 if r[9]=="C" else int(r[0][0]!=prior.COMBAT) for r in rows],device="cuda")
        stats=grads(h,corpus.select(torch.arange(len(rows))),g,rows)
        report[arm]=dict(n=len(rows),gradients=stats)
    save(OUT/"head-activations.json",report)
if __name__=="__main__":run()

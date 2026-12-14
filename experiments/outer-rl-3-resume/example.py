"""Reconstruct the actual four-way score crossing without a hypothetical menu."""
from resume_job import *
import math


def example():
    seed,step=3170100006,23
    names=["legacy","bare","a01","a03","a10","masked"]
    worlds=[read(open_pin(read(JOB/f"panels/check-{k}/{seed}.receipt.json")["file"]))["worlds"][0] for k in names]
    menus=[next(m for m in w["menus"] if m["step"]==step) for w in worlds]
    m=menus[0]
    assert all(w["tape"][:step]==worlds[0]["tape"][:step] for w in worlds)
    assert all(s==m for s in menus)
    decisions=[next(d for d in w["decisions"] if d["step"]==step) for w in worlds[1:]]
    assert all(d["policy"]==read(JOB/"models/M3.json")["checkpoint"]["sha256"] for d in decisions)
    cards=[o["projection"]["deck"][-1]["kind"] if "None" not in o["action"] else None
           for o in m["decision"]["candidates"]]
    assert cards==["StoneArmor","Bludgeon","Taunt",None]
    b=m["decision"]["base"]
    assert b==worlds[0]["tape"][step]==2
    raw=decisions[0]["probs"]
    logits=[math.log(p/raw[b]) for p in raw]
    ratio=max(raw)/raw[b]
    alpha=(ratio-1)/(len(raw)+ratio-1)
    observed=[]
    for a,d,w in zip([0,.01,.03,.10,.30],decisions,worlds[1:],strict=True):
        r=[p*((1-a)/len(raw)+a*(j==b)) for j,p in enumerate(raw)]
        assert max(range(len(r)),key=r.__getitem__)==w["tape"][step]==d["choice"]
        assert max(abs(x/sum(r)-y) for x,y in zip(r,d["probs"]))<1.e-6
        observed.append(dict(alpha=a,choice=d["choice"],probabilities=d["probs"]))
    out=dict(seed=seed,step=step,cards=cards,base=b,residuals=logits,threshold=alpha,observed=observed)
    fixed(JOB/"example.json",out)
    print(logits,alpha)


if __name__=="__main__":
    example()

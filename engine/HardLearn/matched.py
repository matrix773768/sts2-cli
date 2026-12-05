"""Compare old-C A32 and O96 continuations on the same new physical entrances."""
from collections import Counter,defaultdict
from statistics import mean

import numpy as np

from fit import fast_read
from learn_paths import OUT,ROOMS,clock,delta,pinned,read,save


def run():
    old,new=[read(OUT/f"train-{a}.json") for a in ("A32","O96")]
    assert old["identity"]["panel"]==new["identity"]["panel"] and old["identity"]["n"]==new["identity"]["n"]==8192
    t=clock()
    wins={r:Counter() for r in ROOMS}
    teacher={a:{r:Counter() for r in ROOMS} for a in ("A32","O96")}
    values=defaultdict(lambda:[0.,0.,0.,0.])
    for x,y in zip(old["files"],new["files"],strict=True):
        a=fast_read(pinned(x))["records"]
        b=fast_read(pinned(y))["records"]
        for p,q in zip(a,b,strict=True):
            room=p["room"]
            assert all(p[k]==q[k] for k in ("seed","offset","room","enc","entry"))
            for budget,row in (("A32",p),("O96",q)):
                block=teacher[budget][room]
                if not row["verified"]:
                    block["pending"]+=1
                    continue
                block.update(fights=1,C=len(row["C"]),net_loss=row["entry"]-row["hp"],
                             deaths=int(not row["win"]),potions=row["potions"])
            if not p["verified"] or not q["verified"]:
                continue
            col=2*ROOMS.index(room)
            v=values[p["seed"]]
            v[col]+=q["hp"]-p["hp"]
            v[col+1]+=1
            win=wins[room]
            win["rescued"]+=q["win"] and not p["win"]
            win["new_deaths"]+=p["win"] and not q["win"]
            win["same_tape"]+=p["actions"]==q["actions"]
    cells=np.array([values[k] for k in sorted(values)])
    rg=np.random.default_rng(12102)
    reps=[]
    for _ in range(30):
        sampled=cells[rg.integers(len(cells),size=(100,len(cells)))].sum(axis=1)
        reps.append(sampled[:,(0,2)]/sampled[:,(1,3)])
    all_=np.concatenate(reps)
    points=cells.sum(axis=0)
    by={}
    for i,r in enumerate(ROOMS):
        j=2*i
        by[r]=dict(teacherA=dict(teacher["A32"][r]),teacherB=dict(teacher["O96"][r]),n=int(points[j+1]),
                   mean=float(points[j]/points[j+1]),ci95=np.quantile(all_[:,i],[.025,.975]).tolist(),**wins[r])
    save(OUT/"matched-teachers.json",dict(panel=old["identity"]["panel"],rooms=by,
         hard_gain=float(mean(v["mean"] for v in by.values())),ci95=np.quantile(all_.mean(axis=1),[.025,.975]).tolist(),
         worlds=len(cells),native_verified=True,wall=delta(t,clock())))
    print(by,flush=True)

if __name__=="__main__":
    run()

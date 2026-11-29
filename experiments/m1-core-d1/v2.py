"""Evaluate frozen V2 at the first actual post-enemy/pre-draw boundary."""
import os
import sys
import subprocess
import time
from collections import Counter
import numpy as np
from data import HERE,E,BUILD,EXE,W,PIN,sha,read,save,seed,name,json,gzip
sys.path.insert(0,str(HERE.parent/"m1-core-l03"))
from value_rust import FrozenValue, move, project_c, semantic, torch
from value import CENTERS, targets

def main():
    start=time.perf_counter()
    assert sha(W)==PIN and sha(EXE)==read(E/"freeze.json")["exe"]
    value=FrozenValue()
    semantic.CARDS.update(read(HERE.parent/"m1-core-l03/evidence/cards-rust.json"))
    centers=np.asarray(CENTERS)
    specs=[];jobs=[]
    for encounter in ["PUNCH_CONSTRUCT_NORMAL","SEWER_CLAM_NORMAL"]:
        for j,extra in enumerate([[],["INFLAME","TWIN_STRIKE"],["BODY_SLAM","IRON_WAVE"],["POMMEL_STRIKE","SHRUG_IT_OFF"]]):
            keys=["STRIKE_IRONCLAD"]*5+["DEFEND_IRONCLAD"]*4+["BASH"]+extra
            spec=dict(act=1,act_variant="UNDERDOCKS",character="Ironclad",ascension=0,schema=3,
                      deck=[dict(id=k,upgrade=0) for k in keys],hp=[24,40,56,72][j],max_hp=80,encounter=encounter,relics=[],potions=[])
            i=len(specs);specs.append(spec)
            jobs.extend(dict(family=str(i),spec=spec|dict(seed=seed("v2-c",i,k))) for k in range(24))
    path=BUILD/"v2-jobs.json";path.write_text(json.dumps(jobs))
    args=[EXE,W,path,"0","0","off"]
    captured=subprocess.check_output(args,env=os.environ|{"D1_CAPTURE_C":"1"}).splitlines()
    normal=subprocess.check_output(args).splitlines()
    rows=[];reasons=Counter()
    for x,y in zip(captured,normal,strict=True):
        r=json.loads(x);ref=json.loads(y)
        for key in ("seed","status","end","end_max","end_gold","end_potions","steps","opening_hand"):
            assert r[key]==ref[key]
        if not r["c"] or not r["terminal"]:
            reasons[r["status"]]+=1;continue
        p=r["c"];b=p["board"];initial=p["initial"]
        hist=[[move(e,i,len(initial["enemies"]),initial["round"])] for i,e in enumerate(initial["enemies"])]
        state=dict(deck=[(c["kind"],c["level"],[],c["affliction"]) for c in p["run"]["deck"]])
        ids={k:name(k) for k,_,_,_ in state["deck"]}
        c=project_c(b,p["boundary"],state,ids,hist)
        _,_,t,v=value.forward([c],dict(hp=[r["opening"]],max_hp=[r["opening_max"]]))
        prob=t[0].tolist();dead=r["status"]=="Defeat"
        label=int(targets(torch.tensor([c["hp"]]),torch.tensor([r["end"]]),torch.tensor([dead])).item())
        rows.append(dict(family=r["family"],seed=r["seed"],c=c,end=r["end"],dead=dead,label=label,p=prob,utility=v.item()))
    save("v2-c.gz",dict(specs=specs,centers=CENTERS,rows=rows))
    def scores(rs):
        p=np.array([r["p"] for r in rs]);y=np.array([r["label"] for r in rs]);death=y==0
        severe=death|np.array([r["c"]["hp"]-r["end"]>=20 for r in rs])
        sp=p[:,0]+p[:,1:][:,centers>=20].sum(1)
        return dict(n=len(rs),death=float(death.mean()),pred_death=p[:,0].mean(),brier=((death-p[:,0])**2).mean(),
                    nll=-np.log(p[np.arange(len(y)),y].clip(1e-30)).mean(),severe_rate=severe.mean(),pred_severe=sp.mean())
    save("v2-c.json",dict(weights=sha(HERE.parent/"m1-core5a/evidence/v2.pt"),seconds=time.perf_counter()-start,
         paired=len(normal),skipped=reasons,total=scores(rows),groups={str(i):scores([r for r in rows if r["family"]==str(i)]) for i in range(8)}))
if __name__=="__main__":main()

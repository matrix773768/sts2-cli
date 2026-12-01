import gzip
import json
from collections import defaultdict,Counter
import numpy as np
from deploy import OUT,save
from confirm import statistics
def readz(path):return json.loads(gzip.decompress(path.read_bytes()))
def moments(rows):
    won=np.array([r["status"]=="BattleVictory" for r in rows])
    loss=np.array([r["entry_hp"]-r["final_hp"] for r in rows]);n=len(rows)
    return dict(n=n,passed=int(won.sum()),died=sum(r["status"]=="Death" for r in rows),status=Counter(r["status"] for r in rows),
       hp=np.mean([r["final_hp"] for r in rows]),net_hp_loss=float(loss.mean()),survivor_net_loss=float(loss[won].mean()) if won.any() else None,
       potions=np.mean([r["potions"] for r in rows]),actions=np.mean([r["steps"] for r in rows]))
def paired(a,b):
    def matrix(rows):return np.array([[r["status"]=="BattleVictory",r["final_hp"],r["potions"],r["steps"]] for r in rows],float)
    delta=matrix(a)-matrix(b)
    ix=np.random.default_rng(60403).integers(len(a),size=(2000,len(a)))
    return {k:dict(mean=v,CI=ci.tolist()) for k,v,ci in zip(("pass","hp","potions","actions"),delta.mean(0),np.quantile(delta[ix].mean(1),[.025,.975],axis=0).T)}
def main():
    models=("REP4B","Latest","EMA","R0-T")
    allrows={k:readz(OUT/(k+"-historical.json.gz")) for k in models}
    totals={}
    for k,rows in allrows.items():
        rep=allrows["REP4B"]
        assert [(r["root"],r["enc"],r["seed"]) for r in rep]==[(r["root"],r["enc"],r["seed"]) for r in rows]
        by=defaultdict(list)
        for r in rows:
            by[f"act{r['act']}"].append(r);by[r["enc"]].append(r)
        cases=readz(OUT/(k+"-manual.json.gz"))
        totals[k]=dict(overall=moments(rows),strata={s:moments(lst) for s,lst in by.items()},
            vsLatest=paired(rows,allrows["Latest"]),vs4B=paired(rows,rep),
            cases=[{a:b for a,b in r.items() if a!="detail"} for r in cases["fights"]])
    def same_state(k):
        return readz(OUT/(k+"-manual.json.gz"))["decisions"]
    original=same_state("Latest");masked=same_state("R0-T")
    dx=[];n=0
    for a,b in zip(original,masked):
        p=a["detail"][0];q=b["detail"][0];assert p["physical"]==q["physical"]
        dx.append(.5*np.abs(np.subtract(p["prob"],q["prob"])).sum());n+=p["native"]!=q["native"]
    frozen={k:readz(OUT/(k+"-frozen-runs.json.gz")) for k in ("EMA","Latest")}
    panels={mode:{k:statistics(rows[mode],frozen["Latest"][mode]) for k,rows in frozen.items()} for mode in ("greedy","sample")}
    calibration={}
    for k in ("Latest","EMA"):
        rows=readz(OUT/(k+"-calibration.json.gz"))
        res={}
        for key,inside in (("combat",True),("outside",False)):
            sub=[r for r in rows if r[1]==inside]
            a,y,entropy=np.array([r[2:5] for r in sub]).T
            def points(p,q):
                return dict(n=len(p),pred=float(p.mean()),actual=float(q.mean()),rmse=float(np.mean((p-q)**2)**.5),
                    bias=float((p-q).mean()),corr=float(np.corrcoef(p,q)[0,1]) if p.std()>0 and q.std()>0 else None)
            bins=np.array_split(np.argsort(a,kind="stable"),5)
            data=dict(overall=points(a,y),quintiles=[points(a[ix],y[ix]) for ix in bins],entropy=entropy.mean(),
                      complete_episodes=len(set(r[0] for r in sub)))
            if inside:
                p,q=[np.array([r[i] for r in sub]) for i in (5,6)]
                data["future"]=[points(p[:,i],q[:,i]) for i in range(5)]
            res[key]=data
        calibration[k]=res
    save(OUT/"diagnostics.json",dict(historical=totals,full_runs=panels,calibration=calibration,
        strategic_mask=dict(states=len(dx),changed=int(n),mean_tv=np.mean(dx),max_tv=np.max(dx))))
if __name__=="__main__":main()

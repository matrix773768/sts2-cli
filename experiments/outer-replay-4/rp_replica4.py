"""Old-enemy-only association check with explicit ridge settings. No deployment dependence."""
from domain4 import *
from rp_catalog4 import discovery
from rp_vector4 import vector,np
from rp_fit4 import evaluate,ridge
from rp_run import put
from collections import Counter


def run():
    registry=read(JOB/"models/result.json.gz")
    sources={v.name.split(".")[0]:old("main/owners/"+v.name) for v in sorted((HIST/"main/owners").glob("[HR]-*.gz"))}
    truth=discovery({k:v for k,v in sources.items() if k[0]=="R"})
    def label(name,i):
        t=sources[name]["rows"][i]
        r,b=vector(t)
        return t["seed"],t["marks"][0]["enemy"],r[:6],b
    info=[(*label(k,i),target["z1"]) for (k,i),target in truth.items()]
    out=[]
    folds={}
    for row in registry["outputs"]:
        seed,enemy,r,b=label(row["owner"],row["index"])
        if seed not in folds:
            train=[t for t in info if t[0]!=seed and t[1]==enemy]
            freq=Counter(t[0] for t in train)
            w=np.array([1./freq[t[0]] for t in train])
            w*=len(train)/w.sum()
            X,B,Y=[np.array([t[i] for t in train]) for i in [2,3,4]]
            folds[seed]=dict(enemy=enemy,n=len(X),donors=sorted(freq),
                    ridge=ridge(X,Y,w,15.),combined_ridge=ridge(np.column_stack((X,B)),Y,w,900.))
        fold=folds[seed]
        assert fold["enemy"]==enemy and seed not in fold["donors"]
        q=dict(row)
        for k,v in [("ridge",r),("combined_ridge",np.hstack([r,b]))]:
            mu,scale,avg,beta=map(np.asarray,fold[k])
            q[k]=float(np.clip((v-mu)/scale@beta+avg,0.,1.))
        out.append(q)
    report=evaluate(out)
    stats=dict(entries=len(info),first=sum(x["first"] for x in truth.values()),
        wins=sum(x["wins"] for x in truth.values()),labels=sum(x["n"] for x in truth.values()))
    print({k:report["scores"][k] for k in ("ridge","combined_ridge")},flush=True)
    print(put(JOB/"models/replica.json.gz",dict(outputs=out,summary=stats,report=report,code=sha(HERE/"rp_replica4.py"),
        folds={str(k):{q:v[q] for q in ("enemy","n","donors")} for k,v in folds.items()},
        rule="Other worlds, identical enemy only for ridge and combined_ridge. Other columns from main development.")),flush=True)


if __name__=="__main__":
    check()
    run()

"""Cross-fitted, enemy-conditional absolute value. Qualification targets are development data."""
from domain4 import *
from rp_vector4 import *
from rp_catalog4 import discovery
from rp_transfer3 import predict,vector as legacy
from rp_summary3 import interval
from rp_features3 import mean
from rp_select3 import blind,labels,distance
from rp_run import put
import torch
from torch import nn
from itertools import combinations
from statistics import fmean
from collections import defaultdict
from copy import deepcopy

ENSEMBLE=3
UPDATES=110
METHODS=NAMES


def ridge(x,y,weights,l2):
    mu=np.average(x,axis=0,weights=weights)
    sd=np.maximum(np.sqrt(np.average((x-mu)**2,axis=0,weights=weights)),.08)
    avg=np.average(y,weights=weights)
    a=(x-mu)/sd
    mat=weights[:,None]*a
    coef=np.linalg.solve(a.T@mat+l2*np.eye(a.shape[1]),mat.T@(y-avg))
    return [mu.tolist(),sd.tolist(),float(avg),coef.tolist()]


class Net(nn.Module):
    def __init__(self,n,mechanisms):
        super().__init__()
        self.resource=nn.Linear(n,24)
        self.set_layer=nn.Linear(DIM,24) if mechanisms else None
        self.middle=nn.Linear(72 if mechanisms else 24,32)
        self.output=nn.Linear(32,6)

    def forward(self,r,b):
        h=self.resource(r).tanh()
        if self.set_layer is not None:
            s=self.set_layer(b).tanh()
            h=torch.cat([h,s,h*s],dim=1)
        return self.output(self.middle(h).tanh()).sigmoid()

    def export(self):
        layers=[self.resource,self.middle,self.output]
        if self.set_layer is not None:
            layers.append(self.set_layer)
        return [d.detach().tolist() for m in layers for d in (m.weight.T,m.bias)]


def fit(r,b,y,weights,ordno):
    result={}
    R,B,Y,W=[torch.tensor(d,dtype=torch.float32) for d in [r,b,y,weights]]
    for name in ("small","full"):
        ensemble=[]
        for k in range(ENSEMBLE):
            seed=43112+ordno*13+k
            torch.manual_seed(seed)
            net=Net(r.shape[1],name=="full")
            opt=torch.optim.AdamW(net.parameters(),lr=.006,weight_decay=.012)
            g=torch.Generator().manual_seed(seed)
            co=torch.tensor([1.,.13,.06,.035,.035,.04])
            for _ in range(UPDATES):
                i=torch.multinomial(W,128,True,generator=g)
                score=net(R[i],B[i])
                loss=((score-Y[i]).square()*co).sum(1).mean()
                opt.zero_grad()
                loss.backward()
                opt.step()
            exported=net.export()
            ref=net(R[:8],B[:8]).detach().numpy()
            assert np.allclose(ref,neural([np.array(v) for v in exported],r[:8],b[:8]),atol=3e-6)
            ensemble.append(exported)
        result[name]=ensemble
    return dict(ridge=ridge(r,y[:,0],weights,15.),nets=result)


def evaluate(rows):
    worlds={}
    for s in sorted({r["seed"] for r in rows}):
        tests=[v for v in rows if v["seed"]==s]
        pp=[(a,b) for a,b in combinations(tests,2) if a["owner"]==b["owner"] and abs(a["target"]-b["target"])>=.10]
        sites=sorted({v["owner"] for v in tests})
        def score(a,b,name):
            delta=a[name]-b[name]
            return float(delta*(a["target"]-b["target"])>0) if abs(delta)>1e-12 else .5
        worlds[str(s)]={m:dict(n=len(tests),pairs=len(pp),mae=mean(abs(v[m]-v["target"]) for v in tests),
             top=mean(max((t for t in tests if t["owner"]==g),key=lambda t:(t[m],-t["index"]))["target"] for g in sites),
             rank=mean(score(a,b,m) for a,b in pp)) for m in METHODS}
    agg={m:{k:mean(v[m][k] for v in worlds.values() if v[m][k] is not None) for k in ("mae","top","rank")} for m in METHODS}
    diff={m:{k:interval([v["full"][k]-v[m][k] for v in worlds.values() if v[m][k] is not None])
        for k in ("mae","top","rank")} for m in ("resources","small","ridge")}
    return dict(scores=agg,worlds=worlds,diff=diff)


def select(rows,pred):
    # Same six channels of the old blind filter, scoring each eligible set by learned strength.
    x=[rows[j] for j in sorted(pred)]
    tokens={t["index"]:labels(t) for t in x}
    picks=[]
    for k in range(6):
        eligible=[v for v in x if all(v["entrance"]!=q["entrance"] for q in picks)]
        if not eligible:
            break
        pool=[v for v in eligible if all(v["mechanism"]!=q["mechanism"] for q in picks)] or eligible
        if k==3:
            pool=[v for v in pool if len(v["marks"])==1] or pool
        if k==4:
            def spread(t):
                return min(distance(tokens[t["index"]],tokens[q["index"]]) for q in picks)
            f=lambda t:(spread(t),pred[t["index"]])
        elif k==5:
            f=lambda t:(digest(["rp3-ordinary",t["seed"],t["index"]]),)
        else:
            f=lambda t:(pred[t["index"]],)
        picks.append(max(pool,key=lambda t:(f(t),-t["index"])))
    return [v["index"] for v in picks]


def run():
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    start=time.process_time()
    owners={p.name.split(".")[0]:old("main/owners/"+p.name) for p in sorted((HIST/"main/owners").glob("[HR]-*.gz"))}
    check()
    targets=discovery({k:v for k,v in owners.items() if k.startswith("R-")})
    xs=[owners[g]["rows"][i] for g,i in targets]
    assert all(t["arm"]=="R" for t in xs)
    vec=[vector(x) for x in xs]
    r,b=map(np.asarray,zip(*vec))
    # Resource carry tasks are weighted by reaching the second encounter.
    y=np.array([[m["z1"],m["p1"],m["p1"]*(m["hp_last"] or 0)/150,m["saved"]/m["n"]/4,
                   m["tails"]/m["n"],m["z12"]] for m in targets.values()])
    ss=np.array([t["seed"] for t in xs])
    qual=old("learning/transfer.json.gz")["examples"]
    assert len(qual)==128
    # Invariance and intervention checks on a real projection.
    probe=xs[0]
    alt=dict(probe,seed=42,index=-1,arm="hidden",lineage=None,origin=109,status="Victory",
             marks=[dict(probe["marks"][0],z=0,hp=999,won=False)])
    assert all(np.array_equal(a,c) for a,c in zip(vector(probe),vector(alt)))
    x=deepcopy(probe)
    x["public"]["cards"][0]["level"]+=1
    u,v=vector(x)
    assert np.array_equal(u,r[0]) and not np.array_equal(v,b[0])
    x=deepcopy(probe)
    x["public"]["hp"]+=1
    assert not np.array_equal(vector(x)[0],r[0])
    saved=[]
    catalog={}
    results=[]
    registry={}
    train=defaultdict(list)
    for z,t in zip(xs,targets.values()):
        train[z["seed"]].append((legacy(z),t["z1"]))
    for no,seed in enumerate(sorted(set(ss.tolist()))+[None]):
        check()
        train_idx=np.where(ss!=seed)[0] if seed is not None else np.arange(len(ss))
        freq=Counter(ss[train_idx].tolist())
        assert seed not in freq
        weights=np.array([1/freq[ss[i]] for i in train_idx])
        weights*=len(weights)/weights.sum()
        model=fit(r[train_idx],b[train_idx],y[train_idx],weights,no)
        reg=dict(seed=seed,donors=sorted(freq),train=len(train_idx),
            feature_hash=digest([(xs[i]["full_features"],xs[i]["marks"][0]["enemy"],y[i].tolist()) for i in train_idx]))
        reg["weights"]=put(JOB/f"models/fold-{seed}.json.gz",model)
        registry[str(seed)]=reg
        if seed is None:
            break
        estimator=Estimator(model)
        q=[v for v in qual if v["seed"]==seed]
        name="H-"+str(seed)
        rows=owners[name]["rows"]
        ids=[v["index"] for v in rows if v.get("marks") and v["inside"]]
        assert all(v["full_features"]==digest(v["public"]) for v in (rows[i] for i in ids))
        test=[owners[t["owner"]]["rows"][t["index"]] for t in q]+[rows[i] for i in ids]
        rr,bb=map(np.asarray,zip(*[vector(t) for t in test]))
        t0=time.process_time()
        base=estimator.forward(rr,bb,"small")[0]
        full,sd,aux=estimator.forward(rr,bb,"full")
        dt=time.process_time()-t0
        mu,scale,avg,coef=map(np.asarray,model["ridge"])
        linear=np.clip((rr-mu)/scale@coef+avg,0,1)
        z=np.column_stack((r,b))
        mu,scale,avg,coef=map(np.asarray,ridge(z[train_idx],y[train_idx,0],weights,900.))
        both=np.clip((np.column_stack((rr,bb))-mu)/scale@coef+avg,0,1)
        legacy_train=[train[s] for s in sorted(train) if s!=seed]
        for i,t in enumerate(q):
            legacy_fit=predict(legacy(test[i]),legacy_train)
            assert abs(legacy_fit["resources"]-t["estimates"]["resources"])<1e-10
            results.append(dict(owner=t["owner"],seed=seed,index=t["index"],target=t["target"],
                  mean=legacy_fit["enemy"],resources=legacy_fit["resources"],ridge=float(linear[i]),
                  combined_ridge=float(both[i]),small=float(base[i]),full=float(full[i]),sd=float(sd[i])))
        predictions={str(idx):dict(full=float(full[j]),small=float(base[j]),sd=float(sd[j]),
                     aux=aux[j].tolist()) for j,idx in enumerate(ids,len(q))}
        old_ids=[v["index"] for v in blind(rows,owners[name]["meta"]["cap"])]
        assert set(old_ids)=={v["index"] for v in q if v["owner"]==name}
        catalog[name]=dict(original=old_ids,predictions=predictions,forward_cpu=dt,
            resource=select(rows,{int(i):v["small"] for i,v in predictions.items()}),
            full=select(rows,{int(i):v["full"] for i,v in predictions.items()}))
        print(seed,len(ids),len(q),round(time.process_time()-start,1),flush=True)
    report=evaluate(results)
    assert sum(m["full"]["pairs"] for m in report["worlds"].values())==143
    assert abs(report["scores"]["resources"]["mae"]-.138868636518)<1e-8
    print(report["scores"],flush=True)
    print(put(JOB/"models/result.json.gz",dict(folds=registry,outputs=results,report=report,lists=catalog,
             keys=[[k,i] for k,i in targets],train_cpu=time.process_time()-start,
             version=torch.__version__,backend="cpu",epochs=UPDATES,ensemble=ENSEMBLE,
             code={k:sha(HERE/k) for k in ("rp_fit4.py","rp_vector4.py","rp_catalog4.py")})),flush=True)


if __name__=="__main__":
    check()
    run()

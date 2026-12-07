"""Matched grouped cross-validation and label-blind freezing of the 2B routing tape."""
from collections import Counter,defaultdict
from time import perf_counter,perf_counter_ns

import numpy as np
import torch

from route_portfolio_features import vector
from route_portfolio_paths import ENCOUNTERS, JB, NAMES, OUT, P2B, RAW, digest, pin, read, save
from scale_portfolio_stats import Design,performance
from special_portfolio_data import get

RIDGES=(.03,.15,.6)
MLP_EPOCHS=(12,24,48)
THRESHOLDS=(.25,.5,1.,1.5,2.)
ARMS=("R0","R1-enc","R1-public","R2-enc","R2-public")


def folds(rows):
    grouped=defaultdict(list)
    for i,r in enumerate(rows):
        grouped[r["encounter"]].append(i)
    out=np.zeros(len(rows),dtype=int)
    for enc,indices in sorted(grouped.items()):
        order=sorted(indices,key=lambda i:digest(["5a-outer",rows[i]["seed"]]))
        offset=int(digest(["5a-fold-offset",enc])[:8],16)%4
        for j,index in enumerate(order):
            out[index]=(j+offset)%4
    assert len({r["seed"] for r in rows})==len(rows)
    return out


def inner(rows,index):
    held=np.array([int(digest(["5a-inner",rows[i]["seed"]])[:8],16)%5==0 for i in index])
    assert held.any() and (~held).any()
    return index[~held],index[held]


def normalize(x):
    mean=x.mean(axis=0)
    scale=np.maximum(x.std(axis=0),.4)
    return mean,scale,np.clip((x-mean)/scale,-6,6)


def r0(enc,y):
    mean=y.mean(axis=0)
    average={}
    for key in sorted(set(enc)):
        outcomes=y[enc==key]
        if len(outcomes)>=6:
            average[key]=((outcomes.sum(axis=0)+20*mean)/(len(outcomes)+20)).tolist()
    return dict(kind="R0", global_mean=mean.tolist(), encounters=average, parameters=4*(1+len(average)))


def ridge(x,y,penalty):
    mean,scale,z=normalize(x.astype(np.float64))
    center=y.mean(axis=0)
    p=np.linalg.solve(z.T@z+penalty*len(z)*np.eye(z.shape[1]), z.T@(y-center))
    return dict(kind="R1",mean=mean.tolist(),scale=scale.tolist(), coef=p.tolist(), center=center.tolist(),parameters=p.size+4)


def mlp(x,y,doses,seed):
    mean,scale,z=normalize(x)
    device="cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(seed)
    rng=np.random.default_rng(seed)
    net=torch.nn.Sequential(torch.nn.Linear(x.shape[1],64),torch.nn.ReLU(),torch.nn.Linear(64,32),torch.nn.ReLU(),torch.nn.Linear(32,4)).to(device)
    opt=torch.optim.AdamW(net.parameters(),lr=.0008,weight_decay=.02)
    xx=torch.as_tensor(z,dtype=torch.float32,device=device)
    yy=torch.as_tensor(y,dtype=torch.float32,device=device)
    curve=[]
    choices={}
    for epoch in range(1,max(doses)+1):
        vals=[]
        order=rng.permutation(len(z))
        for i in range(0,len(order),128):
            ix=torch.as_tensor(order[i:i+128],device=device)
            opt.zero_grad(set_to_none=True)
            loss=((net(xx[ix])-yy[ix])**2).mean()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),10.,error_if_nonfinite=True)
            opt.step()
            vals.append(float(loss.detach()))
        curve.append(float(np.mean(vals)))
        if epoch in doses:
            layers=[dict(w=p.weight.detach().cpu().numpy().T.tolist(),b=p.bias.detach().cpu().numpy().tolist())
                    for p in net if isinstance(p,torch.nn.Linear)]
            choices[epoch]=dict(kind="R2",mean=mean.tolist(),scale=scale.tolist(),layers=layers,train_curve=curve.copy(),
                                device=device,parameters=sum(p.numel() for p in net.parameters()))
    return choices


class Forward:
    def __init__(self,model):
        self.kind=model["kind"]
        self.model=model
        if self.kind!="R0":
            self.mean=np.asarray(model["mean"],dtype=np.float32)
            self.scale=np.asarray(model["scale"],dtype=np.float32)
        if self.kind=="R1":
            self.coef=np.asarray(model["coef"],dtype=np.float32)
            self.center=np.asarray(model["center"],dtype=np.float32)
        if self.kind=="R2":
            self.layers=[(np.asarray(x["w"],dtype=np.float32),np.asarray(x["b"],dtype=np.float32)) for x in model["layers"]]

    def __call__(self,x,enc):
        if self.kind=="R0":
            p=self.model
            return np.asarray([p["encounters"].get(e,p["global_mean"]) for e in enc],dtype=np.float32)
        h=np.clip((x-self.mean)/self.scale,-6,6)
        if self.kind=="R1":
            return h@self.coef+self.center
        for i,(w,b) in enumerate(self.layers):
            h=h@w+b
            if i<len(self.layers)-1:
                np.maximum(h,0,out=h)
        return h


def actions(score,threshold=0.):
    if threshold is None:
        return np.zeros(len(score),dtype=int)
    both=np.column_stack((np.zeros(len(score)),score))
    chosen=both.argmax(axis=1)
    return np.where(both.max(axis=1)>threshold,chosen,0)


def calibrate(p,h,rows):
    # h is from an inner fold never used to fit the candidate under calibration.
    indices=np.arange(len(p))
    ref=h[:,0]
    group=np.asarray([r["encounter"] for r in rows])
    weights=np.array([1/(len(set(group))*sum(group==name)) for name in group])
    measures=[]
    for threshold in THRESHOLDS:
        route=actions(p,threshold)
        y=h[indices,route]
        gain=float(weights@(y-ref).mean(axis=1))
        rescue=int(((y>0)&(ref==0)).sum())
        added=int(((y==0)&(ref>0)).sum())
        measures.append(dict(threshold=threshold,gain=gain,rescue=rescue,added=added))
    passed=[x for x in measures if x["gain"]>0 and x["rescue"]>=x["added"]]
    return (max(passed,key=lambda x:(x["gain"],x["threshold"]))["threshold"] if passed else None),measures


def fit_model(kind,x,y,h,rows,enc,train,seed):
    a,b=inner(rows,train)
    if kind=="R0":
        options={0:r0(enc[a],y[a])}
    elif kind=="R1":
        options={r:ridge(x[a],y[a],r) for r in RIDGES}
    else:
        options=mlp(x[a],y[a],MLP_EPOCHS,seed)
    metrics={}
    predictions={}
    for knob,model in options.items():
        p=Forward(model)(x[b],enc[b])
        predictions[knob]=p
        metrics[knob]=float(np.mean((p-y[b])**2))
    pick=min(metrics,key=lambda k:(metrics[k],k))
    threshold,curve=calibrate(predictions[pick],h[b],[rows[i] for i in b])
    if kind=="R0":
        fitted=r0(enc[train],y[train])
    elif kind=="R1":
        fitted=ridge(x[train],y[train],pick)
    else:
        fitted=mlp(x[train],y[train],(pick,),seed)[pick]
    return fitted,dict(knob=pick,threshold=threshold,inner_mse={str(k):v for k,v in metrics.items()},
                       inner_fit=len(a),inner_validation=len(b),inner_ids=[rows[i]["id"] for i in b],calibration=curve)


def errors(score,truth,design):
    gap=score-truth
    return dict(rmse=float(np.sqrt(design.mean((gap**2).mean(axis=1)))),mae=float(design.mean(abs(gap).mean(axis=1))),
                teacher_rmse={n:float(v) for n,v in zip(NAMES[1:],np.sqrt(design.mean(gap**2)),strict=True)},
                bias={n:float(v) for n,v in zip(NAMES[1:],design.mean(gap),strict=True)})


def diagnostics(rows,h,p,score,picks):
    d=Design(rows,n=4096)
    gain=h[:,1:]-h[:,:1]
    entry=np.array([r["hp"] for r in rows])
    out={}
    for name,index in picks.items():
        z=h[np.arange(len(rows)),index]
        q=p[np.arange(len(rows)),index]
        out[name]=dict(performance(z,h[:,0],q,entry,d),counts=Counter(NAMES[i] for i in index))
    return dict(routes=out,prediction={k:errors(v,gain.mean(axis=2),d) for k,v in score.items()},
                paired_SE_RMS={name:float(v) for name,v in zip(NAMES[1:],np.sqrt(d.mean(gain.var(axis=2,ddof=1)/h.shape[2])),strict=True)},
                pair_quantiles={name:np.quantile(gain[:,i].mean(axis=1),[.05,.25,.5,.75,.95]).tolist() for i,name in enumerate(NAMES[1:])})


def fit_room(rows,room,encounter_map):
    assert len(rows)>=16
    enc=np.array([r["encounter"] for r in rows])
    catalog=tuple(ENCOUNTERS) if room=="Hard" else tuple(sorted(set(enc)))
    x={mode:np.asarray([vector(r["public"],r["encounter"],catalog,mode=="public") for r in rows]) for mode in ("enc","public")}
    h=np.asarray([r["label"]["hp"] for r in rows])
    p=np.asarray([r["label"]["potions"] for r in rows])
    y=(h[:,1:]-h[:,:1]).mean(axis=2)
    fold=folds(rows)
    scores={}
    picks={"J-B":np.zeros(len(rows),dtype=int),"B-16384":np.full(len(rows),4,dtype=int)}
    if room=="Hard":
        picks["frozen-encounter"]=np.array([NAMES.index(encounter_map[x]) for x in enc])
    models={}
    for i,arm in enumerate(ARMS):
        base,_,mode=arm.partition("-")
        data=x[mode or "enc"]
        out=np.zeros_like(y)
        fallback=np.zeros(len(rows),dtype=int)
        decisions=[]
        for f in range(4):
            model,book=fit_model(base,data,y,h,rows,enc,np.flatnonzero(fold!=f),155011+f)
            valid=fold==f
            out[valid]=Forward(model)(data[valid],enc[valid])
            fallback[valid]=actions(out[valid],book["threshold"])
            decisions.append(dict(book,validation=f,model=model))
        scores[arm]=out
        picks[arm+"-argmax"]=actions(out)
        picks[arm+"-fallback"]=fallback
        model,book=fit_model(base,data,y,h,rows,enc,np.arange(len(rows)),155011)
        models[arm]=dict(model=model, selection=book,folds=decisions,full=mode=="public")
        print("5A fit",room,arm,model["parameters"],"threshold",book["threshold"],flush=True)
    result=diagnostics(rows,h,p,scores,picks)
    fixed_rows=[dict(id=r["id"],seed=r["seed"],fold=int(fold[i]),encounter=r["encounter"],room=r["room"],
                     truth=y[i].tolist(),predicted={k:v[i].tolist() for k,v in scores.items()},
                     route={k:NAMES[int(v[i])] for k,v in picks.items()}) for i,r in enumerate(rows)]
    return dict(catalog=catalog,models=models),result,fixed_rows


def public_panel():
    roots=read(P2B/"root-plan.json")["roots"]
    scope=read(P2B/"resume-index.json")["by_root"]
    gate=read(P2B/"public-gate.json")["roots"]
    selected=[r for r in roots if scope[r["id"]].get("verified_shards",0)==50]
    assert len(selected)==84 and {r["encounter"] for r in selected}==set(ENCOUNTERS)
    out=[]
    for r in selected:
        board=gate[r["id"]]
        assert board["board"]["hp"]==r["hp"] and board["deck"]==r["deck"] and board["menu"]
        out.append(dict(id=r["id"],seed=r["seed"],room=r["room"],encounter=r["encounter"],hp=r["hp"],public=board))
    return out


def predict_panel(panel,release):
    catalog=tuple(release["catalog"])
    enc=np.array([r["encounter"] for r in panel])
    x={full:np.asarray([vector(r["public"],r["encounter"],catalog,full) for r in panel]) for full in (False,True)}
    records=[{k:r[k] for k in ("id","seed","room","encounter","hp")} | dict(prediction={},choices={}) for r in panel]
    times={}
    features=[]
    for r in panel:
        t=perf_counter_ns()
        vector(r["public"],r["encounter"],catalog,True)
        features.append((perf_counter_ns()-t)/1000)
    for arm,o in release["models"].items():
        forward=Forward(o["model"])
        v=forward(x[o["full"]],enc)
        decisions=(actions(v),actions(v,o["selection"]["threshold"]))
        for i,r in enumerate(records):
            r["prediction"][arm]=v[i].tolist()
            for mode,choices in zip(("argmax","fallback"),decisions,strict=True):
                r["choices"][arm+"-"+mode]=int(choices[i])
        elapsed=[]
        for j in range(6):
            for i in range(len(panel)):
                start=perf_counter_ns()
                scores=forward(x[o["full"]][i:i+1],enc[i:i+1])
                actions(scores,o["selection"]["threshold"])
                if j:
                    elapsed.append((perf_counter_ns()-start)/1000)
        times[arm]=dict(p50_us=float(np.median(elapsed)),p95_us=float(np.quantile(elapsed,.95)),parameters=o["model"]["parameters"])
    times["public_input"]=dict(p50_us=float(np.median(features)),p95_us=float(np.quantile(features,.95)))
    return records,times


def run():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    t=perf_counter()
    audit=read(OUT/"data-audit.json")
    assert audit["audited_waves"]==audit["total_waves"],"Complete the available 3-NIGHT audit first"
    rows=get(audit["output"])
    policy=read(P2B/"policy-plan.json")
    releases={}
    cv={}
    raw={}
    for name in ("Hard","Ordinary"):
        use=[r for r in rows if (r["room"] in ("Elite","Boss"))==(name=="Hard")]
        releases[name],cv[name],raw[name]=fit_room(use,name,policy["historical_five_map"])
    name="Hard"
    learned=[(k,v) for k,v in cv[name]["routes"].items() if k.startswith("R") and v["gain"]["mean"]>0 and v["rescued"]>=v["new_deaths"]]
    champion=max(learned,key=lambda x:(x[1]["gain"]["mean"],x[0]),default=("J-B",None))[0]
    panel=public_panel()
    assert not {r["seed"] for r in panel}.intersection(r["seed"] for r in rows)
    pred,timing=predict_panel(panel,releases[name])
    dest=RAW/"models.json.gz"
    save(dest,releases)
    cvp=RAW/"fold-predictions.json.gz"
    save(cvp,raw)
    save(OUT/"learning.json",dict(cv=cv,model=pin(dest),fold_predictions=pin(cvp),champion=champion,
         timing=timing,elapsed=perf_counter()-t,features="signed public hash 256 and dense summaries, encounter only ablation"))
    save(OUT/"frozen-predictions.json",dict(schema="rep15-5a-freeze-v1",model=pin(dest),panel=pred,champion=champion,
         panel_sha=digest([r["id"] for r in pred]),criterion="maximum positive Hard OOF gain with no net added deaths"))
    print("5A frozen",champion,len(pred),"blind 2B choices in",round(perf_counter()-t,1),"seconds",flush=True)


if __name__=="__main__":
    run()

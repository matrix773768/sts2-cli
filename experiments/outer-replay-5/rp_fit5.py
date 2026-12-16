"""Whole-world cross-fitting with fixed hyperparameters. No selection on refresh data."""
from domain5 import *
from rp_labels5 import *
from rp_net5 import *
from rp_vector4 import Estimator,vector
from rp_design5 import RANK
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from functools import lru_cache
from hashlib import sha256

LOCK=DESIGN/"learning.json"
def identities():
    return {n:sha(HERE/n) for n in ("rp_labels5.py","rp_net5.py","rp_fit5.py","rp_pick5.py")}


def lock():
    plan=read(MASTER)
    assert BOSS==ENEMIES
    census=owners()
    assert len(census)==25 and sorted(len(x["blind"]) for x in census)==[3]+[6]*24
    for v in census:
        assert len(v["blind"])==min(len(set(x["entrance"] for x in v["rows"])),6)
    rule=dict(t=now().isoformat(),source=identities(),locked=pin(MASTER),config=CONFIG,
        labels=["standard","development"],eval_only=["held_refresh","qualify","screen","confirm"],
        order=RANK,selector="H=rp_select3.blind; others rank, same entrance and mechanism precedence, archive index ties",
        short="2035923168 only 3 entrances. 24 full worlds primary, 25 incl short panel supplementary",
        unit="unweighted world; bootstrapped paired contrasts, no tuning from held worlds",seeds=plan["worlds"],
        ablation="same first and standard training tasks, no second or inheritance in loss",
        tags=[f"rp5-fixed-{a}" for a,b,n in plan["protocol"]["folds"]],gate=plan["protocol"]["gate2"])
    print(put5(LOCK,rule))


@lru_cache(None)
def inputs():
    census={d["meta"]["seed"]:d for d in owners()}
    all_rows=[t for d in census.values() for t in d["rows"]]
    rows={t["key"]:t for t in all_rows}
    assert len(rows)==len(all_rows)
    return census,rows,read(FIT),{k:features(t["public"]) for k,t in rows.items()}


def tensors(tasks,rows,table):
    vs=[]
    for t in tasks:
        pub=rows[t["key"]]["public"]
        b,n,s,r=table[t["key"]]
        if t["phase"]==0:
            manual=t["mode"]=="full-actual"
            belt=pub["potions"] if manual else [x for x in pub["potions"] if x[1]=="FairyInABottle"]
            r=resources(t["hp"],pub["cap"],belt,pub["tail"],pub["fairy"])
            if not manual:
                n=np.zeros_like(n)
        if t["phase"]==2:
            n=np.zeros_like(n)
            r=resources(t["hp"],t["cap"],t["belt"],t["tail"],"FairyInABottle" in t["belt"])
        vs.append([b,n,s,r])
    batch=pack(vs)
    enemy=torch.tensor([BOSS.index(t["enemy"]) for t in tasks],dtype=torch.long)
    target=torch.tensor([t["target"] for t in tasks],dtype=torch.float32)
    assert torch.isfinite(target).all() and target.min()>=0 and target[:,:2].max()<=1
    # HP can change via maximum-HP growth; fraction at 1 is saturated.
    target.clamp_(max=1)
    group=Counter(t["seed"] for t in tasks)
    weight=torch.tensor([1/len(group)/group[t["seed"]] for t in tasks])
    return batch,enemy,target,weight


def assemble(tasks,rows,table):
    # Real first outcomes and conditional second outcomes are different tasks.
    groups=[[t for t in tasks if t["phase"]==i] for i in range(3)]
    assert all(groups)
    ix={t["key"]:j for j,t in enumerate(groups[1])}
    link=torch.tensor([ix[t["key"]] for t in groups[2]],dtype=torch.long)
    packs=[tensors(g,rows,table) for g in groups]
    return packs,link


def train(data,ablation,seed,steps):
    torch.manual_seed(seed)
    net=Strength()
    optim=torch.optim.AdamW(net.parameters(),lr=CONFIG["lr"],weight_decay=CONFIG["decay"])
    batches,link=data
    trajectory=[]
    for k in range(steps):
        if k==int(steps*.72):
            for pg in optim.param_groups:
                pg["lr"]*=.30
        losses=[]
        for phase,((permanent,belt,s,res),ids,t,w) in enumerate(batches):
            if ablation and phase==2:
                break
            y,h=net.core(net.build(permanent),net.belt(belt),s,res,phase)
            q=y[torch.arange(len(y)),ids]
            err=(q.sigmoid()-t).square()
            cost=3.*err[:,0]
            if not ablation:
                cost=cost+.50*F.binary_cross_entropy_with_logits(q[:,1],t[:,1],reduction="none")
                cost=cost+1.25*err[:,2]+.25*err[:,3:].sum(1)
                if phase==1:
                    dist,inherit=net.distribution(h,ids)
                if phase==2:
                    bucket=(res[:,1]*3).long().clamp(0,2)
                    p=dist[link,bucket]
                    state=inherit[link,bucket]
                    penalty=-p.clamp_min(1e-7).log()+4.*(state-res[:,1:]).square().sum(1)
                    cost=cost+.38*penalty
            losses.append((cost*w).sum()*[1.,1.25,.72][phase])
        loss=sum(losses)
        assert torch.isfinite(loss)
        optim.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
        optim.step()
        if k in (0,steps//2,steps-1):
            trajectory.append([k,*[v.detach().item() for v in losses]])
    return net.eval(),trajectory


def original(seed,data):
    folds=old("learning/folds.json",FOUR)
    info=folds.get(str(seed),folds["None"])
    assert seed not in info["donors"]
    net=Estimator(read(open_pin(info["weights"])))
    r,b=[np.stack(z) for z in zip(*(vector(t) for t in data),strict=True)]
    return info,{name:net.forward(r,b,m)[0] for name,m in [("resource","small"),("V4","full")]}


def fit(seed):
    gate(750000000)
    start=time.time()
    file=LEARN/"models"/f"{seed}.json.gz"
    if file.exists():
        obj=read(file)
        assert obj["data"]==pin(FIT) and obj["registration"]==pin(LOCK) and obj["held"]==seed
        return pin(file)
    census,rows,labels,table=inputs()
    tasks=[t for t in labels["tasks"] if t["seed"]!=seed]
    donors=set(t["seed"] for t in tasks)
    assert donors==set(census)-{seed} and not donors.intersection(CONTROL)
    assert all(rows[t["key"]]["seed"]==t["seed"] for t in tasks)
    candidates=census[seed]["rows"] if seed is not None else []
    test=[x["key"] for x in candidates]
    batch=assemble(tasks,rows,table)
    predictions={k:{} for k in test}
    if test:
        info,bases=original(seed,candidates)
        for j,key in enumerate(test):
            assert rows[key]["seed"]==seed
            for m,v in bases.items():
                predictions[key][m]=float(v[j])
        val=pack([table[k] for k in test])
        enemy=torch.tensor([BOSS.index(t["enemy"]) for t in candidates],dtype=torch.long)
    weights={}
    losses={}
    for arm in ["single","joint"]:
        if seed is None and arm=="single":
            continue
        assert now()<CUTOFF
        trials=[train(batch,arm=="single",rng,CONFIG["steps"]) for rng in CONFIG["replicas"]]
        weights[arm]=[state(net) for net,c in trials]
        losses[arm]=[c for net,c in trials]
        if test:
            pred=forward([p[0] for p in trials],val,enemy)
            fresh=forward([recover(v) for v in weights[arm]],val,enemy)
            assert all(np.array_equal(fresh[k],v) for k,v in pred.items())
            for j,key in enumerate(test):
                if arm=="single":
                    predictions[key][arm]=float(pred["one"][j,0])
                else:
                    q=pred["joint"][j]
                    predictions[key][arm]=.90*float(q[0])+.10*float(q[1])
                    predictions[key]["estimate"]={k:v[j].tolist() for k,v in pred.items()}
    print(seed,len(donors),len(tasks),len(test),round(time.time()-start,1),now(),flush=True)
    return put5(file,dict(data=pin(FIT),registration=pin(LOCK),held=seed,donors=sorted(donors),
         input_tasks=len(tasks),late=sum(t["phase"]==2 for t in tasks),
         wins=sum(t["target"][1] for t in tasks if t["phase"]==2),
         previous=info if test else None,weights=weights,losses=losses,scores=predictions))


def check_shapes():
    # Model interface negative and positive controls use synthetic targets only.
    gate(120000000)
    d=owners()[0]["rows"][0]
    k=d["key"]
    x=d["public"]
    try:
        features(dict(x,seed=1))
        raise RuntimeError("leak")
    except AssertionError:
        pass
    a=features(x)
    batch=pack([a])
    r=dict(seed=1,key=k,enemy=BOSS[0],target=[.4,0,0,0,0,0],hp=42,cap=80,belt=[],tail=False,mode="full-actual")
    data=assemble([dict(r,phase=i) for i in range(3)],{k:d},{k:a})
    for single in [False,True]:
        m,c=train(data,single,1,3)
        y=forward([m],batch,torch.tensor([0]))
        assert np.allclose(y["inheritance"].sum(1),1.)
        assert np.allclose(y["two"],y["per_enemy"][:,1:,:].mean(1))
        assert np.allclose(y["joint"],y["one"][:,1,None]*y["two"][:,:2])
    print("interface checked",y["joint"].shape,flush=True)


if __name__=="__main__":
    if sys.argv[1]=="test":
        check_shapes()
    elif sys.argv[1]=="lock":
        lock()
    else:
        assert identities()==read(LOCK)["source"]
        gate(1500000000)
        with ProcessPoolExecutor(max_workers=int(sys.argv[1])) as pool:
            models=list(pool.map(fit,[*read(LOCK)["seeds"],None]))
        print(put5(LEARN/"complete.json.gz",dict(source=pin(LOCK),models=models)))

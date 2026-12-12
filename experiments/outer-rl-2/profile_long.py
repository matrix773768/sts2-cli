"""Out-of-ancestor estimates using a frozen ABS profile, never training on the test root."""
from rl2_env import JOB,save,read,pin,open_pin,active
from hashlib import sha256
from collections import defaultdict
from time import perf_counter
from profile_fit import Profile,previous,DEST
from bv_features import Codec,BuildBatch
from rl_policy import features
import numpy as np
import torch

ROOT=JOB/"long"
ALPHA=120.
TARGETS=["reach2","clear2","progress"]


def profile():
    ref=read(DEST/"fit.json")["arms"]["ABS"]["model"]
    blob=torch.load(open_pin(ref),map_location="cpu",weights_only=True)
    model=Profile(len(blob["vocab"])).eval()
    model.load_state_dict(blob["weights"])
    return model,blob["vocab"],ref


@torch.no_grad()
def design(rows,model,vocab):
    codec=Codec()
    states=[]
    menus=[]
    enemies=[]
    tiers=[]
    for r in rows:
        req=r["request"]
        s=req["public"]
        state,options,_=features(req)
        pool=r["pool"]
        normal=pool["weak" if s["monster_visits"]<(2 if s["act"]==2 else 3) else "normal"]
        tiers.append([0]*len(normal)+[1]*len(pool["elite"])+[2])
        enemies.append([vocab.index(e) for e in normal+pool["elite"]+[pool["boss"]]])
        for o in req["decision"]["candidates"]:
            b=dict(s,**o["projection"],ascension=10,region=r["region"],weak_limit=2 if s["act"]==2 else 3)
            codec.add_build(b)
            states.append(previous.context(b,b["max"]))
        menus.append(np.concatenate((np.tile(state.numpy(),(4,1)),options.numpy()),axis=1))
    width=max(map(len,enemies))
    def tensor(rows):
        return torch.tensor([r+[0]*(width-len(r)) for r in rows]).repeat_interleave(4,dim=0)
    batch=BuildBatch(tuple(torch.from_numpy(x) for x in codec.build_arrays()))
    risk=model(batch.builds(torch.arange(len(states))),torch.tensor(states,dtype=torch.float32),
               tensor(enemies),tensor(tiers)).numpy().reshape(len(rows),4,width)
    for i,base in enumerate(menus):
        n=len(enemies[i])
        y=risk[i,:,:n]
        vector=np.zeros((4,len(vocab)))
        vector[:,enemies[i]]=y
        extra=np.column_stack((vector,y.max(1),y.mean(1),y[:,-1],np.sort(y)[:,-3:].mean(1),
                              *[y[:,np.array(tiers[i])==k].mean(1) for k in (0,1)]))
        before=np.tile(extra[3],(4,1))
        yield base,np.column_stack((base,before,before-extra))


def make(name,sources,model,vocab,exclude):
    out=ROOT/f"{name}.npz"
    if out.exists():
        return
    xs=[]
    ys=[]
    seeds=[]
    refs=[]
    groups=[]
    width=None
    for tag in sources:
        records=read(open_pin(sources[tag]["file"]))["rows"]
        for pos in range(0,len(records),64):
            active()
            chunk=records[pos:pos+64]
            for r,(base,aug) in zip(chunk,design(chunk,model,vocab),strict=True):
                assert r["seed"] not in exclude
                width=base.shape[1]
                first=r["outcomes"][0]
                g=len(refs)
                refs.append([r["seed"],r["request"]["step"],first["action"],r["request"]["public"]["act"]])
                for o in r["outcomes"][0 if name=="natural" else 1:]:
                    x=aug[o["action"]]
                    y=np.array(o["y"],float)
                    if name!="natural":
                        x=x-aug[first["action"]]
                        y-=first["y"]
                    xs.append(x)
                    ys.append(y)
                    seeds.append(r["seed"])
                    groups.append([g,o["action"]])
        print(tag,len(xs),flush=True)
    tmp=out.with_suffix(".part")
    with tmp.open("wb") as f:
        np.savez_compressed(f,x=np.array(xs,np.float32),y=np.array(ys),seeds=seeds,width=width,refs=refs,groups=groups)
    tmp.replace(out)


def estimate(x,y,seed,absolute):
    fold=np.array([int.from_bytes(sha256(f"profile0/{s}".encode()).digest()[:4],"little")%5 for s in seed])
    result=np.zeros_like(y)
    for i in range(5):
        train=fold!=i
        assert not set(seed[train])&set(seed[~train])
        mean=x[train].mean(0) if absolute else 0
        scale=np.sqrt(np.mean((x[train]-mean)**2,0)).clip(.05)
        z=np.clip((x-mean)/scale,-8,8)
        intercept=y[train].mean(0) if absolute else 0
        X=z[train]
        weight=np.linalg.solve(X.T@X+ALPHA*np.eye(X.shape[1]),X.T@(y[train]-intercept))
        result[~train]=z[~train]@weight+intercept
    return result,fold


def paired(x,seeds):
    groups=np.unique(seeds)
    clusters=[x[seeds==s] for s in groups]
    sums=np.array([v.sum(0) for v in clusters])
    n=np.array([len(v) for v in clusters])
    rng=np.random.default_rng(773)
    boot=[]
    for _ in range(30):
        idx=rng.integers(len(n),size=(100,len(n)))
        boot.extend(sums[idx].sum(1)/n[idx].sum(1)[:,None])
    return dict(mean=x.mean(0).tolist(),ci95=np.percentile(boot,[2.5,97.5],axis=0).tolist())


def evaluate(name):
    path=ROOT/f"{name}.npz"
    data=np.load(path)
    x,y,seed,refs,groups=[data[k] for k in ("x","y","seeds","refs","groups")]
    natural=name=="natural"
    output=dict(ancestors=len(set(seed)),rows=len(y),roots=len(refs),features=pin(path))
    actions=defaultdict(list)
    for i,(root,action) in enumerate(groups):
        actions[root].append(i)
    predictions={}
    differences=[]
    gains=[]
    for label,z in [("base",x[:,:int(data["width"])]),("augmented",x)]:
        p,fold=estimate(z.astype(float),y,seed,natural)
        predictions[label]=p
        loss=(p-y)**2
        m=dict(width=z.shape[1],mse=loss.mean(0).tolist(),r2=(1-loss.mean(0)/y.var(0)).tolist(),
               corr=[float(np.corrcoef(u,v)[0,1]) for u,v in zip(p.T,y.T)])
        differences.append(loss)
        if not natural:
            m.update(non_tied=(y!=0).sum(0).tolist(),direction=[float(np.mean((u*v>0)[v!=0])) for u,v in zip(p.T,y.T)])
            actual=[]
            selected=[]
            for j in range(len(refs)):
                candidates=actions[j]
                a=candidates[p[candidates,2].argmax()]
                change=p[a,2]>0
                selected.append(int(groups[a,1]) if change else int(refs[j,2]))
                actual.append(y[a] if change else np.zeros(3))
            predictions[label+"_actions"]=selected
            gain=np.array(actual)
            m.update(changed=int((np.array(selected)!=refs[:,2]).sum()),realized=paired(gain,refs[:,0]))
            gains.append(gain)
        output[label]=m
    output["mse_change"]=paired(differences[1]-differences[0],seed)
    if not natural:
        output["realized_change"]=paired(gains[1]-gains[0],refs[:,0])
    target=ROOT/f"{name}-oof.npz"
    np.savez_compressed(target,**predictions,fold=fold,reference=refs,outcomes=y)
    output["oof"]=pin(target)
    print(name,len(seed),output["mse_change"],flush=True)
    return output


def main():
    torch.set_num_threads(1)
    start=perf_counter()
    model,vocab,ref=profile()
    data=read(ROOT/"data.json")
    assert data["outcomes"]==TARGETS
    exclude={r["menu"]["seed"] for rows in read(DEST/"cells.json.gz").values() for r in rows}
    report=dict(profile=ref,excluded=len(exclude),alpha=ALPHA,targets=TARGETS,data=pin(ROOT/"data.json"))
    seen=set()
    for name in ["wave1","wave2","natural"]:
        blocks={k:v for k,v in data["sources"].items() if k.startswith("train" if name=="natural" else name)}
        make(name,blocks,model,vocab,exclude)
        seeds=set(np.load(ROOT/f"{name}.npz")["seeds"])
        assert not seeds&(seen|exclude)
        seen.update(seeds)
        report[name]=evaluate(name)
    report.update(seconds=perf_counter()-start)
    save(ROOT/"results.json",report)


if __name__=="__main__":
    main()

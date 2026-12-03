"""Paired budgets, world/group-balanced terminal BCE, dev-only checkpoint selection."""
import argparse, json, os, pickle, random, time, math
import numpy as np
import torch
import torch.nn.functional as F
from cache import CACHE
from features import Family
from network import Value,packed,D
from produce import OUT,MODELS,save
torch.set_num_threads(1)
def load_data():
    parts={"train":[],"dev":[]}
    for path in sorted(CACHE.glob("*.pkl")):
        with path.open("rb") as f:
            for row in pickle.load(f):parts[row[1]].append(row)
    return parts
def natural(r,rng):
    return rng.choice(r[6] if r[6] and rng.randrange(2) else r[5])
def probability(model,items,device):
    with torch.inference_mode():
        return torch.cat([model(*packed(items[i:i+96],device)).sigmoid().cpu() for i in range(0,len(items),96)]).numpy()
def predictor(arm):
    model=Value();model.load_state_dict(torch.load(MODELS/(arm+"-best.pt"),map_location="cpu",weights_only=False)["model"]);model.eval()
    def score(request):
        f=Family(request["cards"],request["maps"]);ss=[f.state(s) for s in request["states"]];f.finish()
        return int(np.argmax(probability(model,[(f,s) for s in ss],"cpu")))
    return score
def loss(y,p):
    return -(y*np.log(np.clip(p,1e-7,1))+(1-y)*np.log(np.clip(1-p,1e-7,1)))
def dev_panel(dev):
    rng=random.Random(1199);ns=[];cs=[];groups=[];labels=[]
    for r in dev:
        w,_,boss,f,y,states,chosen,cf,base,site=r
        if y is not None:
            for _ in range(2):
                s=natural(r,rng);ns.append((f,s));labels.append([w,boss,float(s[2][4]*16),float(s[2][2]),y])
        if cf:
            beg=len(cs);cs.extend((f,s) for s,y in cf)
            groups.append((w,boss,beg,[y for s,y in cf],base,site))
    return ns,labels,cs,groups
def predict_panel(model,panel,device):
    ns,labels,cs,groups=panel
    pn=probability(model,ns,device);pc=probability(model,cs,device)
    y=np.array([m[-1] for m in labels])
    cl=[]
    for _,_,i,ys,_,_ in groups:
        ii=[k for k,y in enumerate(ys) if y is not None]
        if ii:cl.append(np.mean(loss(np.array([ys[k] for k in ii]),pc[i+np.array(ii)])))
    return pn,pc,float(loss(y,pn).mean()),float(np.mean(cl))
def train(steps,batch_size):
    if any((MODELS/(arm+"-latest.pt")).exists() for arm in "BC"):
        raise FileExistsError("Use a fresh checkpoint directory for a new training run.")
    parts=load_data();train=parts["train"];panel=dev_panel(parts["dev"])
    assert len(train)==14336 and len(parts["dev"])==2048
    nats=[r for r in train if r[4] is not None]
    forks=[r for r in train if any(y is not None for s,y in r[7])]
    dev="cuda" if torch.cuda.is_available() else "cpu"
    OUT.mkdir(parents=True,exist_ok=True);MODELS.mkdir(parents=True,exist_ok=True)
    curves=[]
    for arm in "BC":
        torch.manual_seed(1117);rng=random.Random(1117)
        model=Value().to(dev);opt=torch.optim.AdamW(model.parameters(),lr=0.001,weight_decay=0.001)
        best=math.inf;clock=time.time();window=[];seen=0
        for step in range(1,steps+1):
            items=[];ys=[]
            for i in range(batch_size):
                if arm=="C" and i%2==1:
                    r=rng.choice(forks);s,y=rng.choice([(s,y) for s,y in r[7] if y is not None])
                else:
                    r=rng.choice(nats);s=natural(r,rng);y=r[4]
                items.append((r[3],s));ys.append(y)
            x=packed(items,dev);y=torch.tensor(ys,dtype=torch.float32,device=dev)
            logits=model(*x);bce=F.binary_cross_entropy_with_logits(logits,y)
            opt.zero_grad();bce.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),2);opt.step()
            window.append(float(bce.detach()));seen+=len(ys)
            if step%256==0 or step==steps:
                _,_,bn,bc=predict_panel(model,panel,dev)
                score=(bn+bc)/2
                row=dict(arm=arm,step=step,samples=seen,train_bce=float(np.mean(window)),dev_natural_bce=bn,dev_cf_bce=bc,
                    score=score,seconds=time.time()-clock,device=dev,params=sum(p.numel() for p in model.parameters()))
                curves.append(row);save(OUT/"training-curves.json",curves);print(row,flush=True);window=[]
                state=dict(model=model.state_dict(),optimizer=opt.state_dict(),torch_rng=torch.get_rng_state(),rng=rng.getstate(),
                           step=step,arm=arm,samples=seen,selection=score)
                for tag in ["latest"]+(["best"] if score<best else []):
                    target=MODELS/(arm+"-"+tag+".pt");tmp=target.with_suffix(".tmp");torch.save(state,tmp);os.replace(tmp,target)
                best=min(best,score)
    print("done",flush=True)
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--steps",type=int,default=2048);ap.add_argument("--batch-size",type=int,default=96)
    args=ap.parse_args();train(args.steps,args.batch_size)

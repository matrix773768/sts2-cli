"""Supervised actor fitting. Freeze file inventory before opening dev, and checkpoint optimizer and sampler."""
from common import *
from actor import Actor,objective
import numpy as np
import torch
from collections import Counter

def seed():
    torch.manual_seed(121204)
    torch.set_num_threads(1)
    return np.random.default_rng(121204)

def load_split(split):
    paths=sorted((RAW/"actor-data-full"/split).glob("*/*.npz"))
    rows=[];worlds=set();count=Counter();inputs=[]
    for path in paths:
        side=path.with_suffix(".json")
        if not side.is_file():continue
        index=read(side);inputs.append(dict(data=bindings(path),index=bindings(side)))
        with np.load(path) as b:
            data=tuple(torch.from_numpy(b[k]) for k in ("r","g","h","e","order","target"))
            data=(data[0],*(x.long() for x in data[1:]))
            world_ids={int(r[0]) for r in b["records"]}
        assert worlds.isdisjoint(world_ids)
        worlds.update(world_ids);rows.append(data)
        count.update(fights=sum(x[1] for x in index["worlds"]),decisions=len(data[0]),instances=index["instances"],used=index["positives"],targets=index["targets"],shards=1)
        count[index["continuation"]+"_decisions"]+=len(data[0])
    assert rows,split
    return rows,worlds,count,inputs

def batch(data,indices,device):
    return tuple(t[indices].to(device,non_blocking=True) for t in data)

def save(path,state):
    tmp=path.with_suffix(".pt.part")
    torch.save(state,tmp);os.replace(tmp,path)
def fit(steps,batch_size=96,name="actor-stable"):
    rng=seed();device="cuda" if torch.cuda.is_available() else "cpu"
    torch.backends.cuda.matmul.allow_tf32=False
    start=time.time();a,aw,ac,inputs=load_split("train");b,bw,bc,dev=load_split("dev")
    assert aw.isdisjoint(bw)
    write(OUT/"actor-inventory.json",dict(train=dict(ac),dev=dict(bc),train_worlds=len(aw),dev_worlds=len(bw),inputs=inputs,dev_inputs=dev,world_disjoint=True))
    model=Actor().to(device)
    opt=torch.optim.AdamW(model.parameters(),lr=.001)
    best=float("inf");log=[];weights=np.array([len(row[0]) for row in a],dtype=np.float64);weights/=weights.sum()
    report_names=("joint_loss","hand_bce","conditional_use_bce","target_ce","order_bce","hand_set_exact","hand_accuracy","target_accuracy","order_accuracy")
    def validate(step,train_loss=None):
        nonlocal best
        sums=torch.zeros(9,device=device);count=0
        model.eval()
        with torch.no_grad():
            for data in b:
                for i in range(0,len(data[0]),batch_size*2):
                    x=batch(data,slice(i,i+batch_size*2),device)
                    n=len(x[0]);sums+=n*objective(model,x[:4],*x[4:],metrics=True);count+=n
        vals=dict(zip(report_names,(sums/count).cpu().tolist()))
        improved=vals["joint_loss"]<best;best=min(best,vals["joint_loss"])
        log.append(dict(step=step,dev=vals,train_loss=train_loss,time_s=time.time()-start,sample_presentations=step*batch_size))
        state=dict(model=model.state_dict(),step=step,optimizer=opt.state_dict(),sampler=rng.bit_generator.state,history=log)
        save(MODEL/(name+"-last.pt"),state)
        if improved:save(MODEL/(name+"-best.pt"),state)
        if step in (256,1024,2048,4096,steps):save(MODEL/f"{name}-{step}.pt",state)
        write(OUT/(name+"-curve.json"),dict(device=device,parameters=sum(x.numel() for x in model.parameters()),batch=batch_size,points=log))
        print(step,vals,flush=True)
    validate(0)
    running=[]
    for step in range(1,steps+1):
        model.train();data=a[rng.choice(len(a),p=weights)];x=batch(data,rng.integers(len(data[0]),size=batch_size),device)
        opt.zero_grad(set_to_none=True)
        loss=objective(model,x[:4],*x[4:]);loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),5);opt.step();running.append(loss.detach())
        if step%256==0 or step==steps:
            validate(step,torch.stack(running).mean().item());running.clear()

if __name__=="__main__":
    if sys.argv[1]=="cuda":
        subprocess.run([REPO.parent/"rep3e-build/venv/Scripts/python.exe","-u",__file__,"fit",sys.argv[2]],check=True)
    else:fit(int(sys.argv[2]))

"""Same R3 policy, native loader and route NLL as C0, with a shared permanent input store."""
import importlib.util
import random
import time
from scale_config import *
from store import Frames
# Explicit location avoids an older engine module also named train.
spec=importlib.util.spec_from_file_location("witness_route_nll",HERE.parent/"WitnessLearning/train.py")
c0=importlib.util.module_from_spec(spec);spec.loader.exec_module(c0)
from model_io import initial,export,prior,np,torch


def banks(mask,parts=("learning","validation")):
    index=js(RUN/"input-index.json")
    store=Frames(index)
    out={}
    for part in parts:
        selected=gz(RUN/"routes.json.gz") if part=="learning" else gz(old_ref(OLD_CACHE/"validation-routes.json.gz"))
        labels=gz(old_ref(OLD_CACHE/(part+"-labels.json.gz")))
        if part=="learning":
            labels+=gz(RUN/"increment-labels.json.gz")
            # Interleave nested and newly covered sources before fixing equal-route minibatches.
            labels.sort(key=lambda r:stable(TRAIN_SEED,selected[r["route"]]["signature"]))
        assert sorted(l["route"] for l in labels)==list(range(len(selected)))
        def frames():
            reader=prior.Reader.__new__(prior.Reader)
            for l in labels:
                route=selected[l["route"]]
                for i in range(route["begin"],route["end"]):
                    reader.data=store.read(route["episode"],i);reader.pos=0
                    f=reader.frame(mask);assert reader.pos==len(reader.data)
                    yield f
        out[part]=c0.Bank(part,mask,selected=selected,meta=labels,frames=frames())
    store.close()
    return out


@torch.no_grad()
def validation_steps(h,bank,tag):
    details=[]
    for b in bank.batches:
        z,lp,value,_=h.forward(b["d"],b["group"],1.5)
        z=z.cpu().numpy();p=lp.exp().cpu().numpy();v=value.cpu().numpy()[:,1]
        for first,last,r in b["ranges"]:
            steps=[]
            for i in range(first,last):
                s=b["steps"][i];lo,hi=b["starts"][i],b["ends"][i];logits=z[lo:hi];j=s["chosen"];base=s["greedy"]
                steps.append(dict(key=s["key"],hit=int(logits.argmax()==j),rank=1+int((logits>logits[j]).sum()),
                    p=float(p[lo+j]),prep=s["prep"],value=float(v[i]),
                    margin=float(logits[j]-logits[base]) if base is not None and base!=j else None))
            details.append(dict(signature=r["signature"],steps=steps))
    zipout(RUN/(tag+"-decisions.json.gz"),details)


def main():
    if (RUN/"fit-complete.json").exists():raise RuntimeError("Run already archived. Choose a fresh REP9C1_RUN.")
    start=time.perf_counter()
    torch.manual_seed(TRAIN_SEED);random.seed(TRAIN_SEED)
    db,h=initial();mask=np.array([r[1] for r in db["rows"]])
    params=c0.configure(h)
    baseline={k:v.detach().cpu().clone() for k,v in h.net.state_dict().items()}
    bank=banks(mask);train=bank["learning"];val=bank["validation"]
    overlap=set(train.states)&set(val.states)
    assert not overlap
    last=train.batches[-1]
    last["w"]*=len(last["ranges"])/24
    reference=export(db,h,"initial",0,directory=MODELS)
    assert reference["weights"]["sha256"]==PIN["weights"]["sha256"]
    save(MODELS/"initial/files.json",reference)
    a={name:c0.assess(h,b,overlap,True) for name,b in bank.items()}
    validation_steps(h,val,"A")
    save(RUN/"fit-input.json",dict(seconds=time.perf_counter()-start,parameters=params,
        state_overlap=len(overlap),public_states={p:len(b.states) for p,b in bank.items()},
        multi_positive={p:sum(len(v)>1 for v in b.positives.values()) for p,b in bank.items()},baseline=a))
    old=js(OLD_MODEL/"best.json")
    h.net.load_state_dict(torch.load(assets.verify(old["files"]["model"]),map_location="cpu",weights_only=False)["model"])
    validation_steps(h,val,"old-5")
    old_metrics=c0.assess(h,val,overlap)
    expected=next(r for r in js(OLD/"curves.json") if r["epoch"]==5)["metrics"]["validation"]["subsets"]["all"]["top1"]
    assert abs(old_metrics["subsets"]["all"]["top1"]-expected)<1e-9
    h.net.load_state_dict(baseline)
    opt=torch.optim.Adam([p for p in h.net.parameters() if p.requires_grad],lr=.00012)
    updates=0;seconds=0.;presentations=0;curve=[];rng=random.Random(TRAIN_SEED)
    for epoch in range(1,51):
        order=list(range(len(train.batches)));rng.shuffle(order)
        torch.cuda.synchronize();start_step=time.perf_counter()
        for i in order:
            batch=train.batches[i];c0.advance(h,opt,batch)
            updates+=1;presentations+=len(batch["steps"])
            if updates in (500,2000,5000):
                torch.cuda.synchronize();seconds+=time.perf_counter()-start_step
                tag="update-"+str(updates)
                files=export(db,h,tag,epoch,directory=MODELS)
                save(MODELS/tag/"files.json",files)
                save(MODELS/tag/"position.json",dict(epoch_fraction=presentations/train.choices,updates=updates,steps=presentations))
                start_step=time.perf_counter()
        torch.cuda.synchronize();seconds+=time.perf_counter()-start_step
        if epoch not in STAGES:continue
        tag="new-"+str(epoch)
        files=export(db,h,tag,epoch,directory=MODELS)
        save(MODELS/tag/"files.json",files)
        metrics={name:c0.assess(h,b,overlap) for name,b in bank.items()}
        validation_steps(h,val,tag)
        curve.append(dict(epoch=epoch,updates=updates,presentations=presentations,gradient_seconds=seconds,
                          throughput=presentations/seconds,metrics=metrics,checkpoint=files))
        save(RUN/"curves.json",curve);print(epoch,updates,seconds,flush=True)
    for k,p in h.net.named_parameters():
        if not params[k]["train"]:assert torch.equal(p.detach().cpu(),baseline[k]),k
    save(RUN/"fit-complete.json",dict(seconds=time.perf_counter()-start,gradient_seconds=seconds,
        presentations=presentations,updates=updates,peak_cuda=torch.cuda.max_memory_allocated(),frozen_exact=True))


if __name__=="__main__":main()

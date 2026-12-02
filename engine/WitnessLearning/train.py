"""Route-balanced action supervision on frozen native observations. Actor heads only loss."""
import argparse
import math
import random
import time
from collections import Counter,defaultdict
from model_io import *

def batch_input(records):
    v=Rollout(records,"B2","cuda",True,False)
    return v.select(torch.arange(len(records)))

class Bank:
    def __init__(self,part,mask,*,selected=None,meta=None,frames=None):
        self.part=part;self.batches=[]
        reader=None
        if frames is None:
            selected=gz(CACHE/(part+"-routes.json.gz"))
            meta=gz(CACHE/(part+"-labels.json.gz"))
            reader=prior.Reader(assets.verify(js(RUN/(part+"-cache.json"))["packed"]))
        self.states=Counter(s["key"] for route in meta for s in route["steps"])
        self.positives=defaultdict(set)
        for route in meta:
            for s in route["steps"]:self.positives[(s["key"],tuple(s["physical"]))].add(s["native"])
        self.routes=len(meta);self.choices=0;self.parity=[]
        # Route count per update is fixed, independent of fight length.
        for off in range(0,len(meta),24):
            rr=meta[off:off+24];records=[];steps=[];ranges=[];weights=[]
            for rt in rr:
                begin=len(steps);sample=selected[rt["route"]];ss=rt["steps"]
                w=np.array([1/math.sqrt(self.states[s["key"]]) for s in ss]);weights.extend(w/w.sum()/len(rr))
                for s in ss:
                    frame=reader.frame(mask) if reader is not None else next(frames)
                    rec=frame[1]
                    assert frame[4]==s["chosen"] and rec.act[:,2].tolist()==s["physical"]
                    records.append(rec);steps.append(s)
                ranges.append((begin,len(steps),sample))
            d=batch_input(records)
            sizes=np.array([q.m for q in records]);ends=np.cumsum(sizes);starts=ends-sizes
            dev=lambda x:torch.as_tensor(x,device="cuda")
            chosen=np.array([s["chosen"] for s in steps])
            self.batches.append(dict(d=d,group=dev(np.full(len(steps),2)),chosen=dev(chosen+starts),
                  w=dev(np.asarray(weights,np.float32)),ends=ends,starts=starts,steps=steps,ranges=ranges))
            self.choices+=len(steps)
        if reader is not None:assert reader.pos==len(reader.data)
        else:assert next(frames,None) is None
        self.crit_ref={}

def configure(h):
    actor={"memory","direct_num","tactical_read","logit","readout","emb","ident","cat","numerical","mechanism","memb"}
    for name,param in h.net.named_parameters():param.requires_grad_(name.split(".")[0] in actor)
    return {key:dict(shape=list(p.shape),count=p.numel(),train=p.requires_grad) for key,p in h.net.named_parameters()}

def advance(h,opt,b):
    opt.zero_grad(set_to_none=True)
    lp=h.forward(b["d"],b["group"],1.5)[1]
    loss=-(lp[b["chosen"]]*b["w"]).sum()
    loss.backward()
    torch.nn.utils.clip_grad_norm_([p for p in h.net.parameters() if p.requires_grad],1.)
    opt.step()
    return loss.detach()

@torch.no_grad()
def assess(h,bank,shared,initial=False,limit=None):
    sums=defaultdict(Counter);routes=Counter();mx=Counter();aux_abs=0.;crit_abs=0.;n_aux=0;n_crit=0
    for ix,b in enumerate(bank.batches[:limit]):
        logits,lp,value,_=h.forward(b["d"],b["group"],1.5)
        logits=logits.cpu().numpy();lp=lp.cpu().numpy();v=value.cpu().numpy();aux=h.pred.cpu().numpy()
        if initial:bank.crit_ref[ix]=(v.copy(),aux.copy())
        if ix in bank.crit_ref:
            vo,ao=bank.crit_ref[ix];aux_abs+=float(abs(aux-ao).sum());crit_abs+=float(abs(v-vo).sum())
            n_aux+=aux.size;n_crit+=v.size
        for begin,end,rt in b["ranges"]:
            clean=not any(s["key"] in shared for s in b["steps"][begin:end]);row=Counter();correct=True;union=True
            for i in range(begin,end):
                s=b["steps"][i];lo=b["starts"][i];hi=b["ends"][i];z=logits[lo:hi];p=np.exp(lp[lo:hi])
                j=s["chosen"];rank=1+int((z>z[j]).sum());top=int(np.argmax(z))
                pos=bank.positives[(s["key"],tuple(s["physical"]))]
                allowed=[k for k,native in enumerate(s["physical"]) if native in pos]
                row.update(steps=1,nll=-float(lp[lo+j]),rank=rank,prob=float(p[j]),top1=int(top==j),
                           top3=int(rank<=3),top5=int(rank<=5),positive_top1=int(top in allowed),
                           positive_mass=float(p[allowed].sum()))
                correct &= top==j;union &= top in allowed
                if len(z)>1:row.update(nontrivial=1,nontrivial_hit=int(top==j))
                if s["prep"]:row.update(prep=1,prep_rank=rank,prep_prob=float(p[j]),prep_logit=float(z[j]))
                g=s["greedy"]
                if g is not None and g!=j:
                    row.update(paired=1,margin=float(z[j]-z[g]),outrank=int(z[j]>z[g]))
                if initial:
                    mx["logits"]=max(mx["logits"],float(abs(z-np.asarray(s["logits"])).max()))
                    mx["prob"]=max(mx["prob"],float(abs(p-np.asarray(s["prob"])).max()))
            n=end-begin
            row["route_nll"]=row["nll"]/n;row["exact"]=int(correct);row["all_positive"]=int(union)
            for name in ("all","disjoint" if clean else "shared"):
                sums[name].update(row);routes[name]+=1
    out={}
    for name,data in sums.items():
        def rate(k,den):
            return data[k]/den if den else None
        cnt=data["steps"];nr=routes[name]
        out[name]=dict(routes=nr,steps=cnt,route_nll=rate("route_nll",nr),
               **{k:rate(k,cnt) for k in ("top1","top3","top5","rank","prob","positive_top1","positive_mass")},
               route_exact=rate("exact",nr),route_positive_steps=rate("all_positive",nr),
               nontrivial=data["nontrivial"],nontrivial_top1=rate("nontrivial_hit",data["nontrivial"]),
               paired=data["paired"],favorable_minus_greedy=rate("margin",data["paired"]),outrank=rate("outrank",data["paired"]),
               prep=data["prep"],prep_rank=rate("prep_rank",data["prep"]),prep_prob=rate("prep_prob",data["prep"]),
               prep_logit=rate("prep_logit",data["prep"]))
    if initial:assert mx["logits"]<1e-4 and mx["prob"]<2e-5,(bank.part,mx)
    return dict(subsets=out,parity=mx,critic_mae=crit_abs/max(n_crit,1),auxiliary_mae=aux_abs/max(n_aux,1))

def main(epochs):
    t=time.perf_counter()
    torch.manual_seed(SEED);random.seed(SEED)
    db,h=initial();mask=np.array([r[1] for r in db["rows"]])
    params=configure(h)
    original={k:v.detach().cpu().clone() for k,v in h.net.state_dict().items()}
    save(RUN/"parameters.json",params)
    train=Bank("learning",mask);valid=Bank("validation",mask);shared=set(train.states)&set(valid.states)
    save(RUN/"input-check.json",dict(prepare_seconds=time.perf_counter()-t,
        train_states=train.choices,val_states=valid.choices,public_state_overlap=len(shared),
        multi_positive={b.part:sum(len(v)>1 for v in b.positives.values()) for b in (train,valid)},
        init={b.part:assess(h,b,shared,True) for b in (train,valid)}))
    # An isolated fit on one fixed route batch, then restore every tensor from A.
    opt=torch.optim.Adam([p for p in h.net.parameters() if p.requires_grad],lr=.0008)
    small=[]
    for step in range(201):
        if step in (0,10,50,100,200):small.append([step,assess(h,train,shared,limit=1)["subsets"]["all"]])
        if step<200:advance(h,opt,train.batches[0])
    save(RUN/"small-fit.json",small)
    h.net.load_state_dict(original)
    opt=torch.optim.Adam([p for p in h.net.parameters() if p.requires_grad],lr=.00012)
    saved=export(db,h,"epoch-000",0)
    assert saved["weights"]["sha256"]==PIN["weights"]["sha256"]
    curve=[];best=None;updates=0;training=0.;rng=random.Random(SEED);seen=0
    for epoch in range(epochs+1):
        if epoch:
            order=list(range(len(train.batches)));rng.shuffle(order)
            torch.cuda.synchronize();ts=time.perf_counter()
            for i in order:advance(h,opt,train.batches[i]);updates+=1
            torch.cuda.synchronize();training+=time.perf_counter()-ts;seen+=train.choices
        if epoch not in (0,1,5,10,20,50,epochs):continue
        obs={b.part:assess(h,b,shared) for b in (train,valid)}
        if epoch:saved=export(db,h,f"epoch-{epoch:03}",epoch)
        val=obs["validation"]["subsets"]["disjoint"]["route_nll"]
        item=dict(epoch=epoch,updates=updates,supervised_steps=seen,training_seconds=training,
                  steps_s=seen/training if training else None,metrics=obs,checkpoint=saved)
        curve.append(item);save(RUN/"curves.json",curve);save(MODELS/"latest.json",dict(epoch=epoch,files=saved))
        if best is None or val<best:
            best=val;save(MODELS/"best.json",dict(epoch=epoch,route_nll=val,files=saved))
        print(epoch,updates,round(training,2),round(val,4),flush=True)
    for k,p in h.net.named_parameters():
        if not p.requires_grad:assert torch.equal(original[k],p.detach().cpu()),k
    save(RUN/"train-complete.json",dict(epochs=epochs,updates=updates,seconds=time.perf_counter()-t,training=training,
             frozen_exact=True,peak_cuda_bytes=torch.cuda.max_memory_allocated()))
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--epochs",type=int,default=50)
    main(parser.parse_args().epochs)

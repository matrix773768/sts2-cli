"""Paired conditional behavior cloning. Frozen R3 queries are computed once per observation."""
import random, copy, time
from collections import Counter
from demand_config import *
from model_io import torch, initial, np, prior, Rollout
nn=torch.nn
class Adapter(nn.Module):
    def __init__(self):
        super().__init__()
        self.candidate=nn.Linear(64,32)
        self.encoder=nn.Linear(4,32)
        self.read=nn.Parameter(torch.zeros(32))
    def forward(self,z,q,d):
        if d is None:return z
        a,l=d.unbind(-1)
        x=torch.stack((a/24,l/8,a.sqrt()/4,l.sign()*l.abs().sqrt()/3),-1)
        gate=1+self.encoder(x).tanh()
        return z+(self.candidate((q/3).tanh()).tanh()*gate[:,None,:]*self.read).sum(-1)
    def export(self):
        def arr(t):return t.detach().cpu().tolist()
        return dict(candidate=arr(self.candidate.weight),bias=arr(self.candidate.bias),
                    encoder=arr(self.encoder.weight),offset=arr(self.encoder.bias),read=arr(self.read))
def tensor(x,dtype=None):return torch.as_tensor(x,device="cuda",dtype=dtype)
def features(groups):
    db,h=initial();h.net.eval().requires_grad_(False)
    store=Frames(js(OUT/"input-index.json"));reader=prior.Reader.__new__(prior.Reader)
    mask=np.array([r[1] for r in db["rows"]])
    flat=[(r,i) for g in groups for r in g["routes"] for i in range(r["j"]-r["i"])]
    qs=[];zs=[];sizes=[];errors=[];index=0
    with torch.no_grad():
        for off in range(0,len(flat),96):
            chunk=flat[off:off+96];recs=[]
            for r,i in chunk:
                reader.data=store.read(r["ep"],r["i"]+i);reader.pos=0
                f=reader.frame(mask)
                assert reader.pos==len(reader.data) and f[4]==r["chosen"][i] and f[1].act[:,2].tolist()==r["physical"][i]
                recs.append(f[1]);sizes.append(f[1].m)
                if i==0:r["idx"]=index
                index+=1
            rollout=Rollout(recs,"B2","cuda",True,False)
            d=rollout.select(torch.arange(len(recs)))
            z=h.forward(d,tensor([2]*len(recs)),1.5)[0].reshape(-1)
            zs.append(z);qs.append(h.query.detach());assert len(h.query)==len(z)
            expected=tensor([v for r,i in chunk for v in r["logits"][i]])
            errors.append((z-expected).abs().max().item())
    store.close();assert max(errors)<1e-4,max(errors)
    sizes=np.array(sizes);return torch.cat(qs),torch.cat(zs),np.cumsum(sizes)-sizes,sizes,max(errors)

def goals_for(g):
    routes=g["routes"];aa=sorted(r["a"] for r in routes);ll=sorted(r["l"] for r in routes)
    a0,a1=aa;l0,l1=ll
    axis_a={0,a0//2,a0,(a0+a1+1)//2,a1,max(0,a1-1),a0+1}
    axis_l={l0,l1,(l0+l1)//2,max(0,l1-1),l1+4,max(16,l1)}
    buckets=[[],[],[],[]]
    for a in sorted(axis_a):
        for l in sorted(axis_l):
            if held((a,l)):continue
            pos=[r for r in routes if a<=r["a"] and l>=r["l"]]
            if not pos:continue
            # Direction-specific symmetric differences, shared boundary, ordinary slack.
            k=(0 if pos[0]["a"]==a1 else 1) if len(pos)==1 else (2 if a==a0 or l==l1 else 3)
            buckets[k].append(((a,l),pos))
    return buckets

def fit():
    start=time.monotonic();torch.manual_seed(SEED);rng=random.Random(SEED)
    groups=gz(OUT/"train.json.gz");q,z,starts,sizes,err=features(groups)
    heads=[Adapter().cuda()];heads.append(copy.deepcopy(heads[0]))
    opts=[torch.optim.Adam(m.parameters(),lr=.003) for m in heads]
    buckets=[goals_for(g) for g in groups];assert all(any(bs) for bs in buckets)
    curves=[];initial=set();dynamic=set();roles=Counter();updates=0;nrows=0
    for epoch in range(1,js(OUT/"design.json")["epochs"]+1):
        order=list(range(len(groups)));rng.shuffle(order);tot=np.zeros(2);n=0
        for off in range(0,len(order),32):
            indices=[];dem=[];choices=[];weights=[]
            for gi in order[off:off+32]:
                bs=buckets[gi];ks=[k for k,b in enumerate(bs) if b]
                k=rng.choices(ks,weights=[[4,4,1,1][t] for t in ks])[0]
                goal,pos=rng.choice(bs[k]);r=rng.choice(pos)
                rem=[remaining(goal,*v) for v in r["before"]]
                valid=[i for i,v in enumerate(rem) if not held(v)]
                assert valid
                initial.add(goal);roles[k]+=1
                for i in valid:
                    indices.append(r["idx"]+i);dem.append(rem[i]);dynamic.add(rem[i])
                    choices.append(r["chosen"][i]);weights.append(1/len(valid))
            lens=sizes[indices];span=np.arange(lens.max());mask=tensor(span<lens[:,None])
            ix=tensor(starts[indices,None]+np.minimum(lens[:,None]-1,span))
            base=z[ix];query=q[ix];d=tensor(dem,torch.float32);target=tensor(choices)
            w=tensor(weights,torch.float32)/len(order[off:off+32])
            for arm,(m,opt) in enumerate(zip(heads,opts)):
                logits=m(base,query,d if arm else torch.zeros_like(d)).masked_fill(~mask,-torch.inf)
                loss=(nn.functional.cross_entropy(logits,target,reduction="none")*w).sum()
                opt.zero_grad();loss.backward();nn.utils.clip_grad_norm_(m.parameters(),1.);opt.step()
                tot[arm]+=loss.item()
            updates+=1;n+=1;nrows+=len(indices)
        curves.append(dict(epoch=epoch,nll=(tot/n).tolist(),updates=updates))
        if epoch%8==0:print(curves[-1],flush=True)
    for tag,m in zip("BC",heads):
        assert torch.equal(m(z,q,None),z)
        torch.save(dict(adapter=m.state_dict(),R3=PIN["source"],epochs=epoch,updates=updates),OUT/(tag+".pt"))
        save(OUT/(tag+".json"),m.export())
    save(OUT/"fit.json",dict(curves=curves,updates_per_arm=updates,presentations_per_arm=nrows,groups=len(groups),
        roles=roles,initial_goals=sorted(initial),dynamic_goals=sorted(dynamic),parity_max=err,seconds=time.monotonic()-start,
        parameters=sum(p.numel() for p in heads[0].parameters()),bypass_exact=True))
if __name__=="__main__":fit()

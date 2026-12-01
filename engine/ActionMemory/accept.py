"""Cross-engine physical-menu comparisons and gradient paths on genuine sampled fights."""
import copy
import gzip
import json
from collections import Counter
import sys
import numpy as np
from deploy import *
from learning import Rollout,prior,credit
from diagnose import HIST,manual
from train_support import ledger
from collect import online_pool

def fixture_jobs():
    roots=read(HIST/"roots.json")["combat"]
    prescribed=[r for r,t in manual()]
    return [dict(**r,task="C",rng=847341+i,sample=True,prune=True,temperature=1.5,audit_menu=True,timing=True)
            for i,r in enumerate(prescribed+roots[::83])]+[dict(task="A",seed=83351001+i,rng=3001+i,
            sample=True,prune=True,temperature=1.5,audit_menu=True,timing=True) for i in range(3)]

def grads(heads,d,g,rows):
    act=torch.tensor([r[4] for r in rows],device="cuda")
    lengths=d["menu_norm"].flatten().long()
    chosen=act+lengths.cumsum(0)-lengths
    net=heads.net
    saved={}
    hooks=[]
    for name in ("query","kv","update","write"):
        if hasattr(net.memory,name):
            def observer(module,args,out,key=name):
                saved.setdefault(key,[]).append(out)
            hooks.append(getattr(net.memory,name).register_forward_hook(observer))
    hooks.append(net.memory.update.register_forward_pre_hook(
        lambda module,args: saved.setdefault("head_read",[]).append(args[0])))
    logits,lp,_,_=heads.forward(d,g,1.5)
    for h in hooks:h.remove()
    adv=torch.tensor([r[8] for r in rows],device="cuda",dtype=lp.dtype)
    adv=(adv-adv.mean())/adv.std(unbiased=False).clamp_min(1e-8)
    old=torch.tensor([r[5] for r in rows],device="cuda",dtype=lp.dtype)
    policy=-((lp[chosen]-old).exp()*adv).mean()
    keep=g!=1
    y=torch.as_tensor(np.array([r[11][2:] for r in rows]),dtype=lp.dtype,device="cuda")
    future=((heads.future[chosen][keep]-y[keep])**2).mean()
    def summarize(x):
        return float(x.detach().square().mean().sqrt())
    result={}
    for name,objective in [("policy",policy),("future",future)]:
        params=list(net.memory.named_parameters())
        grad=torch.autograd.grad(objective,[p for k,p in params],retain_graph=True,allow_unused=False)
        assert all(z.isfinite().all() for z in grad)
        result[name]={k:summarize(z) for (k,_),z in zip(params,grad)}
        result[name+"_heads"]={}
        for key,outputs in saved.items():
            gs=torch.autograd.grad(objective,outputs,retain_graph=True)
            each=[]
            for z,y0 in zip(outputs,gs):
                if key=="write":
                    chunks=[(z[:,:32],y0[:,:32]),(z[:,32:64],y0[:,32:64]),(z[:,64:],y0[:,64:])]
                elif key=="kv":chunks=[(z[:,:32],y0[:,:32]),(z[:,32:],y0[:,32:])]
                elif key=="update":chunks=[(z,y0)]
                else:chunks=[(z,y0)]
                each.append([[u.detach().reshape(len(u),4,-1).square().mean((0,2)).sqrt().tolist(),
                              v.detach().reshape(len(v),4,-1).square().mean((0,2)).sqrt().tolist()] for u,v in chunks])
            result[name+"_heads"][key]=each
    with torch.no_grad():
        if "write" in saved:
            eta=saved["write"][0][:,64:].sigmoid()
            result["write_strength"]=[float(eta.min()),float(eta.mean()),float(eta.max())]
        kv=saved["kv"][0].tanh().reshape(-1,2,4,8)
        zone=d["ids"][d["offsets"][:len(d["owner"])]+1]
        from model import local_mask
        owners=d["owner"][local_mask(zone,d["groups"]%7)&(g[d["owner"]]!=1)]
        counts=torch.bincount(owners,minlength=d["size"]).clamp_min(1)
        mem=kv.new_zeros(d["size"],4,8,8).index_add_(0,owners,kv[:,1,:,:,None]*kv[:,0,:,None,:])*counts.rsqrt()[:,None,None,None]
        result["initial_matrix_frobenius"]=[float(x) for x in (mem.norm(dim=(-2,-1)).mean(),mem.norm(dim=(-2,-1)).max())]
    return result

def verify(arm,which):
    folder=ENGINEERING/arm
    cp=torch.load(folder/(which+".pt"),map_location="cpu",weights_only=False)
    dest=WORK/"accept"/f"{arm}-{which}"
    dest.mkdir(parents=True,exist_ok=True)
    db,heads=setup(arm,dest,cp)
    w=Workers(EXE,EXP.parent,dest,3)
    mask=np.array([r[1] for r in db["rows"]])
    rows=[];menus=[];hashes=[];times=np.zeros(7)
    errors=Counter()
    try:
        w.publish()
        raw,shards=run_jobs(w,fixture_jobs())
        for shard in shards:
            reader=prior.Reader(shard/"rollout.bin")
            for r in read(shard/"episodes.json"):
                hashes.append(r["actions_hash"])
                times+=r["native_ns"]
                if not r["valid"]:continue
                ep=[reader.frame(mask) for _ in range(r["steps"])]
                credit(ep,r);rows.extend(ep);menus.extend(r["menus"])
            assert reader.pos==len(reader.data)
        fixed=json.loads(gzip.decompress(online_pool.FIXED.read_bytes()))["roots"]
        hidden=next(r for r in fixed if r["boss"]==1)
        result,_=run_jobs(w,[dict(**hidden,task="C",rng=2,sample=False,hidden_test=True)])
        assert result[0]["hidden_test"]
    finally:w.close()
    corpus=Rollout([r[1] for r in rows],"B2","cuda",True,False)
    net=heads.net
    def groups(ids):return torch.tensor([2 if rows[i][9]=="C" else int(rows[i][0][0]!=prior.COMBAT) for i in ids],device="cuda")
    with torch.no_grad():
        for ids in torch.arange(len(rows)).split(64):
            d=corpus.select(ids);g=groups(ids)
            logits,lp,v,_=heads.forward(d,g,1.5)
            start=0
            for j,i in enumerate(ids):
                l,p,val,actions,aux=menus[i]
                assert np.array_equal(actions,rows[i][1].act)
                n=len(l)
                af=torch.cat([heads.future[start:start+n].flatten(),heads.classes[j].flatten(),heads.outcome[j]])
                for key,left,right in [("logits",logits[start:start+n],l),("logp",lp[start:start+n],np.log(p)),
                    ("prob",lp[start:start+n].exp(),p),("value",v[j],val),("aux",af,np.asarray(aux)[:,0])]:
                    errors[key]=max(errors[key],float(np.max(np.abs(left.cpu().numpy()-right))))
                assert int(logits[start:start+n].argmax())==int(np.argmax(l))
                start+=n
        assert max(errors.values())<4e-5,errors
    ids=torch.arange(min(120,len(rows)));d=corpus.select(ids);g=groups(ids)
    branch={}
    if arm!="R0":
        with torch.no_grad():
            orig=heads.forward(d,g,1.5)[0].clone()
            residual=heads.residual.clone()
            pert=d.copy()
            pert["num"]=d["num"].clone()
            zone=d["ids"][d["offsets"][:len(d["owner"])]+1]
            strategic=d["groups"]%7==2
            pert["num"][strategic]+=4.
            pert["num"][zone==7041,24:27]+=4.
            changed=heads.forward(pert,g,1.5)[0].clone()
            branch.update(tactical_change=float((heads.residual-residual).abs().max()),
                          full_logits_change=float((changed-orig).abs().max()),map_rows=int(strategic.sum()))
            assert branch["tactical_change"]==0 and branch["map_rows"]>0,branch
        branch["gradients"]=grads(heads,d,g,rows[:len(ids)])
        if which=="latest":
            assert min(branch["gradients"][name]["kv.weight"] for name in ("policy","future"))>0
            if arm=="R3":assert min(branch["gradients"][name]["write.weight"] for name in ("policy","future"))>0
    report=dict(arm=arm,which=which,sha=file_hash(folder/(which+".pt")),deploy=file_hash(dest/"capacity.bin"),
        trajectories=hashes,menus=len(menus),actions=sum(len(m[0]) for m in menus),errors=errors,native_ns=times.tolist(),
        hidden=True,branch=branch,total_params=sum(p.numel() for p in net.parameters()),
        added_params=sum(p.numel() for k,p in net.named_parameters() if k.startswith("memory.")))
    if which=="start":
        base=initial()
        assert all(torch.equal(v,cp["model"][k]) for k,v in base["model"].items())
        assert all(torch.equal(v,cp["ema"][k]) for k,v in base["ema"].items())
        for k,st in base["optimizer"]["state"].items():
            assert all(torch.equal(v,cp["optimizer"]["state"][k][key]) for key,v in st.items())
        report["inherited_adam"]=len(base["optimizer"]["state"])
        for key in ("rng","cpu_rng","cuda_rng"):
            x,y=base[key],cp[key]
            assert torch.equal(x,y) if torch.is_tensor(x) else x==y
        for key in ("seed","exposures","online","success"):assert cp["state"][key]==base["state"][key]
    save(OUT/f"accept-{arm}-{which}.json",report)
if __name__=="__main__":
    for arm in sys.argv[1:]:
        for which in ("start","latest"):verify(arm,which)

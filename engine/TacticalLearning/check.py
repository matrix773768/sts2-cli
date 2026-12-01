"""Independent recovery, source/candidate masking, and diagnostic calculations."""
import gzip
import json
import shutil
from collections import defaultdict
import numpy as np
from contract import FIELDS,OUT,EXE,SCALES,assets
from checkpoint import directory,read_checkpoint
from policy import torch,base,setup,publish,parent
from supervision import Bank,per_entry
from deploy import run_jobs

def tensor_error(a,b):
    if torch.is_tensor(a):
        assert a.shape==b.shape and a.dtype==b.dtype
        return float((a-b).abs().max()) if a.numel() else 0.
    if isinstance(a,dict):assert a.keys()==b.keys();return max((tensor_error(a[k],b[k]) for k in a),default=0.)
    if isinstance(a,(list,tuple)):assert len(a)==len(b);return max((tensor_error(x,y) for x,y in zip(a,b)),default=0.)
    assert a==b;return 0.

def paired_ci(r,s):
    assert [(x[0],x[1]) for x in r]==[(x[0],x[1]) for x in s]
    groups=defaultdict(list)
    for x,y in zip(r,s):groups[x[0]].append([int(y[2])-int(x[2]),y[3]-x[3]])
    totals=np.array([np.sum(v,axis=0) for v in groups.values()]);counts=np.array([len(v) for v in groups.values()])
    idx=np.random.default_rng(71209).integers(len(groups),size=(10000,len(groups)))
    sims=totals[idx].sum(1)/counts[idx].sum(1)[:,None]
    return dict(worlds=len(groups),delta=(totals.sum(0)/counts.sum()).tolist(),ci95=np.quantile(sims,[.025,.975],axis=0).tolist())

def main():
    a=directory("rep7b-night-smoke-v1");b=directory("rep7b-paced-resume-v1")
    cp=read_checkpoint(a/"milestone-38.pt");other=read_checkpoint(b/"latest.pt")
    ra=base.read(a/"update-000038.json");rb=base.read(b/"update-000038.json")
    assert ra["rollout_sha256"]==rb["rollout_sha256"] and ra["generation"]==rb["generation"]
    for k in ("rng","cpu_rng","cuda_rng","aux_rng","sd"):assert tensor_error(cp[k],other[k])==0
    for k in ("success","exposures","rep7b_pacing"):assert cp["state"][k]==other["state"][k]
    errors={k:tensor_error(cp[k],other[k]) for k in ("model","optimizer","ema")}
    c=base.read(OUT/"confirmation.json")
    report=dict(recovery=dict(rollout=ra["rollout_sha256"],start_export=ra["generation"],rerun_weights_equal=ra["weights"]==rb["weights"],
                             max_abs=errors,parity=[ra["ppo"]["parity"],rb["ppo"]["parity"]],identical_rng_sd_curriculum=True),
                combat_world_cluster=paired_ci(c["initial"]["combat"]["episodes"],c["selected"]["combat"]["episodes"]))
    db,h,*_=setup(read_checkpoint(assets.verify(base.read(OUT/"recommended.json")["file"])))
    mask=np.array([r[1] for r in db["rows"]])
    # The actor projection can be updated while the supervised head receives no gradient from this readout.
    bank=Bank("dev","search",mask);z,_,_,_=bank.batch([0,1,2],h)
    grads=torch.autograd.grad(h.contribution.sum(),[h.net.tactical.weight,h.net.tactical_read.weight],allow_unused=True)
    assert grads[0] is None and grads[1].norm()>0
    report["detached"]=dict(prediction_gradient=False,readout_norm=float(grads[1].norm()))
    pred=torch.zeros(4,14);truth=torch.ones_like(pred);ev=torch.tensor([2,2,3,3],dtype=torch.uint8)[:,None].expand_as(pred)
    pred[:,7]=torch.tensor([0.,2.,0.,2.]);loss=per_entry(pred,truth,ev)[:,7].tolist()
    assert loss==[.5,0.,0.,.5];report["unit_hinge"]=loss
    extra={}
    for which in ("initial","selected"):
        rec=base.read(OUT/"recommended.json")
        p=directory("rep7b-warm-v2")/"start.pt" if which=="initial" else assets.verify(rec["file"])
        _,h,*_=setup(read_checkpoint(p));h.net.eval()
        result={}
        for mode in ("observed","practice"):
            bank=Bank("confirm",mode,mask);predictions=[]
            with torch.no_grad():
                for i in range(0,len(bank.records),128):
                    z,*_=bank.batch(list(range(i,min(i+128,len(bank.records)))),h);predictions.append(z.cpu().numpy())
            z=np.concatenate(predictions);y=bank.y.cpu().numpy();e=bank.e.cpu().numpy()
            buckets=defaultdict(list)
            for i,(choice,tag,status) in enumerate(bank.tags):
                j=bank.starts[i]+choice;r=bank.records[i];bag=r.n+choice
                tokens=set(r.ids[r.ends[bag-1]:r.ends[bag]].tolist())
                for k,token in ((0,13999),(2,13997),(3,14005)):
                    if e[j,k]:buckets[f"task{k}/"+("present" if token in tokens else "absent")].append((z[j,k]*SCALES[k],y[j,k]*SCALES[k]))
                if e[j,0] and tag[0]=="BodySlam":
                    buckets["BodySlam/"+("zero" if tag[1]==0 else "high" if tag[1]>=30 else "low")].append((z[j,0]*32,y[j,0]*32))
            for name,pairs in buckets.items():
                u,v=np.asarray(pairs).T
                result[mode+"/"+name]=dict(n=len(v),prediction=float(u.mean()),truth=float(v.mean()),mae=float(abs(u-v).mean()))
        extra[which]=result
    report["slices"]=extra
    # Standalone outside policy on fresh map decisions uses the sealed REP-5 weights.
    work=assets.resolve("experiment-logs/rep7b-outside-v1");work.mkdir(parents=True,exist_ok=True)
    jobs=[dict(task="A",seed=84950000+i,rng=7200+i,sample=False,one_step=True,eval=True,audit_menu=True,local=True,upgrade=True,temperature=1.5) for i in range(8)]
    records=[]
    for model in ("selected","rep5"):
        folder=work/model;folder.mkdir(exist_ok=True)
        if model=="selected":publish(db,h,folder)
        else:
            for n in ("capacity.json","capacity.bin"):shutil.copyfile(base.OUTSIDE/n,folder/n)
        w=base.Workers(EXE,base.EXP.parent,folder,2)
        try:
            w.publish();rows,_=run_jobs(w,jobs if model=="selected" else [dict(j,local=False) for j in jobs])
            records.append([r["menus"][0][:4] for r in rows])
        finally:w.close()
    assert records[0]==records[1] and assets.sha(base.OUTSIDE/"capacity.bin")==base.deploy.initial()["state"]["weights"]
    report["outside"]=dict(identical_menus_logits_values_probs=len(jobs),sha256=assets.sha(base.OUTSIDE/"capacity.bin"))
    base.save(OUT/"system-checks.json",report)
if __name__=="__main__":main()

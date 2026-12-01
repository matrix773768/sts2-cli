"""Select on development worlds, then evaluate the sealed choice once on held-out worlds."""
import argparse
import gzip
import json
import random
import shutil
import time
import numpy as np
from checkpoint import read_checkpoint,directory
from contract import FIELDS,OUT,ROOT,EXE,assets
from policy import setup,publish,base,torch,prior,Rollout,PARENT
from supervision import Bank,assess,BINARY
from pack import manifest,evidence
from warm import score
from deploy import run_jobs

def archived_jobs(split):
    roots=[r for r in evidence(manifest()) if r["split"]==split]
    random.Random(72104).shuffle(roots)
    return [dict(seed=r["seed"],act=r["act"],enc=r["enc"],prefix=r["prefix"],task="C",sample=True,
                 local=True,upgrade=True,prune=True,temperature=1.5,eval=True,rng=728000+i) for i,r in enumerate(roots[:160])]

def battles(w,jobs):
    outcomes=[]
    for i in range(0,len(jobs),32):
        rows,_=run_jobs(w,jobs[i:i+32])
        assert all(r["valid"] and r["status"] in ("BattleVictory","Death") for r in rows)
        outcomes.extend([[r["seed"],r["rng"],r["status"]=="BattleVictory",r["final_hp"] if r["status"]=="BattleVictory" else 0,r["steps"]] for r in rows])
    return dict(episodes=outcomes,wins=sum(r[2] for r in outcomes),mean_hp=float(np.mean([r[3] for r in outcomes])))

@torch.no_grad()
def parity(w,jobs,h,mask):
    work=[dict(j,eval=False,one_step=True,aux_pack=True,audit_menu=True) for j in jobs[:64]]
    maxima=np.zeros(4);actions=0
    _,shards=run_jobs(w,work)
    for shard in shards:
        reader=prior.Reader(shard/"rollout.bin")
        for ep in base.read(shard/"episodes.json"):
            row=reader.frame(mask);r=row[1];menu=ep["menus"][0]
            assert ep["status"]=="SingleDecision" and r.act.tolist()==menu[3]
            d=Rollout([r],"B2","cuda",True,False).select(torch.tensor([0]))
            logits,lp,values,_=h.forward(d,torch.tensor([2],device="cuda"),1.5)
            target=np.asarray(menu[4])[-14*r.m:,0].reshape(r.m,14)
            errors=[abs(logits.cpu().numpy()-menu[0]).max(),abs(lp[row[4]].item()-row[5]),
                    abs(values[0].cpu().numpy()-menu[2]).max(),abs(h.pred.cpu().numpy()-target).max()]
            maxima=np.maximum(maxima,errors);actions+=r.m
        assert reader.pos==len(reader.data)
    assert np.max(maxima)<4e-5,maxima
    return dict(states=len(work),actions=actions,logit_logp_value_predictions=maxima.tolist())

def thresholds(z,y,fpr=.05):
    if len(y)==0:return 0.
    cuts=np.unique(np.r_[z,np.nextafter(z.max(),np.inf)])
    best=None
    for t in cuts:
        guess=z>=t;pos=y>0;tp=int((guess&pos).sum());fp=int((guess&~pos).sum());fn=int((~guess&pos).sum())
        if fp/max(1,(~pos).sum())>fpr:continue
        rank=(2*tp/max(1,2*tp+fp+fn),tp,-fp,float(t))
        if best is None or rank>best:best=rank
    return float(best[-1]) if best else float(np.nextafter(z.max(),np.inf))
@torch.no_grad()
def classification(h,bank,k,threshold=None):
    zs=[];ys=[]
    for i in range(0,len(bank.records),128):
        z,y,e,_=bank.batch(list(range(i,min(len(bank.records),i+128))),h)
        ok=e[:,k]>0;zs.extend(z[ok,k].cpu().tolist());ys.extend(y[ok,k].cpu().tolist())
    z,y=np.asarray(zs),np.asarray(ys)
    t=thresholds(z,y) if threshold is None else threshold
    pos=y>0;guess=z>=t
    tp=int((pos&guess).sum());fp=int((~pos&guess).sum());tn=int((~pos&~guess).sum());fn=int((pos&~guess).sum())
    return dict(threshold=t,tp=tp,fp=fp,tn=tn,fn=fn,precision=tp/max(1,tp+fp),recall=tp/max(1,tp+fn),fpr=fp/max(1,fp+tn))

@torch.no_grad()
def numeric_fixture(h,mask):
    frozen=base.read(OUT.parent/"m1-rep-7a1/numeric.json")["R3"]
    frames=base.read(assets.verify(frozen["episodes"]))[0]["detail"]
    reader=prior.Reader(assets.verify(frozen["packed"]));out={};error=0
    for i in range(14):
        row=reader.frame(mask);r=row[1]
        if i not in (5,12,13):continue
        f=frames[i];d=Rollout([r],"B2","cuda",True,False).select(torch.tensor([0]))
        h.forward(d,torch.tensor([2],device="cuda"),1.5)
        kinds=r.ids[np.r_[0,r.ends[:r.n-1]]]
        nums=np.asarray(f["native_numeric"]);actual=h.numbers.cpu().numpy()
        for j,(src,tgt,_) in enumerate(r.act):
            vals=[]
            for node,kind,fields in zip((src,tgt,0),(7002,7006,7001),FIELDS):
                vals.extend(nums[node].reshape(24,3)[list(fields)].ravel() if node>=0 and kinds[node]==kind else [0]*24)
            error=max(error,float(abs(vals-actual[j]).max()))
        j=frozen["states"]["BodySlam-"+str(i)]["ix"]
        z=h.pred[j].cpu().numpy()
        out[str(i)]=dict(block=f["board"]["block"],target=1,observed_damage={5:25,12:0,13:6}[i],
                         damage=float(z[0]*32),kill_logit=float(z[5]),potential_damage=float(z[7]*32))
    assert error<1e-6
    return dict(max_native_cuda_72=error,historical_only=out)

def evaluate(accept,name):
    root=directory(accept)
    warm=assets.verify(base.read(OUT/"warm-best.json")["file"])
    paths=dict(migrated=warm.parent/"start.pt",warm=warm,ppo_best=root/"best.pt",ppo_latest=root/"latest.pt")
    folder=assets.resolve("experiment-logs/"+name);folder.mkdir(parents=True,exist_ok=False)
    def load(path):
        cp=read_checkpoint(path);db,h,_,_,_,_=setup(cp)
        h.net.eval();publish(db,h,folder);assert assets.sha(folder/"capacity.bin")==cp["state"]["weights"]
        return h,np.array([r[1] for r in db["rows"]])
    h,mask=load(paths["migrated"]);result={};checked={}
    dev={m:Bank("dev",m,mask) for m in ("observed","search","practice")}
    devjobs=archived_jobs("dev")
    w=base.Workers(EXE,base.EXP.parent,folder,6)
    try:
        w.publish()
        for key,path in paths.items():
            digest=assets.sha(path)
            if digest in checked:result[key]=result[checked[digest]];continue
            h,_=load(path);w.publish()
            devmetrics={m:assess(h,b,m) for m,b in dev.items()}
            result[key]=dict(sha256=digest,dev=devmetrics,score=score(devmetrics),combat=battles(w,devjobs))
            checked[digest]=key
        # Predeclared development gate: allow at most five percentage points of paired win-rate decline.
        threshold=result["migrated"]["combat"]["wins"]-.05*len(devjobs)
        eligible=[k for k in paths if result[k]["combat"]["wins"]>=threshold]
        winner=min(eligible,key=lambda k:result[k]["score"])
        # Seal the choice before accessing independent confirmation.
        src=paths[winner];selected=root/"selected.pt"
        if selected.exists():
            if assets.sha(src)!=assets.sha(selected):raise ValueError("different sealed checkpoint")
        else:shutil.copyfile(src,selected)
        cp=read_checkpoint(selected)
        rec=dict(file=assets.entry(selected),selection=winner,parent=cp["parent_id"],parent_sha256=cp["parent_sha256"],
                 freeze="035bd9dc40a1ce1f8b3609cf8bf5aab0f80a7e5c",contract=cp["rep7b"],model="R3 direct 72x64, 14 tactical outputs",
                 warm=cp["aux_steps"],ppo=cp["ppo_steps"],effective_decisions=(301+cp["ppo_steps"])*4096)
        from checkpoint import launch_commands
        rec.update(launch_commands())
        base.save(OUT/"recommended.json",rec)
        base.save(OUT/"selection.json",dict(eligible=eligible,selected=winner,models=result))
        confirm={m:Bank("confirm",m,mask) for m in dev};jobs=archived_jobs("confirm")
        full={}
        for label,path in [("initial",paths["migrated"]),("selected",selected)]:
            h,_=load(path);w.publish();fit={}
            for m,k in (("observed",5),("search",10),("practice",5)):
                a=classification(h,dev[m],k)
                fit[m]=dict(dev=a,confirm=classification(h,confirm[m],k,a["threshold"]))
            full[label]=dict(metrics={m:assess(h,b,m) for m,b in confirm.items()},calibrated=fit,
                             parity=parity(w,jobs,h,mask),fixture=numeric_fixture(h,mask),combat=battles(w,jobs))
        base.save(OUT/"confirmation.json",full)
    finally:w.close()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("run");p.add_argument("evidence");a=p.parse_args();evaluate(a.run,a.evidence)

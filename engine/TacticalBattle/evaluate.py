"""Shared natural battle panel, hybrid A10 runs, and paired tactical case outputs."""
import numpy as np
import shutil
from base import *
from roots import load,dump,development
from deploy import run_jobs
from diagnose import manual
from rare import OBS

def policy(w,roots,local=True,upgrade=True,details=False):
    rows=[]
    for i in range(0,len(roots),32):
        chunk=roots[i:i+32]
        jobs=[dict(r,task="C",sample=False,rng=r["seed"],eval=True,prune=True,temperature=1.5,
                   local=local,upgrade=upgrade,detail=details) for r in chunk]
        results,_=run_jobs(w,jobs)
        for r,o in zip(chunk,results):
            assert o["valid"] and o["status"] in ("Death","BattleVictory")
            win=o["status"]=="BattleVictory"
            rows.append(dict(id=r.get("id",str(r["seed"])+"/"+r["enc"]),seed=r["seed"],act=r["act"],enc=r["enc"],
                 boss=r["boss"],win=win,hp=o["final_hp"] if win else 0,entry=o["entry_hp"],potions=o["potions_used"],
                 trace=o["actions_hash"],steps=o["steps"],forecast=o["forecast"],**({"detail":o["detail"]} if details else {})))
    return rows

def metrics(rows):
    wins=[r for r in rows if r["win"]]
    return dict(n=len(rows),worlds=len({r["seed"] for r in rows}),wins=len(wins),rate=len(wins)/len(rows),
                hp=np.mean([r["hp"] for r in rows]),winning_loss=np.mean([r["entry"]-r["hp"] for r in wins]) if wins else None,
                potions=np.mean([r["potions"] for r in rows]))

def stages():
    out=WORK/"stages";out.mkdir(exist_ok=True)
    result={};raw={};baseline=None
    rr=development()
    for arm in ("REP5",*ARMS):
        if arm=="REP5":
            for name in ("capacity.bin","capacity.json"):shutil.copyfile(OUTSIDE/name,out/name)
        else:
            cp=start(arm);db,h,_,_,_=learner(arm,cp);publish(db,h,out)
        w=Workers(EXE,EXP.parent,out,8)
        try:
            w.publish()
            for key,loc,up in [("original",False,False),("local",True,False),("upgrade",True,True)]:
                if arm=="REP5" and loc:continue
                rows=policy(w,rr,loc,up)
                trace=[r["trace"] for r in rows]
                if key=="original":
                    if baseline is None:baseline=trace
                    else:assert trace==baseline
                result[arm+"/"+key]=metrics(rows)
                raw[arm+"/"+key]=rows
        finally:w.close()
    save(OUT/"migration.json",result);dump(OUT/"migration-rows.json.gz",raw)

def confirm(arm,cp_path,roots):
    out=WORK/"confirm"/arm;out.mkdir(exist_ok=True,parents=True)
    if arm=="REP5":
        for name in ("capacity.bin","capacity.json"):shutil.copyfile(OUTSIDE/name,out/name)
    else:
        cp=torch.load(cp_path,map_location="cpu",weights_only=False)
        db,heads,_,_,_=learner(arm,cp);publish(db,heads,out)
        assert file_hash(out/"capacity.bin")==cp["state"]["weights"]
    local=arm!="REP5"
    w=Workers(OBS,EXP.parent,out,8)
    try:
        w.publish()
        probe=[dict(task="A",sample=False,seed=2130000000+i,rng=2130000000+i,eval=True,prune=True,temperature=1.5,local=local,upgrade=local) for i in range(8)]
        production=Workers(EXE,EXP.parent,out/"equivalence",2)
        production.directory.mkdir(exist_ok=True)
        for name in ("capacity.bin","capacity.json"):shutil.copyfile(out/name,production.directory/name)
        try:
            production.publish()
            left,_=run_jobs(production,probe);right,_=run_jobs(w,probe)
            assert all(a["actions_hash"]==b["actions_hash"] and a["status"]==b["status"] and a["steps"]==b["steps"] for a,b in zip(left,right))
        finally:production.close()
        rows=policy(w,roots,local,local)
        dump(OUT/(arm+"-panel.json.gz"),rows)
        cases=[r for r,t in manual()]
        extra=dict(cases[0],fixture=True,id="five-card")
        dump(OUT/(arm+"-cases.json.gz"),policy(w,cases+[extra],local,local,True))
        if local:
            aux_panel(w,arm,roots)
        result=[]
        for sample,first,n in [(False,2130000000,512),(True,2131000000,256)]:
            for lo in range(first,first+n,32):
                jobs=[dict(task="A",sample=sample,seed=s,rng=s,eval=True,prune=True,temperature=1.5,local=local,upgrade=local) for s in range(lo,lo+32)]
                part,_=run_jobs(w,jobs)
                for j,r in zip(jobs,part):
                    result.append(dict(sample=sample,**{k:r[k] for k in ("seed","status","floor","act","boss","pass","steps","actions_hash","potions_used","fights")}))
                    if r["status"]=="Victory":
                        replay,_=run_jobs(w,[j])
                        assert replay[0]["tape"]==r["tape"]
                        dump(OUT/(arm+"-victory-"+str(r["seed"])+".json.gz"),dict(job=j,tape=r["tape"],weights=file_hash(out/"capacity.bin")))
        dump(OUT/(arm+"-runs.json.gz"),result)
    finally:w.close()

def aux_panel(w,arm,roots):
    totals=np.zeros((2,6,7))
    for i in range(0,len(roots),8):
        chunk=roots[i:i+8]
        jobs=[dict(r,task="C",sample=False,rng=r["seed"],eval=True,prune=True,temperature=1.5,
                   local=True,upgrade=True,labels=True,audit_menu=True,one_step=True) for r in chunk]
        part,_=run_jobs(w,jobs)
        for r in part:
            menu=r["menus"][0];y=np.asarray(r["labels"][0])
            pred=np.asarray(menu[4])[-6*len(y):,0].reshape(-1,6)
            valid=y!=-999;positive=y>0;guess=pred>0
            for i,mask in enumerate((valid,valid & (np.arange(len(y))[:,None]==np.argmax(menu[0])))):
                totals[i]+=np.stack([mask.sum(0),(np.abs(pred-y)*mask).sum(0),((positive==guess)*mask).sum(0),
                    (positive*mask).sum(0),(positive*guess*mask).sum(0),((~positive)*guess*mask).sum(0),np.full(6,len(y) if i==0 else 1)],1)
    save(OUT/(arm+"-aux.json"),dict(rows=["all physical candidates","greedy selected"],columns=["known","absolute_error","correct_binary","positives","true_positive","false_positive","possible"],totals=totals.tolist()))

if __name__=="__main__":stages()

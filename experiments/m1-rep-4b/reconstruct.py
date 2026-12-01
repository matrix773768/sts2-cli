"""Reconstruct the next rollout at each retained boundary, without an optimizer."""
from collections import Counter,defaultdict
from time import perf_counter
import math
import random
import numpy as np
from common import *
from session import admitted,prior,configure,network
from rollout import Rollout
from curriculum_ppo import diagnostics
from online_pool import Draws,eligible

def rng(state):
    x=random.Random()
    x.setstate(state)
    return x

@torch.inference_mode()
def fault_probe(cp,db,selected):
    configure()
    net=network("B2",db,"cuda")
    net.load_state_dict(cp["model"]);net.eval()
    corpus=Rollout([r[1] for r in selected],"B2","cuda",True,False)
    errors=[]
    for ids in torch.arange(len(selected)).split(768):
        rows=[selected[i] for i in ids]
        inputs=corpus.select(ids)
        menu=inputs["menu_norm"].flatten().long()
        ix=torch.tensor([r[4] for r in rows],device="cuda")+menu.cumsum(0)-menu
        _,lp,v,_=net(inputs,direct_actor=True)
        val=v[torch.arange(len(ids),device="cuda"),[int(r[9]=="C") for r in rows]]
        for r,logp,value in zip(rows,lp[ix].tolist(),val.tolist()):
            errors.append((abs(logp-r[5]),abs(value-r[6]),r[9],r[10],r[5],logp,r[6],value))
    return dict(max_logp=max(x[0] for x in errors),max_value=max(x[1] for x in errors),
                crossing=sum(max(x[:2])>=4e-5 for x in errors),worst=max(errors,key=lambda x:max(x[:2])))

def sample(cp,db,mask,workers,fixed):
    s=cp["state"]; idx=s["update"]+1
    ref=RUN/f"update-{idx:06}.json"
    goal=lambda n:(round(n*.5),n-round(n*.5)-round(n*.2),round(n*.2))
    goals=dict(zip("ABC",[b-a for a,b in zip(goal(s["total"]),goal(s["total"]+4096))]))
    job_rng,choose=rng(cp["rng"]),rng(cp["choose"])
    draws=Draws(fixed,s["online_roots"],rng(cp["pool_rng"]))
    seq=s["seed"]; pools={t:[] for t in "ABC"};runs=[];attempts=Counter();parse_s=0
    while any(len(pools[t])<goals[t] for t in "ABC"):
        jobs=[]
        for t,limit in zip("ABC",(32,42,80)):
            miss=goals[t]-len(pools[t])
            if miss<=0:continue
            n=min(math.ceil(limit*4096/768)-attempts[t],max(1,math.ceil(miss/s["avg"][t])))
            assert n>0
            for _ in range(n):
                if t=="A":
                    root=dict(seed=seq,record_roots=True);seq+=1
                else:root=dict(draws.pick(t),measure_prefix=True)
                jobs.append(dict(**root,task=t,rng=job_rng.getrandbits(63),sample=True,reward=REWARD))
            attempts[t]+=n
        job_rng.shuffle(jobs)
        rows,shards=run_jobs(workers,jobs)
        tick=perf_counter()
        parts=admitted(shards,mask)
        parse_s+=perf_counter()-tick
        for t in "ABC":pools[t].extend(parts[t])
        runs+=rows
    selected=[d for t in "ABC" for d in choose.sample(pools[t],goals[t])]
    statuses={t:dict(Counter(r["status"] for r in runs if r["task"]==t)) for t in "ABC"}
    record=dict(update=idx,attempts=attempts,eligible={t:len(v) for t,v in pools.items()},
        executed=sum(r["steps"] for r in runs),statuses=statuses,parse_s=parse_s,
        A=[{k:r[k] for k in ("seed","rng","status","act","floor","steps","boss","pass","actions_hash")} for r in runs if r["task"]=="A"])
    if ref.exists():
        r=read(ref)
        assert r["curriculum"]["behavior"]==cp["weights"] and r["attempts"]==attempts and r["statuses"]==statuses
        assert record["executed"]==r["executed"] and record["eligible"]==r["admitted"]
        assert json.loads(json.dumps(draws.report()))==r["curriculum"]["starts"]
        for k,g in diagnostics(selected).items():
            for metric,v in g.items():
                expected=r["diagnostics"][k][metric]
                assert (expected is None and v is None) or abs(expected-v)<1e-8
        groups=defaultdict(list)
        for d in selected:groups[f"{d[9]}/{'combat' if d[0][0]==prior.COMBAT else 'outside'}/{d[10]}"].append((d[6],d[8]))
        record["groups"]={}
        for key,rows in groups.items():
            v,a=np.array(rows).T;y=v+a
            record["groups"][key]=[len(rows),float(v.mean()),float(y.mean()),float(a.mean()),float(a.var()),float(y.var()),float(np.mean(a*a))]
    else:
        assert idx==read(RUN/"timing.json")["update"]+1
        for d in shards:
            original=RUN/d.name
            assert read(d/"jobs.json")==read(original/"jobs.json") and sha(d/"rollout.bin")==sha(original/"rollout.bin")
        record["fault"]=fault_probe(cp,db,selected)
        record["selected_before_guard"]=len(selected)
    return record

def main():
    folder=SCRATCH/"reconstruction";folder.mkdir(exist_ok=True)
    last=read(RUN/"timing.json")["update"]
    files=[RUN/"latest.pt",RUN/"first-update.pt",*sorted(RUN.glob("decisions-*.pt"))]
    db=read(WORK/"dataset.json");db.pop("records")
    mask=np.array([r[1] for r in db["rows"]])
    fixed=eligible(json.loads(gzip.decompress((REPO/"experiments/m1-rep-4a1/fixed.json.gz").read_bytes()))["roots"])
    net=model("B2",db)
    workers=Workers(EXE,EXP.parent,folder,4)
    records=[]
    try:
        for i,p in enumerate(files):
            cp=load(p);idx=cp["state"]["update"]+1
            cache=folder/f"verified-{idx}.json"
            if not cache.exists():
                net.load_state_dict(cp["model"]);net.export(folder,db)
                assert sha(folder/"capacity.bin")==cp["weights"]
                workers.publish()
                save(cache,sample(cp,db,mask,workers,fixed))
            records.append(read(cache))
            if i%32==0:print(i,idx,flush=True)
    finally:workers.close()
    assert len({r["update"] for r in records})==len(files)
    gz(HERE/"retained-rollouts.json.gz",sorted(records,key=lambda r:r["update"]))
if __name__=="__main__":main()

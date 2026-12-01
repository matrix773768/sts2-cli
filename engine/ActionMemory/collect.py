"""REP-5 on-policy collection with independently owned roots and RNG per arm."""
from collections import defaultdict,Counter
import json
import shutil
import time
import numpy as np
from deploy import run_jobs,read,save
from learning import prior,credit,center
from train_support import file_hash,root_key,pick,ledger
from curriculum_ppo import diagnostics
import online_pool
def collect(workers, state, fixed, rng, mask, size):
    out=workers.directory
    warm=False
    QUOTA={"A":size//2,"B":round(size*614/4096)}
    QUOTA["C"]=size-sum(QUOTA.values())
    root_seconds=0.
    worker_seconds=prefix_us=0.
    pools=defaultdict(list)
    spans=[]
    episodes=[]
    used=set()
    attempts=Counter()
    successes=defaultdict(list)
    accepted=[]
    prefix=0
    digest=file_hash(out/"capacity.bin")
    while any(len(pools[t])<n for t,n in QUOTA.items()):
        jobs=[]
        for t,goal in QUOTA.items():
            need=goal-len(pools[t])
            if need<=0: continue
            for _ in range(max(1,min(48,(need+{"A":95,"B":64,"C":23}[t]-1)//{"A":95,"B":64,"C":23}[t]))):
                attempts[t]+=1
                if attempts[t]>700:raise RuntimeError("invalid curriculum admission")
                if t=="A":
                    root=dict(seed=state["seed"],record_roots=True)
                    state["seed"]+=1
                else:
                    before=time.perf_counter()
                    root=pick(t,fixed,state["online"],used,rng,state["success"],state["exposures"])
                    root_seconds+=time.perf_counter()-before
                    prefix+=len(root["prefix"])
                jobs.append(dict(**root,task=t,rng=rng.getrandbits(63),sample=True,temperature=1.5,prune=True))
        rng.shuffle(jobs)
        for j in jobs:
            if "prefix" in j:j["measure_prefix"]=True
        started=time.perf_counter()
        rows,shards=run_jobs(workers,jobs)
        worker_seconds+=time.perf_counter()-started
        prefix_us+=sum(r.get("replay_us",0) for r in rows)
        with (out/"natural.jsonl").open("a",encoding="utf8") as f:
            for r in rows:
                if r["task"]=="A":
                    f.write(json.dumps(dict(step=state["step"],warm=warm,weights=digest,**ledger(r)))+"\n")
        pending=[]
        for j,r in zip(jobs,rows):
            meta=ledger(r)
            if j["task"]=="C":
                meta["stratum"]=root_key(j)
                meta["root"]=j["id"]
                successes[meta["stratum"]].append(float(r["status"]=="BattleVictory"))
            episodes.append(meta)
            if r["task"]=="A" and r["status"]=="Victory" and state["last_first"] is None:
                win=out/f"win-{r['seed']}-{digest[:12]}"
                win.mkdir(exist_ok=True)
                for name in ("capacity.bin","capacity.json"):shutil.copyfile(out/name,win/name)
                save(win/"record.json",dict(job=j,episode=r,weights=digest))
                state["last_first"]=win.name
                pending.append((j,r,win))
        accepted.extend(x for x in online_pool.harvest(rows,digest) if x["enc"]!="unknown")
        for shard in shards:
            reader=prior.Reader(shard/"rollout.bin")
            for r in read(shard/"episodes.json"):
                if not r["valid"]:continue
                ep=[reader.frame(mask) for _ in range(r["steps"])]
                spans.extend(credit(ep,r))
                pools[r["task"]].extend(ep)
            if reader.pos!=len(reader.data):raise ValueError("shard alignment")
        for j,r,win in pending:
            replay,shards=run_jobs(workers,[j])
            for key in ("seed","status","steps","actions_hash","tape","reward","boss","pass"):
                if replay[0][key]!=r[key]:raise ValueError("first win replay differs")
            shutil.copyfile(shards[0]/"rollout.bin",win/"rollout.bin")
            save(win/"replay.json",dict(verified=True,weights=digest))
    centered=center(spans)
    state["online"]=online_pool.retain(state["online"],accepted)
    for key,results in successes.items():
        state["success"][key]=.8*state["success"].get(key,.5)+.2*np.mean(results)
    batch=[d for t,n in QUOTA.items() for d in rng.sample(pools[t],n)]
    return batch,dict(episodes=episodes,attempts=attempts,prefix_steps=prefix,root_seconds=root_seconds,
                      worker_seconds=worker_seconds,prefix_cpu_s=prefix_us/1e6,centering=centered,
                      executed=sum(r["steps"] for r in episodes),effective=len(batch),diagnostics=diagnostics(batch))

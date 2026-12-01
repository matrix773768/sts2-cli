"""Run REP-5 from the frozen archive or resume an atomic update checkpoint."""
import argparse
from collections import Counter,defaultdict
import gzip
import json
import msvcrt
import os
import random
import shutil
import time
from learning import HERE, Path, np, torch, prior, boot, save, read, Workers, run_jobs, EXP, DEV, Heads, credit, center, update
import online_pool
from curriculum_ppo import diagnostics
from train_support import file_hash, root_key, pick, ledger, evaluate, write_checkpoint

ROOT=HERE.parents[2]
PARENT=ROOT/"rep4b1-work/ready-best/latest.pt"
EXE=ROOT/"rep5-work/target/release/rep4a1.exe"
PARENT_HASH="a4be0baf9fa2bf67e408fcfec173b40227d1a1787fe57ea37f38eed180dcf312"
COUNT=4096
QUOTA={"A":2048,"B":614,"C":1434}

def main(args):
    start=time.monotonic()
    out=args.out.resolve()
    assert file_hash(PARENT)==PARENT_HASH
    parent=torch.load(PARENT,map_location="cpu",weights_only=False)
    db,net,_,_=boot(parent["seal"]["mode"])
    mask=np.asarray([r[1] for r in db["rows"]])
    net.load_state_dict(parent["model"])
    heads=Heads(net)
    opt=torch.optim.Adam([{"params":[p for k,p in net.named_parameters() if not k.startswith(("future.","readout."))]},
                          {"params":[*net.future.parameters(),*net.readout.parameters()],"lr":1e-4}],lr=.0003)
    sd=torch.ones(5,device="cuda")
    rng=random.Random(518205)
    state=dict(step=0,seed=parent["state"]["seed"],warm=False,online=parent["state"]["online_roots"],
               success={},exposures={},best=None,last_first=None,elapsed=0.,bad=0)
    fixed=json.loads(gzip.decompress(online_pool.FIXED.read_bytes()))["roots"]
    seal=dict(parent=PARENT_HASH,native=file_hash(EXE),fixed=file_hash(online_pool.FIXED),
              source={p.name:file_hash(p) for p in sorted(HERE.glob("*.py")) if p.name in ("learning.py","train.py","train_support.py")})
    latest=out/"latest.pt"
    if latest.exists():
        cp=torch.load(latest,map_location="cpu",weights_only=False)
        if cp["seal"]!=seal:raise ValueError("resume contract mismatch")
        net.load_state_dict(cp["model"])
        opt.load_state_dict(cp["optimizer"])
        sd.copy_(cp["sd"])
        rng.setstate(cp["rng"])
        torch.set_rng_state(cp["cpu_rng"])
        torch.cuda.set_rng_state(cp["cuda_rng"])
        state=cp["state"]
        ema={k:v.cuda() for k,v in cp["ema"].items()}
    else:
        ema={k:p.detach().clone() for k,p in net.named_parameters()}
    base=state["elapsed"]
    def ck(names):
        state["elapsed"]=base+time.monotonic()-start
        state["weights"]=file_hash(out/"capacity.bin")
        write_checkpoint(latest,dict(model=net.state_dict(),optimizer=opt.state_dict(),sd=sd,ema=ema,
            seal=seal,rng=rng.getstate(),state=state,cpu_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state()),names)
    net.export(out,db)
    if latest.exists() and file_hash(out/"capacity.bin")!=state["weights"]:raise ValueError("restored deployment differs")
    workers=Workers(EXE,EXP.parent,out,4)
    def sample(warm):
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
                        root=pick(t,fixed,state["online"],used,rng,state["success"],state["exposures"])
                        prefix+=len(root["prefix"])
                    jobs.append(dict(**root,task=t,rng=rng.getrandbits(63),sample=True,temperature=1.5,prune=True))
            rng.shuffle(jobs)
            rows,shards=run_jobs(workers,jobs)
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
        return batch,dict(episodes=episodes,attempts=attempts,prefix_steps=prefix,centering=centered,
                          executed=sum(r["steps"] for r in episodes),effective=len(batch),diagnostics=diagnostics(batch))
    try:
        workers.publish()
        if not state["warm"]:
            comparison=evaluate(workers,DEV,False,False,1.)
            original=parent["state"]["evals"][-1]["episodes"]
            got=[[r[k] for k in ("seed","status","floor","act","boss","pass","steps","actions_hash")] for r in comparison]
            if got!=original:raise ValueError("migration development trajectories")
            save(out/"migration.json",dict(matches=len(got),episodes=got))
            batch,record=sample(True)
            warm_names=("critic.","value.","outside_critic.","outside_value.","classes.","outcome.","future.")
            for k,p in net.named_parameters():p.requires_grad_(k.startswith(warm_names))
            record["ppo"]=update(heads,opt,batch,sd,1.5,True)
            for p in net.parameters():p.requires_grad_(True)
            net.export(out,db)
            workers.publish()
            if [r["actions_hash"] for r in evaluate(workers,DEV,False,False,1.)]!=[r["actions_hash"] for r in comparison]:
                raise ValueError("actor changed during warmup")
            save(out/"warm.json",record)
            state["warm"]=True
            for k,p in net.named_parameters(): ema[k].copy_(p.detach())
            dev=evaluate(workers,DEV,False,True,1.5)
            state["best"]=rank(dev)
            state["start_floor"]=state["best"][-1]
            save(out/"dev-000000.json",dev)
            ck(["start.pt","best.pt"])
        while state["step"]<args.updates and time.monotonic()-start<args.wall_seconds and state["bad"]<2:
            tick=time.monotonic()
            batch,rec=sample(False)
            rec["collect_s"]=time.monotonic()-tick
            rec["ppo"]=update(heads,opt,batch,sd,1.5)
            with torch.no_grad():
                for k,p in net.named_parameters():ema[k].lerp_(p,.02)
            state["step"]+=1
            net.export(out,db)
            workers.publish()
            aliases=[]
            i=state["step"]
            if i%12==0:
                dev=evaluate(workers,DEV,False,True,1.5)
                save(out/f"dev-{i:06}.json",dev)
                nonreal=sum(r["status"] not in ("Death","Victory") for r in dev)/len(dev)
                state["bad"]=state["bad"]+1 if nonreal>=.25 or rank(dev)[-1]<.5*state["start_floor"] else 0
                aliases.append(f"stage-{i:06}.pt")
                if rank(dev)>state["best"]:
                    state["best"]=rank(dev)
                    aliases.append("best.pt")
            rec.update(step=i,update_s=time.monotonic()-tick,weights=file_hash(out/"capacity.bin"))
            save(out/f"update-{i:06}.json",rec)
            ck(aliases)
            if i==args.interrupt_after:os._exit(75)
            if i%12==0:print(i,i*COUNT,state["best"],flush=True)
    except Exception as error:
        save(out/"fault.json",dict(error=repr(error),last_step=state["step"],elapsed=time.monotonic()-start))
        raise
    finally:
        workers.close()

def rank(rows):
    return [sum(r["status"]=="Victory" for r in rows),sum(r["act"]>=3 for r in rows),
            sum(r["act"]>=2 for r in rows),np.mean([r["floor"] for r in rows])]

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",required=True,type=Path)
    ap.add_argument("--updates",type=int,required=True)
    ap.add_argument("--wall-seconds",type=float,required=True)
    ap.add_argument("--interrupt-after",type=int)
    args=ap.parse_args()
    if args.out.resolve().is_relative_to(PARENT.parent.resolve()):raise ValueError("frozen checkpoint")
    args.out.mkdir(exist_ok=True,parents=True)
    with (args.out/"writer.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        main(args)

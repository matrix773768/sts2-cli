"""Bounded, synchronous A10 curriculum. Checkpoints are complete PPO update boundaries."""
import argparse
from collections import Counter
from contextlib import contextmanager
import gzip
import hashlib
import json
import math
import msvcrt
import os
import random
import shutil
import threading
from time import perf_counter
from session import (Path, HERE, RESULT, torch, np, read, save, boot, export, Workers,
    BANK, NATIVE, EXP, prior, REWARD, START, DEV, run_jobs, admitted, develop)
from curriculum_ppo import update, diagnostics
import online_pool

PRESETS = {"A":("B2",768,384,384,4), "B":("B2",4096,768,768,4), "C":("C+2",4096,768,768,8)}

# Digests of the two changed modules at research/m1-rep@ccca99dd.
def before_ordered_pool(seal):
    return dict(seal,source=dict(seal["source"], **{
        "capacity.py":"c5c854593cb34751fb9749671f053749331e6f42e555b700cd9ecd31afe7da81",
        "curriculum_ppo.py":"a7d11dc89572163baa756d2558ac46f9235204c02c83f143713470fde2f096c8"}))

def alias(src, dest):
    tmp = dest.with_suffix(".copying")
    shutil.copyfile(src,tmp)
    os.replace(tmp,dest)

def quotas(total):
    # Cumulative rounding keeps fractional decisions across update boundaries.
    a, c = round(total*.5), round(total*.2)
    return dict(A=a,B=total-a-c,C=c)

def assess(state, dev):
    w=state["window"]
    nonreal=1-(dev["status"].get("Death",0)+dev["wins"])/dev["n"]
    poor=w["executed"]>0 and w["selected"]/w["executed"]<.25
    dev.update(window=w,nonreal=nonreal)
    state["bad"]=state["bad"]+1 if poor or nonreal>=.25 else 0
    state["window"]=dict(selected=0,executed=0)
    if state["bad"]>=2:
        state["stop"]="two consecutive severe evaluations"
    rank=[dev["wins"],dev["reach"][2],dev["reach"][1],dev["mean_floor"]]
    if state["best"] is None or rank>state["best"]:
        state["best"],state["best_update"]=rank,state["update"]

class BudgetExpired(Exception):
    pass

@contextmanager
def bounded_workers(workers, seconds):
    # Windows anonymous pipe reads block on a stuck worker. Closing the worker
    # processes also releases every pending read and retains the last checkpoint.
    expired=threading.Event()
    def interrupt():
        expired.set()
        for p in workers.processes:
            if p.poll() is None:
                p.kill()
    timer=threading.Timer(max(0.,seconds),interrupt)
    timer.daemon=True
    timer.start()
    try:
        if seconds<=0:
            raise BudgetExpired
        yield
    except (RuntimeError,BrokenPipeError,OSError):
        if expired.is_set():
            raise BudgetExpired
        raise
    finally:
        timer.cancel()
        timer.join()
    if expired.is_set():
        raise BudgetExpired

def first_win(row, jobs, workers, out, state):
    if row["task"]!="A" or row["status"]!="Victory" or len(row["tape"])!=row["steps"]:
        raise ValueError("natural full-run victory required")
    job=next(j for j in jobs if j["rng"]==row["rng"])
    replay,shards=run_jobs(workers,[job])
    other=replay[0]
    for key in ("status","seed","rng","steps","actions_hash","tape","reward","boss","pass"):
        if row[key]!=other[key]:
            raise RuntimeError("natural A win replay mismatch")
    dest=out/"first-natural-A"
    temp=out/"first-natural-A.writing"
    digest=prior.digest(out/"capacity.bin")
    if dest.exists():
        evidence=read(dest/"trajectory.json")
        if evidence["weights"]!=digest or evidence["episode"]!=row:
            raise RuntimeError("existing natural first-win proof differs")
    else:
        temp.mkdir(exist_ok=True)
        alias(shards[0]/"rollout.bin",temp/"rollout.bin")
        for name in ("capacity.bin","capacity.json"):
            alias(out/name,temp/name)
        save(temp/"trajectory.json",dict(job=job,episode=row,weights=digest,
            previous_update=state["update"],verified_replay=True,
            rollout_sha256=prior.digest(temp/"rollout.bin"),native=prior.digest(workers.exe)))
        os.replace(temp,dest)
    state["first_win"]=dict(seed=row["seed"],update=state["update"],weights=prior.digest(out/"capacity.bin"))

def train(args):
    started=perf_counter()
    mode,count,mb,micro,nworker=PRESETS[args.arm]
    count,mb,micro,nworker=[v if v is not None else default for v,default in
        zip((args.rollout,args.minibatch,args.microbatch,args.workers),(count,mb,micro,nworker))]
    online=args.online_pool
    if online and (args.arm!="B" or (mode,count,mb,micro,nworker)!=PRESETS["B"] or not args.start):
        raise ValueError("online curriculum requires the frozen B configuration and a checkpoint")
    if args.migrate_4a and not (online and args.fork):
        raise ValueError("explicit migration requires --online-pool --fork")
    if args.migrate_replay and (not args.fork or args.migrate_4a):
        raise ValueError("replay migration requires a separate fork")
    if not (2<=micro<=mb<=count and count>=10 and 1<=nworker<=32):
        raise ValueError("invalid training dimensions")
    out=args.out.resolve()
    cp_path=out/"latest.pt"
    if (out/"STOP_AFTER_UPDATE").exists():
        raise RuntimeError("STOP_AFTER_UPDATE present")
    db,net,shadow,opt=boot(mode)
    mask=np.array([r[1] for r in db["rows"]])
    seal=dict(version="rep4a/1",mode=mode,rollout=count,minibatch=mb,microbatch=micro,
        reward=REWARD,bank=prior.digest(BANK),native=prior.digest(NATIVE),base=db["key"],graph=db["graph_key"],
        torch=str(torch.__version__),dev=list(DEV),eval_every=args.eval_every,
        source={p.name:hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest() for p in
            (HERE/"curriculum_ppo.py",HERE/"session.py",HERE.parent/"Cuda/rollout.py",HERE.parent/"Capacity/capacity.py")})
    legacy_seal=seal.copy()
    exe=online_pool.EXE if online else NATIVE
    fixed_path=online_pool.FIXED if online else BANK
    fixed_bytes=fixed_path.read_bytes()
    if online:
        fixed_sha=hashlib.sha256(fixed_bytes).hexdigest()
        audit=read(online_pool.OUT/"fixed-audit.json")
        if audit["bank"]!=fixed_sha or audit["native"]!=prior.digest(exe) or audit["old_bank"]!=seal["bank"]:
            raise ValueError("expanded bank audit mismatch")
        seal=dict(seal,version="rep4a.1/1",bank=fixed_sha,native=audit["native"],
                  online_sampler=hashlib.sha256((HERE/"online_pool.py").read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    roots=json.loads(gzip.decompress(fixed_bytes))["roots"]
    pool_rng=random.Random(418019)
    rng,choose=random.Random(301051),random.Random(99317)
    state=dict(total=0,update=0,seed=START,elapsed=0.,window=dict(selected=0,executed=0),
        bad=0,stop=None,best=None,best_update=None,first_win=None,evals=[],avg=dict(A=120.,B=65.,C=20.))
    source=args.start
    if cp_path.exists() and (source is None or source.resolve()!=cp_path):
        raise FileExistsError("resume explicitly from this directory's latest.pt")
    if args.fork and (source is None or cp_path.exists() or list(out.glob("dev-*.json"))):
        raise ValueError("--fork requires a source checkpoint and a fresh destination")
    if not args.fork and source and source.resolve()!=cp_path:
        raise ValueError("use --fork to start a separate run from a saved checkpoint")
    if source:
        if args.migrate_4a and prior.digest(source)!=online_pool.SOURCE:
            raise ValueError("only the frozen REP-4A B/best may be migrated")
        cp=torch.load(source,map_location="cpu",weights_only=False)
        variable={"rollout","minibatch","microbatch","eval_every"} if args.fork else set()
        expected=before_ordered_pool(legacy_seal) if args.migrate_4a else seal
        if args.migrate_replay:
            expected=before_ordered_pool(seal)
            variable=set()
        if online and not args.migrate_replay:
            variable={"eval_every"} if args.fork and not args.migrate_4a else set()
        if (set(cp["seal"])!=set(expected) or any(cp["seal"][k]!=v for k,v in expected.items() if k not in variable)
                or cp["bank"]!=(BANK.read_bytes() if args.migrate_4a else fixed_bytes)):
            raise ValueError("checkpoint contract or root bank mismatch")
        state=cp["state"]
        if state["stop"]:
            raise RuntimeError(state["stop"])
        net.load_state_dict(cp["model"])
        opt.load_state_dict(cp["optimizer"])
        torch.set_rng_state(cp["cpu_rng"])
        torch.cuda.set_rng_state(cp["cuda_rng"])
        rng.setstate(cp["rng"])
        choose.setstate(cp["choose"])
        if online:
            if args.migrate_4a:
                assert state["total"]==147456 and state["update"]==36
                state["online_roots"]=[]
            else:
                pool_rng.setstate(cp["pool_rng"])
                online_pool.validate(state["online_roots"])
            online_pool.check_restore(cp,net,opt,rng,choose,pool_rng,state,out,args.migrate_4a)
    if (args.target-state["total"])<0 or (args.target-state["total"])%count:
        raise ValueError("target minus starting effective decisions must be a multiple of rollout")
    if args.fork:
        parent=dict(sha256=prior.digest(source),total=state["total"],update=state["update"],
                    elapsed=state["elapsed"],scale=cp["seal"],first_win=state["first_win"])
        # The fork gets its own best and elapsed-time origin. Preserve safety history,
        # RNGs and Adam. Re-observing an already evaluated boundary is not a new strike.
        previous=state["evals"][-1] if state["evals"] else None
        if args.migrate_replay:
            state.update(parent=parent,elapsed=0.)
            if state["best_update"] is not None:
                best=next(e for e in state["evals"] if e["update"]==state["best_update"])
                best_file=source if best["update"]==state["update"] else source.parent/"best.pt"
                best_cp=torch.load(best_file,map_location="cpu",weights_only=False)
                if best_cp["weights"]!=best["weights"] or best_cp["state"]["update"]!=best["update"]:
                    raise ValueError("historical best checkpoint mismatch")
                alias(best_file,out/"best.pt")
        else:
            state.update(parent=parent,elapsed=0.,evals=[],best=None,best_update=None)
        save(out/"parent.json",parent)
        if state["first_win"]:
            proof=source.parent/"first-natural-A"
            if prior.digest(proof/"capacity.bin")!=state["first_win"]["weights"]:
                raise RuntimeError("parent first-win proof mismatch")
            shutil.copytree(proof,out/proof.name)
    base=state["elapsed"]
    marker=out/"timing.json"
    if source and source.resolve()==cp_path and marker.exists():
        previous=read(marker)
        if previous["update"]==state["update"]:
            base=max(base,previous["elapsed"])
    def wall():
        return base+perf_counter()-started
    export(net,shadow,out,db)
    frozen=prior.digest(out/"capacity.bin")
    if source:
        if frozen!=cp["weights"]:
            raise RuntimeError("restored native weight hash differs")
        save(out/("restore-"+str(state["update"])+".json"),dict(update=state["update"],effective=state["total"],
            source_sha256=prior.digest(source),weights=frozen,adam_tensors=len(opt.state),seed=state["seed"],
            cpu_rng_equal=torch.equal(torch.get_rng_state(),cp["cpu_rng"]),
            cuda_rng_equal=torch.equal(torch.cuda.get_rng_state(),cp["cuda_rng"])))
    eligible={"C":roots,"B":[r for r in roots if r["act"]>=2 or r["boss"]]}
    workers=Workers(exe,EXP.parent,out,nworker)
    def sync_aliases():
        idx=state["update"]
        if idx==state["best_update"]:
            alias(cp_path,out/"best.pt")
        if state["evals"] and state["evals"][-1]["update"]==idx:
            alias(cp_path,out/f"decisions-{state['total']}.pt")
    def checkpoint():
        state["elapsed"]=wall()
        prior.atomic(cp_path,dict(seal=seal,state=state,model=net.state_dict(),optimizer=opt.state_dict(),
            cpu_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state(),rng=rng.getstate(),
            choose=choose.getstate(),bank=fixed_bytes,**({"pool_rng":pool_rng.getstate()} if online else {}),weights=prior.digest(out/"capacity.bin")))
        sync_aliases()
        save(marker,dict(update=state["update"],elapsed=wall()))
    def evaluate(repeated=False):
        begin=perf_counter()
        with bounded_workers(workers,args.wall_seconds-wall()):
            dev=develop(workers)
        if repeated:
            for key in ("status","reach","episodes","mean_floor"):
                if dev[key]!=previous[key]:
                    raise RuntimeError("restored development replay differs")
            state["best"]=[dev["wins"],dev["reach"][2],dev["reach"][1],dev["mean_floor"]]
            state["best_update"]=state["update"]
            dev.update(window=state["window"].copy(),nonreal=previous["nonreal"])
        else:
            assess(state,dev)
        dev.update(update=state["update"],effective=state["total"],wall_s=wall(),eval_s=perf_counter()-begin,
                   weights=prior.digest(out/"capacity.bin"))
        state["evals"].append(dev)
        save(out/f"dev-{state['total']}.json",dev)
    budget_stop=False
    try:
        workers.publish()
        if source and cp_path.exists():
            sync_aliases()
        if not state["evals"]:
            evaluate(repeated=bool(args.fork and previous and previous["update"]==state["update"]))
            checkpoint()
        elif args.migrate_replay:
            checkpoint()
        while state["total"]<args.target and not state["stop"] and wall()<args.wall_seconds and not (out/"STOP_AFTER_UPDATE").exists():
            tick=perf_counter()
            total=state["total"]
            before,after=quotas(total),quotas(total+count)
            goal={t:after[t]-before[t] for t in "ABC"}
            pools={t:[] for t in "ABC"}
            attempts=Counter()
            episodes=[]
            prefix_steps=0
            if online:
                draws=online_pool.Draws(eligible,state["online_roots"],pool_rng)
                behavior=prior.digest(out/"capacity.bin")
                additions=[]
                replay_us=0
            cap={t:max(4,math.ceil(x*count/768)) for t,x in zip("ABC",(32,42,80))}
            while any(len(pools[t])<goal[t] for t in "ABC"):
                jobs=[]
                for t in "ABC":
                    missing=goal[t]-len(pools[t])
                    if missing<=0:
                        continue
                    num=min(cap[t]-attempts[t],max(1,math.ceil(missing/state["avg"][t])))
                    if num<=0:
                        raise RuntimeError(f"bounded quota exhausted {t} {attempts} {list(map(len,pools.values()))}")
                    for _ in range(num):
                        if t=="A":
                            root=dict(seed=state["seed"])
                            state["seed"]+=1
                            if online:
                                root["record_roots"]=True
                        else:
                            root=(dict(draws.pick(t),measure_prefix=True) if online else rng.choice(eligible[t]))
                            prefix_steps+=len(root["prefix"])
                        jobs.append(dict(**root,task=t,rng=rng.getrandbits(63),sample=True,reward=REWARD))
                    attempts[t]+=num
                rng.shuffle(jobs)
                with bounded_workers(workers,args.wall_seconds-wall()):
                    rows,shards=run_jobs(workers,jobs)
                    parts=admitted(shards,mask)
                    for t in "ABC":
                        pools[t].extend(parts[t])
                    episodes.extend(rows)
                    if online:
                        # A combat lacking public encounter metadata cannot pass physical replay.
                        additions.extend(r for r in online_pool.harvest(rows,behavior) if r["enc"]!="unknown")
                        replay_us+=sum(r.get("replay_us",0) for r in rows)
                    if state["first_win"] is None:
                        winner=next((r for r in rows if r["task"]=="A" and r["status"]=="Victory"),None)
                        if winner:
                            first_win(winner,jobs,workers,out,state)
            selected=[d for t in "ABC" for d in choose.sample(pools[t],goal[t])]
            for t in "ABC":
                state["avg"][t]=max(5.,.65*state["avg"][t]+.35*len(pools[t])/attempts[t])
            collect_s=perf_counter()-tick
            if wall()>=args.wall_seconds:
                raise BudgetExpired
            diag=diagnostics(selected)
            metrics=update(net,opt,selected,mb,micro)
            export(net,shadow,out,db)
            workers.publish()
            state["total"]+=count
            state["update"]+=1
            exe=sum(r["steps"] for r in episodes)
            state["window"]["executed"]+=exe
            state["window"]["selected"]+=count
            if total//args.eval_every != state["total"]//args.eval_every or state["total"]==args.target:
                evaluate()
            record=dict(update=state["update"],total=state["total"],goal=goal,attempts=attempts,
                executed=exe,admitted={t:len(pools[t]) for t in "ABC"},effective=count,admission=count/max(1,exe),
                prefix_steps=prefix_steps,acts={t:Counter(d[10] for d in selected if d[9]==t) for t in "ABC"},
                statuses={t:Counter(r["status"] for r in episodes if r["task"]==t) for t in "ABC"},
                diagnostics=diag,ppo=metrics,collect_s=collect_s,wall_before_save=wall())
            if online:
                previous_ids={r["id"] for r in state["online_roots"]}
                state["online_roots"]=online_pool.retain(state["online_roots"],additions)
                record["curriculum"]=dict(starts=draws.report(),replay_worker_s=replay_us/1e6,
                    behavior=behavior,committed_before=len(previous_ids),new_entries=[
                        [r["id"],r["act"],r["boss"],r["prefix_len"]] for r in additions if r["id"] not in previous_ids],
                    retained=Counter(r["act"] for r in state["online_roots"]))
            path=out/f"update-{state['update']:06d}.json"
            save(path,record)
            checkpoint()
            record.update(wall_s=wall(),update_s=perf_counter()-tick,checkpoint_s=wall()-record["wall_before_save"])
            save(path,record)
            if state["update"]%8==0:
                print(args.arm,state["update"],state["total"],round(wall(),2),flush=True)
            if args.interrupt_after==state["update"]:
                os._exit(75)
    except BudgetExpired:
        budget_stop=True
    except Exception as error:
        save(out/"fault.json",dict(error=repr(error),last_complete=read(marker) if marker.exists() else None))
        (out/"STOP_AFTER_UPDATE").touch()
        raise
    finally:
        for p in workers.processes:
            if p.poll() is None:
                p.stdin.close()
        for p in workers.processes:
            p.wait()
    save(out/"endpoint.json",dict(last_commit=read(marker) if marker.exists() else None,wall_s=wall(),
        reason=state["stop"] or ("budget" if budget_stop or wall()>=args.wall_seconds else
        "operator stop" if (out/"STOP_AFTER_UPDATE").exists() else "target")))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("arm",choices=PRESETS)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--start",type=Path)
    p.add_argument("--online-pool",action="store_true",help="REP-4A.1 B curriculum")
    p.add_argument("--migrate-4a",action="store_true",help="allow-list migration from frozen REP-4A B/best")
    p.add_argument("--migrate-replay",action="store_true",help="fork the frozen pre-ordered-pooling contract, retaining evaluation and safety history")
    p.add_argument("--fork",action="store_true",help="start a separate timed run, retaining Adam, RNG and safety state; records changes in scale and evaluation cadence")
    p.add_argument("--wall-seconds",type=float,required=True,help="cumulative elapsed budget including restored training time")
    p.add_argument("--target",type=int,default=196608)
    p.add_argument("--eval-every",type=int,default=49152)
    for name in ("rollout","minibatch","microbatch","workers","interrupt-after"):
        p.add_argument("--"+name,type=int)
    args=p.parse_args()
    if args.wall_seconds<=0 or args.eval_every<1 or args.target<1:
        p.error("positive budget, evaluation interval and target required")
    if any(args.out.resolve().is_relative_to(p) for p in (RESULT,online_pool.OUT)):
        p.error("choose a working directory outside the archived experiment")
    args.out.mkdir(exist_ok=True,parents=True)
    with (args.out/"writer.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        train(args)

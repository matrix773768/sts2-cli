"""Bounded synchronous REP-3D trials. Every iteration exports the next policy."""
import argparse
import ctypes
import hashlib
import json
import random
import subprocess
import time
from pathlib import Path

import numpy as np
import torch

from smoke import EXE, FORMS, WORK, EXP, prior, batch, model
from performance import Memory

OUT = EXP.parent / "m1-rep-3d"
SCRATCH = WORK.parent / "rep3d-build"
clock = time.perf_counter


def collect(directory, jobs, executable, static):
    prior.save(directory / "jobs.json", jobs)
    t = clock()
    subprocess.run([executable, "collect", EXP.parent, directory], check=True)
    native = clock() - t
    rows = json.loads((directory / "episodes.json").read_bytes())
    data = prior.episodes(directory, rows, static)
    return rows, data, native


def peak(handle=-1):
    mem = Memory()
    mem.cb = ctypes.sizeof(mem)
    assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(handle), ctypes.byref(mem), mem.cb)
    return mem.peak


def trial(args):
    masks = prior.cores()
    if not 1 <= args.threads <= len(masks) or not 0 <= getattr(args,"workers",0) <= args.threads:
        raise ValueError("requested more workers or threads than allocated cores")
    mask = sum(masks[:args.threads])
    prior.pin(mask)
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    db = json.loads((WORK / "dataset.json").read_bytes())
    static = np.array([r[1] for r in db["rows"]])
    del db["records"]
    directory = SCRATCH / args.label
    directory.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(exist_ok=True)
    net = model(args.mode, db)
    opt = torch.optim.Adam(net.parameters(), lr=.002)
    rng, chooser = random.Random(301051), random.Random(99317)
    seed = 90100000
    completed=0
    sources = {name: Path(__file__).with_name(file) for name,file in (
        ("input","inputs.py"),("learner","learner.py"),("packed","packed.py"),("policy","capacity.py"))}
    sources["ppo"] = prior.HERE/"ppo.py"
    seal = dict(exe=prior.digest(args.exe),base=db["key"],relations=db["graph_key"],
                mode=args.mode,micro=args.micro,unique_bags=getattr(args,"unique_bags",False),
                reward="rep3c",count=768)
    hashes = {k:hashlib.sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
              for k,path in sources.items()}
    legacy_seal = dict(seal, **{k:prior.digest(path) for k,path in sources.items()})
    seal.update(hashes)
    if getattr(args,"resume",False):
        cp=torch.load(directory/"latest.pt",weights_only=False,map_location="cpu")
        if cp["seal"] not in (seal,legacy_seal):raise ValueError("checkpoint contract mismatch")
        net.load_state_dict(cp["model"])
        opt.load_state_dict(cp["optimizer"])
        rng.setstate(cp["rng"]);chooser.setstate(cp["chooser"]);torch.set_rng_state(cp["torch"])
        seed,completed=cp["next_seed"],cp["completed"]
    net.export(directory, db)
    if completed:assert prior.digest(directory/"capacity.bin")==cp["weights"]
    result = dict(mode=args.mode, threads=args.threads, affinity=mask, performance_cores=masks,
                  torch=torch.__version__, cuda=torch.cuda.is_available(), updates=[])
    if completed:
        result=cp["ledger"]
        saved=OUT/(args.label+".json")
        if saved.exists():
            try:
                previous=json.loads(saved.read_bytes())["updates"]
            except (ValueError,KeyError):
                previous=[]
            if (len(previous)>=completed and previous[completed-1]["weights"]==cp["weights"]
                    and "checkpoint" in previous[completed-1]):
                result["updates"][-1]["checkpoint"]=previous[completed-1]["checkpoint"]
        assert len(result["updates"])==completed
        result["resumed_after"]=completed
    result.update(workers=getattr(args,"workers",0),micro=args.micro,unique_bags=getattr(args,"unique_bags",False))
    workers=None
    if getattr(args,"workers",0):
        from workers import Workers
        workers=Workers(args.exe,EXP.parent,directory,args.workers)
    for step in range(completed,args.updates):
        start = clock()
        if workers: workers.publish()
        rows, pool, native = [], [], 0.
        rollout_bytes=0
        while len(pool) < 768:
            count = max(2, min(12, (768-len(pool)+99)//100))
            jobs = [dict(seed=seed+i, rng=rng.getrandbits(63), sample=True) for i in range(count)]
            seed += count
            if workers:
                t=clock()
                shards=workers.collect(jobs)
                native+=clock()-t
                for d in shards:
                    episodes=json.loads((d/"episodes.json").read_bytes())
                    rollout_bytes+=(d/"rollout.bin").stat().st_size
                    rows.extend(episodes)
                    pool.extend(prior.episodes(d,episodes,static))
            else:
                episodes, data, elapsed = collect(directory, jobs, args.exe, static)
                rollout_bytes+=(directory/"rollout.bin").stat().st_size
                rows.extend(episodes)
                pool.extend(data)
                native += elapsed
        train = chooser.sample(pool, 768)
        t1 = clock()
        if args.fixed and step==0:
            import pickle
            with (directory / "fixed.pkl").open("wb") as f:
                pickle.dump((train, torch.get_rng_state()), f, protocol=5)
            start += clock()-t1
            t1 = clock()
        if args.micro:
            from learner import update
            metrics = update(net,opt,train,args.micro,unique_bags=getattr(args,"unique_bags",False))
        else:
            from unittest.mock import patch
            with patch.object(prior, "collate", lambda records, _: batch(records,args.mode,FORMS)):
                metrics = prior.update(net,opt,train,args.mode)
        t2 = clock()
        net.export(directory,db)
        end = clock()
        digest=prior.digest(directory/"capacity.bin")
        entry=dict(wall=end-start,native=native,collection=t1-start,rollout_bytes=rollout_bytes,
                   learner=t2-t1, export=end-t2, peak=peak(), admitted=len(pool),
                   worker_peak_bytes=[peak(int(p._handle)) for p in workers.processes] if workers else [],
                   attempted=sum(r["steps"] for r in rows),valid=sum(r["valid"] for r in rows),
                   episodes=len(rows),weights=digest,metrics=metrics)
        result["updates"].append(entry)
        ck=clock()
        prior.atomic(directory/"latest.pt",dict(model=net.state_dict(),optimizer=opt.state_dict(),
                   torch=torch.get_rng_state(),rng=rng.getstate(),chooser=chooser.getstate(),
                   next_seed=seed,completed=step+1,seal=seal,weights=digest,ledger=result))
        entry["checkpoint"]=clock()-ck
        print(args.label,step,round(end-start,3),flush=True)
        prior.save(OUT/(args.label+".json"),result)

    if workers:workers.close()
    eval_start=clock()
    prior.save(directory/"jobs.json",[dict(seed=s,rng=s,sample=False) for s in prior.EVAL_SEEDS])
    subprocess.run([args.exe,"collect",EXP.parent,directory],check=True)
    result["evaluation_32_s"]=clock()-eval_start
    result["evaluation"]=prior.summarize(json.loads((directory/"episodes.json").read_bytes()))
    prior.save(OUT/(args.label+".json"),result)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("label")
    p.add_argument("mode", choices=["A2","B2","C+2"])
    p.add_argument("--threads", type=int, default=1)
    p.add_argument("--workers",type=int,default=0)
    p.add_argument("--micro", type=int, default=0)
    p.add_argument("--updates", type=int, default=3)
    p.add_argument("--exe", type=Path, default=EXE)
    p.add_argument("--unique-bags",action="store_true")
    p.add_argument("--resume",action="store_true")
    p.add_argument("--fixed", action="store_true")
    trial(p.parse_args())

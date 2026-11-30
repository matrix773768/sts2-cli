"""Bounded hybrid on-policy training with ordered native shards and a CUDA learner."""
import argparse
import copy
import hashlib
import json
import random
import subprocess
from time import perf_counter as clock

import numpy as np
import torch
from paths import HERE, ROOT, OUT, WORK, EXP, NATIVE, FORMS, prior, peak
from workers import Workers
from learner_gpu import network, update
from telemetry import Monitor
from verify_gpu import configure


@torch.no_grad()
def export(net,shadow,directory,db):
    t=clock()
    flat=torch.nn.utils.parameters_to_vector(net.parameters()).cpu()
    torch.nn.utils.vector_to_parameters(flat,shadow.parameters())
    copy_s=clock()-t
    shadow.export(directory,db)
    return copy_s,clock()-t-copy_s


def traces(directory,seed,rng):
    clone=random.Random()
    clone.setstate(rng.getstate())
    jobs=[dict(seed=91300000,rng=91300000,sample=False),
          dict(seed=seed,rng=clone.getrandbits(63),sample=True)]
    prior.save(directory/"jobs.json",jobs)
    subprocess.run([NATIVE,"collect",EXP.parent,directory],check=True)
    return [prior.digest(directory/k) for k in ("episodes.json","rollout.bin")]


def main(args):
    configure()
    db=json.loads((WORK/"dataset.json").read_bytes())
    del db["records"]
    mask=np.asarray([r[1] for r in db["rows"]])
    directory=ROOT/args.label
    directory.mkdir(parents=True,exist_ok=True)
    cp_path=directory/"latest.pt"
    if cp_path.exists() and not args.resume:raise FileExistsError(f"choose a fresh label or --resume: {directory}")
    net=network(args.mode,db,"cuda")
    shadow=copy.deepcopy(net).cpu()
    opt=torch.optim.Adam(net.parameters(),lr=.002)
    rng,chooser=random.Random(301051),random.Random(99317)
    seed=90100000
    seal=dict(mode=args.mode,count=args.count,minibatch=args.mb,micro=args.micro,precision=args.precision,
              epochs=2,reward="rep3c",torch=str(torch.__version__),native=prior.digest(NATIVE),
              base=db["key"],graph=db["graph_key"],source={p.name:hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
              for p in (HERE/"learner_gpu.py",HERE/"rollout.py",HERE/"hybrid.py",HERE.parent/"Capacity/capacity.py")})
    result=dict(seal=seal,workers=args.workers,rows=[],telemetry=[],
                telemetry_columns=["s","system_cpu_pct","gpu_pct","gpu_MiB","W","limit_W","C","sm_MHz","mem_MHz"])
    if args.resume:
        cp=torch.load(cp_path,weights_only=False,map_location="cpu")
        if seal!=cp["seal"]:raise ValueError("policy or optimizer contract differs from checkpoint")
        net.load_state_dict(cp["net"])
        opt.load_state_dict(cp["opt"])
        seed=cp["seed"]
        rng.setstate(cp["rng"]);chooser.setstate(cp["chooser"])
        torch.set_rng_state(cp["torch"]);torch.cuda.set_rng_state(cp["cuda"])
        saved=json.loads((OUT/(args.label+".json")).read_bytes()) if (OUT/(args.label+".json")).exists() else {}
        result=cp["result"]
        if [r["weights"] for r in saved.get("rows",[])]==[r["weights"] for r in result["rows"]]:result=saved
    export(net,shadow,directory,db)
    if args.resume:
        assert prior.digest(directory/"capacity.bin")==result["rows"][-1]["weights"]
        if "restart_trace" in result:
            assert traces(directory,seed,rng)==result["restart_trace"]
        result["restored_at"]=len(result["rows"])
    workers=Workers(NATIVE,EXP.parent,directory,args.workers)
    try:
        with Monitor() as monitor:
            for step in range(len(result["rows"]),args.updates):
                t=clock()
                workers.publish()
                publish=clock()-t
                pool=[];runs=[];native_s=0.
                while len(pool)<args.count:
                    n=max(2,min(12 if args.count==768 else 64,(args.count-len(pool)+99)//100))
                    jobs=[dict(seed=seed+i,rng=rng.getrandbits(63),sample=True) for i in range(n)]
                    seed+=n
                    tick=clock()
                    shards=workers.collect(jobs)
                    native_s+=clock()-tick
                    for d in shards:
                        rows=json.loads((d/"episodes.json").read_bytes())
                        pool.extend(prior.episodes(d,rows,mask))
                        runs.extend(rows)
                train=chooser.sample(pool,args.count)
                collected=clock()
                metrics=update(net,opt,train,args.micro,args.mb,args.precision,not args.stream,args.pin)
                d2h,encode=export(net,shadow,directory,db)
                end=clock()
                row=dict(update=step+1,wall=end-t,collect=collected-t,publish=publish,native=native_s,
                         d2h=d2h,export=encode,admitted=len(pool),attempted=sum(r["steps"] for r in runs),
                         effective=len(train),metrics=metrics,weights=prior.digest(directory/"capacity.bin"),
                         host_peak_bytes=peak(),worker_peak_bytes=[peak(int(p._handle)) for p in workers.processes],
                         monitor_session=1 if args.resume else 0,monitor_start=t-monitor.start,monitor_end=end-monitor.start)
                result["rows"].append(row)
                ck=clock()
                prior.atomic(cp_path,dict(net=net.state_dict(),opt=opt.state_dict(),seed=seed,rng=rng.getstate(),
                    chooser=chooser.getstate(),torch=torch.get_rng_state(),cuda=torch.cuda.get_rng_state(),seal=seal,result=result))
                row["checkpoint_s"]=clock()-ck
                prior.save(OUT/(args.label+".json"),result)
                print(args.label,step+1,round(end-t,3),flush=True)
        result["telemetry"].append(monitor.rows)
    finally:
        workers.close()
    if args.proof:result["restart_trace"]=traces(directory,seed,rng)
    t=clock()
    prior.save(directory/"jobs.json",[dict(seed=s,rng=s,sample=False) for s in prior.EVAL_SEEDS])
    subprocess.run([NATIVE,"collect",EXP.parent,directory],check=True)
    result["evaluation_32_s"]=clock()-t
    result["evaluation"]=prior.summarize(json.loads((directory/"episodes.json").read_bytes()))
    prior.save(OUT/(args.label+".json"),result)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("label");p.add_argument("mode",choices=("A2","B2","C+2"))
    p.add_argument("--count",type=int,default=768);p.add_argument("--mb",type=int,default=384)
    p.add_argument("--micro",type=int,default=384);p.add_argument("--workers",type=int,default=4)
    p.add_argument("--precision",choices=("fp32","bf16","tf32"),default="fp32")
    p.add_argument("--updates",type=int,default=3);p.add_argument("--resume",action="store_true")
    p.add_argument("--proof",action="store_true");p.add_argument("--stream",action="store_true");p.add_argument("--pin",action="store_true")
    args=p.parse_args()
    if not 1<=args.workers<=8 or not 1<=args.micro<=args.mb<=args.count or args.updates<1:p.error("invalid dimensions")
    main(args)

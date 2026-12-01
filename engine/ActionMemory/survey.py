"""Disposable on-policy cost trials. No resulting learner state is published or checkpointed."""
import argparse
import copy
import gc
import importlib.util
import inspect
import random
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from deploy import *
from collect import collect,online_pool
from learning import prior,Rollout,update
spec=importlib.util.spec_from_file_location("rep6_learner",HERE/"train.py")
trainer=importlib.util.module_from_spec(spec);spec.loader.exec_module(trainer)
CLOCK=time.perf_counter

def with_minibatch(mb):
    # Only the minibatch literal changes. Compare the entire underlying function first.
    source=inspect.getsource(update)
    assert source.count(".split(768)")==1
    ns=dict(update.__globals__)
    exec(compile(source.replace(".split(768)",f".split({mb})"),"<rep6-isolated-minibatch>","exec"),ns)
    return ns["update"]

def batch_latencies(heads,batch):
    records=[r[1] for r in batch]; report=[]
    torch.cuda.synchronize();t=CLOCK()
    corpus=Rollout(records,"B2","cuda",True,False)
    torch.cuda.synchronize();pack=CLOCK()-t
    group=torch.tensor([2 if r[9]=="C" else int(r[0][0]!=prior.COMBAT) for r in batch],device="cuda")
    heads.net.eval()
    with torch.no_grad():
        for n in (1,8,32,128,384,768):
            ids=torch.arange(n)
            for _ in range(2):heads.forward(corpus.select(ids),group[ids],1.5)
            times=[]
            for _ in range(5):
                torch.cuda.synchronize();t=CLOCK();d=corpus.select(ids);torch.cuda.synchronize();mid=CLOCK()
                heads.forward(d,group[ids],1.5);torch.cuda.synchronize();end=CLOCK()
                times.append([mid-t,end-mid])
            sel,forward=np.median(times,axis=0)
            report.append(dict(n=n,select_s=sel,forward_s=forward,states_s=n/(sel+forward)))
    # Ordered bucketing changes the compute shape, not model predictions here.
    ids=torch.arange(min(768,len(records)))
    by_size=ids[np.argsort([records[i].n for i in ids],kind="stable")]
    def evaluate(order):
        result={};torch.cuda.synchronize();t=CLOCK()
        with torch.no_grad():
            for sub in order.split(96):
                d=corpus.select(sub);logits,lp,v,_=heads.forward(d,group[sub],1.5)
                for i,value in zip(sub.tolist(),v.cpu().tolist()):result[i]=value
        torch.cuda.synchronize()
        return result,CLOCK()-t
    base,t0=evaluate(ids); sorted_values,t1=evaluate(by_size)
    diff=np.abs(np.array([base[k] for k in base])-np.array([sorted_values[k] for k in base])).max()
    assert diff<4e-5
    d=corpus.select(ids);g=group[ids]
    def pass_once():
        heads.net.zero_grad(set_to_none=True)
        l,p,v,_=heads.forward(d,g,1.5)
        (l.mean()+v.square().mean()+heads.future.square().mean()).backward()
    with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU,torch.profiler.ProfilerActivity.CUDA]) as prof:
        pass_once();torch.cuda.synchronize()
    events=prof.key_averages()
    def event(e):return dict(name=e.key,calls=e.count,cpu_self_us=e.self_cpu_time_total,
                               device_self_us=getattr(e,"self_device_time_total",0.))
    torch.cuda.synchronize();t=CLOCK()
    for _ in range(5):pass_once()
    torch.cuda.synchronize();fb=(CLOCK()-t)/5
    selected=sorted([event(e) for e in events if e.key.startswith(("aten::","cuda"))],key=lambda e:-e["device_self_us"])
    return dict(pack_s=pack,batches=report,forward_backward_768_s=fb,bucketing=dict(plain_s=t0,sorted_s=t1,value_error=diff),
                cuda_ops=selected[:18],cpu_ops=sorted(selected,key=lambda e:-e["cpu_self_us"])[:18],
                host_sync=[e for e in selected if "ynchronize" in e["name"]],triton_available=importlib.util.find_spec("triton") is not None)

def publish_fresh(cp,arm,dest,num):
    db,heads,opt,ema,sd=trainer.learner(arm,cp)
    export(heads.net,db,dest,arm)
    w=Workers(EXE,EXP.parent,dest,num)
    t=CLOCK();w.publish();elapsed=CLOCK()-t
    mask=np.array([r[1] for r in db["rows"]])
    return db,heads,opt,ema,sd,w,mask,elapsed

def sample(cp,w,fixed,mask,n):
    state=copy.deepcopy(cp["state"])
    rng=random.Random();rng.setstate(cp["rng"])
    return collect(w,state,fixed,rng,mask,n)

def run_trial(arm,n,mb,profiles=False,overlap=False):
    import gzip
    cp=torch.load(ENGINEERING/arm/"latest.pt",map_location="cpu",weights_only=False)
    dest=WORK/"survey"/f"{arm}-{n}-{mb}"
    dest.mkdir(parents=True,exist_ok=True)
    fixed=json.loads(gzip.decompress(online_pool.FIXED.read_bytes()))["roots"]
    db,heads,opt,ema,sd,w,mask,startup=publish_fresh(cp,arm,dest,4)
    torch.cuda.reset_peak_memory_stats()
    try:
        t=CLOCK();batch,rec=sample(cp,w,fixed,mask,n);collection=CLOCK()-t
        wall=dict(collect=collection,roots=rec["root_seconds"],workers=rec["worker_seconds"],
                  prefix_cpu=rec["prefix_cpu_s"],other_collect=collection-rec["worker_seconds"]-rec["root_seconds"])
        torch.set_rng_state(cp["cpu_rng"]);torch.cuda.set_rng_state(cp["cuda_rng"])
        # Time the real Adam steps with CUDA events without an extra per-step synchronization.
        events=[]
        def pre(*args):
            e=torch.cuda.Event(enable_timing=True);e.record();events.append([e])
        def post(*args):
            e=torch.cuda.Event(enable_timing=True);e.record();events[-1].append(e)
        h1=opt.register_step_pre_hook(pre);h2=opt.register_step_post_hook(post)
        t=CLOCK()
        ppo=with_minibatch(mb)(heads,opt,batch,sd,1.5)
        torch.cuda.synchronize();wall["learn"]=CLOCK()-t
        h1.remove();h2.remove()
        wall["adam_device"]=sum(a.elapsed_time(b) for a,b in events)/1000
        t=CLOCK()
        with torch.no_grad():
            for k,p in heads.net.named_parameters():ema[k].lerp_(p,.02)
        export(heads.net,db,dest,arm);w.publish()
        wall["ema_export_publish"]=CLOCK()-t
        # Measure a genuine full checkpoint write outside the recoverable experiment directories.
        t=CLOCK();torch.save(dict(model=heads.net.state_dict(),optimizer=opt.state_dict(),ema=ema,state=cp["state"],
                            sd=sd,rng=cp["rng"],cpu_rng=cp["cpu_rng"],cuda_rng=cp["cuda_rng"],rep6=cp["rep6"]),dest/"disposable-timing.pt")
        wall["storage"]=CLOCK()-t
        total=sum(wall[k] for k in ("collect","learn","ema_export_publish","storage"))
        row=dict(arm=arm,n=n,mb=mb,wall=wall,total=total,rate=n/total,peak_bytes=torch.cuda.max_memory_allocated(),
            ppo=ppo,raw=rec["executed"],prefix_steps=rec["prefix_steps"],startup_publish=startup,
            quota_attempts=rec["attempts"],snapshot=file_hash(ENGINEERING/arm/"latest.pt"))
        if profiles:
            try:row["layout"]=batch_latencies(heads,batch[:4096])
            except Exception as e:row["layout_error"]=repr(e)
            try:
                from layout import probe
                row["packing"]=probe(heads,batch[:4096])
            except Exception as e:row["packing_error"]=repr(e)
            # Independent runs of the SAME native frozen policy at each worker count.
            worker_scale={}
            for count in (1,4,8,12):
                path=dest/f"cpus-{count}";path.mkdir(exist_ok=True)
                for name in ("capacity.json","capacity.bin"):shutil.copyfile(dest/name,path/name)
                ws=Workers(EXE,EXP.parent,path,count)
                try:
                    ws.publish();t=CLOCK()
                    rows=evaluate(ws,range(827301000,827301128),True,True,1.5)
                    elapsed=CLOCK()-t
                    worker_scale[count]=dict(s=elapsed,steps=sum(r["steps"] for r in rows),hashes=[r["actions_hash"] for r in rows])
                finally:ws.close()
            assert all(v["hashes"]==worker_scale[1]["hashes"] for v in worker_scale.values())
            for v in worker_scale.values():del v["hashes"]
            row["native_workers"]=worker_scale
            prof=Workers(EXE.with_name("rep6prof.exe"),EXP.parent,dest,4)
            try:
                prof.publish()
                jobs=[dict(task="A",seed=s,rng=s,sample=True,prune=True,temperature=1.5,eval=True)
                      for s in range(827301000,827301128)]
                logs,_=run_jobs(prof,jobs)
                assert [r["actions_hash"] for r in logs]==[r["actions_hash"] for r in rows]
                row["native_profile"]=dict(total_steps=sum(r["steps"] for r in logs),
                    seconds=(1e-9*np.sum([r["profile_ns"] for r in logs],axis=0)).tolist())
            finally:prof.close()
        if overlap:
            # Two independent copies. Both chunks were produced at the original snapshot.
            # Discard both updates. No cross-generation experience is admitted.
            db2,h2,o2,_,sd2=trainer.learner(arm,cp)
            export(h2.net,db2,dest,arm);w.publish()
            with ThreadPoolExecutor(1) as executor:
                t=CLOCK()
                fut=executor.submit(sample,cp,w,fixed,mask,4096)
                with_minibatch(768)(h2,o2,batch[:4096],sd2,1.5);torch.cuda.synchronize()
                learnt=CLOCK()-t
                b2,_=fut.result();total_overlap=CLOCK()-t
                assert len(b2)==4096
            row["overlap"]=dict(seconds=total_overlap,learner_elapsed=learnt,produced=4096,
                                 sequential=wall["collect"]+wall["learn"])
        return row
    finally:w.close()

def run():
    out=OUT/"survey.json"
    if out.exists():raise ValueError("existing survey ledger")
    assert read(OUT/"gate.json")["formal_updates"]==0
    start=CLOCK();report=dict(trials=[],started=time.time(),budget_seconds=1350)
    import profile_worker
    profile_worker.main()
    cases=[(a,n,mb) for n,mb in [(4096,768),(8192,1536),(16384,2048),(32768,2048)] for a in ("R0","R3")]
    cases += [(a,8192,768) for a in ("R0","R3")]
    for arm,n,mb in cases:
        if CLOCK()-start>1170:break
        print(arm,n,mb,flush=True)
        t=CLOCK()
        try:res=run_trial(arm,n,mb,n==4096,n==4096)
        except Exception as e:
            res=dict(arm=arm,n=n,mb=mb,error=repr(e))
            import traceback
            traceback.print_exc()
        report["trials"].append(res|dict(actual_trial_s=CLOCK()-t))
        report["elapsed_s"]=CLOCK()-start;save(out,report)
        gc.collect();torch.cuda.empty_cache()
    report["finished"]=time.time();save(out,report)
if __name__=="__main__":
    import sys
    if "--worker" in sys.argv:run()
    else:
        sys.path.insert(0,str(HERE.parent/"Curriculum"))
        from night import launch
        sys.exit(launch(argparse.Namespace(out=WORK/"survey",wall_seconds=1350),[],
                        [sys.executable,"-B",__file__,"--worker"]))

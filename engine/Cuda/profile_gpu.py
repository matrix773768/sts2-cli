"""Strict FP32 profiling and independent lower-precision update comparisons."""
from contextlib import ExitStack
from unittest.mock import patch
import json
import pickle

import torch
from paths import OUT, SCRATCH, prior
from learner_gpu import Timers, network, update
from capacity import base
from torch.nn import functional as F
from verify_gpu import configure, load_data, panel, compare_panel


def profile_update(mode):
    configure()
    db,records=load_data()
    with (SCRATCH/("fixture-"+mode)/"fixed.pkl").open("rb") as f:data,state=pickle.load(f)
    results={}
    ref=None
    for precision in ("fp32","bf16","tf32"):
        net=network(mode,db,"cuda")
        opt=torch.optim.Adam(net.parameters(),lr=.002)
        torch.set_rng_state(state)
        metrics=update(net,opt,data,384,384,precision)
        rows=panel(net,records,"cuda")
        if ref is None:ref=rows
        results[precision]=dict(metrics=metrics,post_vs_strict=compare_panel(ref,rows))
    prior.save(OUT/(mode+"-precision.json"),results)

    net=network(mode,db,"cuda")
    opt=torch.optim.Adam(net.parameters(),lr=.002)
    torch.set_rng_state(state)
    timers=Timers(torch.device("cuda"))
    def timed(name,fn):
        def call(*args,**kwargs):
            with timers.section(name):
                return fn(*args,**kwargs)
        return call
    with ExitStack() as stack:
        for obj,attr,name in [(F,"embedding_bag","embedding_bag"),(net,"static","identity_and_forms"),
                              (base,"aggregate","aggregation"),(net,"interact","mechanism_interaction"),
                              (base,"normalized","segmented_normalize"),(F,"linear","linear")]:
            stack.enter_context(patch.object(obj,attr,timed(name,getattr(obj,attr))))
        update(net,opt,data,384,384)
    prior.save(OUT/(mode+"-operator-events.json"),timers.seconds())

    net=network(mode,db,"cuda")
    opt=torch.optim.Adam(net.parameters(),lr=.002)
    torch.set_rng_state(state)
    with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU,
                                            torch.profiler.ProfilerActivity.CUDA]) as prof:
        update(net,opt,data,384,384)
    events={e.key:dict(count=e.count,self_gpu_us=e.self_device_time_total,
                       gpu_us=e.device_time_total,self_cpu_us=e.self_cpu_time_total) for e in prof.key_averages()}
    prior.save(OUT/(mode+"-operators.json"),events)


if __name__=="__main__":
    for mode in ("B2","C+2"):profile_update(mode)

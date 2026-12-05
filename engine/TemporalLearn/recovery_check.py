"""Audit the actual formal optimizer and sampler restart from persisted files."""
from time import sleep,time
from copy import deepcopy

import numpy as np
import torch

from study_paths import OUT, RAW, cutoff, read, save
from train_value import settings, load_point, optimizer, update
from checkpoints_v2 import initial, deploy
from encode_corpus import Cache
from sampling import Sampler

def run():
    while not (OUT/"training-end.json").exists():
        if time()+60>=cutoff("research_stop"):return
        sleep(5)
    settings()
    torch.set_num_threads(1)
    end=read(OUT/"training-end.json")
    step=end["step"];device=end["device"]
    cache=Cache()
    point=read(OUT/"points"/f"{step:05}.json")
    m=initial().to(device); opt=optimizer(m); sample=Sampler(cache)
    curve=load_point(cache,device,m,opt,sample,point)
    first=sample.next()
    recorded_steps={int(v["step"].item()) for v in opt.state.values()}
    assert recorded_steps=={step}
    track=deepcopy(sample.state())
    v,metrics=update(m,opt,cache,first,device,monitor=True)
    next_a=sample.next()
    u=initial().to(device);q=optimizer(u);r=Sampler(cache)
    load_point(cache,device,u,q,r,point)
    again=r.next()
    assert np.array_equal(first,again)
    v2,_=update(u,q,cache,again,device)
    assert abs(v-v2)<2e-4,(v,v2)
    maximum=0.
    for a,b in zip(m.parameters(),u.parameters(),strict=True):
        maximum=max(maximum,float((a.detach()-b.detach()).abs().max()))
    assert maximum<1e-6,maximum
    assert np.array_equal(next_a,r.next())
    cpu=deploy(point)
    with torch.inference_mode():
        ba,_=cache.batch(first)
        measured=cpu(ba)
        assert torch.isfinite(measured).all()
    save(OUT/"recovery.json",dict(formal_step=step, device=device, optimizer_steps=sorted(recorded_steps),
                                 exact_first_and_second_sample=True, max_single_update_parameter_diff=maximum,
                                 loss_replay_abs_diff=abs(v-v2), curve_entries=len(curve),
                                 cpu_scored_C=len(measured), temporary_updates_recorded=False))

if __name__=="__main__":run()

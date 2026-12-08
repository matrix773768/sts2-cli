"""Four matched mixed-experience arms using the CAPACITY-1 update and checkpoint driver."""
from argparse import ArgumentParser
from time import perf_counter,time

import numpy as np
import torch

from e_paths import ARMS,OUT,PILOT,RAW,SCHEDULE,WIDTH,cutoff,primary_archived,read,save,seal,sha
from e_cache import open_caches
from model import architecture as original_architecture
from optimize import observe,tensor_digest,rms,settings
from sampling import Sampler,same_root
from capacity_study import pilot_model as original_pilot_model
from data import pack,transfer
from study_paths import OLD,SEED
import training as driver


class MixedSampler(Sampler):
    """Same N4 stream for both Hard inventories, with the historical N4 counts."""
    def __init__(self,cache,seed=SEED):
        super().__init__(cache,seed)
        self.ordinary=cache.ordinary
        self.ord_rng=np.random.default_rng(22061206 if seed==SEED else 22061207)
        self.perm=self.ord_rng.permutation(len(self.ordinary))
        self.visits=np.zeros(len(self.ordinary),np.int32)
        self.cursor=0

    def next(self):
        world=set()
        group=[self.take((room,"G"),8,world) for room in (0,1)]
        hard=[self.take((room,"N"),28) for room in (0,1)]
        ordinary=[]
        while len(ordinary)<40:
            if self.cursor==len(self.perm):
                self.ord_rng.shuffle(self.perm)
                self.cursor=0
            n=min(40-len(ordinary),len(self.perm)-self.cursor)
            take=self.perm[self.cursor:self.cursor+n]
            self.visits[take]+=1
            ordinary.extend(self.ordinary[take])
            self.cursor+=n
        return np.concatenate(((np.concatenate(group)[:,None]+np.arange(4)).ravel(),*hard,ordinary))

    def state(self):
        return dict(hard=super().state(),ordinary=dict(permutation=self.perm,visits=self.visits,cursor=self.cursor,
                                                      rng=self.ord_rng.bit_generator.state))

    def restore(self,state):
        super().restore(state["hard"])
        ordinary=state["ordinary"]
        self.perm,self.visits,self.cursor=(ordinary[k] for k in ("permutation","visits","cursor"))
        self.ord_rng.bit_generator.state=ordinary["rng"]

    def coverage(self):
        result=super().coverage()
        result["ordinary"]=dict(eligible=len(self.ordinary),unique=int(np.count_nonzero(self.visits)),
                                seen=int(self.visits.sum()))
        return result


def loss(pred,target):
    err=target-pred
    groups=err[:64].reshape(16,4)
    hard,ordinary=err[64:120],err[120:]
    g,mean,center=same_root(groups)
    return .4*g+.35*hard.square().mean()+.25*ordinary.square().mean(),groups,mean,center,hard


def identity(arm, cache, count, role):
    return dict(study="REP-17-CAPACITY-1E",role=role,arm=arm,updates=count,cache=cache.identity,
                contract=sha(OUT/"training-freeze.json"),old_sha256=OLD)


def bind():
    driver.ARM_ORDER,driver.POINTS,driver.OUT,driver.RAW=ARMS,SCHEDULE,OUT,RAW
    driver.identity,driver.Sampler,driver.objective=identity,MixedSampler,loss
    driver.pilot_model=lambda arm:original_pilot_model(WIDTH[arm])
    driver.architecture=lambda arm:original_architecture(WIDTH[arm])
    driver.observe=lambda model,probe,arm:observe(model,probe,WIDTH[arm])
    observe_batch=driver.measure_panel

    def measured(model,opt,cache,arm,ids,n,probe,probe_target,starting):
        vals,wall,diag=observe_batch(model,opt,cache,arm,ids,n,probe,probe_target,starting)
        with torch.inference_mode():
            err=probe_target-model(*probe)
            diag.update(fixed_probe_Hard_N_RMSE=rms(err[64:120]),fixed_probe_Ordinary_N_RMSE=rms(err[120:]))
        return vals,wall,diag
    driver.measure_panel=measured


def phase_forecast():
    eta=0.
    for arm in ARMS:
        records=read(OUT/"curves"/f"{arm}.json")
        steps=records[-1]["step"]
        time_s=sum(k["block_s"] for k in records)
        eta+=(131072-steps)*time_s/steps
    target=131072 if time()+1.25*eta+20*60<cutoff("train_stop") else 65536
    seal(OUT/"dose-allocation.json",dict(target=target,elapsed_basis=8192,estimate_to_131072_remaining_s=eta,
          fixed_before_later_updates=True,criterion="1.25 times actual estimated remaining wall, with twenty minutes reserve"))
    return target


def run():
    settings()
    torch.cuda.manual_seed_all(SEED)
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")
    a,b,facts=open_caches()
    caches={"A":a,"B":b,"L":b}
    initial=read(PILOT/"fixed-menus.json")["deployment"]
    starts={key:initial[WIDTH[key]] for key in ARMS}
    stock={arm[0]:caches[arm[0]].identity for arm in ARMS}
    seal(OUT/"training-freeze.json",dict(parent=primary_archived(),initial=starts,dataset=stock,
         base_c=OLD,experiment_arms=list(ARMS),dose_range=[65536,131072],zero_momentum=True,
         hard_batch=[8,8,28,28],ordinary=40,mixed_weights=[.40,.35,.25],strength=3.,batch=160,
         optimizer=dict(lr=[.00035,.0001],lower_after=65536,decay=.01,clip=10,scale=64,AMP=False,TF32=False),
         allowed_source="TEMP-2B, newly verified old C O96 Hard, same TEMP-N4 ordinary",
         ordinary_rng=22061206,hard_rng=SEED))
    bind()
    validation=[]
    for cache in (a,b):
        sampler=MixedSampler(cache)
        trial=np.stack([sampler.next() for _ in range(32)])
        validation.append(dict(pool=cache.config,overall=tensor_digest(trial),ordinary=tensor_digest(trial[:,120:])))
    assert validation[0]["ordinary"]==validation[1]["ordinary"]
    seal(OUT/"sample-acceptance.json",dict(initial=validation,ordinary_identical=True))
    probes={k:transfer(pack(caches[k],MixedSampler(caches[k],seed=SEED+1).next()),"cuda") for k in stock}

    def block_digest(matrix):
        x=np.asarray(matrix)
        if x.ndim==2 and x.shape[1]==160:
            block_digest.ordinary=tensor_digest(x[:,120:])
        return tensor_digest(x)

    def tagged_seal(path,data):
        if path.parent.name=="batches":
            seal(path.parent/active_inventory/path.name,dict(data,ordinary_sha256=block_digest.ordinary))
            shared=path.parent/"ordinary"/path.name
            seal(shared,dict(start=data["start"],end=data["end"],sha256=block_digest.ordinary))
        else:
            seal(path,data)

    driver.tensor_digest,driver.seal=block_digest,tagged_seal
    allocation=OUT/"dose-allocation.json"
    target=read(allocation)["target"] if allocation.exists() else SCHEDULE[-1]
    for n in SCHEDULE[1:]:
        if n>target:
            break
        for arm in ARMS:
            if time()+15>=cutoff("train_stop"):
                save(OUT/"training-incomplete.json",dict(target=n,arm=arm,reason="training stop"))
                return
            active_inventory=arm[0]
            x,y=probes[active_inventory]
            driver.continue_arm(arm,n,caches[active_inventory],x,y)
        if not all(driver.point(arm,n).is_file() for arm in ARMS):
            save(OUT/"training-incomplete.json",dict(target=n,reason="training stop before common publication"))
            return
        seal(OUT/"common"/f"{n:06}.json",dict(step=n,arms=list(ARMS),presentations=160*n))
        if n==8192 and not allocation.exists():
            target=phase_forecast()
    save(OUT/"training-end.json",dict(common=target,completed=True))


if __name__=="__main__":
    Arg=ArgumentParser()
    Arg.parse_args()
    run()

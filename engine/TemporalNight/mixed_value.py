"""Restart the selected value arm with a separately frozen Ordinary replay pool."""
from collections import Counter
import hashlib
from time import perf_counter, sleep, time

import numpy as np
import torch

from night_paths import OUT, RAW, arm_directory, cutoff, historical, read, save, seal, sha
import encode_corpus as encoding
from corpus_io import N, NATURAL, encounter_code
from sampling import Sampler
from value_train import (
    ARMS, deploy, forward, model_for, optimizer, restore, save_step, settings, update,
)
from checkpoints_v2 import TRAINING, validate

MARKS=(0,4096,8192,16384)


def eligible(metrics):
    points = metrics["Hard"]["compared"]["JB"]["Hard"]
    ordinary = metrics["Natural"]["compared"]["JB"]["Ordinary"]
    outcome = points["outcome"]
    return points["mean"]>0 and outcome["rescued"]>=outcome["new_deaths"] and ordinary["mean"]>=-.25


def select():
    historic=historical.OUT
    options=[]
    specs=[("T0-2B",historic,None),*((a,arm_directory(a),a) for a in ARMS)]
    for name, folder, arm in specs:
        if not (folder/"battle-full.json").exists():
            continue
        full=read(folder/"battle-full.json")
        panels=full["panels"]
        picked=read(folder/"selection.json")
        hard=panels["Hard"]["compared"]["JB"]["Hard"]
        natural=panels["Natural"]["compared"]["JB"]["Ordinary"]
        point=read(folder/"points"/f'{full["step"]:05}.json')
        passes=eligible(panels)
        options.append(dict(name=name,arm=arm,step=full["step"],hard=hard["mean"],ordinary=natural["mean"],
            qualified_full=passes,qualified_screen=picked["qualified"],point=point,
            ci=hard["ci95"],deaths=[hard["outcome"]["rescued"],hard["outcome"]["new_deaths"]]))
    if not options:
        raise ValueError("No complete paired development result for N4 selection")
    # Complete guard passes take priority, followed by original screen gate, then Hard point estimate.
    winner=max(options,key=lambda p:(p["qualified_full"],p["qualified_screen"],p["hard"],-p["step"]))
    seal(OUT/"value/N4/parent.json",dict(winner=winner,options=options))
    return winner


def ordinary_rows(ref):
    p=RAW/ref["path"]
    assert sha(p)==ref["sha256"]
    data={r["seed"]:r for r in read(p)["rows"]}
    for seed, i in ref["positions"]:
        row=data[seed]["ordinary"][i]
        assert row["verified"] and data[seed]["native_verified"]
        hp=row["hp"]
        for n,(_,board) in enumerate(row["C"]):
            yield board,row["deck"],board["hp"]-hp,(2,N,seed,row["offset"],n,NATURAL,
                                                   encounter_code(row["enc"]),board["hp"],hp)


def ordinary_bank(index):
    # Use the original ragged encoder unchanged on the new public rows.
    old=(encoding.CACHE,encoding.RAW,encoding.legacy_shard)
    try:
        encoding.CACHE=RAW/"value/ordinary-features"
        encoding.RAW=RAW
        encoding.legacy_shard=ordinary_rows
        refs=index["files"]
        plans=[(i//32,"natural",refs[i:i+32],sha(OUT/"value/ordinary/index.json"),None)
               for i in range(0,len(refs),32)]
        result=[item for plan in plans if (item:=encoding.encode(plan)) is not None]
    finally:
        encoding.CACHE,encoding.RAW,encoding.legacy_shard=old
    assert sum(p["rows"] for p in result)==index["counts"]["C"]
    seal(OUT/"value/N4/ordinary-cache.json",dict(files=result,source=sha(OUT/"value/ordinary/index.json")))
    return result


def merge(cache, files):
    old=cache.arr
    base=len(cache.targets)
    columns={k:[x] for k,x in old.items()}
    count=Counter({k:len(x) for k,x in old.items()})
    for pin in files:
        path=RAW/pin["file"]
        assert sha(path)==pin["sha256"]
        with np.load(path,allow_pickle=False) as bundle:
            a={k:bundle[k] for k in columns}
        a["entity"]+=count["card"]
        a["resource"][:,1]+=count["weight"]
        a["slot"][:,0]+=count["win"]
        a["slot"][:,1]+=count["cond"]
        a["ptr"][:,:3]+=[count[k] for k in ("entity","resource","slot")]
        for k in columns:
            columns[k].append(a[k])
            count[k]+=len(a[k])
    cache.arr={k:np.concatenate(x) for k,x in columns.items()}
    cache.meta=cache.arr["meta"]
    cache.targets=cache.arr["target"]
    return np.arange(base,len(cache.targets),dtype=np.int32)


class MixedSampler(Sampler):
    def __init__(self,cache,ordinary):
        super().__init__(cache)
        self.ordinary=ordinary
        self.ord_rng=np.random.default_rng(22061206)
        self.perm=self.ord_rng.permutation(len(ordinary))
        self.visits=np.zeros(len(ordinary),np.int32)
        self.cursor=0

    def next(self):
        seen=set()
        starts=[self.take((r,"G"),8,seen) for r in (0,1)]
        rest=[self.take((r,"N"),28) for r in (0,1)]
        chosen=[]
        while len(chosen)<40:
            if self.cursor == len(self.perm):
                self.ord_rng.shuffle(self.perm)
                self.cursor=0
            n=min(40-len(chosen),len(self.perm)-self.cursor)
            selection=self.perm[self.cursor:self.cursor+n]
            self.visits[selection]+=1
            chosen.extend(self.ordinary[selection])
            self.cursor+=n
        gs=(np.concatenate(starts)[:,None]+np.arange(4)).ravel()
        return np.concatenate([gs,*rest,chosen])

    def state(self):
        return dict(hard=super().state(), ordinary=dict(perm=self.perm,visits=self.visits,at=self.cursor,
                                                       rng=self.ord_rng.bit_generator.state))

    def restore(self,state):
        super().restore(state["hard"])
        ord_pool=state["ordinary"]
        self.perm,self.visits,self.cursor=(ord_pool[k] for k in ("perm","visits","at"))
        self.ord_rng.bit_generator.state=ord_pool["rng"]

    def coverage(self):
        return dict(super().coverage(),ordinary=dict(eligible=len(self.ordinary),unique=int(np.count_nonzero(self.visits)),
                                                    seen=int(self.visits.sum())))


def begin(parent):
    arm=parent["arm"]
    family,weighted=ARMS[arm] if arm else ("T0",False)
    model=model_for(family).cuda().train()
    opt=optimizer(model)
    if arm:
        state=restore(arm,parent["point"],"train","cuda")
    else:
        pin=parent["point"]["training"]
        p=historical.RAW/pin["path"]
        assert sha(p)==pin["sha256"]
        state=torch.load(p,map_location="cuda",weights_only=False)
        validate(state,TRAINING,parent["step"])
    model.load_state_dict(state["weights"],strict=True)
    opt.load_state_dict(state["optimizer"])
    torch.set_rng_state(state["cpu_rng"].cpu())
    torch.cuda.set_rng_state(state["gpu_rng"].cpu())
    assert {int(t["step"]) for t in opt.state.values()}=={parent["step"]}
    return model,opt,family,weighted


def ready():
    while time()+360 < cutoff("value_safe"):
        folders=[arm_directory(a) for a in ARMS]
        stock=OUT/"value/ordinary/index.json"
        if stock.exists() and read(stock)["reached"] and all((p/"battle-full.json").exists() for p in folders):
            return True
        # An orderly incomplete arm can still leave a usable completed comparison.
        if time()+3600 >= cutoff("value_safe") and stock.exists() and read(stock)["reached"]:
            return True
        sleep(12)
    return False


def run():
    if not ready():
        save(OUT/"value/N4-skipped.json",dict(reason="insufficient time or complete Ordinary quota"))
        return
    settings()
    torch.set_num_threads(1)
    directory=arm_directory("N4")
    parent=read(directory/"parent.json")["winner"] if (directory/"parent.json").exists() else select()
    index=read(OUT/"value/ordinary/index.json")
    banks=ordinary_bank(index)
    cache=encoding.Cache()
    ids=merge(cache,banks)
    assert len(ids)==index["counts"]["C"]
    sampler=MixedSampler(cache,ids)
    model,opt,family,weighted=begin(parent)
    seal(directory/"freeze.json",dict(architecture=family,parent=parent,objective=[.4,.35,.25],
          weighted=weighted,cache=cache.identity,ordinary_cache=sha(directory/"ordinary-cache.json"),marks=MARKS,
          sample=dict(elite=[8,28],boss=[8,28],ordinary=40,seed=22061206),optimizer_resume=True))
    prior=0.
    points=sorted((directory/"points").glob("*.json"))
    if points:
        latest=read(points[-1])
        st=restore("N4",latest,"train","cuda")
        sampler.restore(st["sampler"])
        model.load_state_dict(st["weights"],strict=True)
        opt.load_state_dict(st["optimizer"])
        torch.set_rng_state(st["cpu_rng"].cpu())
        torch.cuda.set_rng_state(st["gpu_rng"].cpu())
        step,curve,blocks,pending,totals=latest["step"],st["curve"],st["sample_blocks"],st["pending"],st["totals"]
        prior=totals["wall"]
    else:
        step,curve,blocks,pending,totals=0,[],[],[],dict(wall=0.,clipped=0,updates=0)
        save_step("N4",model,opt,sampler,step,curve,blocks,pending,totals)
    start=perf_counter()
    clip=torch.zeros((),dtype=torch.int32,device="cuda")
    while step<MARKS[-1] and time()+120<cutoff("value_safe"):
        choose=sampler.next()
        pending.append(choose.astype("<i4",copy=False))
        step+=1
        b,y=cache.batch(choose,"cuda")
        gradient,row=update(model,opt,b,y,family,weighted,step%64==0,step%1024==0,mixed=True)
        clip.add_(gradient>10)
        totals["updates"]+=1
        if step%512==0:
            blocks.append(dict(end=step,sha256=hashlib.sha256(np.stack(pending).tobytes()).hexdigest()))
            pending=[]
        if row:
            totals["clipped"]+=int(clip)
            clip.zero_()
            totals["wall"]=prior+perf_counter()-start
            curve.append(dict(row,step=step,**totals))
        if step in MARKS:
            p=save_step("N4",model,opt,sampler,step,curve,blocks,pending,totals)
            cpu,_=deploy("N4",p)
            with torch.inference_mode():
                assert torch.isfinite(forward(cpu,cache.batch(choose)[0],family)).all()
        if step%512==0:
            save(directory/"live.json",dict(step=step,**totals))
            print("N4",step,round(totals["updates"]/totals["wall"],2),flush=True)
    totals["clipped"]+=int(clip)
    totals["wall"]=prior+perf_counter()-start
    if step not in MARKS:
        save_step("N4",model,opt,sampler,step,curve,blocks,pending,totals)
    save(directory/"end.json",dict(arm="N4",step=step,target=MARKS[-1],curve=curve,**totals))


if __name__=="__main__":
    run()

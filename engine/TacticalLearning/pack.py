"""Materialize weight-independent state encodings once; observed labels follow one executed action."""
import gzip
import json
import random
import shutil
import time
from contextlib import ExitStack
from collections import Counter
import numpy as np
from contract import ROOT,OUT,EXE,assets
from policy import base,prior,parent
from library import LIB
from deploy import run_jobs

EVIDENCE={"exact":1,"lower":2,"upper":3,"positive":4,"finite_negative":5}
def manifest():return base.read(OUT/"library.json")
def evidence(m):
    with gzip.open(assets.verify(m["target"]),"rt") as f:return [json.loads(l) for l in f]
def pack(dataset="rep7b-packed-v1"):
    m=manifest();roots=evidence(m)
    directory=assets.resolve("tactical-labels/"+dataset);directory.mkdir(parents=True,exist_ok=False)
    work=assets.resolve("experiment-logs/"+dataset);work.mkdir(parents=True,exist_ok=False)
    for name in ("capacity.json","capacity.bin"):shutil.copyfile(ROOT/"rep6b-work/confirm/R3"/name,work/name)
    assert assets.sha(work/"capacity.bin")==parent()["state"]["weights"]
    db,_,_,_=base.boot("B2");mask=np.array([r[1] for r in db["rows"]])
    rng=random.Random(71074)
    w=base.Workers(EXE,base.EXP.parent,work,8);w.publish()
    outputs={};counter=Counter();started=time.perf_counter()
    try:
        for split in ("train","dev","confirm"):
            subset=[r for r in roots if r["split"]==split]
            for mode in ("search","observed"):
                name=split+"-"+mode;binpath=directory/(name+".bin");labels=directory/(name+".jsonl.gz")
                # Search roots each have an exact physical binding. Rollouts use a distinct genuine sampled action trajectory.
                selected=subset if mode=="search" else rng.sample(subset,min(550 if split=="train" else 160,len(subset)))
                with binpath.open("xb") as stream,gzip.open(labels,"xt") as writer:
                    for lo in range(0,len(selected),40):
                        chunk=selected[lo:lo+40]
                        jobs=[dict(seed=r["seed"],act=r["act"],enc=r["enc"],prefix=r["prefix"],task="C",rng=rng.getrandbits(63),
                                   sample=True,local=True,upgrade=True,prune=True,temperature=1.5,observed=True,aux_only=True,
                                   aux_pack=mode=="search",one_step=mode=="search",detail=mode=="search",
                                   mechanism_policy=mode=="observed" and (lo//40)%2==0) for r in chunk]
                        _,shards=run_jobs(w,jobs)
                        root_iter=iter(chunk)
                        for shard in shards:
                            reader=prior.Reader(shard/"rollout.bin")
                            for ep in base.read(shard/"episodes.json"):
                                r=next(root_iter)
                                if mode=="search":assert ep["status"]=="SingleDecision" and ep["steps"]==1
                                elif not ep["valid"]:continue
                                for n,(status,y) in enumerate(ep["observed"]):
                                    start=reader.pos;row=reader.frame(mask);record=row[1];chosen=row[4];tag=ep["observation_tags"][n]
                                    assert record.act[chosen,2]==tag[-1]
                                    if mode=="search":
                                        f=ep["detail"][0]
                                        assert f["physical"]==record.act.tolist()
                                        pairs=[]
                                        for i,physical in enumerate(record.act[:,2]):
                                            assert r["menu"][physical]==f["menu"][i]
                                            pairs.append(r["y"][physical])
                                    else:pairs=None
                                    stream.write(reader.data[start:reader.pos])
                                    writer.write(json.dumps([r["id"],n,status,chosen,tag,y,pairs],separators=(",",":"))+"\n")
                                    counter[name]+=1
                            assert reader.pos==len(reader.data)
                        assert next(root_iter,None) is None
                outputs[name]=dict(packed=assets.entry(binpath),labels=assets.entry(labels))
            print(split,dict(counter),flush=True)
    finally:w.close()
    base.save(OUT/"packed.json",dict(id=dataset,files=outputs,frames=counter,native=assets.sha(EXE),
              policy=assets.sha(work/"capacity.bin"),parent=assets.sha(OUT/"library.json"),seconds=time.perf_counter()-started))
if __name__=="__main__":
    import sys
    pack(*sys.argv[1:])

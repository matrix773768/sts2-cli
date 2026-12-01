"""Legally execute independent synthetic combat builds on world-separated donor entries."""
import gzip
import json
import random
import shutil
import time
import numpy as np
from contract import EXE,OUT,ROOT,assets
from policy import base,prior
from library import OLD,zipped
from pack import manifest
from deploy import run_jobs

def main(name):
    directory=assets.resolve("tactical-labels/"+name);directory.mkdir(parents=True,exist_ok=False)
    work=assets.resolve("experiment-logs/"+name);work.mkdir(parents=True)
    for n in ("capacity.json","capacity.bin"):shutil.copyfile(ROOT/"rep6b-work/confirm/R3"/n,work/n)
    db,_,_,_=base.boot("B2");mask=np.array([r[1] for r in db["rows"]])
    m=manifest();rng=random.Random(72803);w=base.Workers(EXE,base.EXP.parent,work,8)
    w.publish();files={};counts={};start=time.perf_counter()
    try:
        for split,n in (("train",1024),("dev",256),("confirm",384)):
            worlds=set(m["worlds"][split])
            roots=[r for r in zipped(OLD/("train-extra.json.gz" if split=="train" else "confirm-roots.json.gz")) if r["seed"] in worlds]
            rng.shuffle(roots)
            jobs=[dict(roots[i%len(roots)],practice_build=i%12,task="C",sample=True,local=True,upgrade=True,prune=True,observed=True,aux_only=True,temperature=1.5,rng=rng.getrandbits(62)) for i in range(n)]
            bp=directory/(split+".bin");yp=directory/(split+".jsonl.gz")
            count=0
            with bp.open("xb") as binary,gzip.open(yp,"xt") as labels:
                for lo in range(0,n,48):
                    _,shards=run_jobs(w,jobs[lo:lo+48]);it=iter(jobs[lo:lo+48])
                    for shard in shards:
                        reader=prior.Reader(shard/"rollout.bin")
                        for ep in base.read(shard/"episodes.json"):
                            job=next(it)
                            assert ep["valid"] or ep["status"]=="MechanismObserved"
                            for i,((status,y),tag) in enumerate(zip(ep["observed"],ep["observation_tags"],strict=True)):
                                before=reader.pos;row=reader.frame(mask);chosen=row[4];assert row[1].act[chosen,2]==tag[-1]
                                binary.write(reader.data[before:reader.pos])
                                labels.write(json.dumps([job["id"],i,status,chosen,tag,y,None],separators=(",",":"))+"\n")
                                count+=1
                        assert reader.pos==len(reader.data)
            files[split+"-practice"]=dict(packed=assets.entry(bp),labels=assets.entry(yp));counts[split]=count
    finally:w.close()
    base.save(OUT/"practice.json",dict(files=files,frames=counts,native=assets.sha(EXE),seconds=time.perf_counter()-start))
if __name__=="__main__":
    import sys
    main(sys.argv[1])

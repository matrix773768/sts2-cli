"""Verify linked REP-11A/11B training sources and exact compact sampler on the original range."""
import pickle,random, time
import numpy as np
from settings import *
from compact import COMPACT,World
def main():
    prior=read(OLD/"data-index.json");shards=zipped(assets.verify(prior["files"]["shards"]))
    entries=[];worlds=states=checks=0;begin=time.time()
    for i,s in enumerate(shards):
        w=s["first"];assert w==native.START+i*16 and s["n"]==16
        cached=assets.verify(s["cache"]);assets.verify(s["raw"])
        cp=COMPACT/cached.name
        with cached.open("rb") as f:rows=pickle.load(f)
        with cp.open("rb") as f:packed=pickle.load(f)
        train=[r for r in rows if r[1]=="train" and r[4] is not None]
        for r,e in zip(train,packed["entries"],strict=True):
            worlds+=1;states+=len(r[5])+len(r[6])
            assert all(s[3]==r[5][0][3] for s in (*r[5],*r[6]))
            if i%64==0:
                a=random.Random(r[0]);b=random.Random(r[0]);(family,s),y=World(packed,e).draw(a)
                orig=b.choice(r[6] if r[6] and b.randrange(2) else r[5])
                assert y==r[4]
                assert all(np.array_equal(x,z) for x,z in zip((*family.bank,s[0],*s[1],*s[2:]),(*r[3].bank,orig[0],*orig[1],*orig[2:]),strict=True))
                checks+=1
        entries.append(dict(first=w,compact=assets.entry(cp)))
    assert worlds==57338 and len(shards)==4096
    path=DATA/"historical-compact-index.json.gz";save(path,entries)
    save(OUT/"historical-cache-audit.json",dict(prior_worlds=65536,eligible_training_worlds=worlds,states_checked=states,
        full_tensor_draw_checks=checks,shards=len(entries),historical_compact=assets.entry(path),elapsed_seconds=time.time()-begin))
if __name__=="__main__":main()

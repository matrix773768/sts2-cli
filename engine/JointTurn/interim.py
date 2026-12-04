"""Read the requested common 1,024-world prefix without touching the formal panel."""
from common import *
import numpy as np
import orjson
from statistics import mean
from collections import Counter
def main():
    base=RAW/"independent-act-capped-replay"
    first=4291400000;size=1024
    data={};summary={}
    for arm in ("A","B","C","D","S","E","F"):
        rows={}
        for i in range(first,first+size,4):
            shard=orjson.loads(gzip.decompress((base/arm/f"{i}.json.gz").read_bytes()))
            assert shard["native_verified"]
            for r in shard["rows"]:rows[r["world"]]=tuple(r[k] for k in ("clear","reached","potions","status"))
        assert set(rows)==set(range(first,first+size))
        rows=[rows[i] for i in range(first,first+size)]
        data[arm]=rows;cases=Counter(r[3] for r in rows)
        reach=sum(r[1] for r in rows)
        summary[arm]=dict(clear=cases["Boss1Clear"],death=cases["Death"],reached=reach,
          conditional=cases["Boss1Clear"]/reach,potions=mean(r[2] for r in rows),statuses=dict(cases))
    rng=np.random.default_rng(12012);draws=rng.integers(size,size=(3000,size))
    def pair(a,b):
        delta=np.asarray([int(x[0])-int(y[0]) for x,y in zip(data[a],data[b])])
        return dict(clear_difference=float(delta.mean()),net_worlds=int(delta.sum()),ci95=np.quantile(delta[draws].mean(1),[.025,.975]).tolist())
    pairs={a+"-A":pair(a,"A") for a in data if a!="A"}
    pairs["F-E"]=pair("F","E")
    result=dict(worlds=size,start_seed=first,epoch=time.time(),all_verified=True,requested_during_run=True,formal_setup_unchanged=True,arms=summary,pairs=pairs)
    write(OUT/"requested-prefix-1024.json",result);print(json.dumps(result),flush=True)
if __name__=="__main__":main()

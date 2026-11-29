"""Post-evaluation exposure audit of archived public on-policy tensors; no model calls."""
import gzip
import json
import struct
import sys
import time
from collections import Counter
from pathlib import Path
import numpy as np
from evaluate import HERE,E,PANELS,read,sha,dump

def bucket(s):
    h=2166136261
    for b in s.encode():h=((h^b)*16777619)&0xffffffff
    return h%2048

def main():
    start=time.perf_counter();root=Path(sys.argv[1])
    history=HERE.parent/"m1-core-l0"
    counts=Counter();decisions=0;files={};acts=Counter();third_roots=set()
    chosen=read(history/"freeze.json")["update"]
    for update in read(history/"curve.json")[:chosen]:
        tag="train"+str(update["update"])
        path=root/(tag+".bin");blob=path.read_bytes();files[tag]=sha(path)
        receipts=list(map(json.loads,gzip.open(history/(tag+".jsonl.gz"))))
        ofs=0;nvalid=0
        for battle in receipts:
            if battle["reward"] is None:continue
            acts[battle["act"]]+=1
            if battle["act"]==3:third_roots.add((battle["seed"],battle["floor"]))
            steps,reward=struct.unpack_from("<If",blob,ofs);ofs+=8
            assert steps==battle["steps"] and abs(reward-battle["reward"])<1e-6
            for _ in range(steps):
                n,ns,k,action=struct.unpack_from("<4I",blob,ofs);ofs+=24
                assert 0<=action<k
                rows=np.frombuffer(blob,dtype="<f4",count=n*32,offset=ofs).reshape(n,32)
                # zone 1 (hand) uses column 2. Count once per bucket per decision.
                counts.update(set(rows[:ns,0][rows[:ns,2]==1].astype(int).tolist()))
                ofs+=128*n+12*k
            nvalid+=steps
        assert ofs==len(blob) and nvalid==update["decisions"]
        decisions+=nvalid
    result={}
    for panel in PANELS:
        rows=json.load(gzip.open(E/(panel+"-rows.gz")))
        copies=Counter(kind for r in rows for _,_,kind in r["deck"])
        absent=[k for k in sorted(copies) if not counts[bucket(k)]]
        result[panel]=dict(unique=len(copies),unseen_hand_buckets=len(absent),unseen_names=absent,
                           deck_instances=sum(copies.values()),unseen_instances=sum(copies[k] for k in absent),
                           worlds_with_unseen=sum(any(k in absent for _,_,k in r["deck"]) for r in rows),
                           training_hand_decisions={k:counts[bucket(k)] for k in sorted(copies)})
    dump("coverage.json",dict(update=chosen,decisions=decisions,training_acts=acts,third_act_roots=sorted(third_roots),files=files,panels=result,elapsed=time.perf_counter()-start))
if __name__=="__main__":main()

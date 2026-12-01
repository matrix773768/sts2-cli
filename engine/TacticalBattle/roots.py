"""Independent frozen policy donor worlds and bounded stratified C draws."""
from collections import Counter,defaultdict
import gzip
import json
import random
import shutil
import time
from base import *
from deploy import run_jobs
from train_support import root_key
from diagnose import HIST

def dump(path,rows):
    path.write_bytes(gzip.compress(json.dumps(rows,separators=(",",":")).encode(),mtime=0))

def load(path):return json.loads(gzip.decompress(path.read_bytes()))

def donor():
    out=WORK/"donor"
    out.mkdir(exist_ok=True)
    for name in ("capacity.bin","capacity.json"):shutil.copyfile(OUTSIDE/name,out/name)
    policy=file_hash(out/"capacity.bin")
    assert deploy.initial()["state"]["weights"]==policy
    w=Workers(EXE,EXP.parent,out,8)
    result={}
    try:
        w.publish()
        for label,first,n in [("train-extra",2121000000,512),("confirm-roots",2122000000,768)]:
            started=time.perf_counter()
            roots=[]
            for lo in range(first,first+n,32):
                jobs=[dict(task="A",seed=i,rng=i,sample=True,eval=True,temperature=1.5,record_roots=True,prune=True) for i in range(lo,lo+32)]
                rows,_=run_jobs(w,jobs)
                for r in rows:
                    if not r["valid"] or r["status"] not in ("Death","Victory"):continue
                    for e in r.get("entries",[]):
                        if e["enc"]=="unknown":continue
                        facts={k:e[k] for k in ("act","floor","room","boss","enc")}
                        roots.append(online_pool.identify(dict(**facts,seed=r["seed"],prefix=r["tape"][:e["pos"]]),policy))
            if not roots:raise ValueError("empty donor bank")
            if label=="confirm-roots":
                pool=defaultdict(list)
                for r in roots:pool[(root_key(r),r["enc"])].append(r)
                rng=random.Random(178003)
                for group in pool.values():rng.shuffle(group)
                # Each encounter retained, at most 20 distinct roots per encounter.
                roots=[r for group in pool.values() for r in group[:20]]
            dump(OUT/(label+".json.gz"),roots)
            result[label]=dict(worlds=n,roots=len(roots),strata=Counter(map(root_key,roots)),seconds=time.perf_counter()-started,policy=policy)
            save(OUT/"donor.json",result)
    finally:w.close()

def development():
    return read(HIST/"roots.json")["combat"][::10]

def bank(state):
    excluded={r["seed"] for r in read(HIST/"roots.json")["combat"]}|{84700000,84700012}
    fixed=load(online_pool.FIXED)["roots"]
    items={r["id"]:r for r in fixed+state["online"]+load(OUT/"train-extra.json.gz") if r["seed"] not in excluded}
    assert all(not 2122000000<=r["seed"]<2123000000 for r in items.values())
    groups=defaultdict(lambda:defaultdict(list))
    for r in items.values():groups[root_key(r)][r["enc"]].append(r)
    return groups

class Draw:
    def __init__(self,groups,state,rng):
        self.rng=rng
        self.exposures=state["exposures"]
        self.success=state["success"]
        self.groups={s:{k:[r for r in rows if self.exposures.get(r["id"],0)<64] for k,rows in encs.items()} for s,encs in groups.items()}
        self.groups={s:{k:v for k,v in encs.items() if v} for s,encs in self.groups.items()}
        self.groups={s:v for s,v in self.groups.items() if v}
    def get(self):
        keys=list(self.groups)
        weights=[]
        for k in keys:
            a,t=k.split("/")
            mass=.07 if t.startswith("boss") else {"1":.10,"2":.46,"3":.16}[a]/2
            weights.append(mass*(1.5-self.success.get(k,.5)))
        s=self.rng.choices(keys,weights)[0]
        enc=self.rng.choice(list(self.groups[s]))
        rows=self.groups[s][enc]
        i=self.rng.randrange(len(rows))
        rows[i],rows[-1]=rows[-1],rows[i]
        r=rows.pop()
        if not rows:del self.groups[s][enc]
        if not self.groups[s]:del self.groups[s]
        self.exposures[r["id"]]=1+self.exposures.get(r["id"],0)
        return r

if __name__=="__main__":donor()

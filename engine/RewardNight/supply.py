"""Reserve new donor worlds by shard. Store legal physical prefixes and verified build identities."""
import argparse
from collections import Counter, defaultdict
from night_inputs import *

def generate(w,split,begin,count,policy,late_only=False):
    tick=time.perf_counter()
    train=split=="training_worlds"
    jobs=[full(s,record_roots=True,assist=train and s%4!=0,sample=train and (s//4)%4==0) for s in range(begin,begin+count)]
    roots=[]; records=[]
    for j,r in zip(jobs,rows(w,jobs),strict=True):
        choices=defaultdict(list)
        records.append({k:r[k] for k in ("seed","rng","status","steps","actions_hash","interventions","floor")}|{"assist":j["assist"],"sample":j["sample"]})
        assert j["assist"] or not r["interventions"]
        for e in r.get("entries",[]):
            if e["room"] in ("Weak","Normal","Elite","Boss") and (not late_only or e["act"]>=2):
                choices[(stage(e),e["room"]=="Boss")].append(e)
        for group in choices.values():
            e=min(group,key=lambda e:stable(j["seed"],e["pos"]))
            p=e["pos"]; history=[i for i in r["interventions"] if i[0]<p-1]
            roots.append(dict(e,id=f'{j["seed"]}/{p}',seed=j["seed"],prefix=r["tape"][:p],history=history,
                              origin="assisted-descendant" if history else "direct",ancestor=f'donor/{j["seed"]}',assist=j["assist"]))
    for i in range(0,len(roots),64):
        group=roots[i:i+64]
        for root,ep in zip(group,rows(w,[fight(r,one_step=True) for r in group]),strict=True):
            assert ep["interventions"]==root["history"]
            root.update(build=ep["resources"]["build"],h0=ep["resources"]["run_hp"],max_hp=ep["resources"]["max"])
    dest=LOG/"supply"/split/f"{begin}.json.gz"
    save(dest,dict(policy=policy,roots=roots,worlds=records,seconds=time.perf_counter()-tick,late_only=late_only))
    print(split,begin,len(roots),dict(Counter(map(stage,roots))),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("split",choices=("training_worlds","development_donors","confirmation_donors"))
    p.add_argument("--shards",type=int,required=True);p.add_argument("--folder",type=Path);p.add_argument("--workers",type=int,default=4)
    a=p.parse_args(); folder=a.folder or assets.verify(INDEX["best"]["files"]["weights"]).parent
    policy=assets.sha(folder/"capacity.bin");low,high=CFG[a.split]
    with workers(folder,a.workers) as w:
        for begin in range(low,min(high+1,low+32*a.shards),32):
            if time.time()>deadline("deadline" if a.split=="confirmation_donors" else "train_stop")-75:break
            if not (LOG/"supply"/a.split/f"{begin}.json.gz").exists():
                generate(w,a.split,begin,min(32,high+1-begin),policy)
if __name__=="__main__":main()

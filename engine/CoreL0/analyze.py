"""Root-paired differences, resampling entire donor runs with replacement."""
import collections
import gzip
import json
from pathlib import Path
import sys
import numpy as np

out=Path(sys.argv[1])
read=lambda name:[json.loads(line) for line in gzip.open(out/(name+".jsonl.gz"),"rt")]
meta=lambda name:json.loads((out/name).read_text())
mean=lambda a:float(np.mean(a)) if len(a) else None
def metrics(rows):
    ends=[r for r in rows if r["reward"] is not None]
    return dict(attempts=len(rows),terminal=len(ends),wins=sum(r["status"]=="Victory" for r in rows),
                mean_utility=mean([r["reward"] for r in ends]),drinks=mean([r["drinks"] for r in rows]),
                max_hp_change=mean([r["max_hp"][1]-r["max_hp"][0] for r in rows]),
                gold_change=mean([r["gold"][1]-r["gold"][0] for r in rows]),
                relic_changes=sum(r["relics"][0]!=r["relics"][1] for r in rows),
                reasons=dict(collections.Counter(str(r["status"]) for r in rows if r["reward"] is None)))
def paired(A,B):
    groups=collections.defaultdict(list)
    losses=[];flips=[0,0];low=high=0.
    for a,b in zip(A,B,strict=True):
        for k in ["seed","floor","act","room"]:assert a[k]==b[k]
        for k in ["hp","gold","max_hp","potions","relics"]:assert a[k][0]==b[k][0]
        aw,bw=[r["status"]=="Victory" for r in (a,b)]
        if aw and bw:losses.append((a["hp"][0]-a["hp"][1],b["hp"][0]-b["hp"][1]))
        flips[0]+=aw and not bw
        flips[1]+=bw and not aw
        x,y=a["reward"],b["reward"]
        common=x is not None and y is not None
        low+=(x or 0)-(1.5 if y is None else y)
        high+=(1.5 if x is None else x)-(y or 0)
        groups[a["seed"]].append([x-y if common else 0,int(common),int(aw)-int(bw),1])
    sums=np.array([np.sum(v,axis=0) for v in groups.values()])
    rng=np.random.default_rng(2380)
    boot=sums[rng.integers(len(sums),size=(10000,len(sums)))].sum(1)
    def contrast(k):
        return [sums[:,k].sum()/sums[:,k+1].sum(),*np.quantile(boot[:,k]/boot[:,k+1],[.025,.975])]
    return dict(donors=len(sums),joint_terminal=int(sums[:,1].sum()),utility=contrast(0),win_difference=contrast(2),
                flips=flips,joint_wins=len(losses),joint_hp_loss=np.mean(losses,axis=0).tolist() if losses else [],
                missing_bounds=[low/len(A),high/len(A)])
names=["initial","final","lightweight"]
panels={n:read(n) for n in names}
all_train=[r for c in meta("curve.json") for r in read("train"+str(c["update"]))]
calls=meta("production.json")
p=[c for c in calls if c["name"].startswith("train")]
def speed(p):
    total=sum(c["process_wall"] for c in p)
    return dict(worker_wall_s=total,donor_s=sum(c["donor_s"] for c in p),valid=sum(c["valid"] for c in p),
                decisions_s=sum(c["valid"] for c in p)/total,
                timing_s=np.sum([c["encode_infer_step_io_s"] for c in p],axis=0).tolist())
report=dict(panels={k:metrics(v) for k,v in panels.items()},comparisons={k:paired(panels["final"],panels[k]) for k in ["initial","lightweight"]},
    confirm_rooms=dict(collections.Counter(f"{r['act']}/{r['room']}" for r in panels["final"])),
    train=metrics(all_train),train_rooms=dict(collections.Counter(f"{r['act']}/{r['room']}" for r in all_train)),
    stratified=sum(r["strat"] for r in all_train),unique_train=len(set((r["seed"],r["floor"]) for r in all_train)),
    speed=speed(p),pilot_speed=speed(p[:3]),real_donors=sum(len(c["donors"]) for c in p),
    produced_roots=sum(c["roots"] for c in p),peak_producer_bytes=max(c["peak_bytes"] for c in calls if "peak_bytes" in c) if "peak_bytes" in calls[0] else None,
    child_cpu_s=sum(c.get("cpu_s",0) for c in calls),panel_wall_s={c["name"]:c["process_wall"] for c in calls if c["name"] in names})
train_seeds={s for c in p for s,_,_ in c["donors"]}
dev_seeds={r["seed"] for r in read("dev0")}
confirmation={r["seed"] for r in panels["final"]}
assert not (train_seeds&dev_seeds or train_seeds&confirmation or dev_seeds&confirmation)
assert len(set((r["seed"],r["floor"]) for r in panels["final"]))==len(panels["final"])
(out/"analysis.json").write_text(json.dumps(report,indent=1))

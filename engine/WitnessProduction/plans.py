"""Create breadth-first, outcome-independent root pairs, keeping world families together."""
import random
import sqlite3
from collections import Counter, defaultdict
from config import *

def base_id(r):
    return digest([r["seed"],r["prefix"],r.get("history",[])])

def stratum(r):
    room=r["room"]
    return (r["act"],room if room in ("Elite","Boss") else "Normal")

def select(rows,limit):
    # Each pass serves every world once before assigning it another entrance.
    rng=random.Random(910021)
    rng.shuffle(rows)
    by_world=defaultdict(list)
    for r in rows:by_world[r["seed"]].append(r)
    keys=list(by_world);rng.shuffle(keys)
    strata=Counter()
    weights={(a,c):w for a,vals in enumerate(((12,8,6),(15,10,12),(12,8,17)),1)
             for c,w in zip(("Normal","Elite","Boss"),vals)}
    out=[]
    while keys and len(out)<limit:
        next_keys=[]
        for world in keys:
            choices=by_world[world]
            i=min(range(len(choices)),key=lambda i:strata[stratum(choices[i])]/weights[stratum(choices[i])])
            row=choices.pop(i);out.append(row);strata[stratum(row)]+=1
            if choices:next_keys.append(world)
            if len(out)>=limit:break
        keys=next_keys
    return out

def plan(source):
    held=held_worlds()
    if source=="history":
        rows=read(OUT/"existing.json.gz")
    else:
        rows=[]
        for p in sorted((OUT/"worlds").glob("*.json.gz")):
            for w in read(p)["worlds"]:
                for e in w["entries"]:
                    if e["room"] not in ("Boss","Normal","Weak","Elite"):continue
                    r=dict(seed=w["seed"],prefix=w["tape"][:e["pos"]],history=[],assist=False,
                           stock="new-world",origin="direct",ancestor=f"world/{w['seed']}",
                           **{k:e[k] for k in ("boss","enc","act","room","floor")})
                    r["id"]="natural/"+base_id(r)
                    rows.append(r)
        if len({r["seed"] for r in rows})<4000:raise ValueError("world harvest incomplete")
    with sqlite3.connect(f"file:{(OLD/'witness-v01.sqlite').as_posix()}?mode=ro",uri=True) as db:
        oldids={v[0] for v in db.execute("select distinct root from episode")}
    diag=read(assets.resolve("experiment-logs/rep9b1-p0-v1/panel.json.gz"))
    blocked={base_id(r) for r in diag}
    unique={}
    for r in rows:
        if r["id"] in oldids:blocked.add(base_id(r))
        if r["seed"] not in held and r["act"] in (1,2,3) and r["room"] in ("Normal","Weak","Elite","Boss"):
            unique.setdefault(base_id(r),r)
    for key in blocked:unique.pop(key,None)
    selected=select(list(unique.values()),24000 if source=="history" else 5600)
    dest=OUT/"plans";dest.mkdir(exist_ok=True)
    for part in ("learning","validation"):
        partrows=[r for r in selected if split(r["seed"])==part]
        # Mix strata and expensive roots throughout the run, independent of outcomes.
        random.Random(910031).shuffle(partrows)
        for i in range(0,len(partrows),144):
            path=dest/f"{source}-{part}-{i//144:03d}.json.gz"
            if not path.exists():write(path,partrows[i:i+144])
    print(source,len(selected),len({r["seed"] for r in selected}),flush=True)

def tasks_for(roots):
    tasks=[]
    for root in roots:
        k=int(base_id(root)[:12],16)
        pct=(0,0,75,100)[k%4] if root["room"]=="Boss" and root["boss"]>=2 else 0
        for sample in (False,True):
            j=fight(root,pct,root["seed"]+((2 if sample else 0)<<32),sample)
            tasks.append(dict(root=root,model="latest",source="sample" if sample else "reference",job=j))
    return tasks

if __name__=="__main__":plan(sys.argv[1])

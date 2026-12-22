"""GRM-REUSE-3 primary scoring check. Python 3.10+, stdlib only."""
import argparse
import csv
import json
from pathlib import Path
import random

TIERS = {"T": (4,8,1), "S": (8,16,2), "M": (16,24,3), "L": (32,32,3), "L+": (48,48,3)}
SEEDS = "9461 15991 38327 78691 99233 120011 145007".split()
ARMS = "EDFG"
LAYERS = "IMVU"
SPECS = [
    ("primary", "MV", "D", 0), ("keep", "I", "E", -3),
    ("unfamiliar", "U", "E", -3), ("modified", "M", "D", None),
    ("rebound", "V", "D", None), ("curriculum","MV","F",None), ("vs_parent","MV","E",None)
]

def read_rows(path, header):
    with open(path, encoding="utf-8-sig", newline="") as f:
        it = csv.reader(f, strict=True)
        if next(it, None) != header.split(","):
            raise ValueError(f"{path}: expected {header}")
        for n, row in enumerate(it, 2):
            if len(row) != header.count(",")+1 or any(not x or x.strip()!=x for x in row):
                raise ValueError(f"{path} row {n}: malformed row")
            yield row

def collect(roster, scores, shape):
    ne, n, ns = shape
    rows = {}
    for e,c,l in read_rows(roster, "env,case,layer"):
        table=rows.setdefault(e,{})
        if c in table or l not in list(LAYERS):
            raise ValueError("duplicate case or unknown layer")
        table[c]=(l, bytearray(4*ns))
    if len(rows)!=ne or any(sum(l==k for l,_ in v.values())!=n
                            for v in rows.values() for k in LAYERS):
        raise ValueError("invalid roster size or unbalanced layer")
    si={s:i for i,s in enumerate(SEEDS[:ns])}
    ai={a:i for i,a in enumerate(ARMS)}
    values={"0":1,"1":2,"U":3}
    for e,c,s,a,v in read_rows(scores, "env,case,seed,arm,status"):
        try:
            b=rows[e][c][1]
            idx=4*si[s]+ai[a]
            val=values[v]
        except KeyError as ex:
            raise ValueError(f"unknown key or status: {ex}") from ex
        if b[idx]:
            raise ValueError("duplicate submission")
        b[idx]=val
    if any(0 in b for t in rows.values() for _,b in t.values()):
        raise ValueError("missing submission; retain unresolved as U")
    return rows

def aggregate(rows, ns, layers, base):
    changes=[]
    wins=losses=unknown=den=0
    for e in sorted(rows):
        lo=hi=count=0
        for l,b in rows[e].values():
            if l not in layers:
                continue
            for i in range(ns):
                x=b[4*i+3]
                y=b[4*i+ARMS.index(base)]
                count+=1
                lo+=(x==2)-(y!=1)
                hi+=(x!=1)-(y==2)
                unknown+=int(3 in (x,y))
                wins+=int(x==2 and y==1)
                losses+=int(x==1 and y==2)
        den+=count
        changes.append((100*lo/count,100*hi/count))
    return changes,dict(pairs=den,gained=wins,lost=losses,unresolved_pairs=unknown)

def pct(a,p):
    x=p*(len(a)-1)
    i=int(x)
    return a[i]+(x-i)*(a[min(i+1,len(a)-1)]-a[i])

def summarize(rows,ns,reps=10000):
    rng=random.Random(20261223)
    out={}
    n=len(rows)
    for name,layers,base,margin in SPECS:
        a,d=aggregate(rows,ns,layers,base)
        d.update(layers=layers,comparison=f"G-{base}",margin_pp=margin)
        low,high=zip(*a)
        meanlo=sum(low)/n
        meanhi=sum(high)/n
        d["bounds_pp"]=[meanlo,meanhi]
        d["estimate_pp"]=None if d["unresolved_pairs"] else meanlo
        # Use identical cluster draws for both bounds and all comparisons.
        rng.seed(20261223)
        left=[]
        right=[]
        for _ in range(reps):
            world=rng.choices(a,k=n)
            left.append(sum(z[0] for z in world)/n)
            right.append(sum(z[1] for z in world)/n)
        left.sort()
        right.sort()
        d["lower_bound_ci95_pp"]=[pct(left,.025),pct(left,.975)]
        d["upper_bound_ci95_pp"]=[pct(right,.025),pct(right,.975)]
        if margin is not None:
            d["pass"]=d["lower_bound_ci95_pp"][0]>margin+1e-10
        out[name]=d
    return dict(environment_count=n,seeds=SEEDS[:ns],bootstrap=reps,
                bootstrap_seed=20261223,comparisons=out,
                numeric_gates_pass=all(out[k]["pass"] for k in ("primary","keep","unfamiliar")))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("roster",type=Path)
    p.add_argument("scores",type=Path)
    p.add_argument("--tier",choices=TIERS,required=True)
    p.add_argument("--out",type=Path,help="new output JSON, never overwrite")
    args=p.parse_args()
    shape=TIERS[args.tier]
    data=summarize(collect(args.roster,args.scores,shape),shape[2])
    data["confirmatory_size"]=args.tier!="T"
    message=json.dumps(dict(tier=args.tier,**data),indent=2,allow_nan=False)
    if args.out:
        with args.out.open("x",encoding="utf-8") as f:
            f.write(message+"\n")
    else:
        print(message)

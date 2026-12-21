"""Python 3.10+. Independent point check for one arm and one budget.
No game dependencies. Do not import this evaluator into a controller.
"""
import json
import sys
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import mean

def need(test, why):
    if not test:
        raise ValueError(why)

def rows(path):
    with Path(path).open(encoding="utf-8-sig") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

def value(x):
    need(type(x) is int or (type(x) is str and x.strip()), "use integers or exact strings")
    if type(x) is str and x=="infeasible":
        return x
    return Fraction(str(x))

def score(plan, records):
    seeds = plan["seeds"]
    budget = plan["budget"]
    need(type(budget) is int and budget>=0 and len(set(seeds))==len(seeds)>0, "bad budget/seeds")
    groups = {g["id"]:g for g in plan["groups"]}
    need(len(groups)==len(plan["groups"])>0, "bad groups")
    expected={}
    for gid,g in groups.items():
        for seed in seeds:
            for p in ("change","stable"):
                ans=g[p]
                need(len(ans)==2 and (value(ans[0])!=value(ans[1]))==(p=="change"), "bad twin truth")
                for side in (0,1):
                    expected[gid,seed,p,side]=value(ans[side])
    seen={}
    for r in records:
        k=(r["id"],r["seed"],r["pair"],r["side"])
        need(k in expected and k not in seen, "unexpected or duplicate row")
        need(r["arm"]==plan["arm"] and r["budget"]==budget, "mixed arm or budget")
        need(type(r["calls"]) is int and 0<=r["calls"]<=budget, "over budget")
        need(r["status"] in ("ok","failed","unresolved"), "bad status")
        need(isinstance(r["visible"],str) and len(r["visible"])>0,"missing input digest")
        seen[k]=r
    need(len(seen)==len(expected),"missing row")
    def interval(k):
        r=seen[k]
        good=int(r["status"]=="ok" and value(r["answer"])==expected[k])
        return good,int(good or r["status"]=="unresolved")
    per=defaultdict(list)
    for gid,g in groups.items():
        for seed in seeds:
            both=[]
            for p in ("change","stable"):
                a,b=[(gid,seed,p,i) for i in (0,1)]
                need(seen[a]["visible"]==seen[b]["visible"], "different inputs")
                if seen[a]["calls"]==seen[b]["calls"]==0 and all(seen[k]["status"]=="ok" for k in (a,b)):
                    need(value(seen[a]["answer"])==value(seen[b]["answer"]), "zero-call leak or RNG mismatch")
                both.append(tuple(map(min,zip(interval(a),interval(b)))))
            per[g["category"],g["family"]].append((*both[0],*both[1],*map(min,zip(*both))))
    categories=defaultdict(list)
    for (cat,fam),v in per.items():
        categories[cat].append(list(map(mean,zip(*v))))
    macro=list(map(mean,zip(*(list(map(mean,zip(*v))) for v in categories.values()))))
    return dict(zip(("change_lo","change_hi","stable_lo","stable_hi","all4_lo","all4_hi"),macro),
                n_rows=len(seen),n_groups=len(groups),n_seeds=len(seeds))

if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("usage: python check_pairs.py PLAN.json RECORDS.jsonl")
    print(json.dumps(score(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig")),
                           rows(sys.argv[2])),sort_keys=True))

"""Descriptive coverage of *the same* builds. No model fitting or new seeds."""
from rp_scores5 import *
from collections import Counter
from itertools import permutations


def main():
    gate(270000000,False)
    by=defaultdict(dict)
    for ref in read(TRAIN/"standard-complete.json.gz")["refs"]:
        item=read_ref(ref)
        seq=[x for x in item["rows"] if x["mode"]==MODES[0]]
        assert [x["k"] for x in seq]==list(range(4))
        by[item["key"]][item["enemy"]]=seq
    assert len(by)==768
    kinds={t["key"]:t["kind"] for t in read(MASTER)["parts"]["broad"]}
    builds=[]
    raw=[]
    for k in sorted(by):
        r=by[k]
        assert set(r)==set(BOSS)
        seed=r[BOSS[0]][0]["seed"]
        total={e:sum(int(x["won"]) for x in r[e]) for e in BOSS}
        code="".join(e[0] for e in BOSS if total[e])
        twice="".join(e[0] for e in BOSS if total[e]>=2)
        builds.append(dict(seed=seed,key=k,kind=kinds[k],at_least_one=code or "-",two_or_more=twice or "-",
              breadth=len(code),repeat=len(twice),**{e[0]:n for e,n in total.items()}))
        # Crossed halves remove direct sharing of the deciding trials.
        for first in BOSS:
            for half in range(2):
                win=sum(v["won"] for v in r[first][half::2])
                last=1-half
                for enemy in BOSS:
                    hit=sum(x["won"] for x in r[enemy][last::2])
                    raw.append(dict(seed=seed,key=k,select=first,enemy=enemy,fold=half,
                                uniform=kinds[k]=="uniform",source=win,replication=hit,p=hit/2))
    table("standard/coverage",builds)
    counts=Counter((t["at_least_one"],t["two_or_more"]) for t in builds)
    table("standard/by_pair",[dict(once=a,twice=b,n=n) for (a,b),n in sorted(counts.items())])
    table("standard/worlds",[dict(seed=s,n=len(v),wins=sum(t["breadth"]>0 for t in v),
          single=sum(t["breadth"]==1 for t in v),triple=sum(t["breadth"]==3 for t in v),
          repeated_triple=sum(t["repeat"]==3 for t in v)) for s in sorted({x["seed"] for x in builds})
          for v in [[t for t in builds if t["seed"]==s]]])
    checks=[]
    for a in BOSS:
        for b in BOSS:
            for label,condition in (("0",lambda v:v==0),("1+",lambda v:v>0),("2",lambda v:v==2)):
                group=[t for t in raw if t["select"]==a and t["enemy"]==b and condition(t["source"])]
                checks.append(dict(select=a,enemy=b,first=label,rows=len(group),builds=len({x["key"] for x in group}),
                              attempts=2*len(group),wins=sum(t["replication"] for t in group),**explain(group,"p")))
    table("standard/split",checks)
    print(Counter(t["at_least_one"] for t in builds),Counter(t["two_or_more"] for t in builds))
    print([(r["select"][0],r["enemy"][0],r["worlds"],round(r["mean"],3)) for r in checks if r["first"]=="1+"])


if __name__=="__main__":
    main()

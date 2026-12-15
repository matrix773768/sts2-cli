"""Same visible candidate selector for all arms. No access to paid online results."""
from rp_features3 import digest
from collections import Counter

LIMIT=6
PASSES=[("qualify",4,LIMIT),("screen",16,2),("confirm",48,1)]


def labels(t):
    x=t["public"]
    return Counter(["card="+digest(c) for c in x["cards"]]+["relic="+str(v[0]) for v in x["relics"]]+
                   ["event="+o for o in x["tinker_history"]])


def distance(a,b):
    return 1-sum((a&b).values())/max(1,sum((a|b).values()))


def blind(rows,cap):
    pool=[]
    for row in rows:
        if row["cpu"]>cap or not row.get("marks") or row["status"] not in ("Death","Victory"):
            continue
        # Deliberately discard all scheduler information before selection.
        pool.append({k:row[k] for k in ("marks","mechanism","public","index","entrance","seed")})
    if not pool:
        return []
    tokens={t["index"]:labels(t) for t in pool}
    chosen=[]
    def area(t):
        x=t["public"]
        return x["hp"]/100+len(x["potions"])*.095+.32*int(x["tail"] or x["fairy"])
    def stage(t):
        m=t["marks"]
        return (len(m),m[-1]["z"],m[-1]["hp"])
    def reserve(t):
        m=t["marks"]
        return (len(m),m[-1]["hp"]+.20*m[-1]["z"]*100,area(t))
    def separate(t):
        return min(distance(tokens[t["index"]],tokens[v["index"]]) for v in chosen)
    def channel(t):
        return (int(len(t["marks"])==1),t["marks"][0]["z"],area(t))
    def sample(t):
        return digest(["rp3-ordinary",t["seed"],t["index"]])
    for kind,score in [("fixed",stage),("reserve",reserve),("resource",area),("failed-first",channel),
                       ("diverse",separate),("ordinary",sample)]:
        unique=[v for v in pool if all(v["entrance"]!=w["entrance"] for w in chosen)]
        if not unique:
            break
        varied=[v for v in unique if all(v["mechanism"]!=w["mechanism"] for w in chosen)]
        candidate=max(varied or unique,key=lambda t:(score(t),-t["index"]))
        chosen.append(dict(index=candidate["index"],kind=kind,entrance=candidate["entrance"],
                           mechanism=candidate["mechanism"]))
    return chosen


def promote(items,n):
    # Single-fold ranking. No accumulation of favorable early outcomes into the next fold.
    def rank(pair):
        idx,m=pair
        return m["p12"],m["z12"],m["p1"],m["z1"],m["carry"],-idx
    return [k for k,m in sorted(items.items(),key=rank,reverse=True)[:n]]


def stable(screen,confirm):
    assert screen["n"]==16 and confirm["n"]==48
    return screen["wins"]>=1 and confirm["wins"]>=5

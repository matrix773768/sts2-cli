"""Blind-slate readouts. Only measure ranking on the tested union."""
from rp_summary3 import interval,fold
from rp_features3 import mean
from rp_select3 import promote
from itertools import combinations

ARMS=("original","resource","full")


def cost(data):
    rows=[r for t in data.values() for w in t.values() for v in w.values() for r in v["rows"]]
    return dict(n=len(rows),cpu=sum(v["cpu"] for v in rows),first=sum(len(v["bouts"])==2 for v in rows),
                wins=sum(v["win"] for v in rows))


def diagnostic(pool,pred,key):
    if len(pool)<2:
        return None
    pairs=[(a,b) for a,b in combinations(pool,2) if abs(pool[a]["z1"]-pool[b]["z1"])>=.1]
    ranking=sorted(pool,key=lambda i:(-pred[str(i)][key],i))
    def score(a,b):
        x=pred[str(a)][key]-pred[str(b)][key]
        return float(x*(pool[a]["z1"]-pool[b]["z1"])>0) if abs(x)>1e-12 else .5
    return dict(rank=mean(score(a,b) for a,b in pairs),n=len(pool),pairs=len(pairs),
        mae=mean(abs(v["z1"]-pred[str(i)][key]) for i,v in pool.items()),
        top=pool[ranking[0]]["z1"],first=pool[ranking[0]]["first"],
        best_rank=1+ranking.index(max(ranking,key=lambda i:pool[i]["z1"])),
        bottom_half_first=sum(pool[i]["first"] for i in ranking[(len(pool)+1)//2:]),
        total=sum(t["first"] for t in pool.values()))


def report(panel,rosters,model):
    out={}
    folds=panel["folds"]
    stats={}
    registry=panel["cohort"]["entries"]
    for owner,t in registry.items():
        tables={phase:{v["entry"]["index"]:v for v in ledger[owner].values()} for phase,ledger in folds.items()}
        for phase,g in tables.items():
            assert set(g)=={j for ids in rosters[phase][owner].values() for j in ids}
        scores=model["lists"].get(owner,{}).get("predictions",{})
        qual={i:v["metrics"] for i,v in tables["qualify"].items()}
        stats[owner]={k:diagnostic(qual,scores,k) for k in ("small","full")}
        entry={}
        for arm in ARMS:
            selected={p:z[owner][arm] for p,z in rosters.items()}
            assert selected["qualify"]==t["rosters"][arm]
            for q,p,n in [("qualify","screen",2),("screen","confirm",1)]:
                assert selected[p]==promote({j:tables[q][j]["metrics"] for j in selected[q]},n)
            limited={k:{owner:{v["entry"]["key"]:v for i,v in g.items() if i in selected[k]}} for k,g in tables.items()}
            z=fold(owner,limited)
            entry[arm]=dict(sets=selected,result=z,omitted=t["omitted"][arm],
                new=bool(z and z["entry"]["index"] in t["omitted"][arm]),cost=cost(limited))
        out[owner]=entry
    groups={}
    for arm in ARMS:
        z=[t[arm] for t in out.values()]
        used=[t["result"] for t in z if t["result"]]
        conf=[t["confirm"] for t in used]
        groups[arm]=dict(n=len(used),stable=sum(v["stable"] for v in used),
            newly_chosen=sum(t["new"] for t in z),new_slate=sum(len(t["omitted"]) for t in z),
            nominal={k:sum(t["cost"][k] for t in z) for k in ("n","first","wins","cpu")},
            confirm={k:sum(t[k] for t in conf) for k in ("n","first","wins","saved","tails")},
            rates={k:mean(t[k] for t in conf) for k in ("p1","z1","p12","z12","carry")},
            hp_after=mean(t["hp_after"] for t in conf for _ in range(t["first"])),
            z2=mean(t["z2"] for t in conf for _ in range(t["first"])))
    pairs={}
    for a,b in [("full","original"),("full","resource"),("resource","original")]:
        pairs[a+"-"+b]={k:interval([t[a]["result"]["confirm"][k]-t[b]["result"]["confirm"][k]
                            for t in out.values() if t[a]["result"]]) for k in ("p1","p12","z1","z12","carry")}
    return dict(groups=groups,worlds=out,contrasts=pairs,tests=stats,unique=cost(folds),
           conditional_union={k:{q:mean(v[k][q] for v in stats.values() if v[k] and v[k][q] is not None)
               for q in ("mae","top","rank")} for k in ("small","full")})

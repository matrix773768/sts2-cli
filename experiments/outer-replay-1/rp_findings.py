"""Recomputable descriptive analyses. Population units are always explicit."""
from rp_stats import *
from math import sqrt


def association(pairs):
    n=len(pairs)
    if n<2:
        return None
    x,y=zip(*pairs)
    a,b=fmean(x),fmean(y)
    div=sqrt(sum((t-a)**2 for t in x)*sum((t-b)**2 for t in y))
    return round(sum((u-a)*(v-b) for u,v in pairs)/div,5) if div>0 else None


def test_model(groups,means):
    # The unassisted comparison arms were never used to fit the readout.
    data=defaultdict(list)
    for g in groups:
        if g["arm"] not in ("C","G"):
            continue
        for d in g["rows"]:
            if not d["inside"] or not valid(d):
                continue
            for m in d["marks"]:
                data[g["seed"]].append(m)
    out=[]
    for seed,values in sorted(data.items()):
        groups_by_enemy=defaultdict(list)
        distinct={}
        for v in values:
            key=(v["enemy"],v["build"],v["hp_pre"],str(v["pot"]),str(v["charge"]))
            distinct.setdefault(key,v)
        observations=list(distinct.values())
        for m in observations:
            groups_by_enemy[m["enemy"]].append(m)
        signs=[]
        for sub in groups_by_enemy.values():
            for i,t in enumerate(sub):
                for r in sub[:i]:
                    if abs(t["z"]-r["z"])>=.1:
                        order=(t["z"]-r["z"])*(t["prediction"]-r["prediction"])
                        signs.append(1. if order>0 else .5 if order==0 else 0.)
        out.append(dict(seed=seed,n=len(observations),pairs=len(signs),ranking=avg(signs),
            model=avg(abs(m["prediction"]-m["z"]) for m in observations),
            enemy=avg(abs(means[m["enemy"]]-m["z"]) for m in observations)))
    return dict(worlds=out,mae_improvement=cluster([x["enemy"]-x["model"] for x in out]),
        ranking=cluster([x["ranking"] for x in out if x["ranking"] is not None]))


def diagnose(groups):
    rows=[d for g in groups for d in g["rows"] if d["inside"] and valid(d)]
    marks=[(d["seed"],m) for d in rows for m in d["marks"]]
    cohorts={}
    for e in sorted({m["enemy"] for _,m in marks}):
        v=[m for _,m in marks if m["enemy"]==e]
        cohorts[e]=dict(n=len(v),searches=sum(x["searches"] for x in v),legal=sum(x["legal"] for x in v),
            tried=sum(x["tried"] for x in v),actor_first=sum(x["firsts"] for x in v),
            with_potions=sum(bool(x["pot"]) for x in v),drink=sum(x["drink"] for x in v),
            discard=sum(x["discard"] for x in v),ever_discard=sum(x["discard"]>0 for x in v),
            any_revive=sum(any(q[0]=="LizardTail" and q[1]==0 for q in x["charge"]) for x in v))
    menus=Counter()
    for d in rows:
        menus.update(d.get("smith",{}))
    movement={}
    for arm in "CGOL":
        eligible=[d for d in rows if d["arm"]==arm and "new_streak" in d]
        movement[arm]=dict(audited=len(eligible),multi=sum(x["new_streak"]>=2 for x in eligible),
            long=sum(x["new_streak"]>=5 for x in eligible),steps=quant(x["new_streak"] for x in eligible))
    return dict(coverage=cohorts,smith=dict(menus),movement=movement)


def validation(cases):
    by=defaultdict(list)
    pivots=defaultdict(dict)
    for r in cases:
        t=r["measured"]
        by[(r["id"],r["case"],t["stage"])].append(t)
    groups=[]
    for (name,context,stage),points in by.items():
        z=[t["mark"]["z"] for t in sorted(points,key=lambda x:x["index"])]
        groups.append(dict(name=name,context=context,stage=stage,enemy=points[0]["enemy"],
            wins=sum(t["win"] for t in points),mean=avg(z),n=len(points),exit=avg(t["exit"] for t in points)))
        if len(z)>1:
            pivots[(context,stage)][name]=[avg(z[::2]),avg(z[1::2])]
    return dict(rows=groups,split=[dict(context=k[0],stage=k[1],n=len(val),
        r=association(list(val.values()))) for k,val in pivots.items() if len(val)>2])


def pursue(rows):
    fresh={}
    elapsed=0
    hit=None
    for t in rows:
        elapsed+=t["cpu"]
        if hit is None and t["status"]=="Victory":
            hit=dict(trial=t["trial"],completed_cpu=elapsed)
        if valid(t):
            fresh.setdefault(t["trace"],t)
    return dict(attempts=len(rows),cpu=elapsed,distinct=len(fresh),first=hit,
        stages=dist(len(t["marks"]) for t in fresh.values()),statuses=dist(t["status"] for t in rows),
        best=[max(((t["marks"][s]["z"],t["trial"]) for t in fresh.values() if len(t["marks"])>s),
                  default=None) for s in (0,1)],
        victories=sum(t["status"]=="Victory" for t in fresh.values()))


def growth(items):
    changes=[]
    by=defaultdict(list)
    for x in items:
        by[x["case"]].append(x)
    for k,points in by.items():
        for p,q in zip(points,points[1:]):
            def cards(v):
                return Counter(c+"+"*u for c,u in v["cards"])
            def relics(v):
                return Counter(c for c,_ in v["relics"])
            for stage in (3,4):
                def arm(x):
                    return {r["label"]["index"]:r["label"] for r in x["marks"] if r["label"]["stage"]==stage}
                left,right=arm(p),arm(q)
                ids=sorted(set(left)&set(right))
                if not ids:
                    continue
                assert all(left[i]["key"]==right[i]["key"] and left[i]["actor"]==right[i]["actor"] for i in ids)
                a,b=[[v[i]["mark"]["z"] for i in ids] for v in (left,right)]
                changes.append(dict(seed=p["seed"],case=k,stage=stage,n=len(ids),enemy=left[ids[0]]["enemy"],
                    begin=p["floor"],end=q["floor"],before=avg(a),after=avg(b),delta=round(avg(b)-avg(a),5),
                    positive=sum(x<y for x,y in zip(a,b)),negative=sum(x>y for x,y in zip(a,b)),
                    picked=sorted((cards(q)-cards(p)).elements()),removed=sorted((cards(p)-cards(q)).elements()),
                    relics=sorted((relics(q)-relics(p)).elements()),start_potions=p["potions"],end_potions=q["potions"]))
    return changes

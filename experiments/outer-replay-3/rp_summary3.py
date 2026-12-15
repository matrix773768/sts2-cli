"""World-weighted accounting with a separate conditional-on-reaching estimand."""
from collections import Counter,defaultdict
from random import Random
from statistics import fmean,median
from rp_features3 import mean,metrics
from rp_select3 import stable

OK=("Death","Victory")


def record(t):
    return len(t.get("marks",[]))


def distribution(xs):
    return dict(n=len(xs),mean=mean(xs),median=median(xs) if xs else None,
                lo=min(xs,default=None),hi=max(xs,default=None))


def shape(rows):
    n=len(rows)
    g=Counter(rows)
    return dict(types=len(g),mode=max(g.values(),default=0),
                share=max(g.values())/n if n else None,
                hhi=sum(v*v for v in g.values())/n**2 if n else None)


def world(data,plan):
    d=data["meta"]
    cap=plan["cap"]
    rows=data["rows"]
    x=[v for v in rows if v["inside"]]
    tech=[v for v in x if v["status"] not in OK]
    goals=[v for v in x if v["status"]=="Victory"]
    reached=[v for v in x if record(v)]
    last=[v for v in reached if record(v)==2]
    seats=[v for v in x if v["source"]=="evolve"]
    descendants={v["origin"] for v in seats}
    genes={v["index"]:v["lineage"] for v in x if v.get("lineage")}
    dips={k for k,g in genes.items() if g["regress"]}
    a=d["method"]
    censored=bool(tech) or d["reason"] in ("truncated","deadline")
    curves=[]
    for b in plan["points"]:
        hits=[v for v in goals if v["cpu"]<=b]
        end=hits[0]["cpu"] if hits else b
        uncertain=any(v["cpu"]<=b for v in tech) or (d["spent"]<b and censored)
        curves.append(dict(cpu=b,solved=int(bool(hits)),upper=int(bool(hits or uncertain)),
                    restricted=end,first=int(any(v["cpu"]<=b for v in reached)),
                    last=int(any(v["cpu"]<=b for v in last))))
    leader=goals[0] if goals else None
    return dict(arm=a,seed=d["seed"],n=len(x),spent=d["spent"],cap=cap,reason=d["reason"],
        outcomes=dict(Counter(v["status"] for v in x)),technical=len(tech),
        upper=int(bool(goals or censored)),first_win=leader["cpu"] if goals else None,
        victory=leader["index"] if goals else None,restricted=leader["cpu"] if goals else cap,
        solved=int(bool(goals)),wins=len(goals),curves=curves,
        pass2=int(any(v.get("act")==3 or 2 in v.get("stages",[]) for v in x)),
        first=int(bool(reached)),last=int(bool(last)),n1=len(reached),n2=len(last),
        time1=reached[0]["cpu"] if reached else None,time2=last[0]["cpu"] if last else None,
        depth=max((g["depth"] for g in genes.values()),default=0),dips=len(dips),reused=len(descendants&dips),
        evolve=len(seats),distinct_parents=len(descendants),
        parents=shape([v["origin"] for v in seats]),
        reach_modes=shape([v["mechanism"] for v in reached]),
        last_modes=shape([v["mechanism"] for v in last]),
        precise=len({v["entrance"] for v in reached}),rich=len({v["full_features"] for v in reached}),
        act_rollback=dict(Counter(str(v["back"][0]) for v in seats)),
        tree=sum(v["tree"] for v in rows),assay=sum(v["assay"]["cost"] for v in rows if v["assay"]),
        surplus=max(0,d["spent"]-cap),outside=len(rows)-len(x),past_wins=sum(v["status"]=="Victory" for v in rows[len(x):]),
        proof=data["proof"],feedback=feedback(x,cap) if a=="R" else None)


def feedback(rows,cap):
    eligible={v["index"] for v in rows if record(v)}
    got={j for j in eligible if record(rows[j])==2}
    e=[v["assay"] for v in rows if v["assay"] and v["end"]<=cap]
    f=[v["feedback"] for v in rows if v.get("feedback")]
    ref=[v for v in f if "owner" in v]
    seen=set()
    refresh=[]
    counts=Counter()
    by_source=Counter()
    for q in e:
        j=q["owner"]
        seen.add(j)
        if q["before"]:
            prev=q["before"]
            curr=metrics(q["rows"])
            refresh.append(dict(owner=j,source=q["source"],n=prev["n"],old=prev,new=curr,
                                total=q["after"],keys=[t["index"] for t in q["rows"]]))
        else:
            counts.update(rows[j].get("kinds",[]))
        by_source[q["source"]]+=1
    used={v["owner"] for v in ref}
    changed=[v for v in f if v["changed_parent"]]
    return dict(known=len(seen),unknown=len(eligible-seen),known_last=len(got&seen),unknown_last=len(got-seen),
        coverage=dict(counts),channels=dict(by_source),reason=dict(Counter(v["reason"] for v in f)),
        paid_batches=len(e),keys=sum(len(x["rows"]) for x in e),
        y1=sum(len(t["bouts"])==2 for x in e for t in x["rows"]),y12=sum(t["win"] for x in e for t in x["rows"]),
        used=len(used),invoked=len(ref),changed=sum(v["changed"] for v in f),
        changed_parent=len(changed),weak_due=sum(v["weak_original"] for v in changed),
        zero_used=sum(not v["feedback"]["first"] for v in changed),
        zero_chain=sum(not v["feedback"]["wins"] for v in changed),
        changed_dead=sum(rows[v["owner"]]["status"]=="Death" for v in changed),
        earlier=sum(v.get("earlier",False) for v in changed),refresh=refresh)


def fold(world_id,panels):
    items={k:panel[world_id] for k,panel in panels.items()}
    candidates=items["confirm"]
    if not candidates:
        assert all(not x for x in items.values())
        return None
    key,=candidates
    t=candidates[key]
    m=t["metrics"]
    s=items["screen"][key]["metrics"]
    following=[x["bouts"][1] for x in t["rows"] if len(x["bouts"])==2]
    return dict(key=key,entry=t["entry"],screen=s,confirm=m,qualify=items["qualify"][key]["metrics"],
        stable=int(stable(s,m)),positive=int(m["wins"]>0),last_hp=distribution([v["mark"]["hp"] for v in following]),
        slots=dict(Counter(str(len(v["entry"]["potions"])) for v in following)),
        cpu={k:sum(v["cpu"] for it in group.values() for v in it["rows"]) for k,group in items.items()})


def interval(items,seed=392):
    if not items:
        return None
    n=len(items)
    rng=Random(seed)
    # The random unit is one paired world. These are descriptive, not power guarantees.
    values=sorted(fmean(rng.choices(items,k=n)) for _ in range(5000))
    return dict(mean=fmean(items),lower=values[124],upper=values[4874],n=n,
        pos=sum(x>0 for x in items),neg=sum(x<0 for x in items),tie=sum(x==0 for x in items))


def pair(worlds,left,right):
    table={(x["seed"],x["arm"]):x for x in worlds}
    seeds=sorted({s for s,a in table if a==left and (s,right) in table})
    if not seeds:
        return {}
    tuples=[(table[s,left],table[s,right]) for s in seeds]
    def compare(fn,pairs=tuples):
        return interval([fn(l)-fn(r) for l,r in pairs])
    before={k:compare(lambda t:t[k]) for k in ("first","last","solved","restricted","n1","n2","n","evolve")}
    before["mechanisms"]=compare(lambda t:t["reach_modes"]["types"])
    both=[(l,r) for l,r in tuples if l["readout"] and r["readout"]]
    cond={k:compare(lambda t:t["readout"]["confirm"][k],both) for k in ("p1","p12","z1","z12","carry")}
    for k in ("positive","stable"):
        before[k]=compare(lambda t:t["readout"][k] if t["readout"] else 0)
    for k in ("p1","p12","z12"):
        # Value of finding and delivering a usable entry, not a synthetic combat label.
        before["yield_"+k]=compare(lambda t:t["readout"]["confirm"][k] if t["readout"] else 0)
    return dict(seeds=seeds,matched=[x["seed"] for x,y in both],all=before,conditional=cond)


def aggregate(worlds):
    groups={}
    for arm in sorted({v["arm"] for v in worlds}):
        owners=[v for v in worlds if v["arm"]==arm]
        result=[v["readout"] for v in owners if v["readout"]]
        curve=[]
        for i,q in enumerate(owners[0]["curves"]):
            tests=[d["curves"][i] for d in owners]
            curve.append(dict(cpu=q["cpu"],mean_restricted=mean(t["restricted"] for t in tests),
                    **{k:sum(t[k] for t in tests) for k in ("first","last","solved","upper")}))
        costs=Counter()
        proofs=Counter()
        for d in owners:
            for k in ("tree","feedback"):
                proofs.update(d["proof"][k])
            for k in ("tree","assay","spent","surplus"):
                costs[k]+=d[k]
        hits=sum(x["stable"] for x in result)
        anywin=sum(x["positive"] for x in result)
        total={k:sum(d[k] for d in owners) for k in ("pass2","first","last","solved","n1","n2","n",
                        "technical","wins","evolve","distinct_parents","dips","reused","past_wins")}
        groups[arm]=dict(worlds=len(owners),totals=total,costs=dict(costs),proof=dict(proofs),curve=curve,
            readout=dict(n=len(result),stable=hits,positive=anywin,
                stable_per_1k=1000*hits/costs["spent"],positive_per_1k=1000*anywin/costs["spent"],
                **{k:mean(t["confirm"][k] for t in result) for k in ("p1","p12","z1","z12","carry")}))
    return dict(groups=groups,pairs={a+"-"+b:pair(worlds,a,b) for a,b in (("R","H"),("H","C"),("R","C"))})

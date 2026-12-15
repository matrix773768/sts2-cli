"""Readback functions. The independent assignment is always an original world."""
from collections import Counter,defaultdict
from math import sqrt
from statistics import fmean,median
from random import Random


def avg(xs):
    values=list(xs)
    return fmean(values) if values else None


def wilson(w,n):
    if not n:
        return None
    z=1.95996398454
    m=(w+z*z/2)/(n+z*z)
    half=z*sqrt(w*(n-w)/n+z*z/4)/(n+z*z)
    return [max(0,m-half),min(1,m+half)]


def paired(delta):
    n=len(delta)
    assert n
    rng=Random(41991)
    boot=sorted(fmean(rng.choices(delta,k=n)) for _ in range(5000))
    return dict(n=n,mean=fmean(delta),interval=[boot[124],boot[4874]],
                better=sum(v>0 for v in delta),worse=sum(v<0 for v in delta))


def regression(items):
    groups=defaultdict(list)
    for item in items:
        v=item["pair"]
        if item["case"]["case"]!="stall":
            assert v[0]["trace"]==v[1]["trace"] and v[0]["fights"]==v[1]["fights"]
        for a in v:
            groups[item["case"]["case"],a["who"]].append(a)
    out=[]
    for (case,who),rows in groups.items():
        f=[x for t in rows for x in t["fights"]]
        out.append(dict(case=case,who=who,n=len(rows),fights=len(f),won=sum(x["won"] for x in f),
            death=sum(t["code"]=="Death" for t in rows),technical=sum(t["code"]=="Truncated" for t in rows),
            steps=sum(t["steps"] for t in rows),moves=sum(t["moves"] for t in rows),
            loss=sum(x["loss"] for x in f),growth=sum(x["after"][0]-x["before"][0] for x in f),
            guard=sum(len(t["recovery"]) for t in rows),cpu=sum(t["cpu"] for t in rows),
            wall=sum(t["wall"] for t in rows),tiers=dict(Counter(x["tier"] for x in f))))
    return out


def tail(state):
    return int(any(a=="LizardTail" and b==0 and c for a,b,c in state["native_counters"]))


def count(s):
    return len(s["potions"])


def sequential(rows):
    out=[]
    ids=defaultdict(list)
    for row in rows:
        ids[row["tag"],row["candidate"]].append(row)
    for (fold,name),group in sorted(ids.items()):
        n=len(group)
        a=[r["bouts"][0] for r in group]
        b=[r["bouts"][1] for r in group if len(r["bouts"])==2]
        assert sum(f["mark"]["won"] for f in a)==len(b)
        wins=sum(t["win"] for t in group)
        assert sum(t["mark"]["won"] for t in b)==wins
        hp=[x["entry"]["hp"] for x in b]
        assert len({r["before"] for r in group})==1
        detail=dict(fold=fold,candidate=name,seed=group[0]["seed"],id=group[0]["who"],
            enemy=a[0]["mark"]["enemy"],n=n,start=a[0]["before"]["hp"],
            pot=count(a[0]["before"]),revive=tail(a[0]["before"]),first=len(b),
            z1=avg(t["mark"]["z"] for t in a),after=avg(f["after"]["hp"] for f in a if f["mark"]["won"]),
            second=b[0]["mark"]["enemy"] if b else None,entry=avg(hp),median=median(hp) if hp else None,
            low=min(hp,default=None),high=max(hp,default=None),potions=sum(count(x["entry"]) for x in b),
            tails=sum(tail(x["entry"]) for x in b),z2=avg(t["mark"]["z"] for t in b),win=wins,rate=wins/n,
            interval=wilson(wins,n),drinks=sum(t["drink"] for t in a),discard=sum(t["discard"] for t in a),
            reranked=sum(t["changed"] for t in group),cpu=sum(t["cpu"] for t in group),
            proof=sum(t["proof"] for t in group),steps=sum(t["steps"] for t in group))
        out.append(detail)
    return out


def final_family(initial,rows):
    by=defaultdict(list)
    keys={}
    for v in rows:
        if v["tag"]=="family-verify":
            assert keys.setdefault(v["index"],v["key"])==v["key"]
            by[v["candidate"]].append(v)
    assert set(by)=={x["key"] for x in initial} and len(keys)==48
    out=[]
    for x in initial:
        group=sorted(by[x["key"]],key=lambda t:t["index"])
        assert [t["index"] for t in group]==list(range(48))
        last=[r["bouts"][1] for r in group if len(r["bouts"])==2]
        wins=[t["index"] for t in group if t["win"]]
        if int(x["confirmed"]):
            assert int(x["first48"])==len(last) and int(x["chain48"])==len(wins)
        out.append(dict(key=x["key"],original=x["status"],hp=int(x["hp"]),screen4=int(x["shuffle"]),
            independent24=int(x["independent"]),first16=int(x["first16"]),chain16=int(x["chain16"]),
            added=not int(x["confirmed"]),first48=len(last),chain48=len(wins),
            last_hp=median(t["entry"]["hp"] for t in last) if last else None,
            interval=wilson(len(wins),48),passed=int(x["chain16"])>=1 and len(wins)>=5,indices=wins))
    return out


def entry_audit(data):
    """Keep the immutable outer snapshots and the HP read from the combat frame separate."""
    groups=defaultdict(list)
    for row in data["rows"]:
        for i,bout in enumerate(row["bouts"],1):
            groups[row["tag"],row["candidate"],row["seed"],i].append(bout)
    out=[]
    for (tag,name,seed,boss),items in sorted(groups.items()):
        outer=[b["entry"]["hp"] for b in items]
        effective=[b["mark"]["hp"] for b in items]
        out.append(dict(fold=tag,candidate=name,seed=seed,boss=boss,n=len(items),
            enemy=items[0]["mark"]["enemy"],wins=sum(b["mark"]["won"] for b in items),
            outer_median=median(outer),combat_median=median(effective),
            combat_min=min(effective),combat_max=max(effective),combat_total=sum(effective),
            mismatch=sum(x!=y for x,y in zip(outer,effective)),
            delta_min=min(x-y for x,y in zip(effective,outer)),delta_max=max(x-y for x,y in zip(effective,outer))))
    return out


def arrivals(data,combat=False):
    groups=defaultdict(list)
    specs={t["key"]:t for t in data["plan"]["settings"]}
    for row in data["rows"]:
        t=specs[row["candidate"]]
        assert row["before"]==t["state"] and row["origin"]==t["ref"]
        groups[t["arm"],t["seed"],t["original"],t["inside"]].append(row)
    out=[]
    for (arm,seed,status,inside),rows in sorted(groups.items()):
        routes=sorted({t["candidate"] for t in rows})
        assert len(rows)==8*len(routes)
        orig=[specs[k]["hp"] for k in routes]
        last=[r for r in rows if len(r["bouts"])==2]
        source="mark" if combat else "entry"
        hp=[r["bouts"][1][source]["hp"] for r in last]
        out.append(dict(arm=arm,seed=seed,original=status,inside=inside,routes=len(routes),
            states=len({t["before"] for t in rows}),original_hp_median=median(orig),
            original_hp_max=max(orig),first_enemy=rows[0]["bouts"][0]["mark"]["enemy"],
            n=len(rows),first=len(last),routes_repeating=len({t["candidate"] for t in last}),
            median=median(hp) if hp else None,high=max(hp,default=None),
            more_hp=sum(r["bouts"][1][source]["hp"]>specs[r["candidate"]]["hp"] for r in last),
            last_enemy=last[0]["bouts"][1]["mark"]["enemy"] if last else None,
            peak=max((t["bouts"][1]["mark"]["z"] for t in last),default=None),
            win=sum(t["win"] for t in rows),winning_routes=len({t["candidate"] for t in rows if t["win"]})))
    return out


def resource_effect(rows):
    table=defaultdict(dict)
    for r in rows:
        table[r["candidate"].split("-O96")[0],r["key"]][r["who"]]=r
    by=defaultdict(list)
    for _,d in sorted(table.items()):
        base=d["O96"]
        for who,r in d.items():
            if who=="O96":
                continue
            assert all(base[k]==r[k] for k in ("actor","key","before","cut","origin"))
            assert base["bouts"][0]["entry"]==r["bouts"][0]["entry"]
            by[who].append((base,r))
    summary=[]
    for who,pairs in by.items():
        summary.append(dict(who=who,paired=len(pairs),seeds=len({v["seed"] for u,v in pairs}),
            different=sum(u["bouts"][0]["play"]!=v["bouts"][0]["play"] for u,v in pairs),
            change=sum(v["changed"] for u,v in pairs),
            lost_first=sum(len(u["bouts"])>len(v["bouts"]) for u,v in pairs),
            added_first=sum(len(v["bouts"])>len(u["bouts"]) for u,v in pairs),
            delta_hp_common=avg(v["bouts"][1]["entry"]["hp"]-u["bouts"][1]["entry"]["hp"]
                      for u,v in pairs if len(u["bouts"])==len(v["bouts"])==2)))
        for side,method in enumerate(("base","changed")):
            subset=[t[side] for t in pairs]
            b=[t["bouts"][1]["entry"] for t in subset if len(t["bouts"])==2]
            summary[-1][method]=dict(first=len(b),hp=avg(t["hp"] for t in b),potions=sum(map(count,b)),
                tail=sum(map(tail,b)),wins=sum(t["win"] for t in subset),
                drinks=sum(t["bouts"][0]["drink"] for t in subset),discard=sum(t["bouts"][0]["discard"] for t in subset))
    return summary


def world(g,cap):
    rows=[x for x in g["rows"] if x["cpu"]<=cap]
    wins=[t for t in rows if t["status"]=="Victory"]
    solved=bool(wins)
    r=[t for t in rows if t["status"] in ("Death","Victory")]
    z=[t for t in r if t.get("marks")]
    v=[t for t in z if len(t["marks"])==2]
    e=[t for t in rows if t["source"]=="evolve"]
    gene={t["index"]:t.get("lineage",{}) for t in r}
    parents={t["origin"] for t in e}
    donor=[t for t in e if t["selected"].get("donor") is not None]
    late=[t for t in r if t.get("observed",{}).get("terminal",0)]
    valid_ids={t["index"] for t in r}
    active_trace={t["trace"] for t in r}
    covered=g["arm"]=="A" or solved or g["rows"] and g["rows"][-1]["cpu"]>=cap
    missing=len(rows)-len(r)
    c=sum(t["increment"] for t in rows)
    ev=sum(t["increment"] for t in e)
    cross=sum(t.get("renewal",{}).get("cross",0) for t in e)
    return dict(arm=g["arm"],seed=g["seed"],cap=cap,reached_budget=int(bool(covered)),
        stop=g["stop"],n=len(rows),settled=len(r),technical=missing,won=int(solved),
        upper=int(solved or not covered or missing>0),
        first_cost=wins[0]["cpu"] if solved else None,restricted=wins[0]["cpu"] if solved else cap,
        cpu=c,broad=c-ev,evolve=ev,run=sum(t.get("cpu_run",0) for t in rows),
        proof=sum(t.get("cpu_proof",0) for t in rows),
        a2=int(any(t.get("act")==3 or t in z for t in r)),
        reach=int(bool(z)),first=len(z),distinct_first=len({t["marks"][0]["build"] for t in z}),
        first_won=sum(t["marks"][0]["won"] for t in z),reach4=int(bool(v)),last=len(v),
        last_unique=len({t["marks"][-1]["build"] for t in v}),
        high1=max((t["marks"][0]["z"] for t in z),default=None),
        high2=max((t["marks"][-1]["z"] for t in v),default=None),
        traces=len(active_trace),duplicates=len(r)-len(active_trace),
        terminal_builds=len({t["terminal_group"] for t in r}),
        different_edges=len({t["selected"]["id"] for t in rows if t["selected"]}),
        steps=sum(t.get("actual",0) for t in rows),prefix=sum(t["prefix"] for t in rows),
        battles=sum(len(t.get("battles",[])) for t in rows),o96=sum(t.get("o96",0) for t in rows),
        recovery=sum(len(t.get("guard",[])) for t in rows),oracle=sum(t.get("oracle",{}).get("branches",0) for t in rows),
        origins=len({t["origin"] for t in rows if t["selected"]}),
        early=sum(t["back"] is not None and t["back"][0]==1 for t in rows),
        middle=sum(t["back"] is not None and t["back"][0]==2 for t in rows),
        late=sum(t["back"] is not None and t["back"][0]==3 for t in rows),
        evolve_trials=len(e),parents=len(parents),recombined=len(donor),cross=cross,
        evo_early=sum(t["back"][0]==1 for t in e),evo_middle=sum(t["back"][0]==2 for t in e),
        evo_late=sum(t["back"][0]==3 for t in e),depth=max((t.get("depth",0) for t in gene.values()),default=0),
        regress=sum(t.get("regress",False) for t in gene.values()),
        reused=sum(gene.get(i,{}).get("regress",False) for i in parents),
        came_back=sum(t.get("past_dip",False) and not t.get("regress") for t in gene.values()),
        from_dip=sum(gene[t["index"]].get("past_dip",False) for t in late),
        e_reach=sum(t["source"]=="evolve" for t in z),e_last=sum(t["source"]=="evolve" for t in v))


def curve(groups,caps):
    worlds=[]
    summary=[]
    contrasts={}
    for cap in caps:
        block=[world(g,cap) for g in groups]
        worlds+=block
        arms={arm:sorted((d for d in block if d["arm"]==arm),key=lambda t:t["seed"]) for arm in ("A","C","H")}
        for arm,items in arms.items():
            n=len(items)
            rollup={k:sum(t[k] for t in items) for k in items[0] if k not in ("seed","arm","cap","stop",
                    "first_cost","high1","high2","depth")}
            summary.append(dict(arm=arm,cap=cap,worlds=n,**rollup,depth=max(t["depth"] for t in items),
                max_z1=max((t["high1"] for t in items if t["high1"] is not None),default=None),
                max_z2=max((t["high2"] for t in items if t["high2"] is not None),default=None),
                throughput=1000*rollup["traces"]/max(rollup["cpu"],1e-10),
                mean_restricted=rollup["restricted"]/n,
                upper_endpoint=rollup["upper"]/n,observed=rollup["won"]/n))
        assert [x["seed"] for x in arms["H"]]==[x["seed"] for x in arms["C"]]
        contrasts[str(cap)]={key:paired([u[key]-v[key] for u,v in zip(arms["H"],arms["C"])])
                           for key in ("won","restricted","a2","reach","reach4","traces","first","last","distinct_first")}
    return dict(worlds=worlds,summary=summary,paired=contrasts)

"""Matched real-battle comparisons, case completeness, and measured execution costs."""
from collections import Counter,defaultdict

import numpy as np

from scale_portfolio_stats import Design
from special_portfolio_data import get
from verify_portfolio_paths import ARMS, ENCOUNTERS, JB, OUT, R0, R1, RAW, pin, save

PAIRS=tuple((a,JB) for a in ARMS if a!=JB)+((R0,"B-16384"),(R0,"N1-65536"),(R1,R0))


def quantiles(x):
    return np.quantile(x,[0.,.05,.25,.5,.75,.95,1.]).tolist()


def summary(rows,grouping):
    keys=[{**r,"encounter":r[grouping]} for r in rows] if grouping else [dict(r,encounter="all") for r in rows]
    design=Design(keys)
    entry=np.array([r["hp"] for r in rows])
    finals={name:np.array([r["arms"][name]["hp"] for r in rows]) for name in ARMS}
    wins={name:np.array([r["arms"][name]["win"] for r in rows],dtype=bool) for name in ARMS}
    pots={name:np.array([r["arms"][name]["potions"] for r in rows]) for name in ARMS}
    policies={}
    for name in ARMS:
        z=finals[name]
        w=wins[name]
        routes=[r["choices"][name] for r in rows]
        effect=entry-z
        policies[name]=dict(loss=float(design.mean(effect)),win=float(design.mean(w)),dead=int((~w).sum()),
                            potions=float(design.mean(pots[name])),picks=Counter(routes),
                            loss_quantiles=quantiles(effect),net_benefit=int((effect<0).sum()))
    contrasts={}
    for a,b in PAIRS:
        u,v=wins[a],wins[b]
        delta=finals[a]-finals[b]
        down=delta<0
        up=delta>0
        equal=delta==0
        changed=sum(r["arms"][a]["signature"]!=r["arms"][b]["signature"] for r in rows)
        contrasts[f"{a} vs {b}"]=dict(gain=design.summary(delta),potions=design.summary(pots[a]-pots[b]),
                                      won=int(u.sum()),lost=int((~u).sum()),rescue=int((u&~v).sum()),added=int((~u&v).sum()),
                                      positive=int(up.sum()),negative=int(down.sum()),equal=int(equal.sum()),
                                      positive_rate=float(design.mean(up)),negative_rate=float(design.mean(down)),
                                      equal_rate=float(design.mean(equal)),changed=changed,quantiles=quantiles(delta),
                                      distribution={str(d):n for d,n in sorted(Counter(int(d) for d in delta).items())})
    return dict(n=len(rows),coverage=Counter(r["encounter"] for r in rows),policies=policies,contrasts=contrasts)


def timings(rows,keys):
    out={}
    for name in keys:
        values=[v.get(name,0.) for v in rows]
        if values:
            out[name]=dict(sum=float(sum(values)),p50=float(np.median(values)),p95=float(np.quantile(values,.95)))
    return out


def gather(index):
    roster=get(index["roster"])
    raw={}
    routing={r["id"]:r for f in index["routing"] for r in get(f)["rows"]}
    for ref in index["unique"]:
        for r in get(ref)["rows"]:
            assert r["id"] not in raw
            raw[r["id"]]=r
    quality=Counter()
    errors=[]
    proof=Counter()
    costs=defaultdict(list)
    terminal=defaultdict(Counter)
    complete=[]
    for e in roster:
        key=e["id"]
        if key not in routing:
            quality["no verified public routing"]+=1
            continue
        if key not in raw:
            quality["battle not dispatched"]+=1
            continue
        row=raw[key]
        assert row["choices"]==routing[key]["choices"] and set(row["choices"])==set(ARMS)
        required=set(row["choices"].values())
        assert set(row["results"])==required
        for name,x in row["results"].items():
            proof[x["status"] if x["verified"] else "unverified:"+x["status"]]+=1
            if "timing" in x:
                costs[name].append(x["timing"])
            if x["verified"]:
                t=terminal[name]
                t.update(settled=1, opportunities=x["opportunities"], deferrals=len(x["deferrals"]),
                         battles_delayed=bool(x["deferrals"]), queries=x["queries"],deploy=x["deploy"],transitions=x["transitions"])
                t["max_streak"]=max(t["max_streak"],x["maximum_streak"])
                t["max_actions"]=max(t["max_actions"],x["steps"])
                t["max_no_hp"]=max(t["max_no_hp"],x["max_no_hp"])
                t["max_identical_public"]=max(t["max_identical_public"],x["max_identical_public"])
                for _,available,predicted in x["deferrals"]:
                    terminal[name]["delayed_HP_"+("up" if x["fight"]["hp"]>available else "down" if x["fight"]["hp"]<available else "equal")]+=1
            else:
                errors.append(dict(id=key,teacher=name,status=x["status"],proof=x.get("proof",{}).get("status")))
        if any(not x["verified"] for x in row["results"].values()):
            quality["incomplete native battle proof"]+=1
            continue
        arm={}
        for key_name,name in row["choices"].items():
            r=row["results"][name]
            f=r["fight"]
            arm[key_name]=dict(hp=f["hp"],win=f["win"],potions=f["potions"],steps=r["steps"],signature=r["signature"],status=r["status"])
        complete.append(dict(id=key,seed=row["seed"],encounter=row["encounter"],room=row["room"],hp=row["hp"],choices=row["choices"],arms=arm))
    assert len(complete)==len({r["seed"] for r in complete})==index["totals"]["full"]
    route_cost={name:timings([dict(x["detail"][name],open_ns=x["open_ns"]) for x in routing.values()],
                             ("feature_ns","route_ns","open_ns")) for name in (R0,R1)}
    teacher_cost={name:timings(xs,("resolve_ns","weight_first_loads","weight_load_ns","resident_switches","resident_switch_ns",
                                  "play_s","c_forward_ns","c_encode_pack_other_ns")) for name,xs in costs.items()}
    return complete,dict(quality=quality,failures=errors,proof=proof,terminal=terminal,route=route_cost,teacher_cost=teacher_cost)


def benchmark(index):
    bench=defaultdict(list)
    for desc in index["benchmarks"]:
        data=get(desc["file"])
        assert data["faults"]==desc["faults"] and data["wall"]==desc["wall"]
        rows=data["rows"]
        all_cost=[dict(q["timing"],opening_ns=q["opening_ns"],feature_ns=q["feature_ns"],route_ns=q["route_ns"]) for q in rows]
        costs=timings(all_cost,("opening_ns","feature_ns","route_ns","resolve_ns","play_s","c_forward_ns"))
        bench[desc["arm"]].append(dict(pass_id=desc["pass_id"],wall=desc["wall"],count=len(rows),faults=desc["faults"],
                                      rate=len(rows)/desc["wall"],timing=costs))
    return bench


def run_stats(index):
    rows,quality=gather(index)
    panels={}
    if rows:
        panels["Equal12"]=summary(rows,"encounter")
        panels["Hard"]=summary(rows,"room")
        for name in ("Elite","Boss",*ENCOUNTERS):
            subset=[r for r in rows if name in (r["room"],r["encounter"])]
            if subset:
                panels[name]=summary(subset,None)
    costs=benchmark(index)
    gates={}
    if panels:
        main=panels["Equal12"]["contrasts"]
        r=main[f"{R0} vs {JB}"]
        deployment={}
        for arm,rs in costs.items():
            use=[m for m in rs if not m["faults"]]
            if len(use)==2:
                deployment[arm]=sum(m["wall"] for m in use)/sum(m["count"] for m in use)
        slowdown=deployment[R0]/deployment[JB]-1 if R0 in deployment and JB in deployment else None
        gates=dict(hp=r["gain"]["ci95"][0]>0,no_added_death=r["rescue"]>=r["added"],
                   potions=r["potions"]["mean"]<=.05,cost=slowdown is not None and slowdown<=.10,slowdown=slowdown,
                   full_coverage=len(panels["Equal12"]["coverage"])==12 and len(rows)>=1032,
                   routing_over_fixed=all(main[f"{R0} vs {b}"]["gain"]["ci95"][0]>0 for b in ("B-16384","N1-65536")))
        gates["first_act_research"]=all(gates[k] for k in ("hp","no_added_death","potions","cost","full_coverage"))
    dest=RAW/"paired-battles.json.gz"
    save(dest,rows)
    out=dict(panels=panels,quality=quality,benchmark=costs,gates=gates,complete=len(rows),
             planned=index["planned"],routed=index["routed"],logical=sum(len(r["arms"]) for r in rows),
             unique=index["totals"].get("actual",0),verified=index["totals"].get("verified",0),
             unique_complete=sum(len(set(r["choices"].values())) for r in rows),pair_ledger=pin(dest))
    save(OUT/"analysis.json",out)
    return out

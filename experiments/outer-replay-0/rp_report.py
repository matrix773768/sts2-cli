"""Summarize the read-back matrix. A world, never a suffix or a conditional fight, is a statistical unit."""
from collections import Counter,defaultdict
from statistics import fmean
from itertools import combinations
from math import sqrt
from random import Random
from pathlib import Path
import gzip,json,sys


def read(path):
    data=path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix==".gz" else data)


def technical(r):
    return r["status"] not in ("Death","Victory")


def curve_point(g,b):
    completed=[r for r in g["rows"] if r["inside"] and r["cpu"]<=b]
    wins=[r for r in completed if r["status"]=="Victory"]
    observed=[r for r in completed if not technical(r)]
    # A technical branch leaves an unknown counterfactual. Keep the verified lower bound.
    unknown=not wins and (any(technical(r) for r in completed) or
        (g["cpu"]<b and g["finish"] in ("technical","interrupted","suffix_limit","exhausted","not_started")))
    capped=wins[0]["cpu"] if wins else b
    low=min([capped,g["cpu"]]+[r["cpu"] for r in completed if technical(r)])
    return dict(solved=int(bool(wins)),unresolved=int(unknown),capped=capped,low=low,
        floor=max((r["floor"] for r in observed),default=0),
        stage=max((len(r["stages"]) for r in observed),default=0),attempts=len(completed))


def wilson(x,n):
    z=1.959963984540054
    p=x/n
    half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    center=(p+z*z/(2*n))/(1+z*z/n)
    return [max(0.,center-half),min(1.,center+half)]


def bootstrap(values):
    rng=Random(908152)
    means=sorted(fmean(rng.choices(values,k=len(values))) for _ in range(10000))
    return [means[249],means[9749]]


def paired(gs,arm1,arm2,b):
    a={g["seed"]:curve_point(g,b) for g in gs if g["arm"]==arm1}
    z={g["seed"]:curve_point(g,b) for g in gs if g["arm"]==arm2}
    assert a.keys()==z.keys()
    def differences(key):
        delta=[z[s][key]-a[s][key] for s in sorted(a)]
        return dict(mean=fmean(delta),interval=bootstrap(delta),positive=sum(t>0 for t in delta),
                    negative=sum(t<0 for t in delta))
    return dict(arms=[arm1,arm2],budget=b,n=len(a),solved=differences("solved"),
        capped=differences("capped"),best_floor=differences("floor"),
        unresolved=[sum(r["unresolved"] for r in g.values()) for g in (a,z)])


def per_world(g):
    all_rows=g["rows"]
    verified=[r for r in all_rows if r["inside"] and not technical(r)]
    win=next((r for r in verified if r["status"]=="Victory"),None)
    endings=sorted({r["build"] for r in verified})
    sample=max(verified,key=lambda r:(len(r["stages"]),r["floor"],r["hp"]),default=None)
    attempted=[r for r in all_rows if r["inside"] and "tape" in r]
    final=attempted[-1] if attempted else None
    first=next((r for r in verified if r["index"]==0),None)
    fourth=[f[4] for r in verified for f in r["fights_detail"] if f[0]==4]
    return dict(seed=g["seed"],arm=g["arm"],finish=g["finish"],cpu=g["cpu"],wall=g["wall"],
        baseline_end=first and first["status"],baseline_floor=first and first["floor"],
        baseline_hit=first and len(first["stages"]),baseline_enemy=first and first["terminal"],
        attempts=len(all_rows),inside=len(verified),solved=bool(win),tech=sum(technical(r) for r in all_rows),
        best_floor=sample and sample["floor"],best_hit=sample and len(sample["stages"]),
        best_index=sample and sample["index"],last_enemy=sample and sample["terminal"],
        best_end=sample and sample["status"],fourth_entries=len(fourth),best_fourth_hp=max(fourth,default=None),
        best_trace=sample and sample["tape"],first_index=win and win["index"],first_file=win and win["digest"],
        first_proved=win and win["timestamp"],physical_expansions=all_rows[-1]["expansions"] if all_rows else 0,
        first_cpu=win and win["cpu"],first_wall=win and win["wall"],first_expansions=win and win["expansions"],
        different_ends=len(endings),builds=max((r["builds"] for r in verified),default=0),
        states=max((r["states"] for r in verified),default=0),edges=max((r["edges"] for r in verified),default=0),
        wins_from_failure=int(bool(win and win["index"]>0)),unexpanded=g["stats"]["unexpanded"],
        last_verified=final and final["status"],live_nodes=g["stats"].get("live"))


def breakdown(gs):
    # Count fights only on first execution in a suffix. Prefix revisits are work, never fresh outcomes.
    buckets=defaultdict(list)
    branch=defaultdict(Counter)
    tests=defaultdict(list)
    comparisons=[]
    for g in gs:
        prev=0.
        for r in g["rows"]:
            bill=r["cpu"]-prev
            prev=r["cpu"]
            if "tape" not in r:
                continue
            for f in r["fights_detail"]:
                stage=f[8] if len(f)>8 else "?"
                buckets[f"{stage}/{f[3]}/{f[2]}"].append(f)
            if not r["inside"] or technical(r):
                continue
            counters=branch[r["source"]]
            counters.update(dict(n=1,cpu=bill,moves=r["physical"],changes=r["new_changes"],
                multi=int(r["max_consecutive"]>=2),prefix=r["prefix"],max_stage_hits=len(r["stages"])))
            info=r.get("branch")
            if info:
                counters["act_"+str(info["act"])]+=1
                counters["with_measured_continuation"]+=int(info["guided"])
            profile=r.get("test")
            if not profile:
                continue
            tests[str(profile["act"])].append(profile)
            # Look up an actually measured predecessor on this physical route.
            p=r["origin"]
            cut=r["prefix"]
            while p is not None:
                parent=g["rows"][p]
                old=parent.get("test")
                if old and old["act"]==profile["act"] and old["step"]<=cut:
                    comparisons.append([g["seed"],p,r["index"],old["ability"],profile["ability"]])
                    break
                cut=min(cut,parent["prefix"])
                p=parent["origin"]
    def fight_stats(sub):
        return dict(n=len(sub),win=sum(t[6] for t in sub),entry=fmean(t[4] for t in sub),
            exit=fmean(t[5] for t in sub),loss=sum(t[4]-t[5] for t in sub),
            potions=sum(t[7] for t in sub),mean_loss=fmean(t[4]-t[5] for t in sub))
    return dict(encounters={k:fight_stats(v) for k,v in sorted(buckets.items())},
        source={k:dict(v) for k,v in branch.items()},
        profiles={a:dict(n=len(v),uniform=sum(p["mode"]=="uniform" for p in v),
            mean=fmean(p["ability"] for p in v),maximum=max(p["ability"] for p in v))
            for a,v in tests.items()},continuations=comparisons)


def metrics(group):
    # Physical accounting, including the attempt that crosses the CPU cap.
    all_rows=[r for g in group for r in g["rows"]]
    rows=[r for r in all_rows if "tape" in r]
    verified=[r for r in rows if not technical(r) and r["inside"]]
    labels=[v for r in rows for v in r.get("tests",[])]
    tests=defaultdict(list)
    for v in labels:
        tests[v[0]].append(v)
    by_enemy={e:dict(n=len(sub),wins=sum(t[3] for t in sub),loss=fmean(t[-1]-t[2] for t in sub),
        entry_effects=sum(t[-1]!=t[1] for t in sub)) for e,sub in sorted(tests.items())}
    fights=defaultdict(list)
    for r in rows:
        for v in r["fights_detail"]:
            fights[v[3]].append(v)
    rooms={room:dict(n=len(sub),deaths=sum(not x[6] for x in sub),potions=sum(x[7] for x in sub),
        entry_hp=fmean(x[4] for x in sub),mean_loss=fmean(x[4]-x[5] for x in sub),
        total_loss=sum(x[4]-x[5] for x in sub),composition=dict(Counter(x[2] for x in sub)))
        for room,sub in sorted(fights.items())}
    total_oracle=Counter()
    for r in rows:
        total_oracle.update(r["oracle"])
    return dict(worlds=len(group),outcomes=dict(Counter(r["status"] for r in all_rows)),
        details=breakdown(group),
        logical_revisits=sum(r.get("menu_work",[0,0])[0] for r in rows),
        fresh_menus=sum(r.get("menu_work",[0,0])[1] for r in rows),
        partial_query_actions=sum(r.get("partial_cost",0) for r in rows),
        rejected_queries=sum("rejected_assay" in r for r in rows),
        attempts=len(all_rows),verified_inside=len(verified),cpu=sum(g["cpu"] for g in group),
        physical=sum(r["physical"] for r in rows),prefix=sum(r["prefix"] for r in rows),
        o96=sum(r["o96"] for r in rows),short=sum(r["short"] for r in rows),
        short_verified=sum(r["verified_short"] for r in rows),oracle=dict(total_oracle),
        expansions=sum(g["rows"][-1]["expansions"] for g in group if g["rows"]),
        profiles=sum("tests" in r for r in rows),queries=len(labels),query_actions=sum(x[5] for x in labels),
        query_o96=sum(x[6] for x in labels),query_short=sum(x[7] for x in labels),query_passed=sum(x[8] for x in labels),
        query_cpu=sum(x[9]+x[10] for x in labels),proof_cpu=sum(r["cpu_proof"] for r in rows)+sum(x[10] for x in labels),
        outcome_cpu=sum(r["cpu_run"] for r in rows),tech_cpu=sum(r.get("extra_cpu",0.) for r in all_rows),
        bytes=sum(r["bytes"] for r in all_rows),enemy=by_enemy,rooms=rooms,
        multi=sum(r["max_consecutive"]>=2 for r in verified),longest=max((r["max_consecutive"] for r in verified),default=0),
        changes=dict(Counter(k for r in verified for k in r["suffix_changes"])),
        sources=dict(Counter(r["source"] for r in verified)),scale=dict(Counter(r["scale"] for r in verified)),
        retrieval=sum(r["retrieval"] for r in rows),reranked=sum(r["reranked"] for r in rows),
        third_boss=sum(x[0]==3 for s in fights.values() for x in s),
        fourth_boss=sum(x[0]==4 for s in fights.values() for x in s))


def summarize(data):
    cfg,gs=data["config"],data["groups"]
    assert {(g["seed"],g["arm"]) for g in gs}=={(s,a) for s in cfg["seeds"] for a in cfg["arms"]}
    report=dict(name=cfg["name"],worlds=list(map(per_world,gs)),cost={},curve={},pairs=[])
    for arm in cfg["arms"]:
        arm_groups=[g for g in gs if g["arm"]==arm]
        for g in arm_groups:
            world=next(w for w in report["worlds"] if w["arm"]==arm and w["seed"]==g["seed"])
            for b in cfg["readouts"]:
                world[f"at_{b}"]=world[f"hits_{b}"]=None
                if arm!="A" and b<=cfg["budget"][arm]["cpu"]:
                    point=curve_point(g,b)
                    world[f"at_{b}"]="won" if point["solved"] else "open" if point["unresolved"] else "unsolved"
                    world[f"hits_{b}"]=point["stage"]
        report["cost"][arm]=metrics(arm_groups)
        if arm=="A":
            continue
        report["curve"][arm]=[]
        for b in cfg["readouts"]:
            if b>cfg["budget"][arm]["cpu"]:
                continue
            pts=[curve_point(g,b) for g in arm_groups]
            count=sum(t["solved"] for t in pts)
            report["curve"][arm].append(dict(cpu=b,n=len(pts),solved=count,rate=count/len(pts),
                interval=wilson(count,len(pts)),unknown=sum(t["unresolved"] for t in pts),
                capped=fmean(t["capped"] for t in pts),low=fmean(t["low"] for t in pts),
                best_floor=fmean(t["floor"] for t in pts),
                reach3=sum(t["stage"]>=2 for t in pts),beat3=sum(t["stage"]>=3 for t in pts)))
    for primary in cfg["primary"]:
        arms,b=primary.split("@")
        report["pairs"].append(paired(gs,*arms.split(":"),int(b)))
    return report


if __name__=="__main__":
    report=summarize(read(Path(sys.argv[1])))
    out=Path(sys.argv[2])
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
    print(report["name"],report["pairs"])

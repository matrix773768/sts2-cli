"""Small, portable paired summaries from paid attempts. No dependencies outside the standard library."""
from collections import Counter,defaultdict
from statistics import fmean
from random import Random


def avg(seq):
    values=list(seq)
    return round(fmean(values),6) if values else None


def quant(seq):
    v=sorted(seq)
    return dict(n=len(v),mean=avg(v),q=[round(v[round((len(v)-1)*p)],5) for p in (.1,.5,.9)] if v else [])


def dist(items):
    return dict(sorted(Counter(str(k) for k in items).items()))


def cluster(values):
    if not values:
        return dict(n=0)
    rng=Random(2906801)
    boot=sorted(fmean(rng.choices(values,k=len(values))) for _ in range(3000))
    return dict(n=len(values),mean=avg(values),interval=[round(boot[i],5) for i in (74,2924)])


def valid(d):
    return d["status"] in ("Death","Victory")


def score(g,cap):
    data=[d for d in g["rows"] if d["cpu"]<=cap and valid(d)]
    win=next((t for t in data if t["status"]=="Victory"),None)
    m=[x for d in data for x in d.get("marks",[])]
    stages=[max(d["stages"],default=0) for d in data]
    return dict(clear2=int(any(x>=2 for x in stages)),reach3=int(bool(m)),
                beat3=int(any(x["boss"]==3 and x["won"] for x in m)),victory=int(bool(win)),
                first=win["cpu"] if win else None,censored=win["cpu"] if win else cap,
                best3=max((x["z"] for x in m if x["boss"]==3),default=None),
                best4=max((x["z"] for x in m if x["boss"]==4),default=None))


def by_enemy(battles,index):
    buckets=defaultdict(list)
    for f in battles:
        buckets[f[index]].append(f)
    return {k:dict(n=len(a),hp=avg(f[4] for f in a),loss=avg(f[4]-f[5] for f in a),
        total_loss=sum(f[4]-f[5] for f in a),death=sum(not f[6] for f in a),used=sum(f[7] for f in a))
        for k,a in sorted(buckets.items())}


def marks_summary(pairs):
    return dict(n=len(pairs),seeds=len({s for s,_ in pairs}),builds=len({m["build"] for _,m in pairs}),
        win=sum(m["won"] for _,m in pairs),loss_progress=quant(m["z"] for _,m in pairs if not m["won"]),
        entry=quant(m["hp"] for _,m in pairs),remaining=quant(m["end"] for _,m in pairs if m["won"]),
        potions=quant(len(m["pot"]) for _,m in pairs),used=sum(m["potions"] for _,m in pairs))


def describe(groups,cap):
    rows=[d for g in groups for d in g["rows"] if d["cpu"]<=cap]
    settled=[d for d in rows if valid(d)]
    marks=[(d["seed"],m) for d in settled for m in d.get("marks",[])]
    battles=[f for d in settled for f in d["battles"]]
    backs=[d for d in rows if d["back"]]
    changes=[t for d in rows for t in d.get("guidance",[])]
    deep=[a for d in rows for a in d.get("deep",[])]
    roots=[q for q in deep if q["mode"]=="root"]
    sums=[score(g,cap) for g in groups]
    return dict(worlds=len(groups),**{k:sum(t[k] for t in sums) for k in ("clear2","reach3","beat3","victory")},
        mean_censored=avg(t["censored"] for t in sums),attempts=len(rows),statuses=dist(t["status"] for t in rows),
        actual=sum(max([d["cpu"] for d in g["rows"] if d["cpu"]<=cap] or [0]) for g in groups),
        distinct=len({(d["seed"],d["trace"]) for d in settled}),battles=len(battles),
        counts={k:sum(d.get(k,0) for d in rows) for k in ("cpu_run","cpu_proof","steps","prefix","o96","short",
            "verified_short","new_changes","first_entry","successful_recovery")},
        boss={str(i):marks_summary([(s,m) for s,m in marks if m["boss"]==i]) for i in (3,4)},
        terminal_enemy={e:marks_summary([(s,m) for s,m in marks if m["enemy"]==e]) for e in sorted({m["enemy"] for _,m in marks})},
        rooms=by_enemy(battles,3),enemies=by_enemy(battles,2),back_act=dist(d["back"][0] for d in backs),
        back_floor=dist(d["back"][1] for d in backs),end_floor=dist(d["floor"] for d in settled),
        back_cost={str(a):round(sum(d["increment"] for d in backs if d["back"][0]==a),4) for a in (1,2,3)},
        sources=dist(d["source"] for d in rows),multi=sum(d.get("new_streak",0)>=2 for d in settled),
        long=sum(d.get("new_streak",0)>=5 for d in settled),
        diversity=sum(max([d.get("builds",0) for d in g["rows"] if d["cpu"]<=cap] or [0]) for g in groups),
        influence=dist(t[1] for t in changes),reranked=dist(t[1] for t in changes if t[2]!=t[3]),
        changed_kind=dist(t[5] for t in changes if t[2]!=t[3]),
        changed_target=dist(t[4] for t in changes if t[2]!=t[3]),
        previews={k:sum(d.get("oracle",{}).get(k,0) for d in rows) for k in ("branches","requests","changed","used","fulfilled","prefix_steps")},
        deep=dict(queries=len(roots),used=sum(a["active"] for a in roots),changes=sum(a["changed"] for a in roots),
            steps=sum(a["physical"] for a in roots),cpu=sum(a["cpu"] for a in roots),
            chosen_multi=sum(a["depth"]>=2 and a["active"] for a in roots),
            follow=sum(a.get("use",False) for a in deep),follow_change=sum(a.get("use",False) and a["changed"] for a in deep)))


def report(all_groups):
    group_map={(g["arm"],g["seed"]):g for g in all_groups}
    worlds=[]
    curves={}
    aggregate={}
    pairs={}
    for arm in ("A","C","G","O","L"):
        gs=[g for g in all_groups if g["arm"]==arm]
        if not gs:
            continue
        budget=gs[0]["cap"]
        for g in gs:
            s=score(g,budget)
            ds=[r for r in g["rows"] if r["cpu"]<=budget and valid(r)]
            worlds.append(dict(arm=arm,seed=g["seed"],finish=g["finish"],cpu=round(g["cpu"],4),
                counted=len(ds),technical=len([r for r in g["rows"] if not valid(r)]),
                reach=sum(len(r.get("marks",[]))>=1 for r in ds),end=sum(len(r.get("marks",[]))>=2 for r in ds),
                floor=max((d["floor"] for d in ds),default=0),**s))
        aggregate[arm]=describe(gs,budget)
        curves[arm]=[]
        for p in ([budget] if arm=="A" else [k for k in (144,300,480,660,840) if k<=budget]):
            summary=[score(g,p) for g in gs]
            curves[arm].append(dict(cap=p,censored=avg(s["censored"] for s in summary),
                **{k:sum(s[k] for s in summary) for k in ("clear2","reach3","beat3","victory")}))
        if arm not in ("A","C"):
            for base in (["C"] if arm=="G" else ["C","G"]):
                diffs=[]
                for g in gs:
                    other=group_map[(base,g["seed"])]
                    x,y=score(g,budget),score(other,budget)
                    diffs.append({k:x[k]-y[k] for k in ("clear2","reach3","beat3","victory")})
                pairs[arm+"-"+base]={k:dict(**cluster([d[k] for d in diffs]),
                    plus=sum(d[k]>0 for d in diffs),minus=sum(d[k]<0 for d in diffs),
                    base=sum(score(group_map[(base,g["seed"])],budget)[k] for g in gs)) for k in diffs[0]}
    return dict(worlds=worlds,curves=curves,aggregate=aggregate,pairs=pairs)

"""Seed-clustered model and stability diagnostics. Standard library only."""
from collections import Counter,defaultdict
from itertools import combinations
from rp_tables import avg,paired,wilson


def macro(rows,fn):
    data=defaultdict(list)
    for t in rows:
        data[t["seed"]].append(fn(t))
    return avg(avg(v) for v in data.values())


def deltas(rows,mode="local"):
    bins=defaultdict(list)
    for t in rows:
        key=t["point"] if mode=="rank" else t["route"]
        bins[t["seed"],t["enemy"],t["stage"],key].append(t)
    for block in bins.values():
        for a,b in combinations(block,2):
            if mode=="rank":
                if a["floor"]!=b["floor"] or a["x"]==b["x"]:
                    continue
            elif b["point"]-a["point"]!=(1 if mode=="local" else 3):
                continue
            if a["keys"]!=b["keys"]:
                continue
            yield dict(seed=a["seed"],enemy=a["enemy"],stage=a["stage"],start=a["point"],
                before=a["route"],after=b["route"],mode=mode,left=a["floor"],right=b["floor"],
                x0=a["y"],x1=b["y"],y=b["y"]-a["y"],
                by_key=[n-m for m,n in zip(a["ys"],b["ys"])],
                pred={k:b["pred"][k]-v for k,v in a.get("pred",{}).items()})


def evaluate(rows):
    metrics=[]
    edges=[]
    for mode in ("local","long","rank"):
        ds=list(deltas(rows,mode))
        edges+=ds
        active=[t for t in ds if abs(t["y"])>1e-9]
        large=[t for t in active if abs(t["y"])>=.2]
        rises=[t for t in large if t["y"]>0]
        drops=[t for t in large if t["y"]<0]
        for model in sorted(rows[0]["pred"])+([] if mode=="rank" else ["always_up"]):
            norm=model!="always_up"
            def guess(v):
                return v["pred"][model] if norm else 1
            def correct(v):
                return int(guess(v)*v["y"]>0)
            metrics.append(dict(mode=mode,model=model,worlds=len({v["seed"] for v in active}),total=len(ds),
              nonzero=len(active),direction=sum(map(correct,active)),flat=sum(abs(guess(t))<1e-9 for t in active),
              macro_direction=macro(active,correct),mae=macro(rows,lambda v:abs(v["pred"][model]-v["y"])) if norm else None,
              diff_mae=macro(ds,lambda v:abs(guess(v)-v["y"])) if norm else None,
              mean_abs=macro(ds,lambda v:abs(v["y"])),
              pred_abs=macro(ds,lambda v:abs(guess(v))) if norm else None,
              large=len(large),large_correct=sum(map(correct,large)),up=len(rises),up_dir=sum(map(correct,rises)),
              down=len(drops),down_dir=sum(map(correct,drops)),
              hit_up=sum(guess(t)>=.2 for t in rises) if norm else None,
              hit_down=sum(guess(t)<=-.2 for t in drops) if norm else None,
              called_large=sum(abs(guess(t))>=.2 for t in ds) if norm else None))
    by_enemy=[]
    for foe in sorted({t["enemy"] for t in rows}):
        group=[t for t in rows if t["enemy"]==foe]
        local=[t for t in edges if t["mode"]=="local" and t["enemy"]==foe and abs(t["y"])>1e-9]
        rank=[t for t in edges if t["mode"]=="rank" and t["enemy"]==foe and abs(t["y"])>1e-9]
        for k in sorted(group[0]["pred"]):
            by_enemy.append(dict(enemy=foe,model=k,n=len(group),seeds=len({t["seed"] for t in group}),
                 mae=macro(group,lambda t:abs(t["pred"][k]-t["y"])),growth=len(local),
                 direction=sum(t["pred"][k]*t["y"]>0 for t in local),pairs=len(rank),
                 ordered=sum(t["pred"][k]*t["y"]>0 for t in rank)))
    recorded=defaultdict(list)
    for e in edges:
        if e["mode"]=="local":
            recorded[e["before"],e["start"]].append(e)
    contrasts=[]
    for v in recorded.values():
        if len(v)==2 and v[0]["y"]*v[1]["y"]<0:
            contrasts.append(dict(segments=v,large=max(abs(t["y"]) for t in v)>=.2))
    return dict(metrics=metrics,by_enemy=by_enemy,edges=edges,opposing=contrasts)


def credit(selected,chains,shuffles):
    c=defaultdict(dict)
    s=defaultdict(dict)
    for t in chains:
        c[t["candidate"]][t["tag"],t["index"]]=t
    for t in shuffles:
        s[t["candidate"]][t["index"]]=t
    bykey={t["key"]:t for t in selected["settings"]}
    outcomes=[]
    for v in selected["winners"]:
        seed=v["seed"]
        for method in ("z","basic","bonus"):
            k=v[method]
            t=bykey[k]
            assert t["seed"]==seed
            a=[c[k]["credit-screen",i] for i in range(16)]
            b=[c[k]["credit-verify",i] for i in range(48)]
            d=[s[k][i] for i in range(24)]
            assert all(y["origin"]==t["ref"] for y in a+b+d)
            for group in (a,b,d):
                assert all(y["key"]==(s[v["z"]][y["index"]] if group is d else
                    c[v["z"]][y["tag"],y["index"]])["key"] for y in group)
            screen=sum(q["win"] for q in a)
            confirm=sum(q["win"] for q in b)
            last=sum(q["win"] for q in d)
            outcomes.append(dict(seed=seed,method=method,key=k,original=t["z"],victory=t["victory"],hp=t["hp"],
                trained_chain=t["chain"],trained_shuffle=t["shuffle"],screen=screen,first=sum(len(q["bouts"])==2 for q in b),
                chain=confirm,chain_interval=wilson(confirm,48),robust=screen>=1 and confirm>=5,
                shuffle=last,shuffle_interval=wilson(last,24),flag=last>=8,mean_z=avg(q["mark"]["z"] for q in d)))
    compare={}
    for left,right in (("bonus","basic"),("bonus","z"),("basic","z")):
        pairs=list(zip(*[[t for t in outcomes if t["method"]==m]for m in (left,right)]))
        assert all(a["seed"]==b["seed"] for a,b in pairs)
        compare[left+"-"+right]=dict(changed=sum(a["key"]!=b["key"] for a,b in pairs),
            chain=paired([(a["chain"]-b["chain"])/48 for a,b in pairs]),
            shuffle=paired([(a["shuffle"]-b["shuffle"])/24 for a,b in pairs]))
    return dict(outcomes=outcomes,compared=compare)

"""Standardized, conditional, and fixed-archive results remain distinct."""
from domain5 import *
from rp_tables5 import *
from rp_labels5 import TRAIN,MASTER,FIT,LEARN,condensed
from rp_design5 import BOSS,MODES,RANK
from rp_pick5 import PLACE,SLATES,RULE,delivery,PHASES
from rp_features3 import metrics
from rp_pool5 import owners
from itertools import combinations

def roster():
    return {t["key"]:t for d in owners() for t in d["rows"]}


def standard():
    gate(390000000,False)
    plan=read(MASTER)
    lookup=roster()
    census=read_ref(plan["basis"])
    table("population",census["meta"])
    kinds={x["key"]:x for x in plan["parts"]["broad"]}
    first=next(iter(kinds.values()))
    grouping=next(k for k,v in first.items() if v=="uniform")
    table("population_sampling",[dict(**v,partition=k) for k,vs in plan["parts"].items() for v in vs])
    refs=read(TRAIN/"standard-complete.json.gz")["refs"]
    rows=[]
    stats=Counter()
    verify=Counter()
    for j,ref in enumerate(refs):
        if j%250==0:
            gate(280000000,False)
        entry=read_ref(ref)
        open_pin(entry["payload"])
        stats["bytes"]+=entry["payload"]["bytes"]
        p=lookup[entry["key"]]
        assert p["state"]==plan["entries"][p["key"]]["state"]
        sets=defaultdict(list)
        for v in entry["rows"]:
            assert v["before"]==p["state"]
            sets[v["mode"]].append(v)
            verify.update({k:h for k,h in v["profile"].items() if k.endswith(("_verified","_transitions","_samples")) or k=="transitions"})
            stats.update(dict(cpu=v["play_cpu"]+v["proof_cpu"],proof=v["proof_cpu"],wall=v["wall"],battles=1))
        for mode,items in sets.items():
            assert len(items)==4
            assert [(v["key"],v["actor"]) for v in items]==[(v["key"],v["actor"]) for v in sets[MODES[0]]]
            rows.append(dict(seed=p["seed"],key=p["key"],kind=kinds[p["key"]][grouping],first=p["enemy"],
              mode=mode,enemy=entry["enemy"],n=len(items),p=avg(x["won"] for x in items),z=avg(x["z"] for x in items),
              hp=avg(x["hp"] for x in items),end=avg(x["end"] if x["won"] else 0 for x in items),
              potions=avg(x["potions"] for x in items),had_manual=int(any(q[1]!="FairyInABottle" for q in p["public"]["potions"])),
              tail=int(p["public"]["tail"]),fairy=int(p["public"]["fairy"]),receipt=ref["sha256"]))
    assert stats["battles"]==11520
    table("standard/measurements",rows)
    small("standard/cost.json",dict(**stats,profile=verify))
    by=defaultdict(dict)
    for t in rows:
        by[(t["key"],t["enemy"])][t["mode"]]=t
    contrast=[]
    for (_,enemy),v in by.items():
        if len(v)>1:
            a=v[MODES[0]]
            for m in MODES[1:]:
                contrast.append(dict(seed=a["seed"],key=a["key"],enemy=enemy,p=v[m]["p"]-a["p"],z=v[m]["z"]-a["z"],
                    variant=m,hp=v[m]["hp"]-a["hp"],had_manual=a["had_manual"]))
    table("standard/paired",contrast)
    rates=[]
    for m in MODES:
        for e in BOSS:
            for group in ("all","uniform") if m==MODES[0] else ("all","had_manual"):
                use=[r for r in rows if r["mode"]==m and r["enemy"]==e and (group=="all" or r["kind"]==group or
                     (group=="had_manual" and r["had_manual"]))]
                rates.extend(trend(use,["p","z"],enemy=e,subset=group,mode=m,n=len(use),wins=int(sum(r["p"]*4 for r in use))))
                if m!=MODES[0]:
                    paired_rows=[t for t in contrast if t["enemy"]==e and t["variant"]==m and (group=="all" or t["had_manual"])]
                    rates.extend(trend(paired_rows,["p","z"],enemy=e,subset=group,mode="delta-"+m,n=len(paired_rows),wins=None))
    table("standard/rates",rates)
    print("single",stats,verify,flush=True)
    print([(x["enemy"],x["wins"],x["mean"]) for x in rates if x["metric"]=="p" and x["subset"]=="all" and x["mode"]==MODES[0]])


def rankings(rows,methods,endpoints):
    out=[]
    for seed in sorted({t["seed"] for t in rows}):
        group=[r for r in rows if r["seed"]==seed]
        for target in endpoints:
            valid=[r for r in group if r[target] is not None]
            if not valid:
                continue
            high=max(r[target] for r in valid)
            for model in methods:
                pairs=[(u[model]-v[model],u[target]-v[target]) for u,v in combinations(valid,2) if u[target]!=v[target]]
                choice=max(valid,key=lambda r:(r[model],-r["index"]))
                best=max(valid,key=lambda r:(r[target],-r["index"]))
                out.append(dict(seed=seed,target=target,model=model,n=len(valid),pairs=len(pairs),
                    rank=avg((1 if i*j>0 else .5 if i==0 else 0) for i,j in pairs),top=choice[target],
                    oracle=high,regret=high-choice[target],hit=int(choice[target]==high),best=best["key"],
                    selected=choice["key"],strong_missed=int(choice[target]<high and high>0.)))
    return out


def refresh():
    gate(600000000,False)
    plan=read(MASTER)
    data=read(FIT)
    census=roster()
    refs=read(LEARN/"complete.json.gz")["models"]
    predictions={}
    for ref in refs:
        m=read_ref(ref)
        assert m["held"] not in m["donors"]
        predictions.update(m["scores"])
    dev=data["empirical"]
    held=defaultdict(list)
    by_id={t["ref"]["sha256"]:t for t in plan["entries"].values()}
    for ref in read(TRAIN/"held_refresh-complete.json.gz")["refs"]:
        r=read_ref(ref)
        p=by_id[r["origin"]["sha256"]]
        assert r["tag"]=="rp5-chain-refresh" and r["before"]==p["state"]
        held[p["key"]].append(r)
    assert len(held)==48 and all(len(v)==24 for v in held.values())
    tables=[]
    errors=[]
    summary=[]
    labels=[]
    paireddev=[]
    standard_table={}
    singles=defaultdict(list)
    for t in data["tasks"]:
        if t["mode"]!=MODES[0]:
            continue
        k=t["key"]
        a=predictions[k]["estimate"]["standard"][BOSS.index(t["enemy"])]
        y=t["target"]
        standard_table[k,t["enemy"]]=y
        singles[t["enemy"]].append(dict(seed=t["seed"],z=abs(a[0]-y[0]),p=abs(a[1]-y[1]),hp=abs(a[2]-y[2]),
           bottles=abs(a[3]-y[3]),tail=abs(a[4]-y[4]),fairy=abs(a[5]-y[5])))
    for e,vs in singles.items():
        for f in ("z","p","hp","bottles","tail","fairy"):
            errors.append(dict(set="standard",enemy=e,model="joint",target=f,n=len(vs),**explain(vs,f)))
    for name,cohort in (("development",dev),("refresh",held)):
        local=[]
        for key in sorted(cohort):
            p=census[key]
            if name=="development":
                this=dev[key]["metrics"]
                ys=dev[key]["labels"]
            else:
                this=metrics(held[key])
                ys=[condensed(t) for t in held[key]]
            labels.extend(dict(part=name,seed=p["seed"],key=key,**y) for y in ys)
            second=next((y["second"] for y in ys if y["first"]),None)
            raw=predictions[key]
            scores=raw["estimate"]
            q=p["public"]
            r=dict(seed=p["seed"],key=key,index=p["index"],part=name,enemy=p["enemy"],second=second,
                  hp=q["hp"],cap=q["cap"],n_cards=len(q["cards"]),upgrades=sum(c["level"]>0 for c in q["cards"]),
                  relics=len(q["relics"]),potions=len(q["potions"]),high=int(dev[key]["metrics"]["p1"]>=.5),
                  **{k:v for k,v in this.items() if k not in ("interval","first_interval")},
                  **{m:raw[m] for m in RANK[1:]},pred_z1=scores["one"][0],pred_p1=scores["one"][1],
                  pred_z12=scores["joint"][0],pred_p12=scores["joint"][1],pred_z2=scores["two"][0],pred_p2=scores["two"][1],
                  pred_hp_fraction=scores["paid"][0],pred_belt=scores["paid"][1]*4,
                  empirical_p2=this["wins"]/this["first"] if this["first"] else None,
                  empirical_hp=avg(x["hp2"]/x["cap2"] for x in ys if x["first"]),
                  empirical_belt=avg(len(x["potions"]) for x in ys if x["first"]))
            for e in BOSS:
                r["standard_z_"+e]=standard_table[key,e][0]
                r["standard_p_"+e]=standard_table[key,e][1]
            local.append(r)
        tables.extend(local)
        for field in ("z1","p1","z12","p12","z2","empirical_p2","empirical_hp","empirical_belt"):
            index="second" if field in ("z2","empirical_p2") else "enemy"
            for enemy in (*BOSS,"all"):
                xs=[r for r in local if (enemy=="all" or r[index]==enemy) and r[field] is not None]
                for col in {"empirical_hp":["pred_hp_fraction"],"empirical_belt":["pred_belt"],
                        "empirical_p2":["pred_p2"],"z1":["resource","V4","single","pred_z1"]}.get(field,["pred_"+field]):
                    errors.append(dict(set=name,enemy=enemy,model=col,target=field,n=len(xs),
                        **explain(xs,lambda r:abs(r[field]-r[col]))))
        for mode in ("first","last"):
            for e in (*BOSS,"all"):
                subset=[x for x in labels if x["part"]==name and (mode=="first" or x["first"])
                     and (e=="all" or x["enemy" if mode=="first" else "second"]==e)]
                summary.append(dict(part=name,stage=mode,enemy=e,labels=len(subset),builds=len(set(x["key"] for x in subset)),
                   worlds=len(set(x["seed"] for x in subset)),max_source=max(Counter(x["seed"] for x in subset).values(),default=0),
                   wins=sum(x["first" if mode=="first" else "win"] for x in subset),
                   mean_z=avg(x["z1" if mode=="first" else "z2"] for x in subset)))
        for select,xs in [("all",local),("high",[r for r in local if r["high"]])]:
            paireddev.extend(dict(part=name,subset=select,**r) for r in rankings(xs,RANK[1:],("z1","p1","z12","p12","z2")))
    table("model/entries",tables)
    table("model/labels",summary)
    table("model/mae",errors)
    table("model/rank",paireddev)
    small("model/real.json.gz",labels)
    held_rows=[t for t in tables if t["part"]=="refresh"]
    gaps=[]
    for a,b in combinations(held_rows,2):
        if a["seed"]!=b["seed"]:
            continue
        u,v=[dev[t["key"]]["metrics"] for t in (a,b)]
        if abs(u["p1"]-v["p1"])>.25 or abs(u["z12"]-v["z12"])<.10:
            continue
        if u["z12"]<v["z12"]:
            a,b=b,a
            u,v=v,u
        gaps.append(dict(seed=a["seed"],strong=a["key"],weak=b["key"],discovery=u["z12"]-v["z12"],
             p1=a["p1"]-b["p1"],z12=a["z12"]-b["z12"],p12=a["p12"]-b["p12"],
             **{k:a[k]-b[k] for k in RANK[1:]}))
    if gaps:
        table("model/similar",gaps)
    small("model/slices.json",dict(pairs=len(gaps),gap=explain(gaps,"z12"),high=sum(t["high"] for t in held_rows),
        high_weak=[t["key"] for t in held_rows if t["high"] and t["first"]>=6 and t["z2"]<.25]))
    print([s for s in summary if s["enemy"]=="all"],len(gaps),flush=True)


def evaluate():
    gate(680000000,False)
    rows=delivery()
    table("selection/confirm",rows)
    plan=read(SLATES)
    cols=["p1","p12","z1","z12","z2","stable","hp_last","saved","tails","carry"]
    out=[]
    overall=[]
    results={}
    for cohort in ("full","all"):
        core=[v for v in rows if cohort=="all" or v["width"]==6]
        for arm in RANK:
            arm_rows=[t for t in core if t["arm"]==arm]
            overall.extend(trend(arm_rows,cols,arm=arm,cohort=cohort))
            for other in ("H","resource","V4","single"):
                if arm==other:
                    continue
                diff=paired(core,cols,arm,other)
                out.extend(trend(diff,cols,arm=arm,base=other,cohort=cohort))
        h={v["seed"]:v for v in core if v["arm"]=="H"}
        q={v["seed"]:v for v in core if v["arm"]=="joint"}
        parts=paired(core,cols,"joint","H")
        changed=[s for s in h if h[s]["id"]!=q[s]["id"]]
        nominations=[s for s in h if set(plan["slate"][str(s)]["H"])!=set(plan["slate"][str(s)]["joint"])]
        table("selection/contrast-"+cohort,parts)
        results[cohort]=dict(n=len(h),changed=changed,nominations=nominations,
             **{k:explain(parts,k) for k in cols})
    table("selection/deltas",out)
    table("selection/averages",overall)
    prices=[]
    for tag,n,w in PHASES:
        t=read(PLACE/tag/"complete.json.gz")
        standalone=t["cost"]["standalone"]
        physical=Counter()
        for val in t["results"].values():
            physical.update(val["cost"])
        for arm,values in [("unique",physical),*standalone.items()]:
            prices.append(dict(fold=tag,arm=arm,**values))
    table("selection/cost",prices)
    x=results["full"]
    test=read(RULE)["gate"]
    decision=dict(worlds=x["n"]>=test["worlds"],changed=len(x["changed"])>=test["changed"],
        z12=x["z12"]["mean"]>0,multiple=x["z12"]["pos"]>=test["z12_positive"],drop=x["z12"]["drop_max"]>0,
        p12=x["p12"]["mean"]>=0,stable=x["stable"]["mean"]>=0)
    print(decision,x["z12"],x["p12"],x["stable"],flush=True)
    small("selection/gate.json",dict(results=results,decision=decision,passes=all(decision.values())))


if __name__=="__main__":
    for stage in sys.argv[1:]:
        {"standard":standard,"refresh":refresh,"fixed":evaluate}[stage]()

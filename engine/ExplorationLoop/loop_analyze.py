"""Paired, independently replayed fixed-menu analysis for LOOP-0."""
from collections import Counter, defaultdict
from itertools import combinations
from math import sqrt
from statistics import fmean, stdev

import numpy as np

from loop_paths import BUDGETS, OUT, ROOMS, open_pin, read, save
from loop_labels import pending, seed
from loop_select import axes, redundant
from analysis_search import cluster_interval


ARMS=(("K8",2,4),("K16-wide",4,4),("K16-repeat",2,8))
AXES=("enemy","player","cards","intent","effects")
PANELS=("representative","diagnostic")


def load_root(item, draws, phase):
    spec=read(open_pin(item["design"]))
    doc=read(open_pin(item["asset"]))
    root=spec["root"]
    assert root["id"]==item["id"] and doc["design"]==item["design"]
    assert item["routes"]==len(doc["rows"])
    expected, skipped, all_slots=pending(spec,phase,draws)
    assert doc["planned"]==all_slots and skipped==doc["terminal_skipped"]
    truth={}
    terminal={}
    for row in doc["rows"]:
        name=row["candidate"]
        b,fold,i=row["budget"],row["fold"],row["i"]
        key=(b,fold,i,name)
        assert key not in truth and row["sample"]==seed(root,phase,fold,i)
        assert row["verified"] and row["proof"]["status"]=="verified" and len(row["proof"]["sha256"])==64
        assert row["runtime"]["max_steps"]<=b
        assert bool(row["terminal"])==bool(spec["choices"][name]["endpoint"].get("terminal"))
        fight=row["fight"]
        result=(fight["hp"],bool(fight["win"]),fight["potions"])
        if row["terminal"]:
            assert row["runtime"]["queries"]==0 and fight["hp"]==spec["choices"][name]["endpoint"]["hp"]
            assert name not in terminal
            terminal[name]=result
        truth[key]=result
    assert truth.keys()==set(expected) and item["verified"]==len(truth)
    return spec,truth,terminal


def labels(truth,terminal,nb,budget,fold,name):
    if name in terminal:
        return [terminal[name]]*nb
    return [truth[budget,fold,i,name] for i in range(nb)]


def selection(meta, anchor, names, primary, holdout):
    best=max(names,key=lambda name:fmean(hp for hp,_,_ in primary[name]))
    old,new=holdout[anchor],holdout[best]
    gains=[n[0]-o[0] for o,n in zip(old,new,strict=True)]
    return dict(meta,available=len(names)>1,anchor=anchor,selected=best, gain=fmean(gains),
                discovery=fmean(n[0]-o[0] for o,n in zip(primary[anchor],primary[best],strict=True)),
                outcomes=gains,base_hp=fmean(x[0] for x in old),sel_hp=fmean(x[0] for x in new),
                rescue=sum(not o[1] and n[1] for o,n in zip(old,new,strict=True)),
                added=sum(o[1] and not n[1] for o,n in zip(old,new,strict=True)),
                old_deaths=sum(not x[1] for x in old),new_deaths=sum(not x[1] for x in new),
                old_potions=fmean(x[2] for x in old),new_potions=fmean(x[2] for x in new),
                entry=meta["entry"])


def budgets(spec,truth,term,n,meta):
    anchor=spec["policies"]["M"][0]
    union={x for rule in spec["policies"].values() for x in rule}
    candidates=[anchor]+sorted(union-{anchor},key=lambda x:spec["choices"][x]["native"])
    res={b:{x:labels(truth,term,n,b,"primary",x) for x in candidates} for b in BUDGETS}
    hold={x:labels(truth,term,n,96,"holdout",x) for x in candidates}
    means={b:{x:fmean(v[0] for v in r) for x,r in a.items()} for b,a in res.items()}
    chosen={str(b):selection(meta,anchor,candidates,res[b],hold) for b in BUDGETS}
    delta=[]
    for a,b in combinations(candidates,2):
        mech=list(axes(spec["choices"][a]["endpoint"],spec["choices"][b]["endpoint"]))
        ds={str(k):v[a]-v[b] for k,v in means.items()}
        delta.append(dict(meta,a=a,b=b,mechanism=mech,delta=ds))
    cross={}
    for b in (32,64):
        pairs=[(old,new) for x in candidates for old,new in zip(res[96][x],res[b][x],strict=True)]
        cross[str(b)]=dict(pairs=len(pairs),hp_sum=sum(y[0]-x[0] for x,y in pairs),
                           rescue=sum(not x[1] and y[1] for x,y in pairs),
                           added=sum(x[1] and not y[1] for x,y in pairs),
                           potion_sum=sum(y[2]-x[2] for x,y in pairs))
    if spec["d32"]:
        c=spec["d32"]
        both=[anchor]+[x for x in c if x!=anchor]
        d_high={x:labels(truth,term,n,96,"holdout",x) for x in both}
        d_low={x:labels(truth,term,n,32,"primary",x) for x in both}
        best=max(c,key=lambda name:fmean(hp for hp,_,_ in d_low[name]))
        # The O96 anchor is a common outcome reference, not an eligible O32 pick.
        d=selection(meta,anchor,[best],d_low,d_high)
        d["available"]=len(c)>1
        d["o32_anchor"]=c[0]
        d["changed_beyond_o32_anchor"]=d["selected"]!=c[0]
        chosen["D32"]=d
    return chosen,delta,cross


def sample_rules(spec,truth,term,draws,meta):
    groups={}
    pairs={}
    for policy,order in spec["policies"].items():
        anchor=order[0]
        for arm,limit,n in ARMS:
            assert n<=draws
            key=policy+"/"+arm
            names=order[:limit]
            main={x:labels(truth,term,n,96,"primary",x) for x in names}
            hold={x:labels(truth,term,draws,96,"holdout",x) for x in names}
            old=spec["choices"][anchor]
            entry=selection(meta,anchor,names,main,hold)
            actual=n*sum(x not in term for x in names)+sum(x in term for x in names)
            entry.update(size=len(names),nominal=n*len(names),actual=actual)
            groups[key]=entry
            run=[]
            for x in names[1:]:
                alt=spec["choices"][x]
                p=[a[0]-b[0] for a,b in zip(main[x],main[anchor],strict=True)]
                q=[a[0]-b[0] for a,b in zip(hold[x],hold[anchor],strict=True)]
                s=stdev(q)
                e=fmean(q)
                half=2.364624251*s/sqrt(draws)
                run.append(dict(meta,id=x,axis=list(axes(old["endpoint"],alt["endpoint"])),
                     near_redundant=redundant(old["endpoint"],alt["endpoint"]),score_gap=old["score"]-alt["score"],
                     main=fmean(p),hp_gain=e,sd=s,ties=sum(v==0 for v in q),
                     reliable_positive=e-half>0, reliable_negative=e+half<0,
                     rescue=sum(not b[1] and a[1] for a,b in zip(hold[x],hold[anchor],strict=True)),
                     added=sum(b[1] and not a[1] for a,b in zip(hold[x],hold[anchor],strict=True))))
            pairs[key]=run
    return groups,pairs


def selection_summary(items):
    if not items:return dict(roots=0)
    gain,ci=cluster_interval(items)
    return dict(roots=len(items),worlds=len({x["seed"] for x in items}),
                gain=gain,ci=ci,change=sum(x["selected"]!=x["anchor"] for x in items),
                available=sum(x["available"] for x in items),
                base_loss=fmean(x["entry"]-x["base_hp"] for x in items),
                selected_loss=fmean(x["entry"]-x["sel_hp"] for x in items),
                rescue=sum(x["rescue"] for x in items), added=sum(x["added"] for x in items),
                potions=fmean(x["new_potions"]-x["old_potions"] for x in items),
                base_deaths=sum(x["old_deaths"] for x in items),selected_deaths=sum(x["new_deaths"] for x in items),
                discovery=fmean(x["discovery"] for x in items),
                holdout_positive=sum(x["gain"]>0 for x in items),holdout_negative=sum(x["gain"]<0 for x in items))


def relative(left,right):
    right_by={r["id"]:r for r in right}
    pairs=[dict(r,gain=r["gain"]-right_by[r["id"]]["gain"]) for r in left if r["id"] in right_by]
    v,ci=cluster_interval(pairs) if pairs else (None,None)
    return dict(roots=len(pairs),gain=v,ci=ci)


def differences(items,key):
    def segment(rows):
        if not rows:return dict(pairs=0)
        x=np.array([r["delta"]["96"] for r in rows])
        y=np.array([r["delta"][key] for r in rows])
        diff=y-x
        signed=(x!=0)&(y!=0)
        return dict(pairs=len(rows),rmse=float(np.sqrt(np.mean(diff**2))),mae=float(np.abs(diff).mean()),
                    bias=float(diff.mean()),nonzero=int(signed.sum()),agrees=int(((x*y)>0).sum()),
                    flips=int(((x*y)<0).sum()),lost_to_tie=int(((x!=0)&(y==0)).sum()),
                    gained_from_tie=int(((x==0)&(y!=0)).sum()))
    return dict(all=segment(items),near=segment([r for r in items if abs(r["delta"]["96"])<=2]),
                obvious=segment([r for r in items if abs(r["delta"]["96"])>=4]),
                mechanism=segment([r for r in items if sum(q>0 for q in r["mechanism"])>=2]))


def paired_sample_summary(pairs,choices,n):
    count=len(pairs)
    if not count:return dict(pairs=0)
    fields=lambda name:[r[name] for r in pairs]
    old_gap=fields("score_gap")
    return dict(pairs=count,axes=dict(zip(AXES,(sum(p["axis"][i]>0 for p in pairs) for i in range(len(AXES))))),
                redundant=sum(fields("near_redundant")),signed_hp=fmean(fields("hp_gain")),
                abs_hp=fmean(abs(h) for h in fields("hp_gain")),
                hp_quantiles=np.quantile(fields("hp_gain"),[.1,.5,.9]).tolist(),
                score_gaps=np.quantile(old_gap,[.1,.5,.9]).tolist(),
                pair_sd=sqrt(fmean(s**2 for s in fields("sd"))),
                main_to_hold_rmse=sqrt(fmean((r["main"]-r["hp_gain"])**2 for r in pairs)),
                ties=sum(fields("ties")),draws=n*count,mean_ties=sum(h==0 for h in fields("hp_gain")),
                strong_positive=sum(fields("reliable_positive")),strong_negative=sum(fields("reliable_negative")),
                model_underestimates=sum(r["score_gap"]>0 and r["reliable_positive"] for r in pairs),
                rescue=sum(fields("rescue")),added=sum(fields("added")),
                mean_candidates=fmean(x["size"] for x in choices),
                physical_rollouts=sum(x["actual"] for x in choices),nominal_slots=sum(x["nominal"] for x in choices))


def coverage(nodes):
    result={}
    for b in BUDGETS:
        k=str(b)
        menus=[r["menu"][k] for r in nodes]
        if not menus:continue
        c=Counter(a["count"] for a in menus)
        comparison=[r["compare"][k] for r in nodes if k in r["compare"]]
        entered=[r["timing"][k] for r in nodes]
        result[k]=dict(roots=len(menus),candidate_counts=c,mean_candidates=fmean(a["count"] for a in menus),
                       zero=c[0],one=c[1],deploy=sum(a["deploy"] for a in menus),
                       no_ref=sum(not a["ref"] for a in menus),
                       budget_used=sum(a["steps"]==b for a in menus),
                       stats=dict(aggregate_stats(menus)),
                       reference_stops=Counter(a["stats"].get("reference_stop","missing") for a in menus),
                       avg_overlap=fmean(a["overlap"] for a in comparison) if comparison else None,
                       avg_only_o96=fmean(a["only_96"] for a in comparison) if comparison else None,
                       avg_only_low=fmean(a["only_low"] for a in comparison) if comparison else None,
                       anchor_in=sum(a["anchor_in"] for a in comparison) if comparison else None,
                       extra_axes=Counter(axis for c in comparison for axis in c["extra"]["affected"]),
                       extra_intents=Counter("/".join(t) for c in comparison for t in c["extra"]["intent_pairs"]),
                       search_native_ms=fmean(a["native_ns"] for a in entered)/1e6,
                       root_restore_ms=fmean(a["restore_us"] for a in entered)/1e3)
    return result


def aggregate_stats(menus):
    counts=Counter()
    for m in menus:
        for key,value in m["stats"].items():
            if isinstance(value,int):
                counts[key]+=value
            elif key=="stops":
                counts.update({f"stop/{kind}":n for kind,n in value.items()})
    return counts


def uncovered_axes(spec, budget):
    full=spec["menu"]["96"]
    anchor=full["options"][full["choice"]]["end"]
    low={tuple(o["actions"]) for o in spec["menu"][budget]["options"]}
    extra=[o["end"] for o in full["options"] if tuple(o["actions"]) not in low]
    found=[False]*len(AXES)
    phases=set()
    for endpoint in extra:
        for i,difference in enumerate(axes(anchor,endpoint)):
            found[i] |= difference>0
        before=anchor.get("enemies",[])
        after=endpoint.get("enemies",[])
        phases.update((a["kind"],a["intent"],b["intent"])
                      for a,b in zip(before,after) if a["intent"]!=b["intent"])
    return dict(affected=[axis for axis,present in zip(AXES,found,strict=True) if present],
                intent_pairs=sorted(phases))


def analyze():
    source=read(OUT/"formal.json")
    draws=source["draws"]
    assert draws==8
    selections=defaultdict(list)
    differences_all=[]
    sampling=defaultdict(list)
    candidates=defaultdict(list)
    structures=[]
    cross_rows=[]
    rejected=[]
    for item in source["roots"]:
        if "failure" in item or item["routes"]!=item["verified"]:
            rejected.append({k:item[k] for k in ("id","room","routes","verified")}|
                            {"reason":item.get("failure","unverified native realization")})
            continue
        spec,truth,terminal=load_root(item,draws,"formal")
        root=spec["root"]
        entry=spec["public"]["board"]["hp"]
        # Absolute ratios are from the search root, not the original shared battle entry.
        meta={k:root[k] for k in ("id","seed","room","panel")}|{"entry":entry}
        out,ds,x=budgets(spec,truth,terminal,draws,meta)
        for key,val in out.items():selections[key].append(val)
        differences_all.extend(ds)
        cross_rows.append(dict(meta,result=x))
        choices,pairs=sample_rules(spec,truth,terminal,draws,meta)
        for key in choices:
            sampling[key].append(choices[key])
            candidates[key].extend(pairs[key])
        structures.append(dict(meta,menu={b:{k:m[k] for k in ("count","steps","deploy","ref","stats")}
                                         for b,m in spec["menu"].items()},
                               compare={b:dict(q,extra=uncovered_axes(spec,b)) for b,q in spec["compare"].items()},
                               timing={b:{k:t[k] for k in ("native_ns","restore_us")}
                                                             for b,t in spec["timing"].items()}))
    save(OUT/"analysis-rows.json.gz",dict(selections=selections,rank_pairs=differences_all,sampling=sampling,
                    candidate_pairs=candidates,structures=structures,cross_rows=cross_rows,rejected=rejected))
    panels={}
    for panel in PANELS:
        for room in ("all","Hard",*ROOMS):
            def pick(items):
                return [r for r in items if r["panel"]==panel and (room=="all" or r["room"]==room or
                                 (room=="Hard" and r["room"] in ("Elite","Boss")))]
            rows=pick(structures)
            if not rows:continue
            chosen={b:pick(v) for b,v in selections.items()}
            rules={k:pick(v) for k,v in sampling.items()}
            pairing={k:pick(v) for k,v in candidates.items()}
            cross={b:dict(Counter({f:sum(r["result"][b][f] for r in pick(cross_rows))
                                   for f in ("pairs","hp_sum","rescue","added","potion_sum")})) for b in ("32","64")}
            panels[panel+"/"+room]=dict(roots=len(rows),worlds=len({r["seed"] for r in rows}),coverage=coverage(rows),
                selection={k:selection_summary(v) for k,v in chosen.items()},
                lower_vs_o96={k:relative(chosen[k],chosen["96"]) for k in ("32","64","D32") if k in chosen},
                difference={b:differences(pick(differences_all),b) for b in ("32","64")},
                across_budgets=cross,
                rules={k:dict(selection_summary(v),evidence=paired_sample_summary(pairing[k],v,draws)) for k,v in rules.items()},
                relative_rules={f"{family}/{arm}-N/{arm}":relative(rules[f"{family}/{arm}"],rules[f"N/{arm}"])
                                for family in ("M","U") for arm,_,_ in ARMS}|
                  {f"{family}/{arm}-{family}/K8":relative(rules[f"{family}/{arm}"],rules[f"{family}/K8"])
                   for family in ("M","N","U") for arm,_,_ in ARMS if arm!="K8"})
    cost=read(OUT/"cost.json") if (OUT/"cost.json").exists() else {}
    save(OUT/"analysis.json",dict(draws=draws,completed=len(structures),formal_wall=source["wall"],rejected=rejected,
                                  attempted=source["attempted"],verified=source["verified"],panels=panels,
                                  cost=cost.get("summary",{})))
    print("verified roots",len(structures),"actual routes",source["verified"],"analytic exclusions",len(rejected),flush=True)


if __name__=="__main__":
    analyze()

"""Paired world uncertainty, route/decision diagnostic strata and natural transfer."""
from collections import Counter,defaultdict
import numpy as np
from scale_config import *
from outcomes import interval,cells,average

NAT=("win","hp","loss","potions")


def natural(name,tags):
    rows={tag:gz(RUN/(name+"-"+tag+"-natural.json.gz")) for tag in tags}
    a=rows["A"]
    groups=defaultdict(list)
    for i,r in enumerate(a):
        group="Normal" if r["room"]=="Weak" else r["room"]
        for k in ("all","Act"+str(r["act"]),group,r["enc"],f"Act{r['act']}/{group}"):
            groups[k].append(i)
        if r["boss"]:groups["Boss"+str(r["boss"])].append(i)
    tables={}
    for tag,values in rows.items():
        assert [(r["id"],r["seed"],r["entry"]) for r in values]==[(r["id"],r["seed"],r["entry"]) for r in a]
        tables[tag]={}
        for label,ix in groups.items():
            v=[values[i] for i in ix]
            tables[tag][label]=dict(n=len(v),wins=sum(q["win"] for q in v),worlds=len({q["seed"] for q in v}),**average(v,NAT))
    if name=="confirm":pairs=[("A",tags[1]),("A",tags[2]),(tags[1],tags[2])]
    else:
        pairs=[("A",t) for t in tags if t!="A"]+[("old-5","old-50")]
        pairs += [("old-"+str(i),"new-"+str(i)) for i in STAGES]
        pairs += [("old-5","update-500"),("old-20","update-2000"),("old-50","update-5000")]
    comparisons={}
    for left,right in pairs:
        delta=interval(rows[left],rows[right],NAT,"seed")
        comparisons[left+"/"+right]=dict(interval=delta,cells=cells(rows[left],rows[right],"win"))
    return dict(tables=tables,comparisons=comparisons)


def full(tags):
    rows={tag:gz(RUN/("confirm-"+tag+"-full.json.gz")) for tag in tags}
    table={}
    for tag,values in rows.items():
        assert [r["seed"] for r in values]==[r["seed"] for r in rows["A"]]
        for r in values:
            r["act2"]=int(r["act"]>=2);r["act3"]=int(r["act"]>=3);r["win"]=int(r["status"]=="Victory")
        table[tag]=dict(n=len(values),**average(values,["floor","act2","act3","win"]),statuses=Counter(r["status"] for r in values),
              reached_act2=sum(r["act2"] for r in values),reached_act3=sum(r["act3"] for r in values),
              boss={s:dict(reached=sum(s in r["boss"] for r in values),passed=sum(s in r["pass"] for r in values)) for s in (1,2,3,4)})
    return dict(tables=table,comparisons={l+"/"+r:interval(rows[l],rows[r],["floor","act2","act3","win"],"seed")
                for l,r in (("A",tags[1]),("A",tags[2]),(tags[1],tags[2]))})


def labels_for(s,lab):
    q=s["route"];root=s["root"];n=len(lab)
    free=any(len(step["physical"])>1 for step in lab[1:])
    trial=q["verification"]
    replicated=bool(trial and free and trial[1]>=2)
    bins="2-3" if n<=3 else "4-5" if n<=5 else "6-8" if n<=8 else "9+"
    room="Normal" if root["room"]=="Weak" else root["room"]
    keys=["all","replicated" if replicated else "observed","length/"+bins,
          "act/"+str(root["act"]),"hp/"+str(s["job"]["pct"]),"room/"+room,"enc/"+root["enc"]]
    if root["boss"]:keys.append("boss/"+str(root["boss"]))
    if q["combo"]:keys.append("setup_combo")
    if q["terminal"]:keys.append("terminal_improvement")
    if q["local"]:keys.append("local_improvement")
    if replicated and trial[1]>=6:keys.append("stable_subset")
    return keys


def summarize(free,decisions,original):
    keys=("exact_sequence","known_good","met_effect","met_vector","alternative_effect","win","reward","terminal_hp",
          "damage","hp","actual_prep_steps","reached_prep","matched_prep","wanted_prep")
    counts={k:sum(r[k] for r in free) for k in keys}
    counts["routes"]=len(free)
    counts["any_free_prep"]=sum(r["actual_prep_steps"]>0 for r in free)
    counts["prep_then_effect"]=sum(r["actual_prep_steps"]>0 and r["met_effect"] for r in free)
    counts["prefix_actions"]=sum(r["prefix"] for r in free)
    counts["actions"]=sum(r["target_length"] for r in free)
    steps=[(s,a) for d,o in zip(decisions,original,strict=True) for s,a in zip(d["steps"],o["steps"],strict=True)]
    different=[(s,a) for s,a in steps if s["margin"] is not None]
    prep=[s for s,_ in steps if s["prep"]]
    counts.update(teacher_top1=sum(s["hit"] for s,_ in steps),teacher_top3=sum(s["rank"]<=3 for s,_ in steps),
          teacher_top5=sum(s["rank"]<=5 for s,_ in steps),different=len(different),
          better_rank=sum(s["rank"]<a["rank"] for s,a in different),
          worse_rank=sum(s["rank"]>a["rank"] for s,a in different),
          above_greedy=sum(s["margin"]>0 for s,_ in different),
          mean_margin=float(np.mean([s["margin"] for s,_ in different])) if different else None,
          mean_rank_diff=float(np.mean([s["rank"] for s,_ in different])) if different else None,
          prep_actions=len(prep),prep_hit=sum(s["hit"] for s in prep),
          prep_rank=float(np.mean([s["rank"] for s in prep])) if prep else None,
          prep_prob=float(np.mean([s["p"] for s in prep])) if prep else None)
    return counts


def tactics(tags):
    specs=gz(old_ref(OLD/"autonomy-spec.json.gz"))
    ref=gz(old_ref(OLD_CACHE/"validation-routes.json.gz"))
    meta={ref[l["route"]]["signature"]:l["steps"] for l in gz(old_ref(OLD_CACHE/"validation-labels.json.gz"))}
    groups=defaultdict(list)
    for i,s in enumerate(specs):
        for k in labels_for(s,meta[s["route"]["signature"]]):groups[k].append(i)
    def decisions(tag):
        d={r["signature"]:r for r in gz(RUN/(tag+"-decisions.json.gz"))}
        return [d[s["route"]["signature"]] for s in specs]
    original=decisions("A");tb={};fs={}
    for tag in tags:
        observed=gz(RUN/(tag+"-free.json.gz"));fs[tag]=observed;d=decisions(tag)
        assert [o["id"] for o in observed]==[r["signature"] for r in d]
        tb[tag]={k:summarize([observed[i] for i in ix],[d[i] for i in ix],[original[i] for i in ix]) for k,ix in groups.items()}
    best=js(RUN/"selected.json")["tag"];m=("met_effect","exact_sequence","win","terminal_hp")
    return dict(tables=tb,comparisons={l+"/"+r:dict(interval=interval(fs[l],fs[r],m,"world"),win_pairs=cells(fs[l],fs[r],"win"))
                for l,r in (("A","old-5"),("A",best),("old-5",best))})


def main():
    best=js(RUN/"selected.json")["tag"];new=["new-"+str(i) for i in STAGES];old=["old-"+str(i) for i in STAGES]
    save(RUN/"dev-analysis.json",natural("dev",["A"]+old+new+["update-500","update-2000","update-5000"]))
    save(RUN/"tactic-analysis.json",tactics(["A","old-5"]+new))
    tags=["A","old-5",best]
    save(RUN/"confirmation.json",dict(natural=natural("confirm",tags),full=full(tags)))


if __name__=="__main__":main()

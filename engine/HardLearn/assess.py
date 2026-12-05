"""Real battle screens, complete development comparisons and independent confirmation."""
import argparse
from collections import Counter
from functools import lru_cache
import hashlib
from time import time

from design import RATINGS,SCREEN_PER_ROOM,protocol
from engine_eval import dev_entries,pool_run
from learn_paths import HARD,OUT,RAW,ROOMS,deadline,pinned,read,save,seal
from metrics import measure


def compile_rows(files):
    rows={}
    time_used=Counter()
    for pin in files:
        pack=read(pinned(pin))
        for item in pack["records"]:
            k=item["seed"],item["offset"]
            assert k not in rows
            rows[k]=item
        for k in ("play_worker_s","audit_worker_s","shadow_worker_s"):
            time_used[k]+=pack.get(k,0)
    return rows,dict(time_used)


def stage_file(stage,name):
    return OUT/f"{stage}-{name}.json"


def executed(stage,name,entries,panel,budget,weight,shadows,processes=8):
    identity=dict(panel=panel,stage=stage,name=name,budget=budget,weight=weight,shadows=shadows)
    path=stage_file(stage,name)
    if path.exists():
        result=read(path)
        assert result["identity"]==identity
        return result
    shards,timing=pool_run(RAW/"evaluation"/stage/name,identity,entries,budget,weight,shadows,processes)
    rows,workers=compile_rows(shards)
    assert len(rows)==len(entries)
    result=dict(identity=identity,files=shards,timing=dict(timing,**workers),attempted=len(rows),
                pending=sum(not r["verified"] for r in rows.values()))
    save(path,result)
    print(stage,name,budget,len(rows),timing,flush=True)
    return result


@lru_cache(maxsize=8)
def frozen_rows(stage,arm):
    box=HARD/f"{'battle' if stage=='Hard' else 'natural'}-{arm}.json"
    trial=read(box)
    return compile_rows(trial["files"])[0],trial["cost"]


def statistics(rows,base,axis):
    selected={}
    selectors={"Hard":lambda x:x["room"] in ROOMS,"Elite":lambda x:x["room"]=="Elite",
               "Boss":lambda x:x["room"]=="Boss","Natural":lambda x:True,
               "Ordinary":lambda x:x["room"] not in ROOMS}
    for group in axis:
        pre=[k for k in sorted(rows) if selectors[group](rows[k])]
        assert set(pre)<=set(base)
        keys=[k for k in pre if rows[k]["verified"] and base[k]["verified"]]
        if not keys:
            continue
        used=[rows[k] for k in keys]
        scores=measure(used,[base[k] for k in keys],balanced=group=="Hard" and len(set(r["room"] for r in used))==2)
        menus=sum((Counter(r.get("menus",{})) for r in used),Counter())
        selected[group]=dict(scores,attempted=len(pre),pending=len(pre)-len(keys),menus=dict(menus),
                            mean_candidates=menus["all_candidates"]/max(1,menus["all_menus"]),
                            choice_change=menus["choice_flip"]/max(1,menus["shadow_queries"]),
                            first_action_change=menus["first_action_flip"]/max(1,menus["shadow_queries"]))
    return selected


def summary(stage,name,data,comp,axis):
    path=stage_file(stage,name+"-metrics")
    test,_=compile_rows(data["files"])
    cooked=statistics(test,comp,axis)
    result=dict(identity=data["identity"],timing=data["timing"],metrics=cooked,pending=data["pending"])
    save(path,result)
    return result


def fitpoints(arm):
    return {v["step"]:v for v in read(OUT/f"J-{arm}-curve.json")["checkpoints"]}


def screen(arm,budget,extension):
    points=fitpoints(arm)
    all_steps=(12288,16384) if extension else RATINGS if budget=="A32" else (4096,8192)
    entries,panel=dev_entries("Hard",SCREEN_PER_ROOM)
    baseline,_=frozen_rows("Hard",budget)
    for step in all_steps:
        if step not in points:
            continue
        if time()+40>=deadline("LEARN_RESEARCH_END"):
            break
        name=f"J-{arm}-{step}-{budget}"
        d=executed("screen",name,entries,panel,budget,points[step]["checkpoint"],True)
        summary("screen",name,d,baseline,("Elite","Boss","Hard"))


def ordinary(arm,extension):
    entries,panel=dev_entries("Natural")
    def key(entry):
        j=entry["job"]
        return j["seed"],len(j["prefix"])
    subset=sorted((e for e in entries if e["job"]["room"] not in ROOMS),
                  key=lambda e:hashlib.sha256(f"REP12J-ordinary/{key(e)}".encode()).digest())[:128]
    assert len(subset)==128
    mask=seal(OUT/"ordinary-screen-policy.json",dict(panel=panel,entries=[list(key(e)) for e in subset],
         steps=[*RATINGS,12288,16384],budget="A32",role="fixed descriptive retention screen for both curricula"))
    base,_=frozen_rows("Natural","A32")
    for step,ck in sorted(fitpoints(arm).items()):
        if step not in (RATINGS if not extension else (12288,16384)):
            continue
        if time()+30>=deadline("LEARN_RESEARCH_END"):
            break
        name=f"J-{arm}-{step}-A32"
        trial=executed("screen-Natural",name,subset,mask,"A32",ck["checkpoint"],True)
        summary("screen-Natural",name,trial,base,("Ordinary",))


def select(arm,budget):
    points=fitpoints(arm)
    candidates=[]
    for step in sorted(points):
        path=stage_file("screen",f"J-{arm}-{step}-{budget}-metrics")
        if not path.exists():
            continue
        r=read(path)["metrics"]["Hard"]
        o=r["outcome"]
        candidates.append(dict(step=step,mean=r["mean"],ci95=r["ci95"],deaths=o["deaths"],rescued=o["rescued"],
                               new_deaths=o["new_deaths"],pending=r["pending"]))
    admissible=[r for r in candidates if r["mean"]>0 and r["rescued"]>=r["new_deaths"] and r["pending"]==0]
    chosen=max(admissible,key=lambda r:(r["mean"],-r["step"])) if admissible else None
    representative=chosen["step"] if chosen else (8192 if 8192 in points else max(points))
    return dict(arm=arm,budget=budget,chosen=chosen,screens=candidates,
                descriptive_only=chosen is None,step=representative,checkpoint=points[representative]["checkpoint"])


def full(arm,budget,from_a32=False):
    # J-B at O96 uses the identical A32-selected checkpoint. When A32 retains
    # old C, the A32 screen's fixed 8192 budget serves as the predeclared O96 probe.
    selected=select(arm,"A32" if from_a32 else budget)
    selected["screen_budget"]=selected["budget"]
    selected["budget"]=budget
    name=f"J-{arm}-{selected['step']}-{budget}"
    path=OUT/f"preselect-{arm}-{budget}.json"
    seal(path,selected)
    for stage in ("Hard","Natural"):
        entries,panel=dev_entries(stage)
        baseline,_=frozen_rows(stage,budget)
        table="dev-Hard" if stage=="Hard" else "dev-Natural"
        trial=executed(table,name,entries,panel,budget,selected["checkpoint"],True)
        summary(table,name,trial,baseline,("Elite","Boss","Hard") if stage=="Hard" else ("Ordinary","Natural"))
        if stage=="Hard":
            # Actual physical results also remain paired against the other frozen budgets and V models.
            comparisons={}
            test,_=compile_rows(trial["files"])
            for old in ("A32","O64","O96","V16384","V65536"):
                ref,_=frozen_rows("Hard",old)
                comparisons[old]=statistics(test,ref,("Elite","Boss","Hard"))
            save(stage_file(table,name+"-controls"),comparisons)


def dev_stage():
    protocol()
    seal(OUT/"evaluation-policy.json",dict(description="screen on Hard; only main deployment screen can select a model; fallback step 8192 is a descriptive full evaluation",
         baseline_O96="evaluate same J-B checkpoint selected at A32; fixed descriptive step 8192 when A32 keeps original",
         archive="all screened step outcomes, paired stats, both baselines",section="12I development only"))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("screen","full","ordinary"))
    parser.add_argument("arm",choices=("A","B"))
    parser.add_argument("--budget",choices=("A32","O96"),default="A32")
    parser.add_argument("--extension",action="store_true")
    args=parser.parse_args()
    dev_stage()
    if args.action=="screen":
        screen(args.arm,args.budget,args.extension)
    elif args.action=="ordinary":
        ordinary(args.arm,args.extension)
    else:
        full(args.arm,args.budget,from_a32=args.budget=="O96")


if __name__=="__main__":
    main()

"""A small shared-menu O32/O96 migration check for early and late LOOP-L."""
from collections import defaultdict
from statistics import fmean
from time import perf_counter,time

import numpy as np

from loop1_paths import LOOP0,OUT,RAW,ROOMS,cutoff,open_pin,pin,read,save
from loop1_play import pool,load_policy
import loop1_play
from estimate import get,verify
from analysis_search import cluster_interval
from search_census import rank


def sample(key,fold,i):
    return int.from_bytes(rank("loop1-budget-drift",key,fold,i)[:8],"little")&((1<<63)-1)


def replay(task,weight,token):
    file=RAW/"drift"/token/(task["id"].replace(":","-")+".json.gz")
    if file.exists():return pin(file)
    load_policy(weight)
    live=loop1_play.LIVE
    saved=read(open_pin(task["source"]))
    root=saved["root"]
    plan_ids=saved["policies"]["M"][:2]
    choices=[saved["choices"][x] for x in plan_ids]
    live.snapshot=0
    w,_,_=live.run(dict(root["job"],audit_capture=True,audit_root_public=True,transition_limit=96,one_step=True))
    m,=w["search_log"]
    assert w["audit_root_public"]==saved["public"]
    fresh={tuple(r["actions"]):r["end"] for r in m["options"]}
    assert m["has_reference"] and all(fresh[tuple(o["path"])]==o["endpoint"] for o in choices)
    rows=[]
    proofs=[]
    for route in choices:
        terminal=bool(route["endpoint"].get("terminal"))
        for fold,budget in (("main",32),("main",96),("hold",96)):
            live.roll=budget
            for i in range(4):
                if terminal and (fold,budget,i)!=("main",32,0):continue
                k=sample(root["id"],fold,i)
                x,proof=get(live,root,route,k,saved["public"])
                rows.append(dict(x,fold=fold,budget=budget,i=i,terminal=terminal,runtime=live.meter))
                if proof is not None:proofs.append(proof)
    verify(live,rows,proofs)
    assert all(r["verified"] and r["runtime"]["max_steps"]<=r["budget"] for r in rows)
    save(file,dict(root=root,weight=weight,candidates=choices,rows=rows,plan=task))
    return pin(file)


def analyze(files):
    out=[]
    for f in files:
        d=read(open_pin(f))
        r=d["root"]
        y={tuple((x["candidate"],x["fold"],x["budget"],x["i"])):x["fight"] for x in d["rows"]}
        const={x["candidate"]:x["fight"] for x in d["rows"] if x["terminal"]}
        def outcomes(x,fold,budget):
            return [const[x]]*4 if x in const else [y[(x,fold,budget,j)] for j in range(4)]
        ids=[x["id"] for x in d["candidates"]]
        m32,m96,h=({x:outcomes(x,fold,budget) for x in ids} for fold,budget in (("main",32),("main",96),("hold",96)))
        v32,v96=({x:fmean(q["hp"] for q in table[x]) for x in ids} for table in (m32,m96))
        picks=[max(ids,key=v.get) for v in (v32,v96)]
        v=[fmean(q["hp"] for q in h[x]) for x in picks]
        flips=[(a["win"],b["win"]) for x in ids for a,b in zip(m96[x],m32[x],strict=True)]
        delta=[q[ids[0]]-q[ids[1]] for q in (v32,v96)]
        pairs=list(zip(h[picks[1]],h[picks[0]],strict=True))
        out.append(dict(id=r["id"],seed=r["seed"],room=r["room"],delta=delta,gain=v[0]-v[1],picks=picks,
                        turns_rescued=sum(not a and b for a,b in flips),turns_added=sum(a and not b for a,b in flips),
                        rescue=sum(not a["win"] and b["win"] for a,b in pairs),added=sum(a["win"] and not b["win"] for a,b in pairs)))
    if not out:return dict(roots=0)
    gains,ci=cluster_interval(out)
    return dict(roots=len(out),gain=gains,ci95=ci,pairs=out,
                rmse=float(np.mean([(r["delta"][0]-r["delta"][1])**2 for r in out])**.5),
                flips=sum(a*b<0 for a,b in (r["delta"] for r in out)),
                differing_picks=sum(r["picks"][0]!=r["picks"][1] for r in out),
                rescues=sum(r["rescue"] for r in out),added=sum(r["added"] for r in out),
                same_path_rescues=sum(r["turns_rescued"] for r in out),same_path_added=sum(r["turns_added"] for r in out))


def run():
    progress=read(OUT/"generation-progress.json")
    order=progress["points"]["LOOP-L"]
    if not order:return
    proposed=[order[0]]
    if len(order)>1:proposed.append(order[-1])
    teacher=[dict(gen=q["gen"],weight=q["training"]["learning"]["weight"]) for q in proposed]
    sources=read(LOOP0/"formal.json")["roots"]
    roster=[]
    for room in ROOMS:
        eligible=[r for r in sources if r["panel"]=="representative" and r["room"]==room]
        roster.extend(dict(id=q["id"],source=q["design"]) for q in sorted(eligible,key=lambda r:rank("loop1-drift-roster",r["id"]))[:6])
    save(OUT/"drift-plan.json",dict(roots=roster,teachers=teacher,draws=4,
                                    assignment="same two original native routes; fresh MC keys and independent O96 holdout"))
    result={}
    with pool() as workers:
        for q in teacher:
            if time()+75>=cutoff("evaluation"):break
            t=perf_counter()
            token=f"gen-{q['gen']:02}"
            files=list(workers.map(replay,roster,[q["weight"]]*len(roster),[token]*len(roster)))
            result[token]=dict(weight=q["weight"],seconds=perf_counter()-t,files=files,metrics=analyze(files))
            save(OUT/"drift.json",dict(arms=result))
            print("budget drift",token,result[token]["metrics"]["roots"],flush=True)


if __name__=="__main__":
    run()

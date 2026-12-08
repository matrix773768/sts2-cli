"""Small R/F and R/R competition panel with fresh independently replayed condition keys."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from statistics import fmean
from time import time
import traceback

from paths1 import OUT, PREVIOUS, RAW, cutoff, open_pin, pin, read, runtime_paths, save, sha
from chance_analyze import clustered
from chance_design import rank, sample
from chance_pilot import classics
from chance_random import immediate
from chance_runtime import Runtime
from search_census import root as census_root

WORKER=None
N=16


def init():
    global WORKER
    WORKER=Runtime()
    runtime_paths()
    Finalize(None,WORKER.close,exitpriority=20)


def select(active_only):
    # Previously opened roots supply candidates, not the fresh conditional labels.
    old=read(PREVIOUS/"immediate-plan.json.gz")
    fixed=[dict(root=r["root"],alts=[r["r"]["path"]],old=True) for r in old["roots"] if r["d"] is None]
    if active_only:
        draw=[r for r in old["roots"] if r["r"]["family"]=="unknown_draw/card" and r["d"] is not None]
        ordered=sorted(draw,key=lambda r:rank("active-card-draw",r["root"]["id"]))[:3]
        return [dict(root=e["root"],alts=[e["r"]["path"]],old=True,active_draw=True) for e in ordered]
    for desc,root,_ in classics():
        if "death/spawn" in desc:
            fixed.append(dict(root=root,alts=[[0],[2]],old=True,classic=True))
    development=read(OUT/"fresh-lock.json.gz")
    used={r["job"]["seed"] for r in development["entries"]}
    sources=read(OUT/"source-pool.json.gz")["sources"]
    seen=set()
    starter=[]
    for ref in sources:
        data=read(open_pin(ref))
        if not data.get("source") or data["source"]["world"] in used:
            continue
        for fight in data["fights"]:
            for q in fight["rows"]:
                if q["count"]==0 and q["reference_barrier"] and fight["job"]["room"] in ("Elite","Boss","Normal","Weak"):
                    root=census_root(fight,q,"R1","new no C")
                    starter.append(root)
    runtime=Runtime()
    runtime_paths()
    try:
        for r in sorted(starter,key=lambda z:rank("chance1-new-immediate",z["id"])):
            if r["job"]["seed"] in seen:
                continue
            _,m,_=runtime.fixed_menu(r)
            active=[x for x in immediate(m) if x["binding"]["kind"] in ("card","potion") and x["path"][0]!=m["actor"]]
            if len(active):
                fixed.append(dict(root=r,alts=[active[0]["path"]],old=False))
                seen.add(r["job"]["seed"])
            if len(seen)==5:
                break
    finally:
        runtime.close()
    return fixed


def sample_case(case):
    root=case["root"]
    try:
        public,menu,_=WORKER.fixed_menu(root)
        inc=menu["actor"]
        employed=[dict(id="F",path=[inc])]
        immediate_paths={tuple([p["reveal_action"]]) for p in menu["prefixes"] if not p["prefix"] and "event" in p}
        for alt in case["alts"]:
            assert tuple(alt) in immediate_paths
            if alt!=[inc]:
                employed.append(dict(id=f"R{alt[0]}",path=alt))
        assert len(employed)>1
        assert case.get("classic") or case.get("active_draw") or menu["count"]==0
        folds={}
        for part in ("short","select","holdout"):
            keys=[sample(root,"chance1-r-"+("select" if part=="short" else part),i) for i in range(N)]
            buffer=[]
            for i,key in enumerate(keys):
                for candidate in employed:
                    row,proof=WORKER.rollout(root,candidate,key,public,"P-A" if part=="short" else "P-H",
                                            short=part=="short",witness=part=="short" and i<2)
                    row["i"]=i
                    if proof is None:
                        row["verified"]=False
                    buffer.append((row,proof))
            verify=WORKER.verify(buffer)
            folds[part]=dict(keys=keys,proof_s=verify,rows=[r for r,_ in buffer])
        group={fold:{q["id"]:[r for r in batch["rows"] if r["candidate"]==q["id"]] for q in employed}
               for fold,batch in folds.items()}
        stats={}
        if all(len(rows)==N and all(r["verified"] for r in rows)
               for branches in group.values() for rows in branches.values()):
            labels={part:{i:fmean(r["hp"] for r in rows) for i,rows in group[part].items()} for part in ("select","holdout")}
            held=labels["holdout"]
            choices={f"K{k}":max(group["short"],key=lambda key:fmean(r["quote"] for r in group["short"][key][:k]))
                     for k in (1,2,N)}
            choices["reference"]=max(labels["select"],key=labels["select"].__getitem__)
            stats=dict(deltas={i:v-held["F"] for i,v in held.items()},choice=choices,
                       gains={k:held[v]-held["F"] for k,v in choices.items()},labels=labels)
        report=dict(case=case,root=root["id"],seed=root["job"]["seed"],D=menu["count"],public=public,
                    menu=menu,folds=folds,candidates=employed,stats=stats)
    except Exception:
        report=dict(root=root["id"],error=traceback.format_exc(),case=case)
        WORKER.reset()
    path=RAW/"random-roots"/(root["id"].replace(":","-")+".json.gz")
    save(path,report)
    return pin(path),report


def main(active_only):
    cases=select(active_only)
    tag="active-draw" if active_only else "random"
    save(OUT/f"{tag}-lock.json.gz",dict(roots=cases,prior=sha(PREVIOUS/"immediate-plan.json.gz"),
            draws=N,reference="frozen U5313 + J-B + O96",
            regime="prelocked F/R immediate, separate fresh select/holdout keys; no live application",
            disjoint_fresh_from_live=True))
    rows=[]
    with ProcessPoolExecutor(5,initializer=init) as pool:
        for start in range(0,len(cases),5):
            if time()+170>=cutoff("assignment"):
                break
            for ref,r in pool.map(sample_case,cases[start:start+5]):
                rows.append((ref,r))
                print("random",len(rows),len(cases),r["root"],r.get("error","")[-500:],flush=True)
    full=[r for _,r in rows if r.get("stats")]
    summaries={}
    for name,cohort in (("no_D",[r for r in full if not r["D"]]),("classic",[r for r in full if r["case"].get("classic")]),
                        ("active_draw",[r for r in full if r["case"].get("active_draw")])):
        summaries[name]=dict(n=len(cohort),new_n=sum(not r["case"]["old"] for r in cohort),
            gains={k:clustered([(r["seed"],r["stats"]["gains"][k]) for r in cohort]) for k in ("K1","K2","K16","reference")},
            rows=[dict(id=r["root"],stats=r["stats"]) for r in cohort])
    save(OUT/f"{tag}.json",dict(attempted=len(rows),planned=len(cases),verified=len(full),
                               files=[r for r,_ in rows],summary=summaries,
                               failures=[r for _,r in rows if not r.get("stats")]))
if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--active-draw-only",action="store_true")
    main(cli.parse_args().active_draw_only)

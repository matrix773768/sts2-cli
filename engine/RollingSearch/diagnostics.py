"""Offline paired continuations. Only the two formal policies play the panel."""
import argparse
import random
from evaluate import REPO, Workers, archive, assets, execute, install, jobs, loadgz, read
from contract import EXE as ORIGINAL
import json

def panel(name):
    index=read(assets.resolve("experiment-logs/"+name+"/index.json"))
    return (loadgz(assets.verify(index["roots"])),
            {a:loadgz(assets.verify(index[a]["episodes"])) for a in ("A","D")})

def study(name,natural,history):
    folder=assets.resolve("experiment-logs/"+name)
    install(folder)
    roots,data=panel(natural)
    histories,hdata=panel(history)
    assert len({j["id"] for j in roots})==len(roots)
    index=dict()
    original=Workers(ORIGINAL,REPO/"experiments",folder,6)
    try:
        original.publish()
        rows=execute(original,jobs(roots,None))
        for a,b in zip(rows,data["A"]):
            assert all(a[k]==b[k] for k in ("actions_hash","steps","status","entry_hp","final_hp","potions_used","reward"))
        index["original_greedy"]=dict(binary=assets.entry(ORIGINAL),roots=len(rows),steps=sum(r["steps"] for r in rows))
    finally:original.close()
    release=read(assets.resolve("experiment-logs/"+natural+"/index.json"))["binary"]
    assert release==read(assets.resolve("experiment-logs/"+history+"/index.json"))["binary"]
    w=Workers(assets.verify(release),REPO/"experiments",folder,6)
    try:
        w.publish()
        def clean(r):
            return [{k:v for k,v in t.items() if k not in ("ns","search_ns")} for t in r["decisions"]]
        rows=execute(w,jobs(roots,"D",perturb=True))
        for a,b in zip(rows,data["D"]):
            assert clean(a)==clean(b) and a["actions_hash"]==b["actions_hash"] and a["reward"]==b["reward"]
        index["hidden_invariance"]=dict(roots=len(rows),steps=sum(r["steps"] for r in rows))
        rng=random.Random(81129)
        cells={}
        for i,r in enumerate(data["D"]):
            turns=r["decisions"]
            candidates=[k for k,t in enumerate(turns) if t["comparable"]]
            for k in rng.sample(candidates,min(2,len(candidates))):
                cells.setdefault((i,k),set()).add("ranking")
            options=[k for k,t in enumerate(turns) if len(t["rank"])>3]
            if options:cells.setdefault((i,rng.choice(options)),set()).add("pruning")
            for label,predicate in (("changed",lambda t:t["changed"]),("chance",lambda t:t["exact_edges"]+t["sample_edges"]>0)):
                options=[k for k,t in enumerate(turns) if predicate(t)]
                if options:cells.setdefault((i,rng.choice(options)),set()).add(label)
        wide_candidates=[(i,k) for (i,k),tags in cells.items() if "ranking" in tags and len(data["D"][i]["decisions"][k]["rank"])>3]
        rng.shuffle(wide_candidates)
        wide=wide_candidates[:32]
        records=[]
        lookup={}
        tasks=[]
        def compare(root, prior, record, options):
            # The real tape is used only after search. Unplayed suffixes never enter the planner.
            outcomes={}
            for path in dict.fromkeys(tuple(p) for p in options if p):
                seq=tuple(prior)+path
                key=(root["id"],seq)
                if key not in lookup:
                    lookup[key]=len(tasks)
                    tasks.append(dict(root,force=seq))
                outcomes[",".join(map(str,path))]=lookup[key]
            records.append(dict(root=root["id"],step=len(prior),**record,outcomes=outcomes))
        for (i,k),tags in sorted(cells.items()):
            row=data["D"][i]; turn=row["decisions"][k]; order=turn["rank"]
            paths=[list(p) for p in turn["paths"]]
            options=[]
            if tags & {"ranking","changed","chance"}:options.extend(paths)
            if "pruning" in tags:options.extend([[a] for a in order])  # full actual legal Actor menu
            compare(roots[i],[t["picked"] for t in row["decisions"][:k]],
                    dict(tags=sorted(tags),rank=order,picked=turn["picked"],greedy=turn["greedy"],
                         covered=turn["covered"],depth=turn["depth"],score=turn["score"],selected=turn["selected_native"],nodes=turn["nodes"],
                         paths=paths,modes=turn["modes"]),options)
        wider=[]
        targets=[(roots[i],k,data["D"][i]) for i,k in wide]+[(j,0,r) for j,r in zip(histories,hdata["D"])]
        for top,depth in [(5,3),(5,4)]:
            js=[dict(j,probe_step=k,probe_top=top,probe_depth=depth) for j,k,_ in targets]
            probes=execute(w,jobs(js,"D"),probe=True)
            for (j,k,r),probe in zip(targets,probes):
                prior=[t["picked"] for t in r["decisions"][:k]]
                assert [t["picked"] for t in probe["decisions"][:-1]]==prior
                t=probe["decisions"][-1]
                ref=r["decisions"][k]
                assert t["rank"]==ref["rank"] and t["root_v"]==ref["root_v"] and t["old_offered"]==ref["old_offered"]
                p,q=t["selected_native"],ref["selected_native"]
                compare(j,prior,dict(tags=["width_depth"],top=top,limit=depth,rank=t["rank"],reference=q,selected=p,
                                     score=t["score"],reference_score=ref["score"],n_nodes=len(t["nodes"]),reference_nodes=len(ref["nodes"])),
                        [p,q])
                wider.append(dict(root=j["id"],step=k,top=top,limit=depth,decision=t))
        forced=execute(w,jobs(tasks,None))
        outcomes=[dict(root=r["id"],path=list(j["force"]),reward=r["reward"],win=r["status"]=="BattleVictory",
                       hp=r["final_hp"] if r["status"]=="BattleVictory" else 0,steps=r["steps"]) for j,r in zip(tasks,forced)]
        # Historical native witnesses from REP-6 are measurement tapes only.
        prior=loadgz(REPO/"experiments/m1-rep-6/mechanisms.json.gz")
        known=[]
        by_id={j["id"]:j for j in histories}
        for label,ref in [("raiders-turn3",prior[0]),("five-card",prior[-1])]:
            assert len(ref["forced"])==len(ref["prescribed"])
            r=execute(w,jobs([dict(by_id[label],force=ref["forced"])],None,detail=True))[0]
            ranks=[]
            for native,t in zip(ref["forced"],r["detail"]):
                order=sorted(range(len(t["logits"])),key=lambda i:-t["logits"][i])
                phys=[t["physical"][i][2] for i in order]
                assert t["native"]==native
                ranks.append(phys.index(native)+1)
            known.append(dict(root=label,prescribed=ref["prescribed"],physical=ref["forced"],ranks=ranks,
                              entry=r["entry_hp"],settled_hp=r["final_hp"],reward=r["reward"]))
        index.update(queries=archive(folder,"queries",records),outcomes=archive(folder,"outcomes",outcomes),
                     wider=archive(folder,"wider",wider),known=known,forced_continuations=len(outcomes))
    finally:w.close()
    (folder/"index.json").write_text(json.dumps(index,indent=2))
    print(json.dumps({k:v for k,v in index.items() if k not in ("queries","outcomes","wider")},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("name","natural","history"):p.add_argument(arg)
    a=p.parse_args();study(a.name,a.natural,a.history)

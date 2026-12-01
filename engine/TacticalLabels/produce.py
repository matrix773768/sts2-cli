"""Write versioned splits and small evaluation ledgers. Use a new dataset ID for each run."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import gzip
import hashlib
import json
import re
import subprocess
import sys
import time
from build import REPO, HERE, WORK, OUT
from labels import reduce_tree, names, DEPTHS, BUDGETS
from check import verify
sys.path.insert(0,str(REPO/"tools"))
import research_assets as assets

def load_lines(path):
    with path.open() as f:return [json.loads(l) for l in f]

def pack(x):return json.dumps(x,separators=(",",":"),allow_nan=False)
def write_json(path,x):path.write_text(json.dumps(x,indent=2),encoding="utf8")

def produce(raw,proof,dataset,results,wall):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+",dataset):raise ValueError("invalid dataset id")
    roots=load_lines(raw)
    checks=verify(roots,load_lines(proof))
    directory=assets.resolve("tactical-labels/"+dataset)
    directory.mkdir(parents=True,exist_ok=False)
    results.mkdir(parents=True,exist_ok=True)
    index={}; stats=defaultdict(Counter); sample=defaultdict(list);cases={};resources={}
    natural=[r for r in roots if r["job"]["panel"]=="natural"]
    assert len(natural)>=256
    worlds=defaultdict(set)
    start=time.perf_counter()
    with ExitStack() as stack:
        writers={s:stack.enter_context(gzip.open(directory/(s+".jsonl.gz"),"xt",encoding="utf8",compresslevel=3))
                 for s in ("train","confirm","diagnostic")}
        for r in roots:
            job=r["job"];split=job["split"];worlds[split].add(job["seed"])
            record=dict(split=split,id=job["id"],seed=job["seed"],prefix=r["prefix"],panel=job["panel"],
                        fixture=job.get("fixture",False),act=job["act"],enc=job["enc"],room=job["room"],
                        board=r["board"],root=r["root"],menu=r["menu"],ordinary=r["ordinary"],edges=r["edges"],labels={})
            for budget in BUDGETS:
                rows,ns,edges=reduce_tree(r,budget)
                record["labels"][budget]=rows
                if job["panel"]!="natural":continue
                c=stats[budget];c["roots"]+=1;c["search_ns"]+=ns;c["transitions"]+=sum(e[5] for e in edges)
                c["cache_hits"]+=sum(not e[5] and e[1]!="open" for e in edges)
                c["legal_edges"]+=len(edges);c["open"]+=sum(e[1]=="open" for e in edges)
                c["chance"]+=sum(e[1]=="chance" for e in edges)
                c["at_budget"]+=int(sum(e[5] for e in edges)==budget)
                for row in rows:
                    c["all"]+=1;c["choice"]+=row["choice"];c["unknown_first"]+=row["unresolved_first"]
                    for d in DEPTHS:
                        level=row["levels"][d];v=level["values"][0]
                        c[f"full_D{d}"]+=level["full"];c[f"reach_D{d}"]+=level["reach"];c[f"combo_D{d}"]+=level["combo"]
                        for k in names(r["root"]):
                            ev=v[k][0] if k in v else "unknown"
                            key=k.split("/")[0]
                            c[f"D{d}/{key}/{ev}"]+=1
                            if row["choice"] and key=="kill":c[f"D{d}/choice_kill/{ev}"]+=1
                    for d in (2,3,5):
                        c[f"atleast_D{d}"]+=any(v["combo"] for h,v in row["levels"].items() if h>=d)
                if budget==512:
                    levels=[x["levels"][5]["values"][0] for x in rows]
                    b=r["board"];cards={c["kind"] for c in b["hand"]+b["discard"]}
                    flags={"斩杀临界":any(v[0]=="positive" for l in levels for k,v in l.items() if k.startswith("kill/")),
                           "能量分配":b["energy"]>0 and sum(max(0,c["cost"]) for c in b["hand"])>b["energy"],
                           "多目标":sum(h>0 for h in r["root"][3])>1,
                           "格挡临界":any(l.get("loss",[None,None])[1]==0 for l in levels) and any((l.get("loss",[None,0])[1] or 0)>0 for l in levels),
                           "产能与回收":bool(cards & {"Bloodletting","SeeingRed","Headbutt","Offering"}),
                           "格挡转伤害":"BodySlam" in cards}
                    for k,ok in flags.items():
                        if ok and len(sample[k])<8:sample[k].append(job["id"])
            if "prescribed" in r:cases[job["id"]]=dict(path=job["prescribed"],observed=r["prescribed"])
            writers[split].write(pack(record)+"\n")
    seconds=time.perf_counter()-start
    assert not worlds["train"] & worlds["confirm"]
    splits={s:assets.entry(directory/(s+".jsonl.gz")) for s in writers}
    manifest=dict(id=dataset,version="REP-7A/1",files=splits,source_commit=subprocess.check_output(
        ["git","-C",str(REPO),"rev-parse","8470099"]).decode().strip(),generator_sha256={p.name:assets.sha(p) for p in sorted(HERE.glob("*")) if p.is_file()},
        generator_commit=subprocess.check_output(["git","-C",str(REPO),"rev-parse","HEAD"]).decode().strip(),
        model=None,contract="REP-7A/1",parent_checkpoint=None,effective_training_decisions=0,
        input_hashes={n:assets.sha(REPO/"experiments/m1-rep-6b"/n) for n in ["train-extra.json.gz","confirm-roots.json.gz"]},
        worlds={s:sorted(w) for s,w in worlds.items()},read="python tools/research_assets.py experiments/m1-rep-7a/manifest.json --split train")
    start=time.perf_counter();passes=[sum(1 for _ in assets.rows(manifest)) for _ in range(3)]
    read_s=time.perf_counter()-start
    assert passes==[512]*3
    panel=dict(worlds=len({r["job"]["seed"] for r in natural}),encounters=Counter(r["job"]["enc"] for r in natural),
               act=Counter(r["job"]["act"] for r in natural),room=Counter(r["job"]["room"] for r in natural),
               hand=Counter(len(r["board"]["hand"]) for r in natural),energy=Counter(r["board"]["energy"] for r in natural),
               builds=len({pack(sorted([pack(c) for c in r["deck"]])+sorted(pack(p) for p in r["board"]["relics"])) for r in natural}))
    write_json(results/"manifest.json",manifest)
    write_json(results/"ledger.json",dict(budgets=stats,panel=panel,checks=checks,
        native_wall_all=wall,reduce_write_all_s=seconds,read_3_train_s=read_s,
        diagnostic_ids=sample,history=cases,rows=Counter(r["job"]["split"] for r in roots)))
    return manifest

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("raw","proof","dataset","results","wall"):p.add_argument(arg)
    from pathlib import Path
    a=p.parse_args();produce(Path(a.raw),Path(a.proof),a.dataset,Path(a.results),float(a.wall))

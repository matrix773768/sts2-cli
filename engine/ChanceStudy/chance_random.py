"""Run a limited immediate-R diagnostic, using fixed and physically matched F/D labels."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from time import time
import traceback

from chance_analyze import clustered, dose_quote, label
from chance_design import DRAWS, development, interleave, rank, sample
from chance_paths import OUT, RAW, cutoff, pin, read, save
from chance_runtime import Runtime

_RUNTIME=None
K=16
POLICIES=("P-A","P-S","P-H")


def immediate(menu):
    tokens={}
    for q in menu["prefixes"]:
        if "event" not in q or q["prefix"] or menu["actor"]==q["reveal_action"]:
            continue
        binding=q["binding"]
        if binding["kind"]=="other":
            continue
        a=q["reveal_action"]
        key=f'{q["event"]}/{binding["kind"]}'
        tokens[a]=dict(id=f"R{a}",path=[a],family=key,binding=binding)
    return sorted(tokens.values(),key=lambda q:rank("immediate-alternative",q["family"],q["binding"],q["path"]))


def prepare(n):
    design=development()
    runtime=Runtime()
    split=defaultdict(list)
    empty=[]
    try:
        for r in sorted(design["roots"],key=lambda r:rank("R-B-root",r["id"])):
            base=RAW/"series/development"/r["id"].replace(":","-")
            p=base.with_suffix(".menu.json.gz")
            if not all(base.with_suffix(f".{fold}.json.gz").is_file() for fold in ("menu","short","select","holdout")):
                continue
            obj=read(p)
            choices=immediate(obj["menu"])
            if choices:
                q=choices[0]
                split[q["family"]].append(dict(root=r,public=obj["public"],d=obj["retain"][1],
                                               f=obj["retain"][0],r=q,fixed=pin(p)))
        for root in sorted(design["representative"],key=lambda r:rank("R-no-D",r["id"])):
            if root["census"]["count"]:
                continue
            public,menu,_=runtime.fixed_menu(root)
            choices=immediate(menu)
            if choices:
                empty.append(dict(root=root,public=public,d=None,
                                  f=dict(id="F",path=[menu["actor"]]),r=choices[0],menu=menu))
            if len(empty)==6:
                break
    finally:
        runtime.close()
    return interleave([split[x] for x in sorted(split)])[:n]+empty


def init():
    global _RUNTIME
    _RUNTIME=Runtime()
    Finalize(None,_RUNTIME.close,exitpriority=20)


def job(case):
    root=case["root"]
    dst=RAW/"immediate"/(root["id"].replace(":","-")+".json.gz")
    if dst.exists():
        return pin(dst),read(dst)
    try:
        public,menu,_=_RUNTIME.fixed_menu(root)
        assert public==case["public"]
        assert case["r"] in immediate(menu)
        targets=[case[k] for k in ("f","r")] if case["d"] is None else [case["r"]]
        chunk={}
        for phase in ("short","select","holdout"):
            keys=[sample(root,"label-holdout" if phase=="holdout" else "short-and-select",i)
                  for i in range(DRAWS)]
            buffer=[]
            for i,key in enumerate(keys):
                for target in targets:
                    for p in POLICIES if phase=="short" else ("P-H",):
                        result,check=_RUNTIME.rollout(root,target,key,public,p,short=phase=="short")
                        result["i"]=i
                        if check is None:
                            result["verified"]=False
                        buffer.append((result,check))
            elapsed=_RUNTIME.verify(buffer)
            chunk[phase]=dict(rows=[j for j,_ in buffer],keys=keys,proof_s=elapsed)
        if case["d"]:
            base=RAW/"series/development"/root["id"].replace(":","-")
            for phase in ("short","select","holdout"):
                prior=read(base.with_suffix(f".{phase}.json.gz"))
                assert prior["keys"][:DRAWS]==chunk[phase]["keys"]
                keep={case["f"]["id"],case["d"]["id"]}
                chunk[phase]["rows"] += [r for r in prior["rows"] if r["i"]<DRAWS and r["candidate"] in keep]
        result=dict(root=root["id"],seed=root["job"]["seed"],family=case["r"]["family"],case=case,folds=chunk)
    except Exception:
        result=dict(root=root["id"],error=traceback.format_exc())
        _RUNTIME.reset()
    save(dst,result)
    return pin(dst),result


def summarize(records):
    by_shape=defaultdict(list)
    for record in records:
        if "error" in record:
            continue
        case=record["case"]
        retains=[case[k]["id"] for k in ("f","d","r") if case[k] is not None]
        pane={fold:label({key:[a for a in info["rows"] if a["candidate"]==key] for key in retains},DRAWS)
              for fold,info in record["folds"].items() if fold!="short"}
        if any(set(pane[key])!=set(retains) for key in ("select","holdout")):
            continue
        short=record["folds"]["short"]["rows"]
        quote={}
        for p in POLICIES:
            quote[p]={i:(case["d"]["score"] if case["d"] and i==case["d"]["id"] else
                         dose_quote([a for a in short if a["policy"]==p and a["candidate"]==i],K))
                      for i in retains}
        f,d,r=(case[k]["id"] if case[k] is not None else None for k in ("f","d","r"))
        hold=pane["holdout"]
        choose=max(retains,key=pane["select"].__getitem__)
        comparison=dict(root=record["root"],seed=record["seed"],family=record["family"],quote=quote,
                        holdout=hold,chosen=choose,oracle_gain=hold[choose]-hold[f],r_gain=hold[r]-hold[f],
                        d_gain=(hold[d]-hold[f]) if d else None,
                        quote_gain={p:(hold[max(retains,key=quote[p].__getitem__)]-hold[f]
                                     if all(v is not None for v in quote[p].values()) else None) for p in POLICIES})
        by_shape["FDR" if d else "FR"].append(comparison)
    return {scope:dict(roots=len(rows),rows=rows,families=Counter(r["family"] for r in rows),
                       R_vs_F=clustered([(r["seed"],r["r_gain"]) for r in rows]),
                       D_vs_F=clustered([(r["seed"],r["d_gain"]) for r in rows if r["d_gain"] is not None]),
                       best_select_vs_F=clustered([(r["seed"],r["oracle_gain"]) for r in rows]),
                       quote_vs_F={p:clustered([(r["seed"],r["quote_gain"][p]) for r in rows
                                                if r["quote_gain"][p] is not None]) for p in POLICIES})
            for scope,rows in by_shape.items()}


def main(n, workers):
    plan=prepare(n)
    save(OUT/"immediate-plan.json.gz",dict(roots=plan,dose=K,draws=DRAWS,deploy=False))
    receipts,records=[],[]
    with ProcessPoolExecutor(workers,initializer=init) as pool:
        for i in range(0,len(plan),workers):
            if time()+120>=cutoff("assignment"):
                break
            for ref,row in pool.map(job,plan[i:i+workers]):
                receipts.append(ref)
                records.append(row)
                print("immediate",len(records),len(plan),row["root"],row.get("error","")[-500:],flush=True)
    save(OUT/"immediate.json",dict(planned=len(plan),completed=len(records),asset=receipts,
       summary=summarize(records),errors=[r for r in records if "error" in r]))


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--roots",type=int,default=18)
    cli.add_argument("--workers",type=int,default=3)
    args=cli.parse_args()
    main(args.roots,args.workers)

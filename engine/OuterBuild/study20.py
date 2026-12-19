"""Bounded, resumable native source and counterfactual workers."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from time import perf_counter, time
from traceback import format_exc

from paths20 import OUT, RAW, deadline, open_pin, pin, read, save, sha
from official20 import BattleKernel
from runtime20 import natural
from sources20 import assign_roots, collect_source, source_range, source_summary

SESSION=None


def initialize():
    global SESSION
    SESSION=BattleKernel()
    Finalize(None,SESSION.close,exitpriority=20)


def work(job):
    domain,seed=job
    return collect_source(SESSION,domain,seed)


def sources(domain,count,workers):
    before=perf_counter()
    rows=[]
    with ProcessPoolExecutor(workers,initializer=initialize) as pool:
        seeds=list(source_range(domain,count))
        for i in range(0,count,16):
            if time()>deadline("allocation"):
                break
            rows.extend(pool.map(work,[(domain,x) for x in seeds[i:i+16]]))
            save(OUT/f"sources-{domain}.json.gz",dict(domain=domain,summary=source_summary(rows),
                 rows=rows,planned=count,wall_s=perf_counter()-before))
            print(domain,len(rows),source_summary(rows),flush=True)


def branch(root):
    base=read(open_pin(root["source"]))
    packed=[]
    for action in root["actions"]:
        path=RAW/"branches-r2"/root["kind"]/f'{root["seed"]}-{root["step"]}-{action}.json.gz'
        if path.exists():
            value=read(path)
        else:
            value=natural(SESSION,root["seed"],(root["prefix"],action))
            w=value["world"]
            row=next(r for r in w["rows"] if r["step"]==root["step"])
            original=root["readout"]
            assert row["menu"]==original["menu"] and row["pre"]==original["pre"] and row["offers"]==original["offers"]
            assert row["action"]==action and row["mask"]!=action
            if action==root["deployed"]:
                v=base["world"]
                assert all(v[k]==w[k] for k in ("tape","status","end","settled","terminal_inventory"))
            save(path,value)
        w=value["world"]
        packed.append(dict(action=action,file=pin(path),status=value["status"],end=w["end"],
                           inventory=w["terminal_inventory"],seconds=value["seconds"],proof_s=value["proof_s"],
                           active_potions=value["result"]["active_potions"],verified=value["verified"],
                           next_fight=next((dict(enc=f["enc"],room=f["room"],entry=f["entry"],hp=f["hp"],win=f["win"])
                                            for f in w["settled"] if f["entry_step"]>root["step"]),None)))
    return dict(seed=root["seed"],step=root["step"],kind=root["kind"],floor=root["floor"],
                baseline=root["deployed"],choices=packed)


def branch_checked(root):
    try:
        return branch(root)
    except Exception as error:
        failure=dict(seed=root["seed"],step=root["step"],kind=root["kind"],
                     failure=repr(error),traceback=format_exc())
        try:
            SESSION.reset()
        except OSError:
            failure["reset_traceback"]=format_exc()
        return failure


def outer_plan(count):
    src=OUT/"sources-counterfactual.json.gz"
    panel=assign_roots(read(src)["rows"],count)
    groups={k:[r for r in panel if r["kind"]==k] for k in ("card","rest","route")}
    assert all(len(v)==count for v in groups.values()),[(k,len(v)) for k,v in groups.items()]
    panel=[groups[k][i] for i in range(count) for k in ("card","rest","route")]
    save(OUT/"outer-plan.json.gz",dict(source=sha(src),roots=panel,target_each=count,
         selection="public candidates, hash order, unique source, no alternate rollout results",
         reference="same physical world hindsight among legal menu subset, no conditional worlds"))


def branches(workers):
    plan=OUT/"outer-plan.json.gz"
    roots=read(plan)["roots"]
    begin=perf_counter()
    all_rows=[]
    with ProcessPoolExecutor(workers,initializer=initialize) as pool:
        for i in range(0,len(roots),6):
            if time()>deadline("allocation"):
                break
            tasks=[pool.submit(branch_checked,r) for r in roots[i:i+6]]
            for root,task in zip(roots[i:i+6],tasks,strict=True):
                try:
                    all_rows.append(task.result())
                except Exception as error:
                    all_rows.append(dict(seed=root["seed"],step=root["step"],kind=root["kind"],failure=repr(error),traceback=format_exc()))
            save(OUT/"outer-results-r2.json.gz",dict(plan=sha(plan),rows=all_rows,assigned=len(roots),
                 wall_s=perf_counter()-begin, sparse_only=True))
            print("outer",len(all_rows),len(roots),flush=True)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("phase",choices=("sources","outer-plan","branches","lab"))
    cli.add_argument("--domain",default="inventory",choices=("inventory","counterfactual","engineering","coverage"))
    cli.add_argument("--count",type=int,default=128)
    cli.add_argument("--workers",type=int,default=3)
    args=cli.parse_args()
    if args.phase=="sources":
        sources(args.domain,args.count,args.workers)
    elif args.phase=="outer-plan":
        outer_plan(args.count)
    elif args.phase=="branches":
        branches(args.workers)
    else:
        from labels20 import execute
        execute(args.domain,args.count,args.workers)

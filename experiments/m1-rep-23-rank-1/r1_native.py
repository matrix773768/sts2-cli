"""Produce whole-menu FULL labels for the frozen native availability schedule."""
from argparse import ArgumentParser
from collections import Counter, defaultdict, deque
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime
from itertools import zip_longest
import os
from time import perf_counter
import traceback

from r1_entry import ROOT, open_pin, output, pin, read, save
from r1_plan import DOSES, conditions
from r1_recovery import accepted
from rank_inventory import read_gzip
import rank_native as native


def row_attempt(menu, alternatives, scenario):
    measures, evidence = [], []
    for option,branch in enumerate(alternatives):
        try:
            proof,outcome=native.battle(native.get_lab(),menu,branch,scenario,option)
        except (AssertionError,RuntimeError,OSError,ValueError,KeyError) as err:
            proof=dict(error=repr(err),backtrace=traceback.format_exc(),scenario=scenario,option=option)
            outcome=dict(technical=repr(err))
            if isinstance(err,(RuntimeError,OSError)):
                native.cleanup()
        evidence.append(proof)
        measures.append(outcome)
        if "technical" in outcome:
            break
    return measures,evidence


def produce(args):
    role, item = args
    started=perf_counter()
    i=item["index"]
    menu=item["menu"]
    category=role
    compact,proofs=[],[]
    full=Counter()
    spent=defaultdict(lambda:defaultdict(float))
    root={}
    error=None
    try:
        begin=perf_counter()
        before,alternatives,pool=native.observations(native.get_lab(),menu)
        root=dict(source=before,alternatives=alternatives,pool=pool,prepare_s=perf_counter()-begin,recoveries=5)
        scheduled=list(conditions(menu,before,pool,role))
        for trial in scheduled:
            candidates=[]
            for scenario in trial:
                measurements, raw = row_attempt(menu,alternatives,scenario)
                attempts_ok = sum("technical" not in o for o in measurements)
                full["FULL"]+=attempts_ok
                full["technical"]+=sum("technical" in o for o in measurements)
                full[scenario["tier"]]+=attempts_ok
                spent[scenario["tier"]]["native_s"]+=sum(r.get("native_s",0) for r in measurements)
                spent[scenario["tier"]]["proof_s"]+=sum(r.get("proof_s",0) for r in measurements)
                spent[scenario["tier"]]["service_s"]+=sum(r.get("seconds",0) for r in measurements)
                spent[scenario["tier"]]["short_verified"]+=sum(r.get("short_verified",0) for r in measurements)
                candidates.append(dict(scenario=scenario,options=raw))
                if len(raw)==4 and attempts_ok==4:
                    compact.append(dict(scenario=scenario,options=measurements))
                    break
            else:
                error=dict(type="no_full_condition",tier=trial[0]["tier"],key=trial[0]["key"],index=trial[0]["index"])
            proofs.append(dict(schedule=trial,attempts=candidates,accepted=None if error else scenario["key"]))
            if error:
                break
    except (RuntimeError,AssertionError,OSError,ValueError,KeyError) as err:
        error=dict(type=type(err).__name__,error=repr(err),traceback=traceback.format_exc())
        if isinstance(err,(RuntimeError,OSError)):
            native.cleanup()
    elapsed=perf_counter()-started
    cost={tier:dict(values) for tier,values in spent.items()}
    details=output()/category/"proofs"/f"{i:04}.json.gz"
    native.write_gzip(details,proofs)
    complete=error is None and len(compact)==DOSES[role][0]*sum(DOSES[role][1])
    label=output()/category/"menus"/details.name
    native.write_gzip(label,dict(menu=menu,role=role,index=i,valid=complete,root=root,scenarios=compact,
         proof=pin(details),counts=dict(full),time=cost,elapsed=elapsed,error=error))
    return dict(index=i,role=role,id=menu["id"],seed=menu["seed"],coverage=item["coverage"],valid=complete,
                retained=len(compact)*4 if complete else 0, counts=dict(full),cost=cost,elapsed=elapsed,
                proof=pin(details),menu=pin(label),reserve=item.get("reserve",False),error=error)


def recovered(plan, sources, priors):
    taken={}
    for folder in priors:
        run=ROOT/folder
        intake=accepted(run,plan)
        if intake is not None:
            for r in intake:
                taken[r["role"],r["index"]]=r
            continue
        config=read(run/"config.json")
        assert config["plan"]==plan
        jobs=[read(p) for p in (run/"jobs").glob("*.json")]
        assert jobs and all(j["active_after"]==0 for j in jobs)
        if (run/"result.json").is_file():
            records=read(run/"result.json")["new"]
        else:
            records=[read(p) for p in (run/"progress").glob("*.json")]
        reported={(r["role"],r["index"]) for r in records}
        for item in config["selected"]:
            role,index=item["role"],item["index"]
            path=run/role/"menus"/f"{index:04}.json.gz"
            if (role,index) in reported or not path.is_file():
                continue
            ref=pin(path)
            row=read_gzip(ref)
            expected=sources[role if role in ("dev","confirm") else "train"][index]
            assert row["role"]==role and row["index"]==index and row["menu"]==expected["menu"]
            if row["valid"]:
                open_pin(row["proof"])
                m=row["menu"]
                records.append(dict(index=index,role=role,id=m["id"],seed=m["seed"],coverage=expected["coverage"],
                    valid=True,retained=len(row["scenarios"])*4,counts=row["counts"],cost=row["time"],
                    elapsed=row["elapsed"],proof=row["proof"],menu=ref,reserve=expected.get("reserve",False),error=None))
        for r in records:
            if r["valid"]:
                taken[r["role"],r["index"]]=r
    return taken


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("plan")
    cli.add_argument("roles",nargs="+",choices=DOSES)
    cli.add_argument("--workers",type=int,default=12)
    cli.add_argument("--pilot",action="store_true")
    cli.add_argument("--prior",nargs="*",default=[])
    cli.add_argument("--reserves",action="store_true")
    cli.add_argument("--limit",type=int)
    cli.add_argument("--seal")
    args=cli.parse_args()
    start=perf_counter()
    plan_file=ROOT/args.plan/"plan.json"
    plan=read(plan_file)
    sealed=None
    if "confirm" in args.roles:
        assert args.seal and args.roles==["confirm"]
        target=ROOT/args.seal/"result.json"
        loaded=read(target)
        assert loaded["frozen"] and loaded["plan"]==pin(plan_file)
        sealed=pin(target)
    if args.pilot:
        assert args.roles==["train1"] and not args.reserves
    todo=[]
    spare=deque()
    prior=recovered(pin(plan_file),plan["sources"],args.prior)
    for role in args.roles:
        for sub in ("menus","proofs"):
            (output()/role/sub).mkdir(parents=True)
        entries=plan["sources"][role if role in ("dev","confirm") else "train"]
        entries=[x for x in entries if (not args.pilot or x["index"] in plan["pilot"])
                 and bool(x.get("reserve",False))==args.reserves]
        if args.reserves:
            targets=Counter(x["stratum"] for x in plan["sources"][role] if not x["reserve"])
            provided=Counter(x["stratum"] for x in plan["sources"][role]
                             if (role,x["index"]) in prior)
            selected=[]
            for entry in entries:
                k=entry["stratum"]
                if (role,entry["index"]) not in prior and provided[k]<targets[k]:
                    selected.append(entry)
                    provided[k]+=1
            entries=selected
        if role in ("dev","confirm"):
            entries=sorted(entries,key=lambda r:(r["rank"],r["stratum"]))
        work=[(role,e) for e in entries if (role,e["index"]) not in prior]
        todo.append(work[:args.limit] if args.limit else work)
        if args.roles==["train3"] and args.limit:
            spare.extend(work[args.limit:])
    all_tasks=[task for batch in zip_longest(*todo) for task in batch if task is not None]
    if args.roles==["train3"] and "recovery-intake-v1" in args.prior and len(args.prior)==1:
        from r1_recovery import MISSING
        assert tuple(e["index"] for _,e in all_tasks)==MISSING and not spare
    (output()/"runtime").mkdir()
    progress=output()/"progress"
    progress.mkdir()
    config=dict(plan=pin(plan_file),selected=[dict(role=r,index=e["index"]) for r,e in all_tasks],
                workers=args.workers,seal=sealed,pilot=args.pilot,roles=args.roles,prior=args.prior,
                time_based_extensions=[])
    save(output()/"config.json",config)
    counts={}
    finished=[]
    if all_tasks:
        pending=deque(all_tasks)
        deadline=datetime.fromisoformat(os.environ["FAST1_DEADLINE"])
        with ProcessPoolExecutor(max_workers=args.workers,initializer=native.startup,
                                initargs=((open_pin(plan["binary"]),open_pin(plan["proof"])),)) as pool:
            active={pool.submit(produce,pending.popleft()) for _ in range(min(len(pending),args.workers*2))}
            while active:
                ready, active=wait(active,return_when=FIRST_COMPLETED)
                for done in ready:
                    value=done.result()
                    finished.append(value)
                    save(progress/f"{value['role']}-{value['index']:04}.json",value)
                    counts.setdefault(value["role"],Counter()).update(value["counts"])
                    if len(finished)<=6 or len(finished)%12==0 or not value["valid"]:
                        print("FULL",len(finished),len(all_tasks),counts,
                              "valid",sum(v["valid"] for v in finished),round(perf_counter()-start,2),
                              None if value["valid"] else (value["id"],value["error"]),flush=True)
                    if not pending and spare and len(finished)>=72:
                        left=(deadline-datetime.now(deadline.tzinfo)).total_seconds()-120
                        rate=len(finished)/(perf_counter()-start)
                        room=max(0,int(left*rate*.84)-len(active))
                        count=min(len(spare),room)
                        if count:
                            extension=[spare.popleft() for _ in range(count)]
                            pending.extend(extension)
                            config["selected"].extend(dict(role=role,index=entry["index"]) for role,entry in extension)
                            config["time_based_extensions"].append(dict(added=count,left_s=left,menus_per_s=rate))
                            save(output()/"config.json",config)
                            print("preordered training prefix extended",count,"remaining seconds",round(left,1),flush=True)
                    if pending:
                        active.add(pool.submit(produce,pending.popleft()))
    existing=[r for (role,_),r in prior.items() if role in args.roles]
    all_accepted={(r["role"],r["index"]):r for r in existing+finished if r["valid"]}
    save(output()/"result.json",dict(config,wall_s=perf_counter()-start,counts=counts,new=finished,
          accepted=list(all_accepted.values()),valid=len(all_accepted)))


if __name__=="__main__":
    main()

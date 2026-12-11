"""Freeze the selected schedule and resume only from validated completed Jobs."""
from argparse import ArgumentParser
from collections import Counter
import subprocess
import sys

from tp5_config import HERE, ROOT, WORK_END, now, open_pin, pin, read, receipt
from summarize import load_rows

PLAN={
    "holdout":[("holdout-p","pool","holdout",0,0),("holdout-u","unified","holdout",0,0)],
    "sustained":[("production-p-first","pool","extension",40,0),("production-u-first","unified","extension",40,0),
                 ("production-u-last","unified","extension",40,0),("production-p-last","pool","extension",40,0)],
    "capacity":[("capacity-u","unified","extension",72,20),("capacity-p","pool","extension",72,20)],
}


def check_completed(name, expected_args=None, files=False):
    folder=ROOT/name
    launch=read(folder/"launch.json")
    receipts=list((folder/"jobs").glob("*.json"))
    if len(receipts)!=1:
        raise RuntimeError(f"{name} may still be running or have an incomplete exit receipt")
    job=read(receipts[0])
    if job["exit"] or job["forced"] or job["active_after"]:
        raise RuntimeError(f"{name} is incomplete and must keep its original Job identity")
    if expected_args is not None:
        assert launch["arguments"]==expected_args,name
    results=read(folder/"result.json")
    assert results["completed"]==launch["cases"]==read(folder/"resources.json")["cases"],name
    if files:
        rows=load_rows(folder)[0]
        assert len(rows)==len({row["id"] for row in rows})==launch["cases"] and not list(folder.glob("*.writing"))
        for row in rows:
            checked=open_pin(row["file"])
            assert checked.parent==folder and checked.stat().st_size==row["file"]["bytes"]
    return pin(folder/"result.json")


def freeze(slots, fault_job, why):
    jobs=["screen-p-first","screen-u12","screen-u24","screen-u32","screen-p-last","actor-u24"]
    evidence=[check_completed(name) for name in jobs]
    digests=[]
    for name in jobs:
        rows=load_rows(ROOT/name)[0]
        assert len(rows)==144
        digests.append({row["id"]:row["digest"] for row in rows})
    assert all(d==digests[0] for d in digests)
    actors=Counter()
    for row in load_rows(ROOT/"actor-u24")[0]:
        state=row["pool"]
        assert state["migrations"]+1==state["polls"]
        actors.update({key:state[key] for key in ("actor_checks","actor_logits","migrations")})
    assert all(actors[k]>0 for k in ("actor_checks","actor_logits","migrations"))
    faults=ROOT/fault_job
    closed,=(faults/"jobs").glob("*.json")
    result=read(closed)
    assert not (result["exit"] or result["forced"] or result["active_after"])
    assert read(faults/"result.json")["count"]>=9
    receipt("frozen-plan",slots=slots,why=why,actors=dict(actors),dev=evidence,
            faults=pin(faults/"result.json"),manifest=read(ROOT/"study.json")["upstream"]["pool"],
            contract=PLAN,archive_rule="complete Job and all proof pins before any reuse")


def args_for(item,slots):
    job,mode,panel,menus,skip=item
    args=[job,mode,panel]
    if mode=="unified":
        args+=["--slots",str(slots)]
    if menus:
        args+=["--menus",str(menus)]
    if skip:
        args+=["--skip",str(skip)]
    return args


def run(sections):
    plan=read(ROOT/"frozen-plan.json")
    assert plan["contract"]=={k:[list(x) for x in v] for k,v in PLAN.items()}
    open_pin(plan["manifest"])
    for section in sections:
        name=section+"-stage"
        existing=ROOT/(name+".json")
        found=[]
        for item in PLAN[section]:
            job=item[0]
            arguments=args_for(item,plan["slots"])
            if (ROOT/job).exists():
                ref=check_completed(job,arguments,files=True)
            else:
                assert not existing.exists() and now()<WORK_END
                print(section,job,flush=True)
                subprocess.run([sys.executable,"-B",str(HERE/"run.py"),*arguments],check=True)
                ref=check_completed(job,arguments)
            found.append(ref)
        if existing.exists():
            assert found==read(existing)["results"]
        else:
            receipt(name,results=found,plan=pin(ROOT/"frozen-plan.json"))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="command",required=True)
    select=sub.add_parser("freeze")
    select.add_argument("slots",type=int,choices=(12,24,32))
    select.add_argument("fault_job")
    select.add_argument("why")
    execute=sub.add_parser("run")
    execute.add_argument("sections",nargs="+",choices=tuple(PLAN))
    args=cli.parse_args()
    if args.command=="freeze":
        freeze(args.slots,args.fault_job,args.why)
    else:
        run(args.sections)

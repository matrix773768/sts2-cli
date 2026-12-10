"""Freeze an exact arm, then run and resume the held-out capacity contract by Job ID."""
from argparse import ArgumentParser
import subprocess
import sys

import orjson

from state import HERE, ROOT, WORK_END, now, open_pin, pin, read, receipt

SECTIONS = {
    "holdout": (("confirm-a","baseline","holdout",0,0),("confirm-pool","pool","holdout",0,0)),
    "sustained": (("production-a-first","baseline","extension",40,0),("production-pool-first","pool","extension",40,0),
                  ("production-pool-last","pool","extension",40,0),("production-a-last","baseline","extension",40,0)),
    "capacity": (("capacity-pool","pool","extension",72,20),("capacity-a","baseline","extension",72,20)),
}


def freeze(build,direct,blocking,reason,comparisons):
    assert all(value.isascii() and value.replace("-", "").isalnum() for value in [build,*comparisons])
    manifest=ROOT/build/"artifact.json"
    binary=read(manifest)["binary"]
    open_pin(binary)
    assert not blocking or direct
    validated=ROOT/("pool-blocking-stage.json" if blocking else "pool-direct-stage.json" if direct else "pool-stage.json")
    assert read(validated)["artifact"]==binary
    receipt("production-plan",candidate=pin(manifest),build=build,direct=direct,blocking=blocking,why=reason,
            exactness=pin(validated),shared_probe=pin(ROOT/"score-stage.json"),executors=12,slots=32,
            design=SECTIONS,checks=[pin(ROOT/(p+".json")) for p in comparisons],
            procedure="pre-holdout freeze; same menu order and FULL on both arms")


def arguments(job,mode,panel,menus,skip,plan):
    cmd=[job,mode,panel]
    if mode!="baseline":
        cmd += ["--build",plan["build"],"--executors",str(plan["executors"]),"--slots",str(plan["slots"])]
        if plan["direct"]:
            cmd.append("--direct")
        if plan["blocking"]:
            cmd.append("--blocking-reader")
    if menus:
        cmd += ["--menus",str(menus)]
    if skip:
        cmd += ["--menu-skip",str(skip)]
    return cmd


def completed(job, cmd, verify_files=False):
    folder=ROOT/job
    if not folder.exists():
        return None
    launch=read(folder/"launch.json")
    assert launch["job"]==job and launch["arguments"]==cmd,folder
    slips=list((folder/"jobs").glob("*.json"))
    if len(slips)!=1:
        raise RuntimeError(f"{job} has no unique exit receipt; inspect the supervisor identity before any retry")
    info=read(slips[0])
    if info["exit"] or info["active_after"] or info["forced"]:
        raise RuntimeError(f"{job} was incomplete; original evidence retained and a new Job ID is required")
    path=folder/"result.json"
    assert read(path)["completed"]==launch["cases"]
    if verify_files:
        identities=set()
        for ledger in sorted(folder.glob("lane-*.jsonl")):
            with ledger.open("rb") as stream:
                for line in stream:
                    assert line.endswith(b"\n"),ledger
                    row=orjson.loads(line)
                    case=(row["phase"],row["id"])
                    assert case not in identities,ledger
                    evidence=open_pin(row["file"])
                    assert evidence.parent==folder.resolve() and evidence.stat().st_size==row["file"]["bytes"],evidence
                    identities.add(case)
        assert len(identities)==launch["cases"],folder
    return pin(path)


def run(sections):
    plan=read(ROOT/"production-plan.json")
    assert plan["design"]=={k:[list(p) for p in v] for k,v in SECTIONS.items()}
    open_pin(plan["candidate"])
    for section in sections:
        mark=ROOT/(section+"-stage.json")
        if mark.exists():
            for info,ref in zip(SECTIONS[section],read(mark)["results"],strict=True):
                job=info[0]
                assert completed(job,arguments(*info,plan),verify_files=True)==ref,job
            continue
        rows=[]
        for job,mode,panel,menus,skip in SECTIONS[section]:
            cmd=arguments(job,mode,panel,menus,skip,plan)
            curr=completed(job,cmd,verify_files=True)
            if curr is None:
                assert now()<WORK_END
                print(section,job,flush=True)
                subprocess.run([sys.executable,"-B",str(HERE/"run.py"),*cmd],check=True)
                curr=completed(job,cmd)
            rows.append(curr)
        receipt(section+"-stage",phase=section,results=rows,selection=pin(ROOT/"production-plan.json"))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    commands=cli.add_subparsers(dest="command",required=True)
    select=commands.add_parser("freeze")
    select.add_argument("build")
    select.add_argument("--direct",action="store_true")
    select.add_argument("--blocking-reader",action="store_true")
    select.add_argument("--reason",required=True)
    select.add_argument("--comparisons",nargs="+",required=True)
    execute=commands.add_parser("run")
    execute.add_argument("sections",nargs="+",choices=tuple(SECTIONS))
    args=cli.parse_args()
    if args.command=="freeze":
        freeze(args.build,args.direct,args.blocking_reader,args.reason,args.comparisons)
    else:
        run(args.sections)

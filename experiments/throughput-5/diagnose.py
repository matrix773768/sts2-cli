"""Secondary same-ancestry checks for slot pressure and O96 cost."""
from argparse import ArgumentParser
import subprocess
import sys

from production import args_for, check_completed
from tp5_config import HERE, ROOT, WORK_END, now, pin, read, receipt

DESIGNS={
    "slot-pressure":[("diag-p-first","pool",24,20),("diag-u12-first","unified",24,20),
                     ("diag-u12-last","unified",24,20),("diag-p-last","pool",24,20)],
    "actor-cost":[("profile-p","pool",12,20),("profile-u","unified",12,20)],
}


def run(name):
    candidate=read(ROOT/"frozen-plan.json")["slots"]
    plan=[]
    for job,backend,num,skip in DESIGNS[name]:
        normal=args_for((job,backend,"extension",num,skip),12 if name=="slot-pressure" else candidate)
        if name=="actor-cost":
            normal.append("--actor-profile")
        plan.append(normal)
    plan_file=ROOT/(name+"-plan.json")
    if plan_file.exists():
        assert read(plan_file)["arguments"]==plan
    else:
        receipt(name+"-plan",arguments=plan,primary=pin(ROOT/"frozen-plan.json"))
    results=[]
    for args in plan:
        job=args[0]
        if (ROOT/job).exists():
            ref=check_completed(job,args,files=True)
        else:
            assert now()<WORK_END
            print(name,job,flush=True)
            subprocess.run([sys.executable,"-B",str(HERE/"run.py"),*args],check=True)
            ref=check_completed(job,args)
        results.append(ref)
    if not (ROOT/(name+"-stage.json")).exists():
        receipt(name+"-stage",results=results,plan=pin(plan_file))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("checks",nargs="+",choices=tuple(DESIGNS))
    for check in cli.parse_args().checks:
        run(check)

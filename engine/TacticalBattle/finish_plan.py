"""Budget change approved after the mechanism coverage audit. Only R3 can advance."""
import argparse
import sys
from base import ARMS,HERE,WORK,OUT,read,save
from with_rare import prep

COMPARISON=("R0","R3")
PAUSED=("R1","R2")

def invocations(arm):
    return [read(p) for phase in ("formal","qualified")
            for p in sorted((WORK/phase/arm).glob("invocation-*.json"))]

def directory(arm):
    dest=WORK/"qualified"/arm
    return dest if (dest/"latest.pt").exists() else WORK/"formal"/arm

def main():
    arm="R3"
    prior=invocations(arm)
    if not prior:raise ValueError("missing R3 budget history")
    plan=read(OUT/"contract.json")
    spent=sum(x["elapsed_s"] for x in prior)
    if any(x["reason"]=="wall budget" for x in prior) or spent>=plan["budget_per_arm_s"]:
        raise SystemExit("R3 training allocation already closed")
    dest=WORK/"qualified"/arm
    if not (dest/"latest.pt").exists():prep(arm,dest)
    record={a:sum(x["elapsed_s"] for x in invocations(a)) for a in ARMS}
    save(OUT/"revised-plan.json",dict(comparison=COMPARISON,paused=PAUSED,prior_seconds=record,
        cancelled_seconds={a:plan["budget_per_arm_s"]-record[a] for a in PAUSED},
        r3_remaining_seconds=plan["budget_per_arm_s"]-spent,common="largest shared archived multiple of 12 updates for R0 and R3"))
    sys.path.insert(0,str(HERE.parent/"Curriculum"))
    from night import launch
    args=argparse.Namespace(out=dest,wall_seconds=plan["budget_per_arm_s"]-spent)
    sys.exit(launch(args,[],[sys.executable,"-B",str(HERE/"with_rare.py"),"--worker",arm]))

if __name__=="__main__":main()

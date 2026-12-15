"""Exploratory historical failures, kept outside the twelve new worlds."""
from domain3 import *
from rp_cycle3 import canonical,lock,run,old_record
from rp_select3 import PASSES


def panel():
    prior=read(TWO/"results/chains/historical.json.gz")["plan"]["settings"]
    # Two old failed neighbors, one with high first clearance and one with a different boss.
    roots=[next(x for x in prior if x["key"]==k) for k in ("second-neighbor","third-neighbor")]
    for x in roots:
        s=old_record(x["ref"])
        assert s["verified"] and s["status"]=="Death" and x["id"]=="O96"
        assert s["seed"]==x["seed"] and s.get("identity",x["id"])==x["id"]
    return lock("neighbors",[canonical(x["seed"]) for x in roots],["RH","HR"],600,END.timestamp()-1400,.25,
                warm={str(x["seed"]):x["ref"] for x in roots},extra=dict(
                    selection="old high first success but zero chain wins, and Queen case; development only",
                    advance="re-establish tape, fights and resources from scratch in SF8; do not copy a parent",
                    selector=sha(HERE/"rp_select3.py"),screen=PASSES,protocol=pin(JOB/"study/main/plan.json")))


if __name__=="__main__":
    check()
    verify_backend()
    if not (JOB/"study/neighbors/plan.json").exists():
        print(panel(),flush=True)
    run("neighbors",2)

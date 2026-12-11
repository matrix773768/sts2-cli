"""Prespecified separate deployment experiment after the core training comparison."""
from datetime import datetime
import shutil
from campaign import JOB, block, read, save


def wins(name):
    folder=JOB/"panels"/name
    plan=read(folder/"plan.json")
    receipts=[read(folder/f"{s}.receipt.json") for s in plan["seeds"]]
    assert all(r["full"] for r in receipts)
    return [r["status"] for r in receipts]


def main():
    generation=read(JOB/"selected.json")["generation"]
    plan=read(JOB/"production-freeze.json")
    block("dev-legacy","legacy",plan["dev_seed"],plan["dev"])
    baseline=wins("dev-legacy")
    threshold=.05
    dev={}
    for arm in ("P","G"):
        arm_status=wins(f"dev-{arm}{generation}")
        assert len(arm_status)==len(baseline)
        common=[(a,b) for a,b in zip(arm_status,baseline) if all(k in ("Boss2Clear","Death") for k in (a,b))]
        dev[arm]=sum((a=="Boss2Clear")-(b=="Boss2Clear") for a,b in common)/len(common)
    time_left=datetime.fromisoformat(read(JOB/"start.json")["deadline"]).timestamp()-datetime.now().timestamp()
    eligible=max(dev.values())<threshold and time_left>2400 and shutil.disk_usage(JOB).free>=151_000_000_000
    path=JOB/"extension-decision.json"
    facts=dict(dev_gain=dev,eligible=eligible,trigger=threshold,panel=[4196060000,256],
               alternative="RL-P last joint checkpoint; route residual margin > 0.10 over Legacy; Legacy elsewhere")
    if path.exists():
        facts=read(path)
    else:
        save(path,facts)
    if facts["eligible"]:
        block("extra-legacy","legacy",4196060000,256)
        block("extra-route","route-residual",4196060000,256,f"P{generation}")


if __name__=="__main__":
    main()

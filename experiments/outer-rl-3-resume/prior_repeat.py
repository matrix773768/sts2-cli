"""Independent replication of the alpha sweep winner, before any later policy selection."""
from resume_job import *


def run():
    active()
    verify_backend()
    policy=read(JOB/"models/a10.json")
    assert policy==dict(read(JOB/"models/M3.json"),alpha=.1)
    plan=dict(first=3185000000,count=2048,prior=.10,arms=["repeat-legacy","repeat-a10"],
              model=pin(JOB/"models/a10.json"),selection="highest two-act rate among the five M3 greedy alpha values")
    lock=JOB/"repeat-plan.json"
    if not lock.exists():
        assert not any((JOB/"panels"/n).exists() for n in plan["arms"])
        save(lock,dict(when=now().isoformat(),plan=plan))
    assert read(lock)["plan"]==plan
    if "run" in sys.argv:
        with exclusive("sequence"):
            for name in plan["arms"]:
                active()
                mode,model=("legacy",None) if name.endswith("legacy") else ("greedy","a10")
                stock.supervise(name,plan["first"],plan["count"],mode,model)


if __name__=="__main__":
    run()

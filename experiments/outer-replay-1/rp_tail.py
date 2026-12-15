"""Launch only untouched original allocations with per-unit runtime directories."""
from rp_next import terminal
import rp_panel
from cradle import *
from rp_run import *


def job(spec):
    tag,arm,seed=spec
    h=JOB/"seek"/tag
    rp_panel.label=terminal
    lab=ReplayLab(VERSION,h/"runtime"/f"{arm}-{seed}")
    try:
        return rp_panel.search(lab,h/arm/str(seed),read(h/"plan.json"),seed,arm)
    except Exception:
        put(h/f"{arm}-{seed}-fault.json",dict(error=traceback.format_exc()))
        return None
    finally:
        lab.close()


def dispatch(tag,arms,n):
    check()
    verify_backend()
    root=JOB/"seek"
    h=root/tag
    h.mkdir(exist_ok=False,parents=True)
    roster=read(JOB/"roster.json")
    tasks=[(tag,arm,x["seed"]) for x in roster["pool"][8:] for arm in arms
        if not list(root.glob("*/"+arm+"/"+str(x["seed"])))]
    assert tasks
    plan=put(h/"plan.json",dict(tasks=tasks,cap=roster["cap"],family=roster["family"],workers=n,
        time=now().isoformat(),until=END.timestamp()-1000,code=sha(HERE/"rp_tail.py")))
    with ProcessPoolExecutor(max_workers=n) as pool:
        refs=list(pool.map(job,tasks))
    print(put(h/"closed.json",dict(plan=plan,results=refs)))
    assert all(refs)


if __name__=="__main__":
    dispatch(sys.argv[1],sys.argv[2],int(sys.argv[3]))

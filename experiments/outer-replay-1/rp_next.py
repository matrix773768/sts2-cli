"""Independent extensions with narrowly scoped replay of event deaths."""
import rp_more as more
from cradle import *
from rp_run import *
import rp_panel
from rp_marks import label


def terminal(r):
    w=r["world"]
    if (r["status"]=="Death" and w["rows"] and w["rows"][-1]["step"]+1==w["steps"]
            and not any(f["boss"]>=3 for f in w["settled"])):
        # On event death there is no current combat. The round retained by the
        # previous encounter in diagnostic_ai is neither a label nor a conflict.
        assert r["verified"] and r["proof"]["extra"]["death"]
        assert w["ov_end"]["hp"]<=0 and w["ov_end"]==r["proof"]["extra"]["end"]
        return []
    return label(r)


def task(args):
    rp_panel.label=more.label=terminal
    return more.work(args)


def rescue(tag,arm,seed):
    check()
    verify_backend()
    home=JOB/"seek"/tag
    home.mkdir(exist_ok=False,parents=True)
    roster=read(JOB/"roster.json")
    job=(tag,arm,seed)
    plan=put(home/"plan.json",dict(tasks=[job],cap=roster["cap"],family=roster["family"],workers=1,
        time=now().isoformat(),until=END.timestamp()-1000,code=sha(HERE/"rp_next.py")))
    result=task(job)
    print(put(home/"closed.json",dict(plan=plan,results=[result])))
    assert result


if __name__=="__main__":
    if sys.argv[1]=="learn":
        rp_panel.label=more.label=terminal
        # Install the event gate separately in each spawned child.
        check()
        verify_backend()
        h=JOB/"seek"/"learn"
        h.mkdir(exist_ok=False,parents=True)
        roster=read(JOB/"additional.json")
        tasks=[("learn","L",s["seed"]) for s in roster["pool"]]
        weights=read(JOB/"model/old1/fit.json")["weights"]
        plan=put(h/"plan.json",dict(tasks=tasks,cap=roster["cap"],family=roster["family"],workers=3,
            time=now().isoformat(),weights=weights,until=END.timestamp()-1000,code=sha(HERE/"rp_next.py")))
        with ProcessPoolExecutor(max_workers=3) as pool:
            refs=list(pool.map(task,tasks))
        print(put(h/"closed.json",dict(plan=plan,results=refs)))
        assert all(refs)
    else:
        rescue(sys.argv[1],sys.argv[2],int(sys.argv[3]))

"""Preallocation of engineering and scoring budgets. No outcome-dependent substitution."""
from rp_env import *
from rp_run import put

FILES=("rp_archive.py","rp_run.py","rp_query.py","rp_lab.py","rp_env.py","rp_plan.py","rp_worlds.py","rp_native_reject.py")
SMOKE=1692417281


def plan(name,version,seeds,arms,workers,budget,until,stream,interval=1,draws=1,**extra):
    check()
    assert len(seeds)==len(set(seeds)) and all(0<=n<2**32 for n in seeds)
    assert not (JOB/"panels"/name).exists()
    cfg=dict(name=name,version=version,seeds=seeds,arms=arms,workers=workers,stream=stream,
        draws=draws,interval=interval,budget=budget,until=until,stamp=now().isoformat(),
        backend=pin(JOB/version/"backend.json"),code={f:sha(HERE/f) for f in FILES},**extra)
    print(put(JOB/"plans"/(name+".json"),cfg))


def caps(arms,suffixes,cpu,expansions):
    return {arm:dict(suffixes=1 if arm=="A" else suffixes,cpu=cpu,expansions=expansions) for arm in arms}


if __name__=="__main__":
    name,version=sys.argv[1:3]
    arms="ACDE"
    if name.startswith("development"):
        extra={}
        if name=="development4":
            assert (JOB/"reproduction/qrepaired/passed.json.gz").exists()
            assert (JOB/"panels/development3/quarantine.json").exists()
            extra["resume"]="development3"
        elif name not in ("development","development2","development3"):
            raise ValueError(name)
        if name=="development3":
            assert (JOB/"reproduction/c1/verified-rejection.json").exists()
            assert (JOB/"panels/development2/quarantine.json").exists()
        if name=="development2":
            assert (JOB/"reproduction/crystal1/refusal.json.gz").exists()
            assert (JOB/"panels/development/quarantine.json").exists()
        from rp_worlds import partitions
        assert version=="build3" and (JOB/"smoke/s03/passed.json").exists()
        assert (JOB/"dose/dose3/result.json").exists() and (JOB/"audit/stress2.json.gz").exists()
        assert (JOB/"reproduction/repaired1/passed.json.gz").exists()
        panel=JOB/"partitions.json"
        assert read(panel)["groups"]==partitions()
        seeds=[r["seed"] for r in partitions()["development"]]
        budget=caps(arms,512,480,2_000_000)
        budget["C"]["cpu"]=144
        # CPU boundaries use completed, FULL-verified and archived trajectories only.
        plan(name,version,seeds,arms,10,budget,END.timestamp()-2400,"development-v1",interval=3,
             split="development",partition=pin(panel),readouts=[32,72,144,288,480],
             unit="worker and native CPU seconds through FULL and payload fsync",
             mixture=[.5,.3,.2],primary=["C:D@144","D:E@480"],
             engineering=[pin(JOB/"panels"/label/"complete.json") for label in ("pilot1","stress2")],**extra)
    elif name=="stress2":
        assert (JOB/"reproduction/repaired1/passed.json.gz").exists()
        plan(name,version,[1692417284,SMOKE],arms,8,caps(arms,6,120,400000),
             min(time.time()+360,END.timestamp()-700),"stress",interval=3)
    elif name.startswith("stress"):
        plan(name,version,[SMOKE,1692417282,1692417283,1692417284],arms,8,caps(arms,36,160,400000),
             min(time.time()+750,END.timestamp()-700),"stress")
    elif name.startswith("pilot"):
        plan(name,version,[SMOKE,1692417282],arms,6,caps(arms,8,120,500000),
             min(time.time()+620,END.timestamp()-700),"pilot")
    else:
        raise ValueError(name)

"""Archive admissions and a cost-only feasibility projection before the P2 decision."""
from rp_pick5 import *
from rp_tables5 import RESULTS


def forecast(mark):
    gate(2600000000)
    assert mark in ("before","midpoint","decision")
    if not SLATES.exists():
        assert mark=="before"
        choose()
    registered=read(SLATES)
    labels=read(JOB/"batches/development-complete.json.gz")
    data=read(JOB/"evidence/development.json.gz")["groups"]["development"]
    average=labels["cpu"]/data["n"]
    disk=data["stored"]/data["n"]
    conservative=max(5.5,average*1.35)
    storage=max(390000,disk*1.5)
    snapshots=[]
    for name,n,w in PHASES:
        folder=PLACE/name
        done=folder/"complete.json.gz"
        lock=folder/"plan.json.gz"
        if done.exists():
            d=read(done)
            used=d["cost"]["physical"]
            sources=used//n
        elif lock.exists():
            sources=len(read(lock)["entries"])
            used=0
        else:
            sources=sum(min(len({k for keys in arms.values() for k in keys}),sum(min(w,len(keys)) for keys in arms.values()))
                        for arms in registered["slate"].values())
            used=0
        snapshots.append(dict(fold=name,physical_limit=sources*n,closed=used))
    trials=[]
    for tag,sizes in [("online",[8,4]),("supplement",[16,12,8,4])]:
        for worlds in sizes:
            searches=worlds*(2 if tag=="online" else 1)
            keys=104*worlds*(2 if tag=="online" else 3)
            hours=(searches*1680*1.06+keys*conservative+1450)/3600
            required=searches*300_000_000+keys*storage+850_000_000
            trials.append(dict(tag=tag,worlds=worlds,search=searches,keys=keys,core_h=hours,storage=required,
                        solo_wall_h_at_5_2=hours/5.2+1/3))
    meter=read(JOB/"meter.json")
    info=dict(slates=pin(SLATES),at=now().isoformat(),before_deadline=now()<=START+timedelta(hours=5),
        input=pin(JOB/"batches/development-complete.json.gz"),mean_cpu=average,mean_disk=disk,plan_cpu=conservative,
        projected=trials,unstarted_upper=snapshots,free=meter["free"],footprint=meter["allocation_upper"],
        seconds_left=(CUTOFF-now()).total_seconds())
    print(info["at"],snapshots,average,disk,[x for x in trials if x["worlds"] in (8,16)],flush=True)
    print(put5(JOB/"forecast"/(mark+".json"),info))


if __name__=="__main__":
    forecast(sys.argv[1])

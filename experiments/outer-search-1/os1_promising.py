"""Use one common second development slice to select a prospective test, never promote."""
from os1_run import *
from os1_follow import rows,wait_for
from os1_effects import paired


def prospect():
    name="challenge"
    frozen=read(JOB/"stages/learn.json")["plans"]
    choices=[read(open_pin(r))["spec"]["name"] for r in frozen]
    # Two favorable fixed policies and two fixed high-coverage benchmarks from the library.
    added=[]
    for key in ("pair-first","pair-late","long-focus","long-value"):
        label="dev-check-"+key
        p=read(JOB/"models"/("dev-"+key+".json"))
        plan(label,3250100768,768,p)
        added.append(label)
    fixed(JOB/"stages"/(name+".json"),dict(plans=[pin(home(label)/"plan.json") for label in choices+added],
        created=now().isoformat(),selection="largest paired clear2 net on joint resolved set, then fewer overrides, then label",
        minimum="overrides on at least 20% of actual joint population, else exclude from factorial",
        independent_first=3251000000,primary="all-raw",n=8192))
    return added


def choose():
    meta=read(JOB/"stages/challenge.json")
    names=[read(open_pin(p))["spec"]["name"] for p in meta["plans"]]
    arms={k:rows(k) for k in names}
    base=rows("dev-raw")
    ids=range(3250100768,3250101536)
    assert all(sorted(v)==list(ids) for v in arms.values())
    selected=[s for s in ids if base[s]["ok"] and all(v[s]["ok"] for v in arms.values())]
    rank=[]
    for name,v in arms.items():
        changes=sum(int(v[i]['overrides']>0) for i in selected)
        net=sum(v[i]["win"]-base[i]["win"] for i in selected)
        overrides=sum(v[i]['overrides'] for i in selected)
        rank.append(dict(label=name,eligible=changes>=.2*len(selected),net=net,changes=changes,
            overrides=overrides,raw=sum(base[i]["win"] for i in selected),n=len(selected)))
    rank.sort(key=lambda r:(not r['eligible'],-r['net'],r['overrides'],r['label']))
    assert rank[0]['eligible']
    winner=rank[0]["label"]
    fixed(JOB/"stages/chosen.json",dict(winner=winner,order=rank,seeds=selected,
        at=now().isoformat(),policy=pin(JOB/"models"/(winner+".json")),freeze=pin(JOB/"stages/challenge.json")))
    print("chosen",rank[0],flush=True)
    return winner


def main():
    extra=prospect()
    while not (JOB/"audits/dev-learn-hold.json.gz").exists():
        active()
        if list((JOB/"panels").glob("dev-learn-*/*.failure.json")):
            raise RuntimeError("learn failed")
        time.sleep(25)
    for label in extra:
        run(label)
        wait_for(label)
    winner=choose()
    from os1_factor import register,launch
    spec=read(JOB/"stages/challenge.json")
    register("main",spec["independent_first"],spec["n"],read(JOB/"models"/(winner+".json")),"confirm")
    launch("main")


if __name__=="__main__":
    main()

"""Complete the common-key grid for the neighborhood, including original losers."""
from rp_supplement import *
from rp_shuffle import draw

GRID="rest"
PLUS="hits"


def plan_grid():
    table=read(PLACE/"selected.json")["rows"]
    fixed=set()
    for tag in (SOURCE,TAG):
        fixed.update(t["key"] for t in read(JOB/"chain"/tag/"plan.json")["settings"])
    eligible=[t for t in table if len(t["marks"])==2 and t["key"] not in fixed]
    specs=[]
    for t in eligible:
        r=old_record(t["ref"])
        row=point(r["world"])
        specs.append(dict(key=t["key"],ref=t["ref"],id=STOCK,seed=t["seed"],state=sig(row["ov_pre"]),
                          screen_hits=t["wins"],cut=row["step"]))
    assert len(fixed)+len(specs)==sum(len(t["marks"])==2 for t in table)
    for tag,targets,folds in ((GRID,specs,[("family-screen",16)]),
                         (PLUS,[s for s in specs if s["screen_hits"]],[("family-verify",48)])):
        if not (JOB/"chain"/tag/"plan.json").exists():
            print(locked(tag,targets,folds),flush=True)
    print(put(JOB/"credit"/GRID/"plan.json",dict(settings=specs,n=24,fold=SOURCE,identity=STOCK,
        source=pin(PLACE/"selected.json"),code=sha(HERE/"rp_extensions.py"),
        rule="additional: 24 matching shuffles and 16 matching chains for all remaining last; extra 48 for any screen hit")),
        flush=True)


def shuffle_block(task):
    spec,lo=task
    lab=rp_shuffle.worker()
    path=JOB/"credit"/GRID/spec["key"]
    d=old_record(spec["ref"])
    records=[]
    for i in range(lo,lo+4):
        target=path/f"{i}.json"
        if not target.exists():
            draw(spec,d,SOURCE,i,path)
        records.append(pin(target))
    print(spec["key"],lo+4,flush=True)
    return records


def expand(n):
    home=JOB/"credit"/GRID
    if not (home/"plan.json").exists():
        plan_grid()
    if not (home/"complete.json").exists():
        tasks=[(s,i) for i in range(0,24,4) for s in read(home/"plan.json")["settings"]]
        with ProcessPoolExecutor(max_workers=n) as pool:
            files=sum(pool.map(shuffle_block,tasks),[])
        print(put(home/"complete.json",dict(plan=pin(home/"plan.json"),rows=files)),flush=True)
    for tag in (GRID,PLUS):
        if not (JOB/"chain"/tag/"complete.json").exists():
            run(tag,n)


if __name__=="__main__":
    check()
    verify_backend()
    expand(int(sys.argv[1]))

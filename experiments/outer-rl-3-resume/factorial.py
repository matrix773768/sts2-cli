"""Fresh, matched 3 x 3 readouts. Reuse the prespecified alpha=.10 replication."""
from resume_job import *
from audit3 import compare
from account import single


GRID={"M3":.30,"W3":.10,"X3":0.}
LEVELS={"zero":0.,"a10":.10,"a30":.30}
CENTER={"M3":"repeat-a10","W3":"repeat-weak","X3":"repeat-free"}


def register():
    plan=dict(first=3185000000,n=1024,center=CENTER,training=GRID,readout=LEVELS,
       reference="repeat-legacy",reuse="first 1024 by seed in all 2048 replication panels",
       order=["M3-zero","M3-a30","W3-zero","W3-a30","X3-zero","X3-a30"])
    lock=JOB/"matrix-plan.json"
    if not lock.exists():
        assert not list((JOB/"panels").glob("repeat-*"))
        save(lock,dict(plan=plan,when=now().isoformat()))
    assert read(lock)["plan"]==plan
    return plan


def execute(plan):
    for name in plan["order"]:
        active()
        prefix,level=name.split("-")
        model=read(JOB/f"models/{prefix}.json")
        assert model["alpha"]==GRID[prefix]
        fixed(JOB/f"models/{name}.json",dict(model,alpha=LEVELS[level]))
        stock.supervise("matrix-"+name,plan["first"],plan["n"],"greedy",name)


def prefix(name,plan):
    panel=single(name)
    rows=panel["rows"][:plan["n"]]
    assert [r[0] for r in rows]==list(range(plan["first"],plan["first"]+plan["n"]))
    valid=[r for _,r in rows if r is not None]
    wins=sum(r[2] for r in valid)
    n=len(valid)
    return dict(name=name,attempts=len(rows),rows=rows,n=n,wins=wins,
                rate=wins/n,act1=sum(r[0] for r in valid)/n,reach2=sum(r[1] for r in valid)/n,
                changes=sum(r[14] for r in valid)/n)


def report(plan):
    data={"legacy":prefix(plan["reference"],plan)}
    for model in GRID:
        for level in LEVELS:
            name=CENTER[model] if level=="a10" else f"matrix-{model}-{level}"
            data[model+"-"+level]=prefix(name,plan)
    comparisons={}
    for a in data:
        for b in data:
            if a==b or b=="legacy":
                continue
            if a!="legacy" and (a>b or (a.split("-")[0]!=b.split("-")[0] and a.split("-")[1]!=b.split("-")[1])):
                continue
            comparisons[a+"__"+b]=compare(data[a],data[b])
    for k,r in data.items():
        r.pop("rows")
        print(k,r["wins"],r["n"],round(r["rate"],5),flush=True)
    fixed(JOB/"matrix.json",dict(plan=plan,cells=data,contrasts=comparisons))


if __name__=="__main__":
    plan=register()
    if "run" in sys.argv:
        with exclusive("sequence"):
            execute(plan)
    if "report" in sys.argv:
        report(plan)

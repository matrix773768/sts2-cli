"""Select once by paired gain minus a standard error, freeze the roster, then run pristine FULL panels."""
from resume_job import *
from math import sqrt
from time import sleep
from statistics import median
from audit3 import compare
from variants import register


def rank():
    rows=[]
    for p in sorted((JOB/"panels").glob("*/result.json")):
        name=p.parent.name
        stage=name.split("-")[0]
        if stage not in ("repeat","screen") or name.endswith("-legacy"):
            continue
        ref=stage+"-legacy"
        while not (JOB/f"analysis/{name}.json.gz").exists() or not (JOB/f"analysis/{ref}.json.gz").exists():
            active()
            sleep(20)
        a,b=[read(JOB/f"analysis/{k}.json.gz") for k in (ref,name)]
        cmp=compare(a,b)
        n=cmp["pairs"]
        gain=cmp["win"]["delta"]
        discordant=cmp["win"]["gained"]+cmp["win"]["lost"]
        error=sqrt(max(0.,discordant/n-gain*gain)/(n-1))
        spec=read(p.parent/"plan.json")["spec"]
        assert spec["mode"] in ("greedy","eval") and not spec["roots"]
        model=read(open_pin(spec["model"]))
        assert not any(r.get("epsilon") for r in model.get("rules",{}).values())
        rows.append(dict(name=name,pairs=n,delta=gain,se=error,score=gain-error,
                         reach=cmp["reach2"]["delta"],mode=spec["mode"],model=spec["model"]))
    rows.sort(key=lambda d:(-d["score"],-d["reach"],d["name"]))
    return rows


def estimate():
    files=sorted((JOB/"panels").glob("*/result.json"),key=lambda p:p.stat().st_mtime)
    costs=[d["wall_s"]/d["families"] for p in files if p.parent.name.startswith(("matrix-","screen-","repeat-"))
           for d in [read(p)]]
    return max(.40,median(costs[-6:])*1.16,median(costs[-3:])*1.10)


def freeze(n):
    path=JOB/"final-plan.json"
    if not path.exists():
        assert not list((JOB/"panels").glob("final-*"))
        order=rank()
        first=3190000000
        selected=order[0]
        model=read(open_pin(selected["model"]))
        new=register("final-winner",model)
        assert pin(JOB/f"models/{new}.json")["sha256"]==selected["model"]["sha256"]
        for f in (JOB/"panels").glob("*/plan.json"):
            assert not any(first<=s<first+n for s in read(f)["seeds"])
        assert n>0 and n%512==0
        save(path,dict(first=first,n=n,when=now().isoformat(),mode=selected["mode"],selection=order,
                       estimated_seconds_per_game=estimate(),seconds_left=left(),model=selected["model"]))
    plan=read(path)
    assert plan["n"]==n
    return plan


def confirm(n):
    with exclusive("sequence"):
        active()
        verify_backend()
        data=freeze(n)
        print("final",data["selection"][0]["name"],n,flush=True)
        for name,mode,model in (("final-legacy","legacy",None),("final-winner",data["mode"],"final-winner")):
            active()
            stock.supervise(name,data["first"],n,mode,model)


if __name__=="__main__":
    if len(sys.argv)>1:
        confirm(int(sys.argv[1]))
    else:
        print("pace",estimate(),"left",left(),flush=True)
        for r in rank():
            print(r["name"],r["pairs"],round(r["delta"],5),round(r["score"],5),flush=True)

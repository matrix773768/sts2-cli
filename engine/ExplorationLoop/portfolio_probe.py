"""Recover a small preselected common developer sample with complete raw menus."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import local
from time import perf_counter,time

from portfolio_paths import EXP,OUT,RAW,cutoff,pin,read,save
from runtime_audit import Runtimes,identity
from pipeline import digest,p
import pipeline

local_runtime=local()


def targets():
    base=identity()
    freeze=read(EXP/"m1-rep-14-loop-1/evaluation-plan.json")["screen"]
    groups={"Elite":[],"Boss":[],"Ordinary":[]}
    hard=EXP/"m1-rep-12i-hard"
    for panel,filename in (("Hard","panel.json"),("Natural","natural-panel.json")):
        allowed={tuple(k) for k in freeze[panel]}
        for values in read(hard/filename)["panels"].values():
            for e in values:
                q=e["job"]
                room=q["room"] if q["room"] in ("Elite","Boss") else "Ordinary"
                if (q["seed"],len(q["prefix"])) in allowed and (panel=="Hard" or room=="Ordinary"):
                    groups[room].append(e)
    entries=[]
    for key,n in (("Ordinary",12),("Elite",6),("Boss",6)):
        ordered=sorted(groups[key],key=lambda e:digest(("p0-terminal-public",e["job"]["seed"],e["job"]["prefix"])))
        assert len(ordered)>=n
        entries.extend(ordered[:n])
    arms={"J-B":base["weight"]}
    for file,key in (("m1-rep-14-loop-1/screen-FIX-01.json","FIX-G1"),
                     ("m1-rep-14-loop-1/screen-LOOP-L-10.json","LOOP-L-G10"),
                     ("m1-rep-14-loop-1.1/screen-E64-10.json","E64-G10")):
        obj=read(EXP/file)
        arms[key]=obj.get("result",obj)["policy"]["weight"]
    for gen in (1,2,3):
        obj=read(EXP/f"m1-rep-14-loop-2-large/screen-K16-LARGE-{gen:02}.json")
        arms[f"K16-LARGE-G{gen}"]=obj["policy"]["weight"]
    return dict(arms=arms,entries=entries,native=base,budget=96,scope="isolated diagnostic; fixed public sample")


def inspect(item):
    import torch
    arm,weight,e=item
    if not hasattr(local_runtime,"r"):
        local_runtime.r=Runtimes()
        runtimes.append(local_runtime.r)
    r=local_runtime.r
    if getattr(local_runtime,"weight",None)!=weight:
        from portfolio_paths import checked
        path,_=checked(weight)
        r.model=torch.load(path,map_location="cpu",weights_only=False)["model"]
        if hasattr(r.local,"lane"):
            r.local.lane.sc.model.load_state_dict(r.model)
        local_runtime.weight=weight
    q=e["job"]
    w,_,meter=r.run(q,engine="reference")
    status=w["status"]
    if len(w["settled"])!=1:
        record=dict(arm=arm,seed=q["seed"],offset=len(q["prefix"]),status=status,verified=False,
                    actions=[],raw=w,clock=meter)
    else:
        f,=w["settled"]
        actions=[x[1] for x in f["actions"]]
        proof=r.verify_original(dict(q,open=True,search=False,force=actions))
        settled,=proof["settled"]
        assert f==settled and w["hash"]==proof["hash"]
        assert (f["entry"],f["before"],f["enc"],f["floor"],f["room"])==(e["entry"],e["before"],q["enc"],q["floor"],q["room"])
        assert [w["cards"][j] for j in f["deck"]]==e["deck"]
        for m in w["search_log"]:
            if "chosen" in m:
                path=m["options"][m["chosen"]]["actions"]
                assert actions[m["step"]:m["step"]+len(path)]==path
        record=dict(arm=arm,seed=q["seed"],offset=len(q["prefix"]),status=status,verified=True,
                    hp=f["hp"],actions=actions,menus=w["search_log"],proof=digest(settled),clock=meter)
    raw=RAW/"probe"/arm/f'{q["seed"]}-{len(q["prefix"])}.json.gz'
    save(raw,record)
    return pin(raw)


runtimes=[]


def main():
    import torch
    torch.set_num_threads(1)
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    plan=targets()
    path=OUT/"terminal-probe-plan.json"
    if path.exists():
        assert read(path)==plan
    else:
        save(path,plan)
    start=perf_counter()
    files={}
    try:
        with ThreadPoolExecutor(6) as worker:
            for arm,weight in plan["arms"].items():
                if time()+40>=cutoff("probe"):
                    break
                files[arm]=list(worker.map(inspect,[(arm,weight,e) for e in plan["entries"]]))
                save(OUT/"terminal-probe.json",dict(files=files,elapsed=perf_counter()-start,
                                                  planned=len(plan["arms"])*len(plan["entries"])))
                print("terminal probe",arm,len(files[arm]),flush=True)
    finally:
        for runtime in runtimes:
            runtime.close()


if __name__=="__main__":
    main()

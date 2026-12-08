"""Data-blind auxiliary continuation of a small subset of the once-only roots."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from statistics import fmean
from time import perf_counter,time
import traceback

from paths21 import OUT,RAW,ROOMS,configure,cutoff,open_pin,pin,read,save,sha
from chance_analyze import clustered
from chance_design import rank,room
from chance_runtime import Runtime,digest
from protocol2 import make_keys

SAMPLES=16
RUNNER=None


def init():
    global RUNNER
    configure()
    RUNNER=Runtime()
    Finalize(None,RUNNER.close,exitpriority=20)


def case(item):
    root,keys,live_ref=item
    try:
        once=read(open_pin(live_ref))["arms"]["once"]
        assert once["verified"]
        receipt,=once["c_receipts"]
        public,menu,_=RUNNER.fixed_menu(root)
        assert menu["count"]==0 and menu["actor"]==receipt["actor"]
        assert digest((public["board"],public["masked"],public["deck"]))==receipt["public"]
        picks=receipt["candidates"]
        choice=next(x["id"] for x in picks if x["path"][0]==receipt["chosen"])
        candidates=[x for x in picks if x["id"] in {"F",choice}]
        buffer=[]
        for i,key in enumerate(keys):
            for c in candidates:
                row,proof=RUNNER.rollout(root,c,key,public,"P-H",short=False,witness=i==0)
                row.update(index=i,verified=False)
                buffer.append((row,proof))
        RUNNER.verify(buffer)
        samples=[r for r,_ in buffer]
        results={}
        if all(r["verified"] for r in samples):
            values={c["id"]:[r["hp"] for r in samples if r["candidate"]==c["id"]] for c in candidates}
            gaps=[a-b for a,b in zip(values[choice],values["F"],strict=True)]
            results=dict(gaps=gaps,mean=fmean(gaps),
                         rescues=sum(a>0 and b==0 for a,b in zip(values[choice],values["F"])),
                         added=sum(b>0 and a==0 for a,b in zip(values[choice],values["F"])))
        data=dict(candidates=candidates,selection=choice,samples=samples,results=results,
                  requested=len(keys)*len(candidates),verified=sum(r["verified"] for r in samples))
    except Exception:
        data=dict(error=traceback.format_exc(),results={})
        RUNNER.reset()
    dest=RAW/"single-reference"/(root["id"].replace(":","-")+".json.gz")
    save(dest,dict(root=root,live=live_ref,keys=keys,**data))
    result=dict(file=pin(dest),root=root["id"],seed=root["job"]["seed"],room=room(root["job"]),
                **{k:v for k,v in data.items() if k not in ("candidates","samples")})
    print("single reference",result["root"],result.get("verified",0),bool(result["results"]),flush=True)
    return result


def run():
    assert time()+400<cutoff("assignment")
    source=OUT/"single-sources.json.gz"
    entries=read(source)["entries"]
    roster=[]
    for label in ROOMS:
        ranked=sorted((r for r in entries if room(r["job"])==label),
                      key=lambda r:rank("chance21-aux-root",r["id"]))
        groups=set()
        for r in ranked:
            if r["stratum"] not in groups and len(groups)<4:
                groups.add(r["stratum"])
                roster.append(r)
        assert len(groups)==4
    keys={r["id"]:make_keys(r,"21-single-aux-terminal",SAMPLES) for r in roster}
    lock=dict(source=sha(source),selection="four per room, distinct source strata, hash order, selected without live payoffs",
              target_policy="F versus already fixed P-A/K2 action",reference="J-B-2048 + U5313 + O96, no B or C added",
              dose=SAMPLES,roots=[r["id"] for r in roster],keys=keys)
    save(OUT/"single-reference-lock.json",lock)
    live=read(OUT/"single-battle.json")
    refs={r["path"].rsplit("/",1)[-1].removesuffix(".json.gz"):r for r in live["files"]}
    start=perf_counter()
    with ProcessPoolExecutor(4,initializer=init) as pool:
        results=list(pool.map(case,((r,keys[r["id"]],refs[r["id"].replace(":","-")]) for r in roster)))
    verified=[r for r in results if r["results"]]
    summary=clustered([(r["seed"],r["results"]["mean"]) for r in verified])
    save(OUT/"single-reference.json",dict(lock=sha(OUT/"single-reference-lock.json"),files=results,
        reference=lock["reference"],certified_roots=len(verified),selection=Counter(r.get("selection")!="F" for r in verified),
        terminal_samples=sum(r.get("verified",0) for r in results),estimates=summary,wall_s=perf_counter()-start))


if __name__=="__main__":
    run()

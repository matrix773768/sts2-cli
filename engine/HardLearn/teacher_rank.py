"""Independent original-world A32/O96 labels for a fixed set of 12I candidate pairs."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import threading
import time

from learn_paths import HARD,OUT,PINS,RAW,ROOMS,bind,clock,delta,pinned,read,save,seal


def run():
    from pipeline import Lane,Native,p
    import pipeline
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    archive=read(HARD/"diagnostic.json")
    all_=[r for pin in archive["finished"] for r in read(pinned(pin))]
    subsets=[]
    for room in ROOMS:
        items=[r for r in all_ if r["root_kind"]==room]
        stamp=lambda r:hashlib.sha256(f"REP12J-rank/{room}/{r['job']['seed']}/{len(r['job']['prefix'])}".encode()).digest()
        subsets.extend(sorted(items,key=stamp)[:64])
    ids=[(x["job"]["seed"],len(x["job"]["prefix"])) for x in subsets]
    cases=[dict(seed=x["job"]["seed"],offset=len(x["job"]["prefix"]),room=x["root_kind"],paths=[p["trace"] for p in x["plans"]])
           for x in subsets]
    digest=seal(OUT/"teacher-rank-policy.json",dict(cases=cases,source=archive["finished"],
                                            teachers=["A32","O96"],label="single original world, identical physical prefix and C"))
    proof=pinned(PINS["greedy"])
    start=clock()
    everything=[]
    for arm in ("A32","O96"):
        local=threading.local()
        workers=[]
        def play(group):
            if not hasattr(local,"lane"):
                lane=Lane(arm,"compact")
                native=Native(lane.exe,True)
                local.lane,local.worker=lane,native
                workers.append(native)
            lane,native=local.lane,local.worker
            before=time.perf_counter()
            records=[]
            audits=[]
            for item in group:
                for choice in item["plans"]:
                    q=item["job"]
                    trace=choice["trace"]
                    offset=len(q["prefix"])
                    restored=dict(q,prefix=q["prefix"]+trace,search=True,open=True,
                                  transition_limit=int(arm[1:]),one_step=False,detail=False,force=[])
                    lane.clock=Counter()
                    w,_,_=native.run(restored,lane.score,lane.outer,lane.clock)
                    if len(w["settled"])!=1:
                        records.append(dict(seed=q["seed"],offset=offset,status=w["status"],verified=False))
                        continue
                    f,=w["settled"]
                    actions=[z[1] for z in f["actions"]]
                    joined=trace+actions
                    audits.append((len(records),dict(q,force=joined,search=False,open=True,one_step=False,detail=False),
                                   len(trace),choice["board"],f))
                    records.append(dict(seed=q["seed"],offset=offset,status=w["status"],verified=False,route=trace,
                                        hp=f["hp"],win=f["win"],suffix=actions))
            acted=time.perf_counter()
            checked=p.sim([q for _,q,_,_,_ in audits],proof) if audits else []
            for (i,q,n,expected,f),w in zip(audits,checked,strict=True):
                g,=w["settled"]
                valid=(g["hp"]==f["hp"] and g["win"]==f["win"] and g["after"]==f["after"] and
                       [a[1] for a in g["actions"]]==q["force"] and [n-1,expected] in g["cs"] and
                       [[k-n,b] for k,b in g["cs"] if k>=n]==f["cs"] and
                       [a[1:] for a in g["actions"][n:]]==[a[1:] for a in f["actions"]])
                records[i].update(verified=valid,proof_hash=w["hash"],audit_hp=g["hp"],audit_potions=g["potions"])
            return records,dict(rollout_s=acted-before,audit_s=time.perf_counter()-acted)
        try:
            with ThreadPoolExecutor(14) as pool:
                groups=list(pool.map(play,[subsets[i:i+8] for i in range(0,len(subsets),8)]))
        finally:
            for w in workers:
                w.close()
        merged=[r for group,_ in groups for r in group]
        assert len(merged)==2*len(ids)
        combined=[]
        for i,(seed,offset) in enumerate(ids):
            ref,alt=merged[2*i:2*i+2]
            assert all((x["seed"],x["offset"])==(seed,offset) for x in (ref,alt))
            combined.append(dict(seed=seed,offset=offset,gain=alt["hp"]-ref["hp"] if ref["verified"] and alt["verified"] else None,
                                 outcomes=[ref,alt]))
        path=RAW/"teacher-rank"/f"{arm}.json.gz"
        save(path,dict(policy=digest,teacher=arm,rows=combined))
        everything.append(dict(teacher=arm,source=bind(path),verified=sum(x["gain"] is not None for x in combined),
                               worker=dict(sum((Counter(c) for _,c in groups),Counter()))))
        print("Original-world pairs",arm,everything[-1]["verified"],"/",len(ids),flush=True)
    save(OUT/"teacher-rank.json",dict(teachers=everything,wall=delta(start,clock()),attempted=len(ids)))


if __name__=="__main__":
    run()

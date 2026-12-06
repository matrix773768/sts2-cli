"""World-disjoint native inputs for the general boundary experiment."""
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
import threading

from general_paths import DEVELOP,HARD,LEARN,OUT,PINS,PREVIOUS,RAW,ROOMS,pin,pinned,read,room,save,sha
from search_census import rank
import pipeline
from pipeline import p


def training():
    manifest=LEARN/"train-panel.json.gz"
    data=read(manifest)
    old=read(PREVIOUS/"feature-index.json")
    reused={tuple(map(int,x["id"].split(":")[:2])) for x in old["groups"] if x["split"]=="train"}
    rooms={}
    for category in ("Elite","Boss"):
        rooms[category]=[dict(row,room=category,ref=data["sources"][row["source"]]) for row in data["panels"][category]
                         if (row["seed"],row["offset"]) not in reused]
    ordinary=[]
    for ref in sorted(data["sources"],key=lambda q:rank("s2-ordinary-source",q["path"])):
        blob=read(pinned(ref))
        for i,(w,proof) in enumerate(zip(blob["worlds"],blob["proof"],strict=True)):
            assert w["world"]==proof["world"]
            # No late-act route production. This is the archived first-act source.
            for j,f in enumerate(w["settled"]):
                if room(f["room"])=="Ordinary":
                    ordinary.append(dict(seed=w["world"],offset=f["entry_step"],room=f["room"],
                                         ref=ref,world_index=i,fight_index=j))
        if len(ordinary)>=4200:break
    rooms["Ordinary"]=ordinary
    for r,x in rooms.items():
        x.sort(key=lambda row:rank("s2-train",row["seed"],row["offset"]))
    save(OUT/"train-entrances.json",dict(source=sha(manifest),old_roots=old["source"],rooms=rooms,
                                        excluded_fights=len(reused)))
    print("frozen training entrances",{k:len(v) for k,v in rooms.items()},flush=True)
    return rooms


def development(rooms):
    start,cap=DEVELOP
    past=read(PREVIOUS/"development-source-policy.json")
    old_ranges=[past["range"],*past["prior_ranges"]]
    assert all(start+cap<=a or a+n<=start for a,n in old_ranges)
    used={a["seed"] for x in rooms.values() for a in x}
    used.update(x["seed"] for x in read(PREVIOUS/"feature-index.json")["groups"])
    for name in ("panel.json","natural-panel.json"):
        used.update(r["job"]["seed"] for g in read(HARD/name)["panels"].values() for r in g)
    assert not used & set(range(start,start+cap))
    save(OUT/"development-policy.json",dict(seeds=DEVELOP,old_ranges=old_ranges,
         role="new root development only",teacher=PINS["greedy"],cut="768 seeds then blocks of 128 if a room has <390 entrances"))
    exe=pinned(PINS["greedy"])
    local=threading.local()
    def block(first):
        path=RAW/"source"/f"{first}.json.gz"
        if not path.exists():
            if not hasattr(local,"outer"):local.outer=p.native.scorer()
            jobs=[p.full(i,infer=True,extended=True) for i in range(first,first+8)]
            worlds=[p.native.compact(w) for w in p.sim(jobs,exe,local.outer)]
            proof=p.tape_audit.verify(worlds,p.AUDIT)
            assert len(proof)==len(worlds)==8
            save(path,dict(worlds=worlds,proof=proof))
        z=read(path)
        ref=pin(path)
        result=[]
        for i,(w,proof) in enumerate(zip(z["worlds"],z["proof"],strict=True)):
            assert w["world"]==proof["world"]==first+i
            for j,f in enumerate(w["settled"]):
                result.append(dict(seed=w["world"],offset=f["entry_step"],room=f["room"],ref=ref,
                                   world_index=i,fight_index=j))
        return ref,result
    refs,groups=[],{k:[] for k in ROOMS}
    t=perf_counter()
    with ThreadPoolExecutor(12) as pool:
        for begin in range(start,start+cap,128):
            for ref,items in pool.map(block,range(begin,begin+128,8)):
                refs.append(ref)
                for x in items:groups[room(x["room"])].append(x)
            print("source stop check",len(refs)*8,{k:len(v) for k,v in groups.items()},flush=True)
            if len(refs)*8>=768 and min(map(len,groups.values()))>=390:break
    for v in groups.values():
        v.sort(key=lambda row:rank("s2-dev",row["seed"],row["offset"]))
    save(OUT/"dev-entrances.json",dict(rooms=groups,files=refs,worlds=len(refs)*8,time=perf_counter()-t))


if __name__=="__main__":
    RAW.mkdir(parents=True,exist_ok=True)
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    p.torch.set_num_threads(1)
    development(training())

"""Replay natural source trajectories, before reading any treatment outcomes."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from time import perf_counter, time
import traceback

from paths21 import ONLINE_COUNTS, OUT, RAW, ROOMS, SINGLE_COUNTS, SPANS, check_domains, configure, cutoff, pin, read, save
from chance_design import interleave, rank, room
from chance_panel import census_rows, world_record
from chance_runtime import Proof, Runtime, p
from search_census import root as make_root
from sources2 import mechanism,phase


def collect(stage, workers):
    start=perf_counter()
    check=check_domains()
    configure()
    local=threading.local()
    runners=[]
    candidates=defaultdict(list)
    counts={"online":ONLINE_COUNTS,"single":SINGLE_COUNTS,
            "safety":{"Ordinary":48,"Elite":48,"Boss":48},
            "online-extra":{"Ordinary":0,"Elite":512,"Boss":512}}[stage]
    refs,failed=[],[]
    start_seed,limit=SPANS[stage]

    def one(seed):
        file=RAW/"source"/stage/f"{seed}.json.gz"
        if not file.exists():
            try:
                if not hasattr(local,"runner"):
                    if stage=="single":
                        from native21 import Session
                        local.runner=Session()
                        runners.append((local.runner,None))
                    else:
                        local.runner=Runtime(short=False)
                        local.proof=Proof(p.AUDIT,False)
                        runners.append((local.runner,local.proof))
                if stage=="single":
                    w,result=local.runner.world(seed,"JBK2",record_world=True)
                    assert result["verified"],result.get("failure")
                    data=dict(source=dict(world=seed,status=w["status"],proof=result["proof"]),
                              fights=[with_live_census(w,f,seed) for f in w["settled"]])
                else:
                    data=world_record(local.runner,local.proof,seed)
            except Exception:
                data=dict(error=traceback.format_exc(),seed=seed)
                if hasattr(local,"runner"):
                    local.runner.reset()
            save(file,data)
        return pin(file),read(file)

    def assign():
        if stage!="single":
            n=min(counts["Elite"],len(candidates["Elite"]),len(candidates["Boss"]))
            sizes={"Elite":n,"Boss":n,"Ordinary":min(counts["Ordinary"],len(candidates["Ordinary"]))}
            return {g:sorted(candidates[g],key=lambda r:rank("chance21-entry",stage,r["key"]))[:sizes[g]] for g in ROOMS}
        chosen={}
        used=set()
        for g in sorted(ROOMS,key=lambda k:len({r["job"]["seed"] for r in candidates[k]})):
            buckets=defaultdict(list)
            for r in sorted(candidates[g],key=lambda t:rank("chance21-single",t["id"])):
                buckets[(r["stratum"],phase(r["census"]))].append(r)
            order=interleave([buckets[k] for k in sorted(buckets,key=lambda k:rank("chance21-single-stratum",*k))])
            chosen[g]=[]
            for r in order:
                seed=r["job"]["seed"]
                if seed not in used:
                    chosen[g].append(r)
                    used.add(seed)
                if len(chosen[g])>=counts[g]:
                    break
        return chosen

    try:
        with ThreadPoolExecutor(workers) as pool:
            for first in range(start_seed,start_seed+limit,32):
                if time()+200>=cutoff("assignment"):
                    break
                end=min(first+32,start_seed+limit)
                for f in as_completed([pool.submit(one,seed) for seed in range(first,end)]):
                    ref,d=f.result()
                    refs.append(ref)
                    if "error" in d:
                        failed.append(dict(file=ref,seed=d["seed"],error=d["error"]))
                        continue
                    for battle in d["fights"]:
                        j=battle["job"]
                        label=room(j)
                        if stage=="single":
                            candidates[label].extend(make_root(battle,q,"single",mechanism(q)) for q in battle["rows"]
                                                     if qualifies(q))
                        else:
                            key=f'{j["seed"]}-{len(j["prefix"])}'
                            candidates[label].append(dict(job=j,key=key,baseline_actions=battle["actions"]))
                chosen=assign()
                if len(refs)%64==0 or all(len(chosen[g])>=counts[g] for g in ROOMS):
                    print(stage,len(refs),{g:len(chosen[g]) for g in ROOMS},len(failed),round(perf_counter()-start),flush=True)
                if all(len(chosen[g])>=counts[g] for g in ROOMS):
                    break
    finally:
        for r,p_ in runners:
            r.close()
            if p_ is not None:
                p_.close()
    chosen=assign()
    path=OUT/f"{stage}-sources.json.gz"
    assert not path.exists()
    save(path,dict(stage=stage,domain=check,files=sorted(refs,key=lambda r:r["path"]),failed=failed,
                   targets=counts,frozen={k:len(v) for k,v in chosen.items()},
                   entries=interleave([chosen[g] for g in ROOMS]),wall_s=perf_counter()-start))
    print(path.name,len(refs),len(failed),flush=True)


def qualifies(q):
    stats=q["stats"]
    return (q["count"]==0 and q["legal"]>1 and q["fallback"]=="actor"
            and stats["reference_stop"] in ("unknown_draw","mechanism_rng") and q["reference_barrier"] is not None)


def with_live_census(w,f,seed):
    # Translate B overrides into actual route markers before using the attested extractor.
    # The B routes have complete selected plans and can never be selected as C roots.
    logs=[]
    for q in w["search_log"]:
        q=q.copy()
        if "chance_override" in q:
            q["chosen"]=q["chance_override"]
        logs.append(q)
    return census_rows(dict(w,search_log=logs),f,seed)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("stage",choices=("online","single","safety","online-extra"))
    cli.add_argument("--workers",type=int,default=6)
    args=cli.parse_args()
    collect(args.stage,args.workers)

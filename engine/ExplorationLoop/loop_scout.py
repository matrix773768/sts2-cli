"""Select prospective exploration roots from already opened, physically verified battles."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from time import perf_counter,time

from loop_paths import OUT,RAW,ROOMS,cutoff,pin,read,save
from loop_select import question
import general_runtime
from general_runtime import Runtime,p
from pipeline import digest
from search_census import rank
from shared_battle import original

LIVE=None


def start():
    global LIVE
    general_runtime.RAW=RAW
    p.torch.set_num_threads(1)
    LIVE=Runtime()
    Finalize(None,LIVE.close,exitpriority=20)


def key(job):
    return job["seed"],len(job["prefix"])


def scout(item,base):
    job=item["job"]
    t=perf_counter()
    w,menu,clock=LIVE.run(job,engine="reference")
    f,=w["settled"]
    tape=[a[1] for a in f["actions"]]
    score=digest([(a,s) for _,a,s in menu])
    assert (f["hp"],f["win"],f["potions"],f["cs"],tape,score)==(
         base["hp"],base["win"],base["potions"],base["C"],base["actions"],base["scores"])
    room=job["room"] if job["room"] in ("Elite","Boss") else "Ordinary"
    candidates=[]
    coverage=Counter()
    for m in w["search_log"]:
        coverage["queries"]+=1
        if not m["has_reference"]:coverage["no_reference"]+=1
        if m["count"]==0:coverage["zero"]+=1
        if m["count"]==1:coverage["single"]+=1
        if "chosen" in m:coverage["actually_deployed"]+=1
        hint=question(m)
        if hint is None:continue
        coverage["forkable"]+=1
        step=m["step"]
        anchor=m["options"][m["chosen"]]["actions"]
        assert tape[step:step+len(anchor)]==anchor
        root_id=f"{job['seed']}:{len(job['prefix'])}:{step}"
        root=dict(id=root_id,seed=job["seed"],room=room,enc=job["enc"],job=dict(job,prefix=job["prefix"]+tape[:step]),
                  natural_tail=tape[step:],step=step,hint=hint,
                  proof=digest(f),menu_identity=digest([m["options"],m["scores"],m["chosen"]]))
        candidates.append(root)
    candidates.sort(key=lambda q:rank("loop-natural-root",q["id"]))
    representative=candidates[:1]
    directional=sorted(candidates[1:],key=lambda q:(q["hint"]["near_redundant"],q["hint"]["touches"],q["hint"]["diversity"]),reverse=True)[:2]
    return dict(source=key(job),room=room,coverage=coverage,representative=representative,
                directional=directional,wall=perf_counter()-t,clock=clock)


def world_order(jobs,room):
    by=defaultdict(list)
    for e in jobs:
        j=e["job"]
        if (j["room"] if j["room"] in ("Elite","Boss") else "Ordinary")==room:by[j["seed"]].append(e)
    seeds=sorted(by,key=lambda s:rank("loop-source-world",room,s))
    groups=[sorted(by[s],key=lambda x:rank("loop-source-entrance",room,*key(x["job"]))) for s in seeds]
    return [g[i] for i in range(max(map(len,groups))) for g in groups if i<len(g)]


def run():
    t=perf_counter()
    hard,h=original("Hard")
    natural,n=original("Natural")
    pool={"Ordinary":world_order(natural,"Ordinary"),"Elite":world_order(hard,"Elite"),"Boss":world_order(hard,"Boss")}
    coverage=Counter()
    reps={k:[] for k in ROOMS}
    targets={k:[] for k in ROOMS}
    records=[]
    with ProcessPoolExecutor(10,initializer=start) as work:
        for i in range(0,112,16):
            if time()+60>=cutoff("production"):break
            queue=[]
            for room in ROOMS:
                for e in pool[room][i:i+16]:
                    index=n if room=="Ordinary" else h
                    queue.append(work.submit(scout,e,index[key(e["job"])]))
            for f in queue:
                r=f.result()
                records.append(r)
                coverage.update({r["room"]+"/"+k:v for k,v in r["coverage"].items()})
                reps[r["room"]].extend(r["representative"])
                targets[r["room"]].extend(r["directional"])
            print("prospective roots", {k:len(v) for k,v in reps.items()},flush=True)
            if min(map(len,reps.values()))>=60:break
    assert min(map(len,reps.values()))>=36
    file=RAW/"scout.json.gz"
    save(file,records)
    save(OUT/"root-roster.json",dict(roots=reps,diagnostic=targets,coverage=coverage,archive=pin(file),wall=perf_counter()-t,
        scanned=len(records),source="opened 12J Hard and ordinary Natural, archived O96 tape and C parity"))


if __name__=="__main__":run()

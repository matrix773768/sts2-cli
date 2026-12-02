"""Immutable donor reservations and model selection on development outcomes only."""
import sqlite3
import time
from collections import Counter,defaultdict
from scale_config import *
from native_jobs import fulljob,held_worlds,run,fight,workers
from combat_eval import score_fight


def lock():
    path=RUN/"design.json"
    design=dict(dev=dict(start=3740000000,donors=8192,cap=320,full=0),
                confirm=dict(start=3750000000,donors=16384,cap=768,full=1536),
                eligible=["new-"+str(i) for i in STAGES],
                selection="Maximum total wins on fixed dev roots, then total settled HP including zero for losses, then earlier epoch",
                comparator="Latest 8213, old-5, development-selected new epoch",full_offset=50000)
    if path.exists():
        assert js(path)==design
        return design
    excluded=set(held_worlds())
    for source in ("eval-lock.json","replication-eval-lock.json"):
        old=js(old_ref(OLD/source));excluded.update(old["full"]+old["donors"])
    excluded.update(map(int,gz(LIB/"world-partitions.json.gz")["worlds"]))
    reserved=js(LIB/"partition.json")
    excluded.update(range(reserved["new_world_start"],reserved["new_world_start"]+reserved["new_world_count"]))
    with sqlite3.connect(f"file:{(LIB/'catalog.sqlite').as_posix()}?mode=ro",uri=True) as db:
        excluded.update(v[0] for v in db.execute("select distinct world from root"))
    for name in ("dev","confirm"):
        spec=design[name];start=spec["start"]
        ids=set(range(start,start+spec["donors"]))|set(range(start+50000,start+50000+spec["full"]))
        assert not ids & excluded
        excluded.update(ids)
    save(path,design)
    return design


def make_panel(name):
    design=lock()
    if name=="confirm":js(RUN/"selected.json")
    cfg=design[name];seeds=range(cfg["start"],cfg["start"]+cfg["donors"])
    path=RUN/(name+"-roots.json.gz")
    if path.exists():return
    tick=time.perf_counter();groups=defaultdict(dict);statuses=Counter()
    with workers(scratch=RUN) as w:
        for off in range(0,len(seeds),48):
            jobs=[dict(fulljob(s),record_roots=True) for s in seeds[off:off+48]]
            for j,r in zip(jobs,run(w,jobs),strict=True):
                assert not r["interventions"];statuses[r["status"]]+=1
                for e in r.get("entries",[]):
                    if e["room"] not in ("Boss","Elite","Normal","Weak"):continue
                    group=(e["act"],"Normal" if e["room"]=="Weak" else e["room"],e["boss"])
                    key=stable("panel",j["seed"],e["floor"],e["enc"]);g=groups[group]
                    if j["seed"] in g and g[j["seed"]][0]<=key:continue
                    g[j["seed"]]=key,dict(e,seed=j["seed"],prefix=r["tape"][:e["pos"]],assist=False,id=key)
    result=[r for _,g in sorted(groups.items()) for _,r in sorted(g.values())[:cfg["cap"]]]
    zipout(path,result);save(RUN/(name+"-donors.json"),dict(seconds=time.perf_counter()-tick,
        statuses=statuses,roots=len(result),worlds=len({r["seed"] for r in result}),strata={str(k):len(v) for k,v in groups.items()}))
    print(name,len(result),flush=True)


def evaluate(name,tag):
    design=lock()
    if name=="confirm":
        chosen=js(RUN/"selected.json")
        assert tag in ("A","old-5",chosen["tag"]) and weight(chosen["tag"])==chosen["weights"]
    path=RUN/(name+"-"+tag+"-score.json")
    if path.exists():
        assert js(path)["weights"]==weight(tag)
        return js(path)
    t=time.perf_counter();roots=gz(RUN/(name+"-roots.json.gz"));short=[];full=[]
    with workers(assets.verify(weight(tag)).parent,scratch=RUN) as w:
        for off in range(0,len(roots),48):
            part=roots[off:off+48]
            short.extend(score_fight(q,r) for q,r in zip(run(w,[fight(r,0) for r in part]),part,strict=True))
        cfg=design[name];first=cfg["start"]+design["full_offset"]
        seeds=range(first,first+cfg["full"])
        for off in range(0,len(seeds),48):
            for row in run(w,[fulljob(s) for s in seeds[off:off+48]]):
                full.append({k:row[k] for k in ("seed","floor","act","boss","pass","status","steps","actions_hash")})
    zipout(RUN/(name+"-"+tag+"-natural.json.gz"),short)
    if full:zipout(RUN/(name+"-"+tag+"-full.json.gz"),full)
    stats=dict(tag=tag,weights=weight(tag),n=len(short),wins=sum(s["win"] for s in short),
               total_hp=sum(s["hp"] for s in short),seconds=time.perf_counter()-t)
    save(path,stats);print(name,tag,stats["wins"],stats["total_hp"],flush=True)
    return stats


def choose():
    design=lock()
    rows=[js(RUN/("dev-"+tag+"-score.json")) for tag in design["eligible"]]
    best=max(rows,key=lambda s:(s["wins"],s["total_hp"],-int(s["tag"][4:])))
    result=dict(tag=best["tag"],weights=best["weights"],development=rows,rule=design["selection"],
                roots=assets.entry(RUN/"dev-roots.json.gz"))
    path=RUN/"selected.json"
    if path.exists():assert js(path)==result
    else:save(path,result)
    return best["tag"]


if __name__=="__main__":
    if sys.argv[1]=="dev":
        make_panel("dev")
        for tag in sys.argv[2:]:evaluate("dev",tag)
    elif sys.argv[1]=="confirm":
        selected=choose()
        make_panel("confirm")
        for tag in ("A","old-5",selected):evaluate("confirm",tag)

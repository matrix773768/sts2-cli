"""Read a witnessed route, compare its peers, rescore its decisions, or resume a pre-draw boundary."""
import argparse
import math
import sqlite3
from library import DB,alternatives,by_state,get_route
from replay import episode,resume_job,script
from common import *

def root_for(ep):
    return next(r for r in read(WORK/"course-roots.json.gz") if r["id"]==ep["root"])

def route_source(route,archive):
    if archive is None:
        ep=episode(route["episode"])
        return ep,root_for(ep)
    item=archive.get(route["episode"])
    return item["episode"],item["root"]

def actor_scores(route,model,archive=None):
    ep,root=route_source(route,archive)
    j=fight(root,ep["policy"]["pct"],witness=True)
    j.update(script=script(ep,route["end"]),prune=False)
    with pool(model,"query-scores",n=1,work=archive.directory.parent/"scratch" if archive else None) as w:r=run(w,[j])[0]
    assert r["script_hits"]==route["end"]
    out=[]
    for s in r["detail"][route["begin"]:route["end"]]:
        idx=s["chosen_slot"];val=s["logits"][idx]
        out.append(dict(state=s["key"],binding=s["physical"][idx],action=s["action"],
                        ranks=1+sum(x>val for x in s["logits"]),score=val,probability=s["prob"][idx],
                        logits=s["logits"],menu=s["menu"]))
    return dict(model=model,weights=INDEX["models"][model]["weights"]["sha256"],scores=out)

def continue_c(route,model,rng,sampled=True,archive=None):
    ep,root=route_source(route,archive);bi=route["boundary_index"]
    if bi<0:raise ValueError("select an occurrence ending at C")
    job=resume_job(root,ep,bi,rng,sampled)
    # Physical prefix may include an alternative outside the original pruned menu.
    with pool(model,"query-continue",n=1,work=archive.directory.parent/"scratch" if archive else None) as w:r=run(w,[job])[0]
    assert r["script_hits"]==len(job["script"])
    start=job["restore_c"]["step"]+1
    return dict(model=model,rng=rng,sampled=sampled,boundary=bi,hash=r["actions_hash"],
                suffix=r["detail"][start:],terminal=r["settled"],reward=r["reward"])

def metric_leaders(db,peers,metric,minimum):
    scored=[]
    for rid,*rest in peers:
        effect=json.loads(db.execute("select z from route where id=?",(rid,)).fetchone()[0])
        value=effect
        for key in metric.split("."):
            value=value.get(key) if isinstance(value,dict) else None
        if isinstance(value,(int,float)) and math.isfinite(value):scored.append((rid,value))
    if not scored:return []
    best=(min if minimum else max)(value for _,value in scored)
    return [dict(route=rid,metric=metric,value=value) for rid,value in scored if value==best]

def main():
    p=argparse.ArgumentParser();p.add_argument("op",choices=["state","show","peers","leaders","attempts","score","resume"])
    p.add_argument("key");p.add_argument("--episode");p.add_argument("--model",choices=["latest","R3","combat"],default="latest")
    p.add_argument("--rng",type=int,default=9009001);p.add_argument("--greedy",action="store_true")
    p.add_argument("--metric",default="damage");p.add_argument("--minimum",action="store_true")
    p.add_argument("--collection",type=Path,help="versioned witness shard directory")
    a=p.parse_args()
    archive=None
    database=DB
    if a.collection:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"WitnessPipeline"))
        from archive import Archive
        archive=Archive(a.collection)
        database=a.collection/"index.sqlite"
    with sqlite3.connect(f"file:{database.as_posix()}?mode=ro",uri=True) as db:
        if a.op=="state":out=by_state(db,a.key)
        else:
            r=get_route(db,int(a.key),a.episode,archive=archive)
            if a.op=="show":out=r
            if a.op=="score":out=actor_scores(r,a.model,archive)
            if a.op=="resume":out=continue_c(r,a.model,a.rng,not a.greedy,archive)
            if a.op=="attempts":
                out=db.execute("""select e.id,e.source,e.model,e.rng,e.win,e.reward,o.begin,o.end from occurrence o
                   join episode e on o.ep=e.id where o.route=? order by e.root,e.source,e.rng""",(r["id"],)).fetchall()
            if a.op in ("peers","leaders"):
                state,horizon=db.execute("select state,horizon from route where id=?",(int(a.key),)).fetchone()
                out=alternatives(db,r["source"]["root"],r["source"]["policy"]["pct"],state,horizon)
                if a.op=="leaders":out=metric_leaders(db,out,a.metric,a.minimum)
    print(json.dumps(out,ensure_ascii=False,separators=(",",":")))
if __name__=="__main__":main()

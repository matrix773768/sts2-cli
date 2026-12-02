"""Select existing observed routes with a real comparator. No rollout is generated here."""
import sqlite3
import time
from collections import Counter,defaultdict
from native_jobs import Dataset,history
from settings import *

QUERY="""
select e.world,e.root,e.id,r.sig,r.state,r.horizon,r.length,r.flags,c.better_local,c.better_final,
       o.begin,o.end,o.boundary,(o.begin=b.turn_start) as full,e.win,e.reward,
       r.dp,r.hp,r.block,r.energy,-r.spent,r.damage,e.source,r.id
from comparison c join route r on r.id=c.route join occurrence o on o.route=r.id
join episode e on e.id=o.ep and e.root=c.root and e.h=c.h
join edge b on b.ep=o.ep and b.ordinal=o.boundary
where (c.better_local or c.better_final) and e.source!='reference' and r.length between 2 and 16
and (o.begin=b.turn_start or r.flags&16 or (c.better_final and e.win))
"""
def choose():
    t=time.perf_counter();ds=Dataset()
    exclude={q["seed"] for q in history()}
    shared={r[0].hex() for r in ds.db.execute("select sig from route group by sig having count(*)>1")}
    options={};avoided=Counter()
    for cid,name,part in ds.db.execute("select id,name,part from collection order by id"):
        arc=ds._archive(cid)
        db=sqlite3.connect(f"file:{(arc.directory/'index.sqlite').as_posix()}?mode=ro",uri=True)
        evidence={rid:(n,x,y,w) for rid,n,x,y,w in db.execute("select template,count(*),sum(exact),sum(effect),sum(win) from verification group by template")}
        baselines=defaultdict(list)
        for row in db.execute("""select e.root,r.state,r.horizon,e.id,o.begin,r.sig,e.win,e.reward,
                        r.dp,r.hp,r.block,r.energy,-r.spent,r.damage from episode e
                        join occurrence o on o.ep=e.id join route r on r.id=o.route
                        where e.source='reference' and o.boundary>=0"""):
            baselines[row[:3]].append(row[3:])
        for world,root,eid,sig,state,horizon,n,flags,loc,fin,i,j,bi,full,win,reward,*tail in db.execute(QUERY):
            score=tail[:6];source,rid=tail[6:]
            if world in exclude:continue
            if sig in shared:
                avoided[part]+=1
                continue
            for be,begin,bs,bwin,br,*bv in baselines[root,state,horizon]:
                if bs==sig:continue
                local=bool(loc and all(v>=u for v,u in zip(score,bv)) and any(v>u for v,u in zip(score,bv)))
                terminal=bool(fin and win>bwin)
                if not (local or terminal):continue
                ev=evidence.get(rid)
                family="verified" if ev and ev[1]>=2 else "terminal" if terminal else "setup" if flags&16 else "local"
                rank=(bool(ev and ev[1]>=2),bool(full),bool(flags&16),stable(SEED,world,sig,eid))
                key=(part,world,family)
                if key in options and options[key][0]>=rank:continue
                options[key]=(rank,dict(part=part,world=world,root=root,episode=eid,group=[root,state,horizon],
                    signature=sig,base_episode=be,base_begin=begin,base_signature=bs,begin=i,end=j,boundary=bi,
                    state=state,horizon=horizon,full=bool(full),combo=bool(flags&16),local=local,terminal=terminal,
                    effects=score,baseline_effects=bv,reward=reward,baseline_reward=br,win=win,baseline_win=bwin,
                    source=source,verification=ev,category=family))
        db.close()
    meta={}
    for part,limit in (("learning",2400),("validation",600)):
        choices=defaultdict(list);selected=[];worlds=set()
        for (s,world,category),(_,v) in options.items():
            if s==part:choices[category].append(v)
        for name,items in choices.items():items.sort(key=lambda v:stable(SEED,part,name,v["world"]))
        while len(selected)<limit:
            before=len(selected)
            for cat in ("verified","terminal","setup","local"):
                pool=choices[cat]
                while pool and pool[-1]["world"] in worlds:pool.pop()
                if pool and len(selected)<limit:
                    v=pool.pop();worlds.add(v["world"]);selected.append(v)
            if before==len(selected):break
        assert len(worlds)==len(selected)
        zipout(CACHE/(part+"-routes.json.gz"),selected)
        meta[part]=dict(routes=len(selected),steps=sum(v["end"]-v["begin"] for v in selected),
                                    categories=Counter(v["category"] for v in selected))
    ds.close()
    save(RUN/"selection.json",dict(sets=meta,shared_library_signatures=len(shared),excluded_occurrence_rows=avoided,seconds=time.perf_counter()-t))
    print(meta,flush=True)

if __name__=="__main__":choose()

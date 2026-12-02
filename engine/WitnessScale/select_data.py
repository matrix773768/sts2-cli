"""Enumerate the frozen C0 quality contract, then take capped distinct learning routes."""
import sqlite3
import time
from collections import Counter,defaultdict
from scale_config import *
from select_routes import QUERY
from native_jobs import Dataset,held_worlds

LIMIT=16800
def enumerate_routes(ds):
    banned=held_worlds()
    shared={r[0].hex() for r in ds.db.execute("select sig from route group by sig having count(*)>1")}
    best={};groups=set();worlds=set();occurrences=set();root_ids=set()
    for cid, in ds.db.execute("select id from collection where part='learning' order by id"):
        arc=ds._archive(cid)
        db=sqlite3.connect(f"file:{(arc.directory/'index.sqlite').as_posix()}?mode=ro",uri=True)
        trials={rid:(n,x,y,w) for rid,n,x,y,w in db.execute("select template,count(*),sum(exact),sum(effect),sum(win) from verification group by template")}
        base=defaultdict(list)
        for row in db.execute("""select e.root,r.state,r.horizon,e.h,e.id,o.begin,r.sig,e.win,e.reward,
                   r.dp,r.hp,r.block,r.energy,-r.spent,r.damage from episode e join occurrence o on e.id=o.ep
                   join route r on r.id=o.route where e.source='reference' and o.boundary>=0"""):
            base[row[:4]].append(row[4:])
        for world,root,eid,sig,state,horizon,n,flags,loc,fin,i,j,bi,full,win,reward,*tail in db.execute(
                QUERY.replace("e.source,r.id","e.source,r.id,e.h")):
            if sig in shared or world in banned:continue
            vector=tail[:6];source,rid,hp=tail[6:];group=(root,hp,state,horizon)
            for be,begin,bs,bwin,br,*bv in base[root,state,horizon,hp]:
                if bs==sig:continue
                local=bool(loc and all(v>=u for v,u in zip(vector,bv)) and any(v>u for v,u in zip(vector,bv)))
                terminal=bool(fin and win>bwin)
                if not (local or terminal):continue
                groups.add(group);worlds.add(world);root_ids.add(root);occurrences.add((eid,i,j,sig))
                ev=trials.get(rid);combo=bool(flags&16)
                rank=(bool(ev and ev[1]>=2),terminal,combo,bool(full),local,stable(TRAIN_SEED,sig,eid,be))
                if sig in best and best[sig][0]>=rank:continue
                best[sig]=(rank,dict(part="learning",world=world,root=root,episode=eid,group=[root,state,horizon],
                    signature=sig,base_episode=be,base_begin=begin,base_signature=bs,begin=i,end=j,boundary=bi,
                    state=state,horizon=horizon,full=bool(full),combo=combo,local=local,terminal=terminal,
                    effects=vector,baseline_effects=bv,reward=reward,baseline_reward=br,win=win,baseline_win=bwin,
                    source=source,verification=ev,category="verified" if ev and ev[1]>=2 else "terminal" if terminal else "setup" if combo else "local"))
        db.close()
    return best,dict(signatures=len(best),groups=len(groups),worlds=len(worlds),roots=len(root_ids),occurrences=len(occurrences))


def main():
    tick=time.perf_counter();ds=Dataset()
    old=gz(old_ref(OLD_CACHE/"learning-routes.json.gz"))
    pool,census=enumerate_routes(ds)
    assert all(r["signature"] in pool for r in old)
    meta={r[0]:r[1:] for r in ds.db.execute("select id,family,h,act,enc,build from root")}
    ds.close()
    selected=list(old);world=Counter();family=Counter();root=Counter();sigs=set();groups=Counter();starts=Counter()
    def record(r):
        fam,h,*_=meta[r["root"]]
        world[r["world"]]+=1;family[fam]+=1;root[r["root"]]+=1;sigs.add(r["signature"])
        groups[(r["root"],h,r["state"],r["horizon"])]+=1;starts[(r["world"],r["state"])]+=1
    for r in selected:record(r)
    options=sorted(pool.values(),key=lambda v:v[0],reverse=True)
    for cap,per_group in ((1,1),(2,1),(3,1),(4,1),(6,1),(8,1),(8,2)):
        for _,r in options:
            if len(selected)>=LIMIT:break
            fam,h,*_=meta[r["root"]]
            if (r["signature"] in sigs or world[r["world"]]>=cap or family[fam]>=cap or root[r["root"]]>=6 or
                starts[r["world"],r["state"]]>=per_group or groups[r["root"],h,r["state"],r["horizon"]]>=per_group):continue
            selected.append(r);record(r)
    assert len(sigs)==len(selected) and max(groups.values())<=2 and selected[:len(old)]==old
    zipout(RUN/"routes.json.gz",selected)
    save(RUN/"selection.json",dict(census=census,routes=len(selected),worlds=len(world),families=len(family),roots=len(root),
        nested=len(old),groups=len(groups),group_counts=Counter(groups.values()),limit=LIMIT,world_counts=Counter(world.values()),family_counts=Counter(family.values()),root_counts=Counter(root.values()),
        actual_steps=sum(r["end"]-r["begin"] for r in selected),elapsed=time.perf_counter()-tick,
        unique_states_at_start=len(starts),categories=Counter(r["category"] for r in selected),episodes=len({r["episode"] for r in selected})))
    print(js(RUN/"selection.json"),flush=True)
if __name__=="__main__":main()

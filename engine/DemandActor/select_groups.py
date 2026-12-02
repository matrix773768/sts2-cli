"""Census of first-boundary segments; sample a single comparison per world."""
import itertools, collections
from demand_config import *
from native_jobs import Dataset, held_worlds

def select():
    ds=Dataset()
    meta={r:(w,f,b) for r,w,f,b in ds.db.execute("select id,world,family,build from root")}
    other={p:{s for (s,) in ds.db.execute("select key from public_state where part=?", (q,))}
           for p,q in [("learning","validation"),("validation","learning")]}
    shared={s.hex() for (s,) in ds.db.execute("select sig from route group by sig having count(*)>1")}
    banned=held_worlds()
    cache=Frames(snapshot())
    keys=set()
    for db in cache.databases:keys.update(db.execute("select ep,ordinal from frame"))
    cache.close()
    counts=collections.defaultdict(collections.Counter)
    pool=collections.defaultdict(dict)
    db=readonly(OUT/"census.sqlite")
    assert db.execute("select count(*) from done").fetchone()==ds.db.execute("select count(*) from collection").fetchone()
    sql="select root,h,state,horizon,full,part,sig,ep,i,j,bi,a,l,flags,win,hp,first,paired from seen order by root,h,state,horizon,full"
    for group,rows in itertools.groupby(db.execute(sql),lambda r:r[:5]):
        root,h,state,horizon,full=group
        rows=list(rows);part=rows[0][5]
        c=counts[(part,full)]
        def pairs(rr):
            return itertools.combinations(rr,2)
        def trade(x,y):
            return (x[11]-y[11])*(x[12]-y[12])>0
        c["groups"]+=1;c["routes"]+=len(rows);c["multi"]+=len(rows)>1
        c["divergent"]+=len({x[16] for x in rows})>1
        c["trade"]+=any(trade(x,y) for x,y in pairs(rows))
        c["combo_routes"]+=sum(bool(x[13]&16) for x in rows)
        c["paired_routes"]+=sum(bool(x[17]) for x in rows)
        world,family,build=meta[root]
        if len(rows)<2 or world in banned or state in other[part]:continue
        live=[x for x in rows if x[15]>0 and (horizon!="terminal" or x[14]) and x[6] not in shared and x[9]-x[8]<=32]
        options=[(x,y) for x,y in pairs(live) if x[11:13]!=y[11:13]]
        if not options:continue
        def score(pair):
            x,y=pair
            return (trade(x,y),x[16]!=y[16],int(full),sum((r[7],r[8]) in keys for r in pair),
                    int(bool((x[13]|y[13])&16)),min(20,abs(x[11]-y[11]))+min(12,abs(x[12]-y[12])))
        x,y=max(options,key=score)
        rank=(*score((x,y)),stable(SEED,group))
        if world in pool[part] and rank<=pool[part][world][0]:continue
        rr=[dict(sig=r[6],ep=r[7],i=r[8],j=r[9],bi=r[10],a=r[11],l=r[12],combo=bool(r[13]&16),
                 win=r[14],first=r[16],paired=r[17]) for r in (x,y)]
        pool[part][world]=(rank,dict(root=root,world=world,h=h,state=state,horizon=horizon,full=full,part=part,
                   family=family,build=build,routes=rr,trade=trade(x,y),divergent=x[16]!=y[16]))
    db.close();ds.close()
    save(OUT/"census.json",{p+("-full" if f else "-suffix"):dict(c) for (p,f),c in counts.items()})
    for part,limit in [("learning",2400),("validation",192)]:
        ranked=sorted(pool[part].values(),reverse=True,key=lambda p:p[0])
        seen=set();selected=[]
        for _,g in ranked:
            if g["family"] in seen:continue
            seen.add(g["family"]);selected.append(g)
            if len(selected)==limit:break
        zipout(OUT/(part+"-groups.json.gz"),selected)
        print(part,len(ranked),len(selected),sum(g["trade"] for g in selected),flush=True)
if __name__=="__main__":select()

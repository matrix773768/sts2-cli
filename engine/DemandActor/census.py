"""One row per same-root, same-boundary distinct witnessed signature and start type."""
import sqlite3
from collections import defaultdict
from demand_config import *
from native_jobs import Dataset

SQL="""select e.root,e.h,r.state,r.horizon,o.begin=b.turn_start,r.sig,e.id,o.begin,o.end,o.boundary,
 r.damage,json_extract(r.z,'$.player_hit_loss'),r.flags,e.win,json_extract(r.z,'$.resolution_hp')
 from occurrence o join edge b on b.ep=o.ep and b.ordinal=o.boundary
 join episode e on e.id=o.ep join route r on r.id=o.route
 where not exists(select 1 from edge k where k.ep=b.ep and k.ordinal=b.ordinal-1 and k.step=b.step)"""
def archive_losses(item):
    # Public HP at each observed write and endpoint. Same-step unobserved opposite writes
    # can cancel in an archive gap. The learning and evaluation sets undergo native certification.
    ep=item["episode"];steps=ep["steps"];bound={}
    for k,c in ep["boundaries"]:bound.setdefault(k,c)
    prefix=[0]
    for k,s in enumerate(steps):
        hp=s["board"]["hp"];loss=0
        parts=item["events"]["steps"][k]
        if k in bound:
            parts=parts[:1];end=bound[k]["board"]["hp"]
        else:end=steps[k+1]["board"]["hp"]
        for _,rows in parts:
            for _,whose,old,new,*rest in rows:
                if whose=="player":
                    loss+=max(0,hp-max(old,0))+max(0,max(old,0)-max(new,0));hp=max(new,0)
        prefix.append(prefix[-1]+loss+max(0,hp-end))
    return prefix
def main():
    ds=Dataset()
    dest=sqlite3.connect(OUT/"census.sqlite")
    dest.executescript("""create table if not exists seen(part,root,h,state,horizon,full,sig,ep,i,j,bi,a,l,flags,win,hp,first,paired,
    primary key(root,h,state,horizon,full,sig)) without rowid;
    create table if not exists done(id primary key);""")
    for cid,name,part in ds.db.execute("select id,name,part from collection order by id"):
        if dest.execute("select 1 from done where id=?",(cid,)).fetchone():continue
        arc=ds._archive(cid)
        with readonly(arc.directory/"index.sqlite") as db:
            trials=dict(db.execute("select template,count(*) from verification group by template"))
            paired={sig:trials[rid] for rid,sig in db.execute("select id,sig from route where id in(select template from verification)")}
            routes=defaultdict(list)
            for row in db.execute(SQL):routes[row[6]].append(row)
        for shard in sorted({arc.index["episodes"][eid][0] for eid in routes}):
            for item in arc.shard(shard):
                ep=item["episode"]
                rows=routes.pop(ep["id"],[])
                if not rows:continue
                hp=archive_losses(item)
                dest.executemany("""insert into seen values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    on conflict do update set paired=max(paired,excluded.paired)""",
                    ((part,*r[:11],hp[r[8]]-hp[r[7]],*r[12:],ep["steps"][r[7]]["native"],paired.get(r[5],0)) for r in rows))
        assert not routes
        dest.execute("insert into done values(?)",(cid,));dest.commit()
        if cid%10==0:print(cid,name,flush=True)
    ds.close();dest.close()
if __name__=="__main__":main()

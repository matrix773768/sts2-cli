"""Build a resumable, split-scoped lookup index; all trajectory bodies remain in P1 collections."""
import sqlite3
import time
from config import *
from plans import base_id
from verify import QUERIES

DB=OUT/"catalog.sqlite"
SCHEMA="""
create table if not exists collection(id integer primary key,name text unique,part text,stats text);
create table if not exists root(id text primary key,world integer,family text,physical text,act integer,
 room text,enc text,floor integer,boss integer,origin text,stock text,h integer,build text) without rowid;
create table if not exists episode(id text primary key,root text,part text,coll integer,source text,
 rng integer,win integer,reward real,steps integer,edges integer) without rowid;
create table if not exists route(sig blob,part text,coll integer,rid integer,state text,n integer,
 mask integer,full integer,features integer,primary key(sig,part)) without rowid;
create table if not exists public_state(key text,projection text,part text,
 primary key(key,projection,part)) without rowid;
create table if not exists boundary(key blob,part text,coll integer,ep text,ordinal integer,
 primary key(key,part)) without rowid;
create table if not exists improved(root text,h integer,state text,horizon text,coll integer,
 primary key(root,h,state,horizon)) without rowid;
"""
FEATURES=("down","targeted_down","multi_target_damage","energy_gain","net_hand_gain",
          "zero_settlement_loss","return_alive","roster_arrival")
def feature_bits(z):
    z=json.loads(z)
    values=(z.get("observed_down") or z["permanent_kills"],z.get("targeted_down") or z["targeted_kills"],
            sum(v>0 for v in z["actual_hits"].values())>=2,z["energy"]>0,
            z["zones"].get("hand",0)>0,z["settlement_hit_loss"]==0,
            z.get("returned_alive"),z.get("roster_arrivals"))
    return sum(1<<i for i,v in enumerate(values) if v)

def open_catalog():
    db=sqlite3.connect(DB,timeout=60)
    db.execute("pragma journal_mode=wal")
    db.execute("pragma synchronous=normal")
    db.execute("pragma cache_size=-131072")
    db.executescript(SCHEMA)
    return db

def add(db,name):
    part="validation" if "-validation-" in name else "learning"
    follow=name.startswith("follow-")
    p=OUT/"collections"/name
    t=time.perf_counter()
    src=sqlite3.connect(f"file:{(p/'index.sqlite').as_posix()}?mode=ro",uri=True)
    try:
        local={k:src.execute(q).fetchone()[0] for k,q in QUERIES.items()}
        local["occurrences"]=src.execute("select count(*) from occurrence").fetchone()[0]
        local["all_comparable"]=src.execute("""select count(*) from
          (select c.root,c.h,r.state,r.horizon from comparison c join route r on r.id=c.route
           group by c.root,c.h,r.state,r.horizon having count(*)>1 and max(c.greedy)=1)""").fetchone()[0]
        roots=({t["root"]["id"]:t["root"] for t in read(OUT/"follow-plans"/(name+".json.gz"))["tasks"]} if follow
               else {r["id"]:r for r in read(OUT/"plans"/(name+".json.gz"))})
        with db:
            cid=db.execute("insert into collection(name,part,stats) values(?,?,?)",(name,part,"{}")).lastrowid
            for rid,world,h,build in src.execute("select distinct root,world,h,build from episode"):
                r=roots[rid]
                assert r["seed"]==world and split(world)==part
                db.execute("insert or ignore into root values(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (rid,world,r["ancestor"],base_id(r),r["act"],r["room"],r["enc"],r["floor"],
                            r["boss"],r["origin"],r["stock"],h,build))
            # Reexecuted templates have the same identity. Prefer the collection with the complete retest group.
            episodes=src.execute("""select e.id,e.root,e.source,e.rng,e.win,e.reward,max(b.step)+1,
                 sum(b.kind='C') from episode e join edge b on e.id=b.ep group by e.id""")
            for eid,rid,source,rng,win,reward,n,c in episodes:
                db.execute("""insert into episode values(?,?,?,?,?,?,?,?,?,?) on conflict(id) do update set
                       coll=case when ? then excluded.coll else episode.coll end""",
                           (eid,rid,part,cid,source,rng,win,reward,n,c,follow))
            db.executemany("insert or ignore into public_state values(?,?,?)",
                           ((key,proj,part) for key,proj in src.execute("select key,projection from public_state")))
            db.executemany("insert or ignore into boundary values(?,?,?,?,?)",
                           ((bytes.fromhex(key),part,cid,eid,ordinal) for key,eid,ordinal in
                            src.execute("select key,ep,ordinal from edge where kind='C'")))
            # Follow collections contain both original routes and every associated continuation.
            order_retest=""" on conflict(root,h,state,horizon) do update set coll=excluded.coll""" if follow else " on conflict do nothing"
            groups=src.execute("""select c.root,c.h,r.state,r.horizon from comparison c join route r on c.route=r.id
                group by c.root,c.h,r.state,r.horizon having max(c.greedy)=1 and max(c.better_local or c.better_final)=1""")
            db.executemany("insert into improved values(?,?,?,?,?)"+order_retest,((*g,cid) for g in groups))
            full={x[0] for x in src.execute("""select distinct o.route from occurrence o join edge b on
                           o.ep=b.ep and o.boundary=b.ordinal and o.begin=b.turn_start""")}
            better={x[0] for x in src.execute("select distinct route from comparison where better_local or better_final")}
            verified={x[0] for x in src.execute("select distinct template from verification")}
            route_sql="""insert into route values(?,?,?,?,?,?,?,?,?) on conflict(sig,part) do update set
                    mask=route.mask|excluded.mask,full=max(route.full,excluded.full),
                    coll=case when ? then excluded.coll else route.coll end,
                    rid=case when ? then excluded.rid else route.rid end"""
            db.executemany(route_sql,((bytes.fromhex(sig),part,cid,rid,state,n,flags|(8 if rid in better else 0),
                                      int(rid in full),feature_bits(z),rid in verified,rid in verified)
                                     for rid,sig,state,n,flags,z in src.execute("select id,sig,state,length,flags,z from route")))
            local["catalog_seconds"]=time.perf_counter()-t
            db.execute("update collection set stats=? where id=?",(json.dumps(local),cid))
    finally:src.close()

def main(watch):
    db=open_catalog()
    while True:
        done={r[0] for r in db.execute("select name from collection")}
        available=sorted(p.stem for p in (OUT/"receipts").glob("*.json") if p.stem not in done)
        for name in available:
            add(db,name)
            if len(done)%10==0:print(len(done)+1,name,flush=True)
            done.add(name)
        if not watch or (OUT/"production-closed.json").exists():break
        time.sleep(3)
    db.execute("create index if not exists routes_by_state on route(part,state)")
    db.execute("create index if not exists episodes_by_root on episode(part,root)")
    db.execute("pragma wal_checkpoint(truncate)")
    db.close()

if __name__=="__main__":main("--watch" in sys.argv)

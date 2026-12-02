"""Measure an isolated replay of the unchanged extraction algorithm on nested real panels."""
import collections,cProfile,io,pstats,sqlite3,time,inspect,functools
from settings import *
import effects,library
from rewards import TARGETS
STORE=OUT/"D";library.WORK=STORE
clock=time.perf_counter
original_progress=effects.progress
# v0.1's Boss projection has no objective for ordinary fights. A constant neutral
# comparison coordinate preserves all observed action/HP/damage/terminal facts.
effects.progress=lambda enc,en,first:original_progress(enc,en,first) if enc.removesuffix("_BOSS") in TARGETS else 0.0

class SQL:
    def __init__(self,db,stats):self.db=db;self.stats=stats
    def __getattr__(self,k):return getattr(self.db,k)
    def execute(self,query,*args):
        kind=" ".join(query.split()[:3]);t=clock()
        r=self.db.execute(query,*args);self.stats[kind][0]+=1;self.stats[kind][1]+=clock()-t
        return r
    def executemany(self,query,*args):
        t=clock();r=self.db.executemany(query,*args);key="many "+query.split()[2]
        self.stats[key][0]+=1;self.stats[key][1]+=clock()-t;return r
def measure(size,diagnostic):
    refs=read(OUT/"d-refs.json.gz")[:size*2];t0=clock();ledger=collections.defaultdict(lambda:[0,0.]);sql=collections.defaultdict(lambda:[0,0.])
    def wrap(key,fn):
        @functools.wraps(fn)
        def measured(*args,**kw):
            t=clock();result=fn(*args,**kw);ledger[key][0]+=1;ledger[key][1]+=clock()-t;return result
        return measured
    path=OUT/f"index-{size}-{'probe' if diagnostic else 'plain'}.sqlite"
    if path.exists():raise FileExistsError(path)
    db=sqlite3.connect(path);db.executescript(library.DDL)
    conn=SQL(db,sql) if diagnostic else db;patch={}
    if diagnostic:
        for key in ("read","project","delta","effect","expanded","js","digest","dominates"):
            patch[key]=getattr(library,key);setattr(library,key,wrap(key,patch[key]))
    t=clock();occ=0;rd=0.;projected_decisions=0;prof=cProfile.Profile()
    if diagnostic:prof.enable()
    for r in refs:
        tt=clock();ep=read(STORE/"episodes"/(r["id"]+".json.gz"));rd+=clock()-tt
        projected_decisions+=len(ep["steps"]);occ+=library.extract(conn,ep,"profile")
    db.commit()
    extract=clock()-t
    # Instrument the existing compare_all statements without changing SQL or priorities.
    source=inspect.getsource(library.compare_all)
    source=source.replace("def compare_all(db):","def compare_profile(db):")
    source=source.replace('db.executescript("""','statements="""',1).replace('""")','"""\n    for stmt in statements.split(";"):\n        if stmt.strip():\n            start=clock();db.execute(stmt);phases[stmt.strip().splitlines()[0][:65]]=clock()-start',1)
    scope=dict(library.__dict__,clock=clock,phases={})
    exec(source,scope)
    t=clock();scope["compare_profile"](conn);db.commit();comp=clock()-t
    t=clock();assert db.execute("pragma integrity_check").fetchone()==("ok",);integrity=clock()-t
    if diagnostic:prof.disable()
    elapsed=clock()-t0
    if diagnostic:
        buf=io.StringIO();pstats.Stats(prof,stream=buf).sort_stats("cumulative").print_stats(85)
        (OUT/"extract-cprofile.txt").write_text(buf.getvalue(),encoding="utf8")
    for k,v in patch.items():setattr(library,k,v)
    stats={k:db.execute("select count(*) from "+k).fetchone()[0] for k in ("public_state","edge","route","occurrence","comparison","episode")}
    stats["full"]=db.execute("select count(distinct o.route) from occurrence o join edge b on o.ep=b.ep and o.boundary=b.ordinal and o.begin=b.turn_start").fetchone()[0]
    stats["tactics"]=db.execute("select count(*) from route where flags>0 or id in(select route from comparison where better_final or better_local)").fetchone()[0]
    stats["groups"]=db.execute("select count(*) from (select c.root,c.h,r.state,r.horizon from comparison c join route r on c.route=r.id group by c.root,c.h,r.state,r.horizon having max(c.greedy)=1 and max(c.better_local or c.better_final)=1)").fetchone()[0]
    dist=db.execute("select n,count(*),sum(v*(v-1)) from (select count(*) n,count(distinct printf('%g;%d;%d;%d;%d;%d',dp,hp,block,energy,economy,damage)) v from peers group by root,h,state,horizon) group by n").fetchall()
    db.close();result=dict(size=size,diag=diagnostic,wall=elapsed,extract=extract,episode_read=rd,comparison=comp,integrity=integrity,
                          phases=scope["phases"],ledger=ledger,sql=sql,counts=stats,peers=dist,decisions=projected_decisions,bytes=path.stat().st_size)
    save(f"extract-{size}-"+("probe" if diagnostic else "plain"),result);print(size,diagnostic,elapsed,flush=True)
if __name__=="__main__":
    for size in (24,72,144):measure(size,False)
    measure(144,True)

"""Free suffixes from the exact archived validation decision; effects are retrospective only."""
import sqlite3
import time
from collections import Counter
from native_jobs import *
from archive import unpack,projection
import library

def cache_spec():
    ds=Dataset();rows=gz(CACHE/"validation-routes.json.gz");spec=[]
    for ix,r in enumerate(rows):
        item=ds.source("validation",r["episode"]);ep=item["episode"];i=r["begin"];j=r["end"]
        coll=ds.db.execute("select coll from episode where id=?",(ep["id"],)).fetchone()[0]
        arc=ds._archive(coll)
        db=sqlite3.connect(f"file:{(arc.directory/'index.sqlite').as_posix()}?mode=ro",uri=True)
        try:
            target=json.loads(db.execute("select z from route where sig=?",(r["signature"],)).fetchone()[0])
            good=[v[0] for v in db.execute("""select r.sig from comparison c join route r on r.id=c.route
                 where c.root=? and c.h=? and r.state=? and r.horizon=? and (c.better_local or c.better_final)""",
                (ep["root"],ep["policy"]["pct"],r["state"],r["horizon"]))]
        finally:db.close()
        assert r["signature"] in good
        pre=script(ep,i);moves=script(ep,j)[i:]
        job=dict(item["job"],prefix=item["root"]["prefix"],script=pre,sample=False,eval=True,witness=True,effect_events=True)
        taps=sum(k>=i for k,c in ep["boundaries"][:r["boundary"]+1])
        assert taps>=1 and moves[0][0]==r["state"]
        spec.append(dict(route=r,root=item["root"],job=job,moves=moves,taps=taps,target=target,good=good))
    ds.close();zipout(RUN/"autonomy-spec.json.gz",spec)

def observed(row,spec,tag,native,weights,inspect=None):
    r=spec["route"];job=spec["job"];begin=r["begin"]
    assert row["script_hits"]==begin and row["detail"][begin]["key"]==r["state"] and row["valid"]
    rec=unpack(pack_record(spec["root"],"latest","autonomous-"+tag,job,row,native));ep=rec["episode"]
    ep.update(weights=weights,model=tag)
    if spec["root"]["room"]!="Boss":ep["ordinary_labels"]=True
    edges=[(bi,k,c) for bi,(k,c) in enumerate(ep["boundaries"]) if k>=begin]
    bi,k,c=edges[min(spec["taps"],len(edges))-1]
    # If a new turn already started, evaluate the first C. Never extend a fragment beyond its turn.
    if any(t<k for _,t,_ in edges[:min(spec["taps"],len(edges))-1]):bi,k,c=edges[0]
    db=sqlite3.connect(":memory:")
    try:
        db.executescript(library.DDL);library.extract(db,ep,"held-validation",rec["events"],projection)
        sig,z,horizon=db.execute("""select r.sig,r.z,r.horizon from occurrence o join route r on r.id=o.route
                 where o.ep=? and o.begin=? and o.end=? and o.boundary=?""",(ep["id"],begin,k+1,bi)).fetchone()
    finally:db.close()
    z=json.loads(z);target=spec["target"]
    def kills(zz):return set(zz.get("observed_down") or zz.get("permanent_kills") or [])
    compatible=horizon==r["horizon"] and (not target["victory"] or z["victory"]==1)
    early=bool(z["victory"]==1 and r["horizon"]=="C")
    progress=0. if z["progress0"] is None else round(z["progress1"]-z["progress0"],9)
    v=[progress,z["hp"],z["block"],z["energy"],-z["drinks"]-z["discard_potions"],z["damage"]]
    # Require the measured gain, survival and same target defeats. Also publish the stricter six-axis check.
    effect=bool(early or (compatible and z["damage"]>=target["damage"] and z["resolution_hp"]>=target["resolution_hp"]
                           and kills(z)>=kills(target)))
    vector=bool(early or (compatible and all(x>=y for x,y in zip(v,r["effects"]))))
    moves=script(ep,k+1)[begin:]
    result=dict(world=r["world"],id=r["signature"],category=r["category"],combo=r["combo"],
          verified=r["verification"],full=r["full"],exact_sequence=moves==spec["moves"] and horizon==r["horizon"],
          exact_signature=sig==r["signature"],known_good=sig in spec["good"],met_effect=effect,met_vector=vector,
          alternative_effect=effect and sig!=r["signature"],matched_boundary=compatible,early_win=early,
          damage=z["damage"],hp=z["resolution_hp"],vector=v,kills=sorted(kills(z)),target_damage=target["damage"],
          target_hp=target["resolution_hp"],executed_length=len(moves),win=ep["status"]=="BattleVictory",
          reward=ep["reward"],terminal_hp=ep["settled"][0]["hp"] if ep["status"]=="BattleVictory" else 0)

    if inspect is not None:result.update(inspect(ep,begin,k+1,spec))
    return result

def evaluate(tag):
    ts=time.perf_counter();source=js(MODELS/"best.json")["files"]["weights"] if tag=="B" else PIN["weights"]
    if tag.startswith("epoch-"):
        source=next(x["checkpoint"]["weights"] for x in js(RUN/"curves.json") if x["epoch"]==int(tag[6:]))
    folder=assets.verify(source).parent;native=assets.sha(PACKED_EXE)
    specs=gz(RUN/"autonomy-spec.json.gz");out=[]
    with workers(folder,exe=PACKED_EXE) as w:
        for off in range(0,len(specs),16):
            block=specs[off:off+16]
            for row,s in zip(run(w,[r["job"] for r in block]),block,strict=True):
                out.append(observed(row,s,tag,native,source["sha256"]))
    zipout(RUN/(tag+"-autonomous.json.gz"),out)
    print(tag,len(out),time.perf_counter()-ts,flush=True)

if __name__=="__main__":
    if sys.argv[1]=="prepare":cache_spec()
    else:evaluate(sys.argv[1])

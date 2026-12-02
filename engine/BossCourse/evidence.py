"""Revisit preselected first divergences on eight paired Actor streams per root."""
from collections import defaultdict
import sqlite3
from common import *
from library import DB,episode

def turn(db,eid,start,load_episode=episode):
    # Index of the first actual C/terminal tap after the divergent decision.
    ep=load_episode(eid)
    bi,edge=next((bi,k) for bi,(k,c) in enumerate(ep["boundaries"]) if k>=start)
    row=db.execute("""select r.id,r.z,r.horizon,r.sig from occurrence o join route r on r.id=o.route
      where o.ep=? and o.begin=? and o.end=? and o.boundary=?""",(eid,start,edge+1,bi)).fetchone()
    if not row:raise ValueError((eid,start,edge,bi))
    return row[0],json.loads(row[1]),row[2],row[3]

def evaluate(db,design,attempts,load_episode=episode):
    groups=defaultdict(list)
    for r in attempts:groups[r["root"],r["source"]].append(r)
    result=[]
    db.execute("""create table if not exists verification(root text,arm text,template integer, ep text,
      route integer,rng integer,exact integer,effect integer,win integer,reward real,
      primary key(root,arm,rng))""")
    for case in design:
        rid=case["root"]
        observed={}
        for arm,ref in case["arms"].items():
            template,z0,typ,sig=turn(db,ref["ep"],ref["start"],load_episode)
            trials=[]
            for row in groups[rid,"retest-"+arm]:
                route,z,boundary,sig1=turn(db,row["id"],ref["start"],load_episode)
                # Success on the declared components, even if a different action sequence achieved them.
                # An earlier victory satisfies a C objective; a template victory requires an actual win.
                boundary_ok=(boundary==typ or z["victory"]==1)
                # Avoid counting a dead player as a successful survivor.
                actual,threshold=z["progress1"],z0["progress1"]
                if threshold is None:
                    progress_ok=actual is None
                else:
                    progress_ok=actual is not None and actual+1e-9>=threshold
                matched=(boundary_ok and progress_ok and z["resolution_hp"]>=z0["resolution_hp"]
                         and (z0["victory"]!=1 or z["victory"]==1))
                trial=dict(ep=row["id"],route=route,rng=row["policy"]["rng"],exact=sig==sig1,
                        effect=bool(matched),win=row["status"]=="BattleVictory",reward=row["reward"])
                trials.append(trial)
                db.execute("insert or replace into verification values (?,?,?,?,?,?,?,?,?,?)",
                           (rid,arm,template,row["id"],route,trial["rng"],trial["exact"],trial["effect"],trial["win"],trial["reward"]))
            assert len({t["rng"] for t in trials})==len(trials)==8
            observed[arm]=dict(template=template,template_ep=ref["ep"],state_start=ref["start"],
                threshold=dict(hp=z0["resolution_hp"],progress=z0["progress1"],boundary=typ,win=z0["victory"]),
                trials=sorted(trials,key=lambda x:x["rng"]))
        assert [r["rng"] for r in observed["base"]["trials"]]==[r["rng"] for r in observed["alternative"]["trials"]]
        result.append(dict(root=rid,arms=observed))
    db.execute("create index if not exists verified_template on verification(template)")
    return result

def main():
    with sqlite3.connect(DB) as db:
        result=evaluate(db,read(WORK/"retest-design.json.gz"),read(WORK/"attempts-retest.json.gz")["attempts"])
    write(WORK/"verification.json.gz",result)

if __name__=="__main__":main()

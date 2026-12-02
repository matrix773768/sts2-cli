"""Cross-shard, legacy-partition, replay, and offline-reader acceptance."""
import random
import sqlite3
import statistics
import time
from collections import Counter,defaultdict
from config import *
from dataset import Dataset
from audit import check
from common import pool, run
from events import EVENT_EXE
from replay import resume_job
from plans import base_id

def accept():
    ds=Dataset()
    db=ds.db;held=held_worlds()
    roots=db.execute("select id,world,family,physical from root").fetchall()
    mapping={};families={}
    for rid,world,family,physical in roots:
        assert world not in held
        mapping[world]=split(world)
        assert families.setdefault(family,world)==world
    assert len({r[3] for r in roots})==len(roots)
    allrows=read(OUT/"existing.json.gz")
    old_roots={r["id"]:r for r in allrows}
    old_roots.update({r["id"]:r for r in read(OLD/"course-roots.json.gz")})
    legacy=sqlite3.connect(f"file:{(OLD/'witness-v01.sqlite').as_posix()}?mode=ro",uri=True)
    old_ep={};old_phys=set();old_world=set()
    for eid,rid,world in legacy.execute("select id,root,world from episode"):
        r=old_roots[rid]
        assert world==r["seed"] and world not in held
        old_ep[eid]=dict(root=rid,world=world,partition=split(world))
        old_world.add(world);old_phys.add(base_id(r))
        assert mapping.get(world,split(world))==split(world)
        assert families.setdefault(r["ancestor"],world)==world
    legacy.close()
    assert not old_phys.intersection(r[3] for r in roots)
    parent=read(OLD/"parents.json.gz")
    for r in allrows:
        q=parent.get(r["id"]) or r.get("donor_parent")
        if q is None:continue
        if q in old_roots:assert old_roots[q]["seed"]==r["seed"]
        # Historical REP-7 root IDs also carry their native world as a decimal prefix.
        prefix=q.split("/")[0]
        if prefix.isdigit():assert int(prefix)==r["seed"]
    assert not db.execute("""select root from episode group by root having count(distinct part)>1 limit 1""").fetchone()
    assert not db.execute("""select world from episode join root on root.id=episode.root group by world
                             having count(distinct part)>1 limit 1""").fetchone()
    write(OUT/"world-partitions.json.gz",dict(worlds={w:split(w) for w in sorted(set(mapping)|old_world)},
         families=families,legacy_episodes=old_ep))
    # Select one greedy and one sampled trial per (partition, act, tier, Boss stage, HP).
    chosen={}
    for part,eid,source,act,room,boss,h,world,rid in db.execute("""select e.part,e.id,e.source,r.act,r.room,
           r.boss,r.h,r.world,r.id from episode e join root r on r.id=e.root where e.source in ('reference','sample')"""):
        assert part==split(world)
        group=(part,act,room,boss,h,source)
        rank=digest(["frozen-acceptance",eid])
        if group not in chosen or rank<chosen[group][0]:chosen[group]=(rank,eid,rid)
    per_archive=defaultdict(list);cjobs=[];expected=[];counts=Counter()
    for group,(_,eid,rid) in chosen.items():
        part=group[0];cid=db.execute("select coll from episode where id=?",(eid,)).fetchone()[0]
        arc=ds._archive(cid);item=arc.get(eid);ep=item["episode"]
        per_archive[cid].append(eid)
        edges=[i for i,(_,c) in enumerate(ep["boundaries"]) if c["draw"]>=0]
        if edges and ep["source"]=="reference":
            bi=edges[len(edges)//2];j=resume_job(item["root"],ep,bi)
            cjobs.append(j);expected.append(ep)
            counts["resume_"+part]+=1
    for cid,ids in per_archive.items():
        result=check(ds._archive(cid),ids,scratch=OUT/"scratch")
        counts["independent_episodes"]+=result["episodes"]
        counts["independent_decisions"]+=result["decisions"]
    with pool("latest","verify-c",exe=EVENT_EXE,n=8,work=OUT/"scratch") as w:
        for k in range(0,len(cjobs),8):
            for j,ep,row in zip(cjobs[k:k+8],expected[k:k+8],run(w,cjobs[k:k+8]),strict=True):
                assert row["valid"] and row["script_hits"]==len(j["script"])
                assert (row["actions_hash"],row["reward"],row["settled"])==(ep["hash"],ep["reward"],ep["settled"])
                counts["C_exact_terminal"]+=1
    latencies=defaultdict(list);examples={}
    randomizer=random.Random(910093)
    for part in ("learning","validation"):
        ids=list(ds.episode_ids(part));randomizer.shuffle(ids)
        for eid in ids[:32]:
            other="validation" if part=="learning" else "learning"
            try:ds.source(other,eid)
            except KeyError:pass
            else:raise AssertionError("partition leak")
            t=time.perf_counter();s=next(ds.actions(part,[eid]));latencies["action"].append(time.perf_counter()-t)
            t=time.perf_counter();found=ds.from_state(part,s["state"]["key"]);latencies["state_index"].append(time.perf_counter()-t)
            assert found
            t=time.perf_counter();route=ds.route(part,found[0][0]);latencies["route"].append(time.perf_counter()-t)
            assert route["signature"]==found[0][0].lower() and route["partition"]==part
            examples.setdefault(part,dict(episode=eid,signature=route["signature"],key=s["state"]["key"]))
        groups=db.execute("""select g.root,g.h,g.state,g.horizon from improved g join collection c on g.coll=c.id
                             where c.part=? limit 8""",(part,)).fetchall()
        for root,h,state,horizon in groups:
            peers=ds.peers(part,root,h,state,horizon)
            assert any(p["greedy"] for p in peers) and any(p["better_local"] or p["better_final"] for p in peers)
        keys=db.execute("select hex(key) from boundary where part=? limit 12",(part,)).fetchall()
        for (key,) in keys:
            t=time.perf_counter();cs=ds.continuations(part,key);c=ds.boundary(part,key,cs[0]["episode"],cs[0]["ordinal"])
            assert c["resume_job"]["restore_c"]["state"]==c["C"]
            latencies["C_with_cohort"].append(time.perf_counter()-t)
    ds.close()
    result=dict(legacy_episodes=len(old_ep),legacy_worlds=len(old_world),shared_worlds=len(old_world&mapping.keys()),
                new_worlds=len(mapping.keys()-old_world),worlds=len(mapping),held_worlds=len(held),
                legacy_physical_overlap=0,world_crossings=0,family_crossings=0,trajectory_crossings=0,
                accepted_groups=len(chosen),replay=counts,examples=examples,
                timings_ms={k:dict(n=len(v),median=statistics.median(v)*1000,p95=sorted(v)[int(.95*(len(v)-1))]*1000)
                            for k,v in latencies.items()})
    save_json(OUT/"acceptance.json",result)
    print(result,flush=True)

if __name__=="__main__":accept()

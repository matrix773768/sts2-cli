"""Reusable R3 cache keyed by immutable witness episode and ordinal. Old frames stay in place."""
import json
import sqlite3
import time
from collections import Counter,defaultdict
from contextlib import ExitStack
from scale_config import *
from native_jobs import Dataset,workers,script
from cache_inputs import frame,preparation

from store import readonly,snapshot,seal

DB=CACHE/"frames.sqlite" if RUN_NAME=="rep9c1-scale-v1" else RUN/"cache-staging.sqlite"
SCHEMA="""create table if not exists frame(ep text, ordinal integer, ref text, off integer, size integer,
             raw blob, primary key(ep,ordinal)) without rowid;
          create table if not exists legacy(part text primary key, digest text);
          create table if not exists identity(k text primary key, digest text);"""


def register(db,existing_segments):
    db.executescript(SCHEMA)
    pins=dict(library=OLD_LEDGER["input_manifest"]["sha256"],model=PIN["weights"]["sha256"],
              encoder=OLD_LEDGER["independent_native"]["sha256"],format="r3-11-cols/scrubbed-v1")
    prior=dict(db.execute("select * from identity"))
    if prior:assert prior==pins
    else:db.executemany("insert into identity values(?,?)",pins.items())
    if existing_segments:
        db.commit()
        return
    for part in ("learning","validation"):
        path=old_ref(OLD_CACHE/(part+".bin"));digest=assets.sha(path)
        existing=db.execute("select digest from legacy where part=?",(part,)).fetchone()
        if existing:
            assert existing[0]==digest
            continue
        source=gz(old_ref(OLD_CACHE/(part+"-routes.json.gz")))
        labels=gz(old_ref(OLD_CACHE/(part+"-labels.json.gz")))
        buf=path.read_bytes();pos=0
        for label in labels:
            r=source[label["route"]]
            for ordinal,s in enumerate(label["steps"],r["begin"]):
                chosen,physical,_,nxt=frame(buf,pos)
                assert chosen==s["chosen"] and [p[2] for p in physical]==s["physical"]
                db.execute("insert into frame values(?,?,?,?,?,null)",(r["episode"],ordinal,part,pos,nxt-pos))
                pos=nxt
        assert pos==len(buf)
        db.execute("insert into legacy values(?,?)",(part,digest))
    db.commit()


def build():
    if (RUN/"cache-build.json").exists():
        saved=js(RUN/"cache-build.json")
        assert saved["selection"]==assets.entry(RUN/"routes.json.gz"),"cache labels belong to another route set"
        seal()
        return
    t=time.perf_counter();ds=Dataset()
    routes=gz(RUN/"routes.json.gz");nested=js(RUN/"selection.json")["nested"]
    assert routes[:nested]==gz(old_ref(OLD_CACHE/"learning-routes.json.gz"))
    db=sqlite3.connect(DB)
    existing=[readonly(assets.verify(ref)) for ref in snapshot()["segments"]]
    register(db,existing);registered=time.perf_counter()-t
    grouped=defaultdict(list)
    for ix,r in enumerate(routes[nested:],nested):grouped[r["episode"]].append(ix)
    def location(eid):
        cid=ds.db.execute("select coll from episode where id=? and part='learning'",(eid,)).fetchone()[0]
        return cid,ds._archive(cid).index["episodes"][eid][0]
    order=sorted(grouped,key=location)
    counts=Counter();labels=[];error=0.;replayed=set()
    with ExitStack() as stack:
        w=None
        for off in range(0,len(order),8):
            batch=order[off:off+8];jobs=[];required=[];episodes={}
            for eid in batch:
                item=ds.source("learning",eid);ep=item["episode"];episodes[eid]=ep
                need={j for ix in grouped[eid] for j in range(routes[ix]["begin"],routes[ix]["end"])}
                have={p[0] for p in db.execute("select ordinal from frame where ep=?",(eid,))}
                for src in existing:
                    have.update(p[0] for p in src.execute("select ordinal from frame where ep=?",(eid,)))
                counts["reused_unique_frames"]+=len(need & have)
                missing=need-have
                if not missing:continue
                jobs.append(dict(item["job"],prefix=item["root"]["prefix"],script=script(ep,len(ep["steps"])),
                            sample=True,eval=False,audit_menu=True,witness=False))
                required.append((eid,missing))
            if jobs and w is None:
                w=stack.enter_context(workers(scratch=RUN))
            for (eid,missing),directory in zip(required,w.collect(jobs) if jobs else [],strict=True):
                assert eid not in replayed
                replayed.add(eid);ep=episodes[eid]
                row=js(directory/"episodes.json")[0];data=(directory/"rollout.bin").read_bytes()
                assert row["valid"] and row["script_hits"]==row["steps"]==len(ep["steps"])
                assert (row["actions_hash"],row["settled"],row["reward"])==(ep["hash"],ep["settled"],ep["reward"])
                pos=0
                for j,(s,menu) in enumerate(zip(ep["steps"],row["menus"],strict=True)):
                    chosen,physical,raw,pos=frame(data,pos)
                    assert chosen==s["chosen_slot"] and [list(p) for p in physical]==s["physical"]==menu[3]
                    assert s["menu"][chosen]==s["full_menu"][s["native"]]==s["action"]
                    if j not in missing:continue
                    e=max(abs(x-y) for x,y in zip(menu[0],s["logits"],strict=True));assert e<4e-5
                    error=max(error,e)
                    db.execute("insert into frame values(?,?,null,0,?,?)",(eid,j,len(raw),raw))
                    counts["new_frames"]+=1;counts["new_bytes"]+=len(raw)
                assert pos==len(data)
                counts["replayed_decisions"]+=row["steps"]
            for eid in batch:
                ep=episodes[eid];bases={}
                for ix in grouped[eid]:
                    r=routes[ix];be=r["base_episode"]
                    if be not in bases:
                        b=ds.source("learning",be)["episode"]
                        assert b["world"]==ep["world"] and b["policy"]["pct"]==ep["policy"]["pct"] and b["root"]==ep["root"]
                        bases[be]={s["key"]:s["native"] for s in b["steps"]}
                    ss=[]
                    for j in range(r["begin"],r["end"]):
                        s=ep["steps"][j];p=[x[2] for x in s["physical"]];g=bases[be].get(s["key"])
                        ss.append(dict(key=s["key"],chosen=s["chosen_slot"],native=s["native"],physical=p,
                            logits=s["logits"],prob=s["prob"],greedy=p.index(g) if g in p else None,
                            prep=preparation(ep,j,r["end"]),temperature=ep["policy"]["temperature"]))
                    assert ss[0]["key"]==r["state"]
                    counts["additional_presentations"]+=len(ss)
                    counts["routes_with_action_disagreement"]+=any(s["greedy"] is not None and s["chosen"]!=s["greedy"] for s in ss)
                    labels.append(dict(route=ix,steps=ss))
            db.commit()
            if off%256==0:print(off,len(order),counts["new_frames"],flush=True)
    assert len(labels)==len(routes)-nested
    zipout(RUN/"increment-labels.json.gz",labels)
    ds.close();counts["episodes_replayed"]=len(replayed)
    counts["new_route_episodes"]=len(order)
    counts["stored_increment_frames"]=db.execute("select count(*) from frame where ref is null").fetchone()[0]
    db.close()
    for src in existing:src.close()
    save(RUN/"cache-build.json",dict(seconds=time.perf_counter()-t,registration=registered,counts=counts,selection=assets.entry(RUN/"routes.json.gz"),
         error=error,source=assets.entry(DB),legacy={p:assets.entry(OLD_CACHE/(p+".bin")) for p in ("learning","validation")}))
    seal()
    print(js(RUN/"cache-build.json")["counts"],flush=True)


if __name__=="__main__":build()

"""Verify selected archive pairs and benchmark a read-only reuse of every training frame."""
import hashlib
import sqlite3
import time
from collections import Counter,defaultdict
from scale_config import *
from store import Frames
from native_jobs import Dataset,held_worlds
from cache_inputs import frame


def main():
    ds=Dataset()
    cache=Frames(js(RUN/"input-index.json"))
    chosen=gz(RUN/"routes.json.gz")
    nested=gz(old_ref(OLD_CACHE/"learning-routes.json.gz"))
    assert chosen[:len(nested)]==nested
    meta=gz(old_ref(OLD_CACHE/"learning-labels.json.gz"))+gz(RUN/"increment-labels.json.gz")
    assert len(chosen)==len(meta)==len({r["route"] for r in meta})
    valid=gz(old_ref(OLD_CACHE/"validation-routes.json.gz"));vl=gz(old_ref(OLD_CACHE/"validation-labels.json.gz"))
    context={r[0]:r[1:] for r in ds.db.execute("select id,world,family,act,enc,room,h,build,origin from root")}
    frame_hashes={};public_keys={};timings={};templates={}
    for part,rs,ls in (("learning",chosen,meta),("validation",valid,vl)):
        hs=set();keys=set();refs=set();out=Counter();tick=time.perf_counter()
        for l in ls:
            r=rs[l["route"]]
            for j,s in enumerate(l["steps"],r["begin"]):
                raw=cache.read(r["episode"],j)
                selected,physical,_,size=frame(raw,0)
                assert size==len(raw) and selected==s["chosen"] and [p[2] for p in physical]==s["physical"]
                hs.add(hashlib.sha256(raw[17:]).digest());refs.add((r["episode"],j));keys.add(s["key"])
                out["route_steps"]+=1;out["candidates"]+=len(physical);out["bytes_read"]+=len(raw)
        timings[part]=dict(counts=out,unique_episode_frames=len(refs),distinct_public_bytes=len(hs),seconds=time.perf_counter()-tick)
        frame_hashes[part]=hs;public_keys[part]=keys
    cache.close()
    for part,rs,ls in (("learning",chosen,meta),("validation",valid,vl)):
        columns={k:Counter() for k in ("act","room","hp","origin","evidence","quality","length","source","boss","horizon")}
        worlds=set();families=set();builds=set();action_different=0
        def location(l):
            r=rs[l["route"]]
            cid=ds.db.execute("select coll from episode where part=? and id=?",(part,r["episode"])).fetchone()[0]
            return cid,ds._archive(cid).index["episodes"][r["episode"]][0]
        for l in sorted(ls,key=location):
            r=rs[l["route"]];ep=ds.source(part,r["episode"])["episode"];b=ds.source(part,r["base_episode"])["episode"]
            start=ep["steps"][r["begin"]];base=b["steps"][r["base_begin"]]
            world,fam,act,enc,room,h,build,origin=context[r["root"]]
            assert ep["root"]==b["root"]==r["root"] and ep["world"]==b["world"]==world==r["world"]
            assert ep["policy"]["pct"]==b["policy"]["pct"]==h and b["source"]=="reference" and not b["policy"]["sample"]
            assert start["key"]==base["key"]==r["state"] and start["physical"]==base["physical"] and start["menu"]==base["menu"]
            assert r["local"] or r["terminal"]
            if r["local"]:assert all(x>=y for x,y in zip(r["effects"],r["baseline_effects"])) and r["effects"]!=r["baseline_effects"]
            if r["terminal"]:assert r["win"] and not r["baseline_win"]
            assert len(l["steps"])==r["end"]-r["begin"] and 2<=len(l["steps"])<=16
            for s,truth in zip(l["steps"],ep["steps"][r["begin"]:r["end"]],strict=True):
                assert (s["key"],s["native"],s["chosen"])==(truth["key"],truth["native"],truth["chosen_slot"])
            different=any(s["greedy"] is not None and s["chosen"]!=s["greedy"] for s in l["steps"])
            action_different+=different
            free=any(len(s["physical"])>1 for s in l["steps"][1:])
            ev=r["verification"]
            grade="replicated" if free and ev and ev[1]>=2 else "observed"
            for k,val in (("act",act),("room",room),("hp",h),("origin",origin),("length",len(l["steps"])),
                           ("source",r["source"]),("evidence",grade),("boss",ep["stage"]),("horizon",r["horizon"])):
                columns[k][str(val)]+=1
            for k in ("local","terminal","full","combo","win"):columns["quality"][k]+=int(r[k])
            columns["quality"]["stable_subset"]+=int(bool(free and ev and ev[1]>=6))
            worlds.add(world);families.add(fam);builds.add(build)
        assert not (worlds&held_worlds())
        templates[part]=dict(counts=columns,worlds=len(worlds),families=len(families),builds=len(builds),
            action_disagreement_routes=action_different,distinct_public_keys=len(public_keys[part]))
    ds.close()
    families=[{context[r["root"]][1] for r in rs} for rs in (chosen,valid)]
    overlap=dict(world=len({r["world"] for r in chosen}&{r["world"] for r in valid}),family=len(families[0]&families[1]),
        signature=len({r["signature"] for r in chosen}&{r["signature"] for r in valid}),
        public_key=len(public_keys["learning"]&public_keys["validation"]),packed=len(frame_hashes["learning"]&frame_hashes["validation"]))
    assert not any(overlap.values())
    save(RUN/"data-audit.json",dict(sets=templates,overlap=overlap,warm_read=timings))


if __name__=="__main__":main()

"""Check actual comparator identity, partitions, evidence grades and label provenance."""
from collections import Counter
from native_jobs import Dataset, history, held_worlds
from settings import *


def packed_signatures(part):
    from cache_inputs import frame
    buf=assets.verify(js(RUN/(part+"-cache.json"))["packed"]).read_bytes()
    offset=0
    signatures=set()
    while offset<len(buf):
        _,_,_,end=frame(buf,offset)
        signatures.add(hashlib.sha256(buf[offset+17:end]).digest())
        offset=end
    assert offset==len(buf)
    return signatures


def audit():
    ds=Dataset()
    sets={}
    summary={}
    for part in ("learning","validation"):
        routes=gz(CACHE/(part+"-routes.json.gz"))
        labels=gz(CACHE/(part+"-labels.json.gz"))
        data={name:set() for name in ("world","family","root","group","sig","states","build")}
        counts={name:Counter() for name in ("native_source","room","act","origin","hp_condition","length",
                "observations","evidence","trial_outcomes","horizon","model","boss","policy_temperature")}
        for label in labels:
            r=routes[label["route"]]
            meta=ds.db.execute("select world,family,act,room,origin,h,build,boss from root where id=?",(r["root"],)).fetchone()
            world,family,act,room,origin,h,build,boss=meta
            ep=ds.source(part,r["episode"])["episode"]
            base=ds.source(part,r["base_episode"])["episode"]
            assert root_matched(r,ep,base,h,world)
            for key,value in zip(("world","family","root","group","sig","build"),
                    (world,family,r["root"],tuple(r["group"]),r["signature"],build)):
                data[key].add(value)
            data["states"].update(s["key"] for s in label["steps"])
            for key,value in (("native_source",r["source"]),("room",room),("act",act),("origin",origin),
                    ("hp_condition",h),("length",r["end"]-r["begin"]),("horizon",r["horizon"]),
                    ("model",ep["model"]),("boss",boss),("policy_temperature",ep["policy"]["temperature"])):
                counts[key][str(value)]+=1
            for key in ("full","combo","terminal","local","win","baseline_win"):
                counts["observations"][key]+=int(r[key])
            ev=r["verification"]
            free=any(len(s["physical"])>1 for s in label["steps"][1:])
            grade="replicated" if ev and ev[1]>=2 and free else "observed"
            counts["evidence"][grade]+=1
            if ev:
                counts["evidence"]["with_paired_trials"]+=1
                counts["evidence"]["stable_subset"]+=int(free and ev[1]>=6)
                for k,v in zip(("attempts","exact","effect","win"),ev):
                    counts["trial_outcomes"][k]+=v
        assert len(routes)==len(data["world"])==len(data["root"])==len(data["group"])
        assert data["world"].isdisjoint(held_worlds() | {r["seed"] for r in history()})
        data["packed_input_bytes"]=packed_signatures(part)
        opposite="learning" if part=="validation" else "validation"
        opposite_keys={k for k in data["states"] if ds.db.execute(
            "select 1 from public_state where key=? and part=? limit 1",(k,opposite)).fetchone()}
        touched=sum(any(s["key"] in opposite_keys for s in label["steps"]) for label in labels)
        sets[part]=data
        summary[part]=dict(public_keys_in_entire_opposite_partition=len(opposite_keys),
                           routes_touching_opposite_partition=touched,counts=counts,unique={k:len(v) for k,v in data.items()})
    overlap={k:len(sets["learning"][k]&sets["validation"][k]) for k in sets["learning"]}
    assert all(overlap[k]==0 for k in ("world","family","root","group","sig","states"))
    library_overlap=ds.db.execute("""select count(*) from public_state v where v.part='validation'
            and exists(select 1 from public_state l where l.key=v.key and l.projection=v.projection
            and l.part='learning')""").fetchone()[0]
    ds.close()
    save(RUN/"selection-audit.json",dict(sets=summary,overlap=overlap,library_shared_public_projections=library_overlap))


def root_matched(r,ep,base,h,world):
    assert ep["world"]==base["world"]==r["world"]==world
    assert ep["root"]==base["root"]==r["root"]
    assert ep["policy"]["pct"]==base["policy"]["pct"]==h
    assert base["source"]=="reference" and not base["policy"]["sample"]
    assert base["model"]=="latest"
    first=ep["steps"][r["begin"]];reference=base["steps"][r["base_begin"]]
    assert first["key"]==reference["key"]==r["state"]
    assert first["physical"]==reference["physical"] and first["menu"]==reference["menu"]
    return True


if __name__=="__main__":
    audit()

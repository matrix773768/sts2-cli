"""Incrementally bind acquired families, encoded inputs and compacted training banks."""
import collections,os,pickle,random,time
import numpy as np
from settings import *
from compact import COMPACT, World

PARTS=LOG/"inventory"
PARTS.mkdir(exist_ok=True)
def inspect(first):
    raw=DATA/"natural"/f"{first}.json.gz"
    encoded=CACHE/(raw.stem+".pkl")
    packed=COMPACT/encoded.name
    shard=zipped(raw)
    roots=shard["rows"]
    assert [r["world"] for r in roots]==list(range(first,first+16))
    counts=collections.Counter();bosses=collections.Counter();floors=collections.Counter()
    statuses=collections.Counter();cards=collections.Counter()
    for row in roots:
        w=row["world"];part=native.split(w)
        assert row["fork"] is None and row["split"]==part and row["arm"]=="A"
        counts[part]+=1;statuses[part+"/"+row["status"]]+=1;bosses[row["boss"]]+=1
        counts["decisions"]+=len(row["rows"])
        for point in row["rows"]:
            floors[point["pre"]["floor"]]+=1
        cards.update(set(c["kind"] for c in row["cards"]))
    with encoded.open("rb") as stream: canonical=pickle.load(stream)
    assert [r[0] for r in canonical]==[r["world"] for r in roots]
    for r,rawrow in zip(canonical,roots):
        assert r[4]=={"Death":0,"Boss1Clear":1}.get(rawrow["status"]) and not r[7]
        counts["sampled_states"]+=len(r[5]);counts["chosen_states"]+=len(r[6])
        for s in (*r[5],*r[6]):
            assert s[3]==r[5][0][3]  # mechanism sketch is a deterministic function of this public boss identity
    if (first-START)%1024==0:
        with packed.open("rb") as stream: data=pickle.load(stream)
        train=[r for r in canonical if r[1]=="train" and r[4] is not None]
        for ix,(r,e) in enumerate(zip(train,data["entries"],strict=True)):
            a=random.Random(first+ix);b=random.Random(first+ix)
            world=World(data,e);(family,s),y=world.draw(a)
            reference=b.choice(r[6] if r[6] and b.randrange(2) else r[5])
            aa=(*family.bank,s[0],*s[1],*s[2:]);bb=(*r[3].bank,reference[0],*reference[1],*reference[2:])
            assert y==r[4] and all(np.array_equal(x,z) for x,z in zip(aa,bb,strict=True))
            counts["exact_draw_checks"]+=1
    return dict(first=first,seconds=shard["seconds"],raw=assets.entry(raw),cache=assets.entry(encoded),
                packed=assets.entry(packed),counts=counts,statuses=statuses,bosses=bosses,floors=floors,card_world_frequency=cards)
def main():
    first=START
    while time.time()<END-150:
        point=OUT/"scale-point.json";n=read(point)["increment"] if point.exists() else 196608
        if first>=START+n:break
        path=PARTS/f"{first}.json"
        if not path.exists():
            if not (COMPACT/f"{first}.json.pkl").exists():
                time.sleep(1);continue
            save(path,inspect(first))
        first+=16
        if (first-START)%8192==0:print(first,time.time(),flush=True)
    assert first==START+n
    records=[read(PARTS/f"{w}.json") for w in range(START,START+n,16)]
    keys=["counts","statuses","bosses","floors","card_world_frequency"]
    totals={k:collections.Counter() for k in keys}
    for r in records:
        for k in keys:totals[k].update(r[k])
    manifest=DATA/"increment-index.json.gz";save(manifest,records)
    prior=read(OLD/"data-index.json")
    save(OUT/"data-index.json",dict(worlds=65536+n,prior_worlds=65536,new_worlds=n,new_range=[START,first-1],
        old_manifest=prior["files"]["shards"],prior_index="experiments/m1-rep-11b/data-index.json",
        increment_manifest=assets.entry(manifest),increment=totals,
        worker_seconds=sum(r["seconds"] for r in records),bytes={k:sum(r[k]["size"] for r in records) for k in ["raw","cache","packed"]},
        split="(world-4120000000) % 8 == 7 gives development; otherwise train. All descendants stay with ancestor."))
if __name__=="__main__":main()

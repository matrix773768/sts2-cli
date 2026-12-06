"""Prospective training entrance allocation on disjoint, ordered source worlds."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import chain
from math import ceil

from loop1_paths import FRESH_FIRST,FRESH_SIZE,LEARN,OUT,RAW,ROOMS,open_pin,pin,read,save,sha
from shared_paths import HARD
from search_census import rank


def catalog():
    path=OUT/"source-catalog.json"
    if path.exists():return read(open_pin(read(path)["asset"]))
    orig=read(LEARN/"train-source-progress.json")
    new=read(OUT/"fresh-source.json") if (OUT/"fresh-source.json").is_file() else {"sources":[],"worlds":0}
    assert new["worlds"]==FRESH_SIZE
    opened={e["job"]["seed"] for name in ("panel.json","natural-panel.json")
            for entries in read(HARD/name)["panels"].values() for e in entries}
    def shard(ref,kind):
        obj=read(open_pin(ref))
        out=[]
        for wi,(world,proof) in enumerate(zip(obj["worlds"],obj["proof"],strict=True)):
            s=world["world"]
            assert proof["world"]==s and s not in opened
            assert (orig["sources"] and 4294920000<=s<4294930240) if kind=="archived" else FRESH_FIRST<=s<FRESH_FIRST+FRESH_SIZE
            by=defaultdict(list)
            for fi,f in enumerate(world["settled"]):
                room=f["room"] if f["room"] in ("Elite","Boss") else "Ordinary"
                e=dict(seed=s,offset=f["entry_step"],room=room,source=ref,world_index=wi,fight_index=fi,origin=kind)
                by[room].append(e)
            for room,rows in by.items():
                # Select one prospective encounter in each room from this source.
                out.append(min(rows,key=lambda r:rank("loop1-entry-within-world",s,room,r["offset"])))
        return out
    with ThreadPoolExecutor(8) as worker:
        old=list(worker.map(shard,orig["sources"],["archived"]*len(orig["sources"])))
        fresh=list(worker.map(shard,new["sources"],["fresh"]*len(new["sources"])))
    rows={room:[] for room in ROOMS}
    for e in chain.from_iterable(old+fresh):
        rows[e["room"]].append(e)
    for room,v in rows.items():
        v.sort(key=lambda r:rank("loop1-entry-sequence",room,r["seed"],r["offset"]))
    raw=RAW/"source-catalog.json.gz"
    save(raw,rows)
    save(path,dict(asset=pin(raw),worlds=len({e["seed"] for e in chain.from_iterable(rows.values())}),
                   counts={k:dict(Counter(x["origin"] for x in v)) for k,v in rows.items()},
                   isolated_from_opened=len(opened),archived=sha(LEARN/"train-source-progress.json"),
                   fresh=sha(OUT/"fresh-source.json")))
    return rows


def quotas(n):
    ordinary=round(n*.20)
    elite=(n-ordinary)//2
    return dict(Ordinary=ordinary,Elite=elite,Boss=n-ordinary-elite)


def plan(gen,rows,n,used,slate_factors):
    q=quotas(n)
    selected=[]
    new=set()
    for room in ("Boss","Elite","Ordinary"):
        count=ceil(q[room]*slate_factors[room])
        fresh=round(.14*count) if gen>0 else 0
        by=defaultdict(list)
        for e in rows[room]:
            if e["seed"] not in used and e["seed"] not in new:
                by[e["origin"]].append(e)
        first=by["fresh"][:fresh]
        old=by["archived"][:count-len(first)]
        rem=by["fresh"][len(first):len(first)+max(0,count-len(first)-len(old))]
        slate=first+old+rem
        if len(slate)<count:return None
        assert len({e["seed"] for e in slate})==count
        new.update(e["seed"] for e in slate)
        selected.extend(slate)
    selected.sort(key=lambda r:rank("loop1-generation-slate",gen,r["seed"],r["offset"]))
    return dict(gen=gen,quotas=q,entries=selected,worlds=len(new),slate_factors=slate_factors)


def bound_plan(n,gen,used,slate_factors):
    path=OUT/("pilot-plan.json" if gen==0 else f"gen-{gen:02}-plan.json")
    if path.exists():
        design=read(path)
        assert design["quotas"]==quotas(n) and design["slate_factors"]==slate_factors
        assert used.isdisjoint(e["seed"] for e in design["entries"])
        return design
    design=plan(gen,catalog(),n,used,slate_factors)
    if design is not None:save(path,design)
    return design

"""Normalize verified physical assets and precompute the common frozen representation."""
from collections import Counter,defaultdict
from functools import lru_cache
from time import perf_counter

import torch

from general_paths import FORMAT,HERE,OUT,PREVIOUS,RAW,open_pin,pin,read,room,save,sha
from general_runtime import Runtime,p
from general_model import ResourceEncoder
from pipeline import digest


@lru_cache(maxsize=6)
def cached(path,sig):
    return read(open_pin(dict(path=path,sha256=sig)))


def load(ref):
    return cached(ref["path"],ref["sha256"])


def previous(pilot):
    old=read(PREVIOUS/"feature-index.json")
    items=[z for z in old["groups"] if z["split"]=="train"]
    for z in items[:24] if pilot else items:
        x=load(z["record"])
        recipe=load(z["recipe"])
        spec=recipe["root"]
        assert x["passed"] and x["split"]=="train" and spec["id"]==z["id"]
        header=dict(id=z["id"],seed=z["seed"],room=room(z["room"]),category="B",enc=x["enc"],
                    full_candidates=recipe["menu"]["count"],native_reference=False)
        paths=recipe["routes"]
        outcomes={k:label for k,label in x["labels"].items()}
        facts=dict(multiple_immediate=sum(not q["prefix"] for q in recipe["menu"]["prefixes"] if q.get("event"))>=2,
                   any_later=any(q["prefix"] for q in recipe["menu"]["prefixes"] if q.get("event")),
                   same_action_after_prefix=False)
        yield dict(root=header,recipe=dict(recipe,deck=recipe["entry"]["deck"]),split="train",kind="paired",routes=paths, folds=outcomes,
                   coverage=facts,source=z["record"],recipe_pin=z["recipe"],old=True)


def generated(ledger):
    for z in ledger["roots"]:
        b=load(z["file"])
        a=next(r for r in b["roots"] if r["root"]["id"]==z["id"])
        assert a["native_verified"] and z["native_verified"]
        if a["kind"]=="natural":
            yield dict(root=a["root"],recipe=a,split=z["split"],kind="natural",routes=a["routes"],
                       folds=None, coverage=a["coverage"],source=z["file"],recipe_pin=None,old=False)
        else:
            recipe=load(a["recipe"])
            folds={}
            for k,raw in a["phases"].items():
                packet=load(raw)
                assert packet["recipe"]==a["recipe"]["sha256"]
                folds[k]=packet["rows"]
            yield dict(root=a["root"],recipe=recipe,split=z["split"],kind="paired",
                       routes=recipe["routes"],folds=folds,coverage=a["coverage"],
                       source=z["file"],recipe_pin=a["recipe"],old=False)


def verified_labels(x):
    if x["kind"]=="natural":
        end=x["recipe"]["end"]
        return dict(primary={"F":[[end[k]] for k in ("hp","win","potions")]})
    by={}
    used=set()
    for key,rows in x["folds"].items():
        idx=defaultdict(set)
        paths=defaultdict(list)
        for a in rows:
            idx[a["i"]].add(a["sample"])
            paths[a["candidate"]].append(a)
        assert set(idx)==set(range(8)) and all(len(z)==1 for z in idx.values())
        sampled={r for v in idx.values() for r in v}
        assert len(sampled)==8 and not sampled & used
        used.update(sampled)
        fold={}
        for k,items in paths.items():
            assert {s["i"] for s in items}==set(range(8))
            if not all(s["verified"] for s in items):continue
            ordered=sorted(items,key=lambda a:a["i"])
            assert all(a["proof"]["status"]=="verified" for a in ordered)
            fold[k]=[[a["fight"][field] for a in ordered] for field in ("hp","win","potions")]
        assert "F" in fold
        by[key]=fold
    return by


def immediate_match(routes, coverage):
    if not coverage["same_action_after_prefix"]:
        return None
    delayed=next((r for r in routes if r["id"]=="DR"),None)
    if delayed is None:return None
    def binding(route):
        ctx=route["context"]
        action=next(a for a in ctx["actions"] if a["native"]==route["action"])
        hand=ctx["board"]["hand"]
        slot=action["hand_slot"]
        fact=hand[slot] if slot is not None else None
        return ((fact,action["target"],route["event"]) if fact is not None and hand.count(fact)==1 else None)
    target=binding(delayed)
    if target is None:return None
    return next((r["id"] for r in routes if r["family"] in ("BASE","R") and binding(r)==target),None)


def collect(pilot=False):
    name="pilot" if pilot else "main"
    ledger=OUT/f"production-{name}.json"
    raw=RAW/f"features-{name}.pt"
    old=PREVIOUS/"feature-index.json"
    encoding={s:sha(HERE/s) for s in ("general_model.py","general_cache.py")}
    if raw.exists():
        data=torch.load(raw,map_location="cpu",weights_only=False)
        assert data["production"]==sha(ledger) and data["old_receipt"]==sha(old)
        assert data["encoding"]==encoding,"feature encoder changed"
        return data
    t=perf_counter()
    with Runtime() as rt:
        backbone=p.value().model
        backbone.load_state_dict(rt.model)
        frozen=rt.identity["weight"]
    model=ResourceEncoder(backbone)
    xlist=[]; pool=[]; weights=[]; meta=[]; mapstate=[]; facts={}
    entries={"train":[],"dev":[]}
    trace=[]
    counts={k:Counter() for k in entries}
    worlds=defaultdict(set)
    ids=set()
    total=read(ledger)
    from itertools import chain
    for atom in chain(previous(pilot),generated(total)):
        root=atom["root"]
        rid=root["id"]
        assert rid not in ids,rid
        ids.add(rid)
        split=atom["split"]
        worlds[split].add(root["seed"])
        folds=verified_labels(atom)
        routes=[r for r in atom["routes"] if all(r["id"] in f for f in folds.values())]
        by=defaultdict(list)
        for row in routes:
            if "context" in row:
                by[digest(row["context"])].append(row)
        deck=atom["recipe"]["deck"]
        act={}
        detail={}
        role=counts[split]
        role.update({atom["kind"]:1,root["room"]:1,root["category"]:1,
                     "legacy":atom["old"],"multi_R":atom["coverage"]["multiple_immediate"],
                     "after_prefix":atom["coverage"]["any_later"],"same_delayed":atom["coverage"]["same_action_after_prefix"]})
        for group in by.values():
            context=group[0]["context"]
            packed=model.material(context,deck,[a["action"] for a in group])
            state_id=len(pool)
            pool.append(packed["resource"].clone())
            for i,r in enumerate(group):
                idx=len(xlist)
                row=packed["facts"][i]
                xlist.append(packed["base"][i].clone())
                weights.append(packed["weights"][i].clone())
                meta.append(packed["meta"][i])
                mapstate.append(state_id)
                act[r["id"]]=idx
                d=dict(kind=r["kind"],event=r["event"],card=r["card"],family=r["family"],
                       current_energy=context["board"]["energy"],current_hand=len(context["board"]["hand"]),
                       source_hp=context["board"]["hp"],**{k:v for k,v in row.items() if k!="draw_weights"})
                detail[r["id"]]=d
                role.update({"R samples":1,"law/"+row["code"]:1,
                             "action/"+r["kind"]+"/"+str(r["event"] or "none"):1,
                             "role/"+r["id"].rstrip("012"):1,
                             "ED":r["kind"]=="end_turn"})
        det={r["id"]:r["score"] for r in routes if r["family"]=="D96"}
        top=next((r["id"] for r in routes if r.get("best") or r.get("category")=="best"),None)
        assert (not det and top is None) or (top in det)
        entries[split].append(dict(root=root,split=split,kind=atom["kind"],legacy=atom["old"],
                    actions=act,detail=detail,det=det,top=top,folds=folds,coverage=atom["coverage"],
                    same_action=immediate_match(routes,atom["coverage"])))
        trace.append(dict(id=rid,seed=root["seed"],room=root["room"],category=root["category"],split=split,
                          kind=atom["kind"],legacy=atom["old"],source=atom["source"],
                          recipe=atom["recipe_pin"],coverage=atom["coverage"]))
    assert worlds["train"].isdisjoint(worlds["dev"])
    longest=max(1,*map(len,pool))
    resource=torch.zeros(len(pool),longest,40)
    for i,state in enumerate(pool):resource[i,:len(state)]=state
    weight=torch.zeros(len(weights),longest,3)
    for i,a in enumerate(weights):weight[i,:len(a)]=a
    cache=dict(format=FORMAT,production=sha(ledger),old_receipt=sha(old),encoding=encoding,frozen=frozen,records=entries,
               weights=weight,resource=resource,mapstate=torch.tensor(mapstate,dtype=torch.long),
               common=torch.stack(xlist),meta=torch.stack(meta),
               counts=counts,worlds={k:len(w) for k,w in worlds.items()},cache_time=perf_counter()-t,
               timing=model.clock)
    mid=raw.with_suffix(".writing")
    torch.save(cache,mid)
    mid.replace(raw)
    save(OUT/f"features-{name}.json",dict(format=FORMAT,production=cache["production"],old_receipt=cache["old_receipt"],encoding=encoding,
         binary=pin(raw),roots=trace,counts=counts,worlds=cache["worlds"],seconds=cache["cache_time"],
         tensors={k:list(cache[k].shape) for k in ("common","resource","weights","meta")},frozen=frozen))
    print("cache",{k:len(v) for k,v in entries.items()},cache["worlds"],round(cache["cache_time"],2),flush=True)
    return cache


def arrays(data, records,device):
    nr=max(len(x["actions"]) for x in records)
    nd=max(1,max(len(x["det"]) for x in records))
    m=len(records)
    ids=torch.zeros((m,nr),dtype=torch.long)
    valid=torch.zeros((m,nr),dtype=torch.bool)
    y=torch.zeros((m,nr))
    hp=torch.zeros((m,nr))
    d=torch.zeros((m,nd))
    det=torch.zeros((m,nd),dtype=torch.bool)
    for i,x in enumerate(records):
        f=x["folds"]["primary"]
        for j,(name,act) in enumerate(x["actions"].items()):
            ids[i,j]=act
            valid[i,j]=True
            q=f[name][0]
            y[i,j]=sum(q)/len(q)
            hp[i,j]=x["detail"][name]["source_hp"]
        for j,(name,score) in enumerate(x["det"].items()):
            q=f[name][0]
            d[i,j]=(score-sum(q)/len(q))/8
            det[i,j]=True
    material={k:data[k].to(device) for k in ("common","resource","mapstate","weights","meta")}
    return material,tuple(v.to(device) for v in (ids,valid,hp,y,d,det))


def get_tensors(data, i):
    state,mapping=torch.unique(data["mapstate"][i],sorted=True,return_inverse=True)
    return data["common"][i],data["resource"][state],mapping,data["weights"][i],data["meta"][i]

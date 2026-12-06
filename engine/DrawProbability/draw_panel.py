"""Freeze draw-heavy natural roots before opening their conditional outcomes."""
from concurrent.futures import ProcessPoolExecutor
from time import time

from draw_paths import BASE, OUT, RAW, cutoff, open_pin, pin, read, save
from draw_model import draw_probability
import general_data as producer
import general_runtime
from general_cache import immediate_match
from runtime_audit import parity
from shared_source import materialize

TARGET = 64
ROOMS = ("Ordinary","Elite","Boss")


def worker_start():
    general_runtime.RAW = RAW
    producer.start()


def revealed(route):
    ctx=route.get("context")
    if ctx is None:return False
    action=next(a for a in ctx["actions"] if a["native"]==route["action"])
    p=draw_probability(ctx["board"],action)
    return p.request is not None and p.request>0 and p.reference is not None and any(p.reference)


def scout(spec):
    rt=producer.WORKER
    entry=materialize(spec["ref"],spec)
    job=entry["job"]
    world,_,_=rt.run(dict(job,s1_input=True),deck=entry["deck"])
    if len(world["settled"])!=1:return None
    fight,=world["settled"]
    assert (fight["entry"],fight["before"],fight["enc"])==(entry["entry"],entry["before"],job["enc"])
    assert [world["cards"][i] for i in fight["deck"]]==entry["deck"]
    eligible=[]
    for menu in world["search_log"]:
        routes=[b for b in producer.random_paths(menu) if not b["prefix"]]
        hits=sum(revealed(dict(producer.action_pack(menu["s1_context"],b["reveal_action"]),action=b["reveal_action"]))
                 for b in routes)
        if hits:
            has_late=any(b["prefix"] and b["binding"]["card"] in {r["binding"]["card"] for r in routes}
                         for b in producer.random_paths(menu))
            eligible.append((hits,has_late,producer.rank("draw-panel",job["seed"],len(job["prefix"]),menu["step"]),menu))
    if not eligible:return None
    for *_,menu in sorted(eligible,key=lambda r:r[:3],reverse=True)[:3]:
        root=producer.source_root(entry,fight,menu)
        world,_,_=rt.run(dict(root["job"],s1_input=True,one_step=True,audit_capture=True,audit_root_public=True),
                         deck=entry["deck"])
        actual,=world["search_log"]
        parity(dict(actual,step=menu["step"]),menu)
        assert actual["s1_context"]==menu["s1_context"]
        routes,coverage=producer.candidates(rt,entry,root,actual,True)
        kept=[a for a in routes if a["id"]=="F" or a.get("best") or revealed(a)]
        for r in producer.random_paths(actual):
            if r["prefix"]:continue
            a=r["reveal_action"]
            if [a] in [p["path"] for p in kept]:continue
            q=dict(producer.action_pack(actual["s1_context"],a),
                   id=f"R{len(kept)+10}",family="R",path=[a])
            if revealed(q):kept.append(q)
            if sum(x["family"]=="R" for x in kept)>=2:break
        draws=[a for a in kept if revealed(a)]
        if not draws or len([a for a in kept if "context" in a])<2:continue
        path=RAW/"panel-recipes"/(root["id"].replace(":","-")+".json.gz")
        doc=dict(root=root,paths=kept,coverage=coverage,deck=entry["deck"],public=world["audit_root_public"],
                 draws=len(draws),matched=immediate_match(kept,coverage),source=entry["source"])
        save(path,doc)
        return dict(seed=root["seed"],root=root["id"],room=root["room"],recipe=pin(path),draws=len(draws),matched=doc["matched"])
    return None


def research(item):
    doc=read(open_pin(item["recipe"]))
    store=producer.WORKER
    restored,_,_=store.run(dict(doc["root"]["job"],s1_input=True,one_step=True,audit_capture=True,
                                 audit_root_public=True),deck=doc["deck"])
    assert restored["audit_root_public"]==doc["public"]
    folds={}
    for name in ("primary","holdout"):
        rows,proof_s=producer.labels(producer.WORKER,doc["root"],doc["paths"],doc["public"],f"search2p_{name}")
        if not all(r["verified"] for r in rows):
            return dict(**item,failure=[r for r in rows if not r["verified"]])
        folds[name]=rows
    stored=RAW/"panel-results"/(item["root"].replace(":","-")+".json.gz")
    save(stored,dict(recipe=item["recipe"],folds=folds))
    return dict(**item,proof=pin(stored),routes=sum(map(len,folds.values())))


def run():
    inputs=read(OUT/"dev-entrances.json")["rooms"]
    trained=read(BASE/"features-main.json")["roots"]
    seen={x["seed"] for x in trained}
    seeds=set(seen)
    eligible=[]
    with ProcessPoolExecutor(10,initializer=worker_start) as pool:
        design=OUT/"panel-design.json"
        if design.exists():
            selected=read(design)["roots"]
        else:
            jobs=[row for batch in zip(*(inputs[k] for k in ROOMS)) for row in batch]
            for i in range(0,len(jobs),48):
                if len(eligible)>=TARGET or time()+210>cutoff("panel_stop"):break
                for row in pool.map(scout,jobs[i:i+48]):
                    if row is None or row["seed"] in seeds:continue
                    seeds.add(row["seed"])
                    eligible.append(row)
                print("prospective draw roots",min(len(eligible),TARGET),flush=True)
            selected=eligible[:TARGET]
            save(design,dict(target=TARGET,roots=selected,excluded=len(seen),
                             folds="8 separate common worlds per batch",
                             selection="stable entrance order, distinct world, at least one usable active draw plus another R"))
        progress=OUT/"panel.json"
        results=read(progress)["results"] if progress.exists() else []
        for i in range(len(results),len(selected),10):
            if time()+65>cutoff("panel_stop"):break
            results.extend(pool.map(research,selected[i:i+10]))
            save(progress,dict(results=results,planned=len(selected)))
            print("verified draw roots",sum("proof" in r for r in results),flush=True)


if __name__=="__main__":run()

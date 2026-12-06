"""Counterbalance C-only battle latency and reuse exactly the same native C menus."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
from multiprocessing.util import Finalize
from statistics import median
from time import perf_counter,perf_counter_ns

import torch

from joint_paths import OUT,RAW,SEARCH2,open_pin,pin,read,save
from joint_model import restoration
from pipeline import Lane,digest
from shared_battle import original
from search_census import rank
import general_runtime
from general_runtime import Runtime

ARMS=("J-B","F-Joint","R2")
PERM=tuple(permutations(ARMS))
WORKERS={}


def start(refs):
    global WORKERS
    torch.set_num_threads(1)
    general_runtime.RAW=RAW
    for arm in ARMS:
        rt=Runtime()
        Finalize(None,rt.close,exitpriority=20)
        if arm in refs:rt.model=restoration(refs[arm]).c.state_dict()
        WORKERS[arm]=rt


def one(seq,task,previous):
    q=task["job"]
    stats=[]
    for arm in PERM[seq%len(PERM)]:
        w,menu,meter=WORKERS[arm].run(q,engine="reference")
        fight,=w["settled"]
        cert=previous[arm]
        assert cert["verified"] and digest(fight)==cert["proof"]
        assert digest([(ans,vals) for _,ans,vals in menu])==cert["aux"]["menu_digest"]
        stats.append(dict(arm=arm,seconds=meter["play_s"],encoding_ms=meter.get("c_encode_pack_other_ns",0)/1e6,
                          forward_ms=meter.get("c_forward_ns",0)/1e6,queries=len(menu),
                          candidates=sum(len(vals) for _,_,vals in menu)))
    return dict(root=[q["seed"],len(q["prefix"])],room=q["room"],stats=stats)


def quant(rows):
    measured={}
    own={k:[next(a["seconds"] for a in r["stats"] if a["arm"]==k) for r in rows] for k in ARMS}
    for arm,x in own.items():
        ordered=sorted(x)
        ratio=[a/b for a,b in zip(x,own["J-B"],strict=True)]
        measured[arm]=dict(median_sec=median(ordered),p95_sec=ordered[min(len(x)-1,int((len(x)-1)*.95))],
                           matched_ratio=median(ratio))
    return measured


def native_menus(refs):
    trace=read(SEARCH2/"features-main.json")["roots"]
    source=sorted((a for a in trace if a["split"]=="dev"),key=lambda a:rank("joint-fixed-menu-cost",a["id"]))
    engines={arm:Lane("O96","compact") for arm in ARMS}
    for arm,weight in refs.items():
        engines[arm].sc.model.load_state_dict(restoration(weight).c.state_dict())
    rows=[]
    general_runtime.RAW=RAW
    with Runtime() as rt:
        measured=0
        for item in source:
            recipe=read(open_pin(item["recipe"]))
            w,_,_=rt.run(dict(recipe["root"]["job"],one_step=True),engine="reference",deck=recipe["deck"])
            root,=w["search_log"]
            opts=root["options"]
            if len(opts)<2:continue
            q=dict(c_menu=opts,deck=recipe["deck"])
            for engine in engines.values():
                engine.clock=Counter()
                engine.score(q)
            for i in range(18):
                for arm in PERM[(measured+i)%len(PERM)]:
                    engine=engines[arm]
                    engine.clock=Counter()
                    tick=perf_counter_ns()
                    engine.score(q)
                    elapsed=perf_counter_ns()-tick
                    rows.append(dict(root=item["id"],menu=len(opts),arm=arm,elapsed=elapsed,
                         encode=engine.clock["c_encode_pack_other_ns"],forward=engine.clock["c_forward_ns"]))
            measured+=1
            if measured==48:break
    means={}
    for arm in ARMS:
        candidates=[r for r in rows if r["arm"]==arm]
        means[arm]={g:median(r[g] for r in candidates)/1e6 for g in ("elapsed","encode","forward")}
    return dict(rows=rows,terms_ms=means,roots=len({r["root"] for r in rows}))


def run():
    torch.set_num_threads(1)
    results=read(OUT/"battle.json")
    refs={arm:results["arms"][arm]["policy"]["weight"] for arm in ARMS if arm!="J-B"}
    whole={}
    started=perf_counter()
    with ProcessPoolExecutor(10,initializer=start,initargs=(refs,)) as pool:
        for panel in ("Hard","Natural"):
            jobs,_=original(panel)
            def key(q):
                return rank("search3-counterbalanced",panel,q["job"]["seed"],len(q["job"]["prefix"]))
            ordered=sorted(jobs,key=key)
            pick=([x for room in ("Elite","Boss") for x in [a for a in ordered if a["job"]["room"]==room][:48]]
                  if panel=="Hard" else ordered[:48])
            found={}
            for arm in ARMS:
                files=results["arms"][arm]["panels"][panel]["files"]
                found[arm]={(x["seed"],x["offset"]):x for f in files for x in read(open_pin(f))["rows"] if x["verified"]}
            tasks=[]
            for i,q in enumerate(pick):
                k=q["job"]["seed"],len(q["job"]["prefix"])
                tasks.append(pool.submit(one,i,q,{a:found[a][k] for a in ARMS}))
            rows=[f.result() for f in tasks]
            whole[panel]=dict(rows=rows,summary=quant(rows))
            print("interleaved",panel,len(rows),whole[panel]["summary"],flush=True)
    fixed=native_menus(refs)
    save(OUT/"cost.json",dict(interleaved=whole,same_menu=fixed,elapsed=perf_counter()-started))
    print("same native menus",fixed["roots"],fixed["terms_ms"],flush=True)


if __name__=="__main__":run()

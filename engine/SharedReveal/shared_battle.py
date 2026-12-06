"""Common-entry development battle evaluation behind the offline gate."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from statistics import mean
from time import perf_counter,time
import traceback

import torch

from shared_paths import FORMAT,HARD,LEARN,OUT,RAW,ROOMS,cutoff,open_pin,pin,pinned,read,save,sha
from shared_runtime import Runtime,p
from shared_model import Encoder,Judge,architecture
from guard import cpu
from analysis_search import cluster_interval
from pipeline import digest

LIVE=None
HEAD=None
POLICY=None


def key(q):
    return q["seed"],len(q["prefix"])


def original(panel):
    release=read(LEARN/f"dev-{panel}-J-B-2048-O96.json")
    hp=HARD/("panel.json" if panel=="Hard" else "natural-panel.json")
    assert release["identity"]["panel"]==sha(hp)
    roster=read(hp)["panels"]
    jobs=[e for group in roster.values() for e in group]
    saved={(r["seed"],r["offset"]):r for ref in release["files"] for r in read(pinned(ref))["records"]}
    assert len(jobs)==len(saved) and all(r["verified"] for r in saved.values())
    return jobs,saved


def startup(meta):
    global LIVE,HEAD,POLICY
    LIVE=Runtime()
    Finalize(None,LIVE.close,exitpriority=20)
    POLICY=meta
    obj=torch.load(open_pin(meta["model"]["weight"]),map_location="cpu",weights_only=False)
    assert obj["schema"]==FORMAT and obj["frozen"]==LIVE.identity["weight"]
    HEAD=architecture()
    HEAD.load_state_dict(obj["model"])


def verify_physical(entries,pairs):
    requests=[]
    for e,(w,_,_) in zip(entries,pairs,strict=True):
        f,=w["settled"]
        tape=[a[1] for a in f["actions"]]
        for m in w["search_log"]:
            if "released" in m:
                assert not m["has_reference"] and m["count"]>=2 and "chosen" not in m
                o=m["options"][m["released"]]
                step=m["step"]
                path=o["actions"]
                assert tape[step:step+len(path)]==path
                end=step+len(path)-1
                if o["end"].get("terminal"):
                    assert end+1==len(tape) and f["hp"]==o["end"]["hp"]
                else:
                    assert [end,o["end"]] in f["cs"]
        requests.append(dict(e["job"],open=True,search=False,force=tape))
    return p.sim(requests,LIVE.physical_proof)


def block(panel,block_i,job_list):
    directory=RAW/"battles"/POLICY["name"]/panel
    destination=directory/f"{block_i:04}.json.gz"
    if destination.exists():return pin(destination)
    outputs=[]
    accepted,results=[],[]
    for e in job_list:
        q=e["job"]
        try:
            judge=Judge(HEAD,POLICY["model"]["threshold"],admit=POLICY["admit"])
            w,menu,stamps,timing=LIVE.deployment(q,judge)
            assert len(w["settled"])==1,w["status"]
            released=[m for m in w["search_log"] if "released" in m]
            assert len(released)==sum(r["released"] for r in stamps)
            if not POLICY["admit"]: assert not released
            accepted.append(e)
            results.append((w,dict(menu_digest=digest([(i,vals) for _,i,vals in menu]),
                                   queries=len(w["search_log"]),c_queries=len(menu),releases=len(released),
                                   r=stamps),timing))
        except Exception:
            outputs.append(dict(seed=q["seed"],offset=len(q["prefix"]),failure=traceback.format_exc()))
            LIVE.reset()
    tick=perf_counter()
    proven=verify_physical(accepted,results) if results else []
    for e,(w,aux,timing),v in zip(accepted,results,proven,strict=True):
        f,=w["settled"]
        a,=v["settled"]
        assert (f["entry"],f["before"])==(e["entry"],e["before"])
        q=e["job"]
        for z in ("enc","room","floor"): assert f[z]==q[z]
        good=f==a and w["hash"]==v["hash"]
        outputs.append(dict(seed=q["seed"],offset=len(q["prefix"]),room=q["room"],enc=q["enc"],entry=f["entry"],
                            hp=f["hp"],win=f["win"],potions=f["potions"],verified=good,actions=[a[1] for a in f["actions"]],
                            proof=digest(a),fight=f,aux=aux,timing=timing))
    save(destination,dict(panel=panel,job=POLICY,rows=outputs,proof_s=perf_counter()-tick))
    return pin(destination)


def total(rows, refs, balanced):
    moments=[]
    by_key={}
    for a,b in zip(rows,refs,strict=True):
        k=(a["seed"],a["offset"])
        assert k==(b["seed"],b["offset"]) and a["room"]==b["room"] and a["entry"]==b["entry"]
        by_key[k]=b["hp"]
        moments.append(dict(seed=a["seed"],room=a["room"] if balanced else "all",gain=a["hp"]-b["hp"]))
    point,interval=cluster_interval(moments)
    gain=dict(mean=point,ci95=interval,worlds=len({r["seed"] for r in rows}),n=len(rows))
    counts=Counter()
    def avg(func):
        if not balanced:return mean(map(func,rows))
        return mean(mean(func(r) for r in rows if r["room"]==room) for room in ROOMS)
    for a,b in zip(rows,refs,strict=True):
        r=a["aux"]["r"]
        counts.update(rescue=a["win"] and not b["win"],added=b["win"] and not a["win"],dead=not a["win"],
                      baseline_dead=not b["win"],changed=a["actions"]!=b["actions"],query=a["aux"]["queries"],
                      eligible=len(r),released=a["aux"]["releases"],release_battle=a["aux"]["releases"]>0,
                      r_ns=sum(v["cost_ns"] for v in r),head_ns=sum(v["head_ns"] for v in r))
    return dict(**gain,counts=counts,loss=avg(lambda r:r["entry"]-r["hp"]),
                baseline_loss=avg(lambda r:r["entry"]-by_key[r["seed"],r["offset"]]),
                win=avg(lambda r:r["win"]),potions=avg(lambda r:r["potions"]))


def check_model_interface(meta):
    if not (OUT/"gate.json").exists(): raise ValueError("Engineering gate missing")
    rt=Runtime()
    model=p.value().model
    model.load_state_dict(rt.model)
    rt.close()
    packed=torch.load(open_pin(read(OUT/"feature-index.json")["asset"]),map_location="cpu",weights_only=False)
    by_id={x["id"]:x for x in packed["groups"]["dev"]}
    head=architecture()
    head.load_state_dict(torch.load(open_pin(meta["model"]["weight"]),map_location="cpu",weights_only=False)["model"])
    judge, delta, seen=Judge(head,meta["model"]["threshold"]),0.,0
    for g in read(OUT/"feature-index.json")["groups"]:
        if g["split"]!="dev":continue
        recipe=read(open_pin(g["recipe"]))
        f=recipe["routes"][0]
        x=by_id[g["id"]]
        choice,actual=judge(f["context"],recipe["entry"]["deck"],0,x["d_scores"],model)
        with torch.inference_mode(): ref=float(x["r_hp"][0]-head(x["feature"][:1])[0,0]*8)
        delta=max(delta,abs(actual["f"]-ref))
        seen+=1
        if seen==64:break
    assert seen>=32 and delta<=1e-6
    return dict(roots=seen,max_abs_score_diff=delta)


def run(lanes=10):
    result=read(OUT/"offline.json")
    meta=dict(name="prototype" if result["eligible"] else "zero-shadow",admit=result["eligible"],model=result["replay_model"])
    parity=check_model_interface(meta)
    save(OUT/"battle-plan.json",dict(meta=meta,parity=parity,selected=sha(OUT/"offline-selection.json"),
         acceptance="Hard gain positive with lower world-cluster interval at least zero; rescue >= added; Ordinary loss gain >= -0.25 HP"))
    t=perf_counter()
    cp=cpu()
    final={}
    with ProcessPoolExecutor(lanes,initializer=startup,initargs=(meta,)) as pool:
        for panel in ("Hard","Natural"):
            start=perf_counter()
            before=cpu()
            jobs,ref=original(panel)
            shards=[]
            for i in range(0,len(jobs),8*lanes):
                if time()+70>=cutoff(): break
                futures=[pool.submit(block,panel,j//8,jobs[j:j+8]) for j in range(i,min(i+8*lanes,len(jobs)),8)]
                shards.extend(f.result() for f in futures)
                save(OUT/f"battle-{panel}-progress.json",dict(model=meta,planned=len(jobs),files=shards,
                                                              elapsed=perf_counter()-start))
            played=[a for file in shards for a in read(open_pin(file))["rows"]]
            rows=[a for a in played if a.get("verified")]
            bases=[ref[a["seed"],a["offset"]] for a in rows]
            if not meta["admit"]:
                for a,b in zip(rows,bases,strict=True):
                    assert (a["actions"],a["hp"],a["potions"],a["aux"]["menu_digest"],a["fight"]["cs"])==(
                        b["actions"],b["hp"],b["potions"],b["scores"],b["C"])
            partitions={}
            for lab in (panel,*ROOMS,"Ordinary","Weak","Strong"):
                pairs=[(a,b) for a,b in zip(rows,bases,strict=True) if lab==panel or a["room"]==lab or
                       lab=="Ordinary" and a["room"] not in ROOMS]
                if pairs:
                    a,b=zip(*pairs)
                    balanced=lab=="Hard" and {r["room"] for r in a}==set(ROOMS)
                    partitions[lab]=total(a,b,balanced)
            final[panel]=dict(files=shards,attempted=len(played),planned=len(jobs),verified=len(rows),
                              partitions=partitions,wall=perf_counter()-start,cpu=cpu()-before)
            save(OUT/"battle.json",dict(meta=meta,parity=parity,panels=final,wall=perf_counter()-t,cpu=cpu()-cp))
            print(panel,len(rows),partitions.get(panel),flush=True)


if __name__=="__main__":
    run()

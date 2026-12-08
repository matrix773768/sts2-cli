"""Prospective CHANCE-1 parity pilot, natural paired trial, and Hard evaluator interaction."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing.util import Finalize
from statistics import fmean
from time import perf_counter, time
import traceback

from paths1 import OUT, PREVIOUS, RAW, ROOMS, cutoff, open_pin, pin, read, save, sha
from chance_analyze import clustered
import numpy as np
from chance_design import interleave, rank, room
from guard import cpu
from live_runtime import LiveLane

FROZEN={
    "A":dict(),
    "K1":dict(k=1),
    "K2":dict(k=2),
    "legacy":dict(k=2,mode="legacy"),
    "inline":dict(k=2,mode="inline"),
}
CAPS=(128,192,320,512)
WORKER=None


def init():
    global WORKER
    WORKER=LiveLane()
    Finalize(None,WORKER.close,exitpriority=25)


def one(entry,arms,stage,traced,queued):
    tick=perf_counter()
    final=RAW/"eval"/stage/(entry["key"]+".json.gz")
    if final.is_file():
        return pin(final),read(final)
    values={}
    try:
        # Rotate the first arm by the frozen hash to balance position and warm-up.
        shift=rank("chance1-arm-order",stage,entry["key"])[0]%len(arms)
        order=list(arms)
        order=order[shift:]+order[:shift]
        for arm in order:
            values[arm]=WORKER.fight(entry,arm,trace=traced,**arms[arm])
        if "A" in values and values["A"]["verified"]:
            assert [x[1] for x in values["A"]["actions"]]==entry["baseline_actions"],"O96 physical source mismatch"
        out=dict(entry=entry,values=values,queue_s=tick-queued,wall_s=perf_counter()-tick)
    except Exception:
        out=dict(entry=entry,values=values,error=traceback.format_exc(),queue_s=tick-queued,wall_s=perf_counter()-tick)
        WORKER.close()
        init()
    save(final,out)
    return pin(final),out


def evaluate(entries,arms,stage,workers,trace_ids=()):
    start=perf_counter()
    used=cpu()
    pending={}
    results=[]
    queue=iter(entries)
    eta=0.
    def send(pool):
        if time()+max(55,eta*1.75)>=cutoff("assignment"):
            return
        entry=next(queue,None)
        if entry is not None:
            future=pool.submit(one,entry,arms,stage,entry["key"] in trace_ids,perf_counter())
            pending[future]=entry["key"]
    with ProcessPoolExecutor(workers,initializer=init) as pool:
        for _ in range(workers):
            send(pool)
        while pending:
            complete,_=wait(pending,return_when=FIRST_COMPLETED)
            for future in complete:
                expected=pending.pop(future)
                ref,obj=future.result()
                assert obj["entry"]["key"]==expected
                results.append((ref,obj))
                eta=eta*.85+obj["wall_s"]*.15 if eta else obj["wall_s"]
                if len(results)%24==0 or "error" in obj:
                    print(stage,len(results),len(entries),round(perf_counter()-start,1),
                          sum("error" in x for _,x in results),obj.get("error","")[-1100:],flush=True)
                send(pool)
    return results,dict(wall_s=perf_counter()-start,cpu_s=cpu()-used,workers=workers)


def summarized(rows,arms):
    groups={"all":rows,"Hard":[r for r in rows if room(r["entry"]["job"]) in ("Elite","Boss")]}
    groups.update({g:[r for r in rows if room(r["entry"]["job"])==g] for g in ROOMS})
    report={}
    for scope,items in groups.items():
        paired=[r for r in items if "error" not in r and all(r["values"].get(k,{}).get("verified") for k in arms)]
        modes={}
        for model in arms:
            plays=[r["values"][model] for r in paired]
            modes[model]=dict(n=len(plays),wall_s=sum(x["wall_s"] for x in plays),
                mean_hp=fmean(x["hp"] for x in plays) if plays else None,
                deaths=sum(not x["win"] for x in plays),potions=sum(x["potions"] for x in plays),
                b_roots=sum(x["b_roots"] for x in plays),overrides=sum(x["overrides"] for x in plays),
                queries=sum(x["queries"] for x in plays),actor_fallback=sum(x["actor_fallback"] for x in plays),
                quotes_verified=sum(x["quotes_verified"] for x in plays),quotes_failed=sum(x["quotes_failed"] for x in plays),
                actual_search=sum(x["search_steps"] for x in plays),
                terminal_delay=sum(x["delay_count"] for x in plays),
                limit_delay=sum(x["longest_delay"]>=32 for x in plays),
                longest_delay=max((x["longest_delay"] for x in plays),default=0),
                proof_s=sum(x["actual_proof_s"]+x["conditional_proof_offline_s"] for x in plays))
        report[scope]=dict(entered=len(items),paired=len(paired),modes=modes)
    return report


def auction(rows):
    ids=[r["id"] for r in rows]
    assert len(ids)==len(set(ids))
    return {r["id"]:r for r in rows}


def root_pair(old,new):
    assert old["actor"]==new["actor"] and old["root_public"]==new["root_public"]
    assert old["menu"]==new["menu"] and old["scores"]==new["scores"]
    assert old["selected"]==new["selected"] and old["d_path"]==new["d_path"] and old["applied"]==new["applied"]
    assert len(old["samples"])==len(new["samples"])
    error=[]
    for i,j in zip(old["samples"],new["samples"],strict=True):
        for k in ("key","status","actions","first_c","terminal","verified","events","views"):
            assert i.get(k)==j.get(k),(old["id"],k)
        error.append(abs(i["quote"]-j["quote"]))
    assert max(error,default=0.)<=.000001
    return error


def old_archive(entry,refs):
    world=read(open_pin(refs[entry["key"]]))
    assert world["entry"]==entry
    return world["values"]["CHANCE"]


def parity_check(rows,archive):
    number=Counter()
    differences=[]
    near=[]
    for obj in rows:
        assert "error" not in obj and all(v["verified"] for v in obj["values"].values()),obj["entry"]["key"]
        old=old_archive(obj["entry"],archive)
        values=obj["values"]
        a,b,c=(values[k] for k in ("legacy","inline","K2"))
        assert a["actions"]==b["actions"]==c["actions"]==old["actions"]
        assert a["hp"]==b["hp"]==c["hp"]==old["hp"]
        number["actual_fights"]+=1
        a0,b0,c0=map(lambda v:auction(v["receipts"]),(a,b,c))
        aa=auction(old["receipts"])
        assert set(a0)==set(b0)==set(c0)==set(aa)
        for key in a0:
            assert a0[key]["applied"]==aa[key]["applied"] and a0[key]["d_path"]==aa[key]["path"]
            for old_sample,legacy in zip(aa[key]["samples"],a0[key]["samples"],strict=True):
                for field in ("key","status","actions","first_c","terminal","quote"):
                    assert old_sample.get(field)==legacy.get(field),(key,field)
            differences+=root_pair(a0[key],b0[key])+root_pair(a0[key],c0[key])
            number["B_gates"]+=1
            number["matched_samples"]+=len(a0[key]["samples"])
            number["trace_samples"]+=sum(s.get("events") is not None for s in a0[key]["samples"])
            if abs(a0[key]["d_score"]-a0[key]["quote"]-1)<=.25:
                near.append(dict(id=key,margin=a0[key]["d_score"]-a0[key]["quote"],
                                 legacy=a0[key]["applied"],optimized=c0[key]["applied"]))
    return dict(counts=number,max_quote_difference=max(differences,default=0),
                nonzero_quote_checks=sum(x!=0 for x in differences),near=near,
                verified=True,archived="CHANCE-0, paired actual K2")


def profiles(rows,arms):
    total={}
    for arm in arms:
        plays=[r["values"][arm] for r in rows]
        named={n:Counter() for n in ("native","native_io","host","gate_host","cpu_deploy","cpu_review")}
        legacy={}
        native_short=Counter()
        for v in plays:
            for k,b in named.items():
                b.update(v.get(k,{}))
            for k,b in v["legacy"].items():
                legacy.setdefault(k,Counter()).update(b)
            for gate in v["receipts"]:
                for s in gate["samples"]:
                    native_short.update(s.get("native_profile",{}))
        total[arm]=dict(battles=len(plays),wall_s=sum(x["wall_s"] for x in plays),
                        conditional_proof_offline_s=sum(x["conditional_proof_offline_s"] for x in plays),
                        actual_proof_s=sum(x["actual_proof_s"] for x in plays),
                        B=sum(x["b_roots"] for x in plays),
                        search_steps=sum(x["search_steps"] for x in plays),
                        generation_ns=sum(x["generation_ns"] for x in plays),
                        physical_samples=sum(sum(s["physical"] for q in a["receipts"] for s in q["samples"]) for a in plays),
                        **named,legacy=legacy,embedded_short=native_short)
    return total


def pilot(stage,n,workers):
    old=read(PREVIOUS/"online.json")
    archive={r["path"].rsplit("/",1)[1].split(".")[0]:r for r in old["files"]}
    available=read(PREVIOUS/"online-plan.json.gz")["entries"]
    ordered=interleave([sorted((x for x in available if room(x["job"])==g),
                              key=lambda e:rank("chance1-profile",g,e["key"])) for g in ROOMS])[:n]
    trace_ids=set(x["key"] for x in ordered[:(n if stage.startswith("smoke") else 9)])
    arms=dict(FROZEN)
    if stage=="profile":
        arms.update({f"O{x}":dict(budget=x) for x in CAPS})
    save(OUT/f"{stage}-plan.json",dict(keys=[x["key"] for x in ordered],arms=arms,trace=sorted(trace_ids),
                                     sources=sha(PREVIOUS/"online-plan.json.gz")))
    results,timing=evaluate(ordered,arms,stage,workers,trace_ids)
    rows=[r for _,r in results]
    pairs=parity_check(rows,archive)
    # Detailed witness timing is measured separately from normal deployment.
    ordinary=[r for r in rows if r["entry"]["key"] not in trace_ids]
    report=dict(arms=arms,pairs=pairs,files=[r for r,_ in results],timing=timing,
                total=profiles(rows,arms),deployment=profiles(ordinary or rows,arms),
                summary=summarized(rows,arms))
    if stage=="profile":
        assert len(rows)==n and len(ordinary)>=24
        active=read(OUT/"combination-lock.json")["k"]
        costs=report["deployment"]
        aim=costs[f"K{active}"]["wall_s"]
        comparator=min(CAPS,key=lambda cap:abs(costs[f"O{cap}"]["wall_s"]/aim-1))
        report["cost_lock"]=dict(cap=comparator,k=active,margin=1,
                                 ratio=costs[f"O{comparator}"]["wall_s"]/aim,
                                 choice="closest same-fight wall volume, with trace roots excluded")
    save(OUT/f"{stage}.json",report)
    print(stage,pairs["counts"],"max_quote_diff",pairs["max_quote_difference"],timing,flush=True)


def performance(n,workers):
    plan=read(OUT/"fresh-lock.json.gz")
    old=read(OUT/"independent.json")
    archive={r["path"].rsplit("/",1)[-1].split(".")[0]:r for r in old["files"]}
    ordered=interleave([sorted((e for e in plan["entries"] if room(e["job"])==g),
                              key=lambda e:rank("chance1-confirm-speed",g,e["key"])) for g in ROOMS])[:n]
    arms={name:dict(config,cpu_profile=True) for name,config in FROZEN.items()}
    arms["Cost"]=dict(budget=read(OUT/"profile.json")["cost_lock"]["cap"],cpu_profile=True)
    cost_archive={r["path"].rsplit("/",1)[1].split(".")[0]:r for r in read(OUT/"cost.json")["files"]}
    save(OUT/"performance-plan.json",dict(keys=[e["key"] for e in ordered],arms=arms,
              mask="Preset room-stratified hash; no enemy outcome or timing in selection",
              base=sha(OUT/"fresh-lock.json.gz"),independent=sha(OUT/"independent.json")))
    results,timing=evaluate(ordered,arms,"performance",workers)
    rows=[r for _,r in results]
    differences=[]
    counts=Counter()
    for r in rows:
        v=r["values"]
        previous=read(open_pin(archive[r["entry"]["key"]]))["values"]
        assert "error" not in r and all(a["verified"] for a in v.values())
        assert v["K2"]["actions"]==v["inline"]["actions"]==v["legacy"]["actions"]==previous["K2"]["actions"]
        assert v["K2"]["hp"]==v["inline"]["hp"]==v["legacy"]["hp"]==previous["K2"]["hp"]
        assert v["A"]["actions"]==previous["A"]["actions"] and v["K1"]["actions"]==previous["K1"]["actions"]
        fixed_cost=read(open_pin(cost_archive[r["entry"]["key"]]))["values"]["Cost"]
        assert v["Cost"]["actions"]==fixed_cost["actions"] and v["Cost"]["hp"]==fixed_cost["hp"]
        old0,fast0,inline0=map(lambda m:auction(v[m]["receipts"]),("legacy","K2","inline"))
        assert set(old0)==set(fast0)==set(inline0)
        for key,a in old0.items():
            differences+=root_pair(a,fast0[key])+root_pair(a,inline0[key])
            counts["B_gates"]+=1
            counts["samples"]+=len(a["samples"])
        counts["fights"]+=1
    stats=profiles(rows,arms)
    units=[]
    for r in rows:
        v=r["values"]
        units.append(dict(id=r["entry"]["key"],source=r["entry"]["job"]["seed"],
                          room=room(r["entry"]["job"]),clock={k:x["wall_s"] for k,x in v.items()}))
    base=clustered([(u["source"],u["clock"]["legacy"]-u["clock"]["K2"]) for u in units])
    revised=clustered([(u["source"],u["clock"]["legacy"]-u["clock"]["inline"]) for u in units])
    def ratio_interval():
        by_source={}
        for u in units:
            by_source.setdefault(u["source"],[]).append(u["clock"])
        masses=np.array([[sum(r[k] for r in group) for k in ("K2","legacy")] for group in by_source.values()])
        n=len(masses)
        draws=np.random.default_rng(18032026).integers(n,size=(4000,n))
        count=masses[draws].sum(1)
        return (1-masses.sum(0)[0]/masses.sum(0)[1]).item(),np.quantile(1-count[:,0]/count[:,1],[.025,.975]).tolist()
    result=dict(planned=len(ordered),counts=counts,numeric_max=max(differences,default=0.),
                nonzero_counts=sum(d!=0 for d in differences),timing=timing,temp=stats,units=units,
                savings=base,inline_savings=revised,deployment_savings_fraction=ratio_interval(),
                queue_ms={p:float(np.quantile([r["queue_s"]*1000 for r in rows],f)) for p,f in (("p50",.5),("p95",.95))},
                files=[ref for ref,_ in results])
    save(OUT/"performance.json",result)
    print("performance verified",counts,"seconds saved",base,"relative",result["deployment_savings_fraction"],flush=True)


def lock_fresh(workers):
    target=OUT/"fresh-lock.json.gz"
    if target.exists():
        return read(target)
    profile=read(OUT/"profile.json")
    assert profile["pairs"]["verified"]
    material=read(OUT/"source-pool.json.gz")
    stages=profile["deployment"]
    arms=[stages[k] for k in ("A","K1","K2")]
    # Extrapolate conservatively from separately audited paired runs, retaining
    # time for the prespecified Hard two-factor and the final job drain.
    lane_secs=sum(x["wall_s"]+x["actual_proof_s"]+x["conditional_proof_offline_s"] for x in arms)/arms[0]["battles"]
    projections={str(n):lane_secs*n*3/max(1,workers*.58) for n in (128,256,384,512)}
    left=cutoff("assignment")-time()
    n=next((c for c in (512,384,256,128) if c<=min(material["counts"].values()) and
            projections[str(c)]*1.7+180<left),None)
    if n is None:
        raise TimeoutError("No prospectively meaningful independent quota")
    group={k:[] for k in ROOMS}
    for e in material["entries"]:
        group[room(e["job"])].append(e)
    rows=interleave([v[:n] for v in group.values()])
    plan=dict(room_quota=n,entries=rows,pilot=sha(OUT/"profile.json"),source=sha(OUT/"source-pool.json.gz"),
              combination=sha(OUT/"combination-lock.json"),projections_s=projections,seconds_available=left,
              deployment_engine=read(OUT/"build.json")["binary"],b40=read(
                  OUT.parents[1]/"experiments/m1-rep-17-capacity-1e/first/act1-route-policy.json")["hard"])
    save(target,plan)
    return plan


def prospective(stage,workers):
    plan=lock_fresh(workers)
    active=read(OUT/"combination-lock.json")["k"]
    if stage=="independent":
        entries=plan["entries"]
        arms={a:FROZEN[a] for a in ("A","K1","K2")}
    elif stage=="combination":
        entries=[e for e in plan["entries"] if room(e["job"])!="Ordinary"]
        arms={"B0":dict(model="B40"),"B1":dict(model="B40",k=active)}
        if not (OUT/"independent.json").is_file():
            raise FileNotFoundError("P2 verification before P3")
    else:
        assert (OUT/"independent.json").is_file()
        entries=plan["entries"]
        budget=read(OUT/"profile.json")["cost_lock"]["cap"]
        arms={"Cost":dict(budget=budget)}
    results,timing=evaluate(entries,arms,stage,workers)
    rows=[r for _,r in results]
    save(OUT/f"{stage}.json",dict(arms=arms,attempted=len(rows),plan=sha(OUT/"fresh-lock.json.gz"),
                                  target=len(entries),files=[r for r,_ in results],timing=timing,
                                  summary=summarized(rows,arms),failures=[r for r in rows if "error" in r or
                                      any(not v["verified"] for v in r["values"].values())]))
    print(stage,len(rows),len(entries),timing,flush=True)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("stage",choices=("smoke","smoke-r2","smoke-r3","profile","independent","combination","cost","performance"))
    cli.add_argument("--workers",type=int,default=8)
    cli.add_argument("--count",type=int,default=48)
    opt=cli.parse_args()
    if opt.stage.startswith("smoke") or opt.stage=="profile":
        pilot(opt.stage,opt.count,opt.workers)
    elif opt.stage=="performance":
        performance(opt.count,opt.workers)
    else:
        prospective(opt.stage,opt.workers)

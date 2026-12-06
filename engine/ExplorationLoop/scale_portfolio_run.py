"""Reuse the 2A policy evaluator and proof protocol with 100+100 fixed draws."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from time import perf_counter, time

import pilot_portfolio_run as pilot
from pipeline import digest as native_digest
from scale_portfolio_paths import DRAWS, NAMES, OUT, PILOT, RAW, checked, cutoff, digest, pin, read, save

BLOCK=20
WORKERS=12


class MeteredSession(pilot.Session):
    capture_s=0.

    def capture(self,root,public):
        started=perf_counter()
        super().capture(root,public)
        if self.capture_s==0.:
            self.capture_s=perf_counter()-started

    def play(self,job,name,engine="conditional"):
        started=perf_counter()
        load=name not in self.policies
        w,menus,timing=super().play(job,name,engine)
        if load:
            timing["load_s"]=max(0.,perf_counter()-started-timing["play_s"])
        if "paired_sample" in job:
            timing["capture_s"]=self.capture_s
            self.capture_s=0.
            timing["native_restore_s"]=w["restore_us"]/1e6
            chances=longest=streak=0
            for menu in w["search_log"]:
                if ("chosen" not in menu or not any(
                    o["end"].get("terminal") and o["end"]["hp"]>0 for o in menu["options"])):
                    streak=0
                    continue
                chances+=1
                if menu["options"][menu["chosen"]]["end"].get("terminal"):
                    streak=0
                else:
                    streak+=1
                    longest=max(longest,streak)
            timing["terminal_chances"]=chances
            timing["terminal_longest"]=longest
        return w,menus,timing


def start():
    pilot.RAW=RAW
    pilot.BLOCK=BLOCK
    pilot.LIVE=MeteredSession(read(OUT/"policy-plan.json"))
    Finalize(None,pilot.LIVE.close,exitpriority=20)


def execute(task):
    stage,root,name,fold,first,public=task
    pilot.RAW=RAW if stage=="formal" else RAW/"calibration"
    return pilot.execute((root,name,fold,first,public))


def freeze():
    original=PILOT/"policy-plan.json"
    plan=read(original)
    for ref in (plan["reference"],plan["conditional"],plan["proof"],plan["actor"],plan["historical_matrix"],
                *(s["weight"] for s in plan["policies"].values())):
        checked(ref)
    assert tuple(plan["names"])==NAMES and plan["historical_global"]=="TEMP-2C-B-16384"
    historic=plan["historical_entrances"]
    plan["historical_entrances"]=[next(r for r in historic if r["entry"]["job"]["room"]==room) for room in ("Elite","Boss")]
    plan["pilot_plan_sha"]=digest(read(original))
    plan["workers"],plan["block"],plan["draws"]=WORKERS,BLOCK,DRAWS
    path=OUT/"policy-plan.json"
    if path.exists():
        assert read(path)==plan
    else:
        save(path,plan)
    return plan


def tasks_for(stage,root,public,draws):
    order=sorted(NAMES,key=lambda n:digest(["p2b-run-order",root["id"],n]))
    return [(stage,root,name,fold,lo,public) for lo in range(0,draws,BLOCK)
            for fold in ("A","B") for name in order]


def calibrate(pool):
    # Warm and measure only previously opened 2A roots, using exactly their prior keys.
    roots=read(PILOT/"root-plan.json")["roots"]
    public=read(PILOT/"public-gate.json")["roots"]
    sample=[r for r in roots if r["room"]!="Ordinary" and r["id"]==next(
            x["id"] for x in roots if x["encounter"]==r["encounter"])]
    assert len(sample)==12
    sample.sort(key=lambda r:digest(["p2b-calibration",r["id"]]))
    pilot_ref=read(PILOT/"condition-index.json")
    historic_rate=7680/pilot_ref["elapsed"]
    # Use 20 keys per model and fold. The first pair of roots is excluded from the warm estimate.
    rows=[]
    for i in range(0,len(sample),4):
        bunch=sample[i:i+4]
        tasks=[q for r in bunch for q in tasks_for("calibration",r,public[r["id"]],BLOCK)]
        t=perf_counter()
        results=list(pool.map(execute,tasks,chunksize=1))
        elapsed=perf_counter()-t
        counts=Counter()
        for ref, count in results:
            counts.update(count)
        assert sum(counts.values())==len(bunch)*len(NAMES)*2*BLOCK
        assert not any(status.startswith("unverified") and n for status,n in counts.items()),counts
        rows.append(dict(roots=[r["id"] for r in bunch],routes=sum(counts.values()),wall_s=elapsed,
                         files=[ref for ref,_ in results]))
        print("calibration",i+len(bunch),sum(counts.values()),f"{elapsed:.2f}s",flush=True)
    number=sum(r["routes"] for r in rows[1:])
    elapsed=sum(r["wall_s"] for r in rows[1:])
    # 0.97 allows modest timing or menu-mix drift; use warmed, verified route throughput.
    rate=.97*number/elapsed
    budget=max(0.,cutoff("production")-time()-35.)
    target=120 if rate*budget>=120*len(NAMES)*2*DRAWS else 96
    save(OUT/"capacity.json",dict(calibration=rows,rate=rate,warm_routes_per_s=number/elapsed,
         prior_pilot_total_wall_s=pilot_ref["elapsed"],prior_conservative_hard_rate=historic_rate,
         usable_seconds=budget,target=target,criterion="0.97 times warmed prior-root rate times remaining seconds less 35",
         estimated_routes=rate*budget,selected_at_epoch=time()))
    return target


def run():
    plan=freeze()
    options=read(OUT/"root-options.json")
    ordered=options["roots"]
    assert len(ordered)==120 and len(set(x["seed"] for x in ordered))==120
    # Gate pins hardware and model scoring against history, then perturbs two fresh public entrances.
    pilot.RAW,pilot.OUT=RAW,OUT
    reserved={key for root in ordered for keys in root["conditions"].values() for key in keys}
    gate=[]
    for root in ordered:
        keys={a:[int(digest(["p2b-public-gate-v1",root["id"],a])[:16],16)&((1<<63)-1)] for a in ("A","B")}
        assert all(z[0] not in reserved for z in keys.values())
        gate.append(dict(root,conditions=keys))
    public=pilot.parity(plan,gate)
    assert all(q["board"]["round"]==1 and q["board"]["phase"]=="PlayerPlayPhase" for q in public.values())
    print("historical scoring and fresh public entrance gates passed",flush=True)
    with ProcessPoolExecutor(WORKERS,initializer=start) as pool:
        if (OUT/"capacity.json").exists():
            target=read(OUT/"capacity.json")["target"]
        else:
            target=calibrate(pool)
        picked=ordered[:target]
        root_plan=dict(roots=picked,draws=DRAWS,counts=Counter(x["room"] for x in picked),options_sha=digest(options),
                       target=target,capacity_sha=digest(read(OUT/"capacity.json")))
        path=OUT/"root-plan.json"
        if path.exists():
            assert root_plan==read(path)
        else:
            save(path,root_plan)
        print("frozen formal design",target,"roots",flush=True)
        files=[]
        total=Counter()
        stopped={}
        bad={n:set() for n in NAMES}
        finished=[]
        t=perf_counter()
        for r in picked:
            if time()+35>=cutoff("production"):
                break
            active=[q for q in tasks_for("formal",r,public[r["id"]],DRAWS) if q[2] not in stopped]
            for task,(ref,count) in zip(active,pool.map(execute,active,chunksize=1),strict=True):
                files.append(ref)
                total.update(count)
                name=task[2]
                if count["unverified:Truncated"] or count["unverified:Unresolved"]:
                    bad[name].add(r["id"])
                    if len(bad[name])>=2:
                        stopped[name]=sorted(bad[name])
            finished.append(r["id"])
            wall=perf_counter()-t
            save(OUT/"condition-index.json",dict(totals=total,files=files,attempted_roots=finished,
                 target=target,elapsed=wall,termination_stops=stopped))
            print(len(finished),target,sum(total.values()),sum(n for s,n in total.items() if s.startswith("unverified")),
                  f"{sum(total.values())/wall:.2f}/s",flush=True)


if __name__=="__main__":
    run()

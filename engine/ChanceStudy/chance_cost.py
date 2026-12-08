"""Extend the cost-only deterministic calibration without reading independent outcomes."""
from argparse import ArgumentParser
from statistics import fmean

from chance_analyze import clustered
from chance_design import room
from chance_online import evaluate, results
from chance_paths import OUT, open_pin, read, save, sha

EXTRA=(384,512,768,1024,1536,2048)


def calibrate(lanes):
    first=read(OUT/"online-cost.json")
    prior=read(OUT/"online-lock.json")
    gate=read(OUT/"online-gate.json")
    assert gate["passed"] and prior["gate"]==sha(OUT/"online-gate.json")
    assert not (OUT/"online-analysis.json").exists()
    entries=[read(open_pin(r))["entry"] for r in first["fights"]]
    arms=[("O96",96),("CHANCE",96),("O320",320)]+[(f"O{x}",x) for x in EXTRA]
    measurements,refs,wall=evaluate(entries,prior["config"],arms,lanes,"extended-cost-pilot")
    report=results(measurements,[k for k,_ in arms])
    payload=dict(receipts=refs,summary=report,wall_s=wall,prior=sha(OUT/"online-lock.json"))
    save(OUT/"extended-cost-pilot.json",payload)
    if report["verified_pairs"]<12:
        return
    stats=report["summary"]
    target=stats["CHANCE"]["all"]["wall_s"]
    available=[(k,v,stats[k]["all"]["wall_s"]/target) for k,v in arms if k!="CHANCE"]
    arm,steps,ratio=min(available,key=lambda t:abs(t[2]-1))
    save(OUT/"extended-cost-lock.json",dict(arm=arm,steps=steps,ratio=ratio,
         source=sha(OUT/"extended-cost-pilot.json"),choose="closest paired total wall time, cost pilot only",
         plan_identity="exact same prospective main natural fight entrances", config=prior["config"]))


def main(lanes):
    lock=read(OUT/"extended-cost-lock.json")
    original=read(OUT/"online-lock.json")
    if lock["steps"]==original["budget"]:
        return
    data=read(OUT/"online-plan.json.gz")
    entries=data["entries"]
    key="Extended-"+lock["arm"]
    records,refs,wall=evaluate(entries,lock["config"],[("O96",96),(key,lock["steps"])],lanes,"extended-cost-main")
    pairs=[r for r in records if "error" not in r and all(a["verified"] for a in r["values"].values())]
    strata={}
    for group in ("all","Ordinary","Elite","Boss"):
        rows=[r for r in pairs if group=="all" or room(r["entry"]["job"])==group]
        bids=[(r["entry"]["job"]["seed"],r["values"]["O96"],r["values"][key]) for r in rows]
        strata[group]=dict(n=len(rows),gain=clustered([(seed,b["hp"]-a["hp"]) for seed,a,b in bids]),
                           rescue=sum(b["win"] and not a["win"] for _,a,b in bids),
                           added=sum(a["win"] and not b["win"] for _,a,b in bids),
                           potions=sum(b["potions"]-a["potions"] for _,a,b in bids),
                           wall_s=sum(b["wall_s"] for _,_,b in bids),base_s=sum(a["wall_s"] for _,a,_ in bids),
                           search=sum(b["search"] for _,_,b in bids),actor=sum(b["actual_actor"] for _,_,b in bids),
                           menus=sum(b["menus"] for _,_,b in bids))
    save(OUT/"extended-cost.json",dict(arm=key,fights=refs,attempted=len(records),passed=len(pairs),summary=strata,
         wall_s=wall,errors=[r for r in records if "error" in r or any(not a["verified"] for a in r["values"].values())]))


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("phase",choices=("pilot","main"))
    cli.add_argument("--lanes",type=int,default=4)
    args=cli.parse_args()
    (calibrate if args.phase=="pilot" else main)(args.lanes)

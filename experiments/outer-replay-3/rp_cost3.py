"""Cost breakdown. Embedded inference and proof times are subsets, never added to Job CPU."""
from collections import Counter,defaultdict
from pathlib import Path


def report(out,read,tasks):
    by_job=defaultdict(Counter)
    for job in tasks:
        d=by_job[job["module"]+" "+" ".join(job["args"])]
        d.update(calls=1,cpu=job["cpu"],elapsed=job["stop"]-job["start"],failed=int(job["exit"]!=0))
    stages=defaultdict(Counter)
    by_panel={}
    for panel in ("pilotA","neighbors","main"):
        report=read(out/panel/"report.json")
        bill=Counter()
        for arm,t in report["groups"].items():
            expense=t["costs"]
            bill["owner_cpu"]+=expense["spent"]
            bill["assay_cpu"]+=expense["assay"]
            bill["tree_cpu"]+=expense["tree"]
            bill["overrun"]+=expense["surplus"]
            stages[panel+"/owner-"+arm].update(t["proof"])
        by_panel[panel]=bill
    for p in sorted((out/"chains").glob("*.json.gz")):
        batch=read(p)
        group=p.name.split(".")[0]
        panel=next(k for k in by_panel if k in group)
        for mode,owners in batch["folds"].items():
            key=panel+"/"+mode
            q=batch["audit"]["proof"][mode+".json.gz"]
            stages[key].update(q)
            total=q.get("proof_cpu",0)+q.get("run_cpu",0)
            by_panel[panel][mode+"_run_plus_proof"]+=total
            field="blind_run_plus_proof" if mode in ("qualify","screen","confirm") else "diagnostic_run_plus_proof"
            by_panel[panel][field]+=total
            for label,items in owners.items():
                for v in items.values():
                    cost=sum(t["cpu"] for t in v["rows"])
                    arm=v["entry"]["owner"]
                    by_panel[panel][arm+"_"+field]+=cost
    counts=Counter()
    for totals in stages.values():
        counts.update(totals)
    return dict(tasks=dict(by_job),panels=by_panel,proof=stages,counts=counts,
        note="Counters cover all archive attempts and their diagnostic chains incl repeated prefixes. "
             "Cold replication and controls have separate source records. Job CPU includes these and process overhead.")


def write_costs(out,read,tasks,write):
    value=report(out,read,tasks)
    write("costs.json",value)

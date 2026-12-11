"""Compare qualified capacity jobs against their simultaneous O96 arms."""
from argparse import ArgumentParser
from runpy import run_path
from statistics import fmean

from tp8_build import HERE, ROOT, open_pin, read, save
from tp8_results import read_battles


def run_details(name):
    summary,labels=read_battles(name)
    roster=read(open_pin(summary["panel"]))
    frozen={r["id"]:r for r in read(open_pin(roster["previous"]))["labels"]}
    for item in labels.values():
        if summary["arm"]=="o96" or (item["act"],item["tier"])!=(2,"N"):
            assert item["full_proof"]==frozen[item["id"]]["full_proof"], (name,item["id"])
    measure=run_path(str(HERE.with_name("throughput-4")/"metrics.py"))["one"](ROOT/name)
    phase=measure["phases"][0]
    summary.update(role_ms={k:fmean(row[k] for row in labels.values())/1e6
                            for k in ("collector_ns","host_ns","proof_ns","writer_ns")},
        proof_wall_ms=fmean(r["proof_wall"] for r in labels.values())/1e6,
        fixed_probes=[dict(position=r["position"],wall_s=(r["end"]-r["start"])/1e9,
            collector_ms=fmean(x["collector"][0] for x in r["native"])/1e6) for r in measure["probes"]],
        stable_sliding=measure["rolling"], aligned_minutes=measure["full_minutes"],
        affinity_windows=[dict(seconds=w["s"],completed=w["counts"]["end"],busy=w["core_busy"],parked=w["parked_samples"])
                          for w in phase["windows"]],publication=measure.get("publication"))
    return summary,labels


def compare(pairs):
    runs={}
    for a,b in pairs:
        for name in (a,b):
            if name not in runs:
                runs[name]=run_details(name)
    seen={}
    for name,(stats,labels) in runs.items():
        key=stats["panel"]["sha256"],stats["arm"]
        proofs={ident:r["full_proof"] for ident,r in labels.items()}
        assert seen.setdefault(key,proofs)==proofs,name
    summaries={}
    for a,b in pairs:
        x,left=runs[a]
        y,right=runs[b]
        assert x["panel"]==y["panel"] and left.keys()==right.keys() and x["arm"]=="o96"
        comparisons=dict(warm_ratio=y["warm_rate"]/x["warm_rate"],job_ratio=y["job_rate"]/x["job_rate"],
            warm_cpu_ms_delta=(y["warm_cpu_s"]-x["warm_cpu_s"])*1000/x["n"],
            job_cpu_ms_delta=(y["job_cpu_s"]-x["job_cpu_s"])*1000/x["n"])
        survivors=[(left[i],right[i]) for i in left if left[i]["win"] and right[i]["win"]]
        def cost(r):
            return sum(r[k] for k in ("collector_ns","host_ns","proof_ns","writer_ns"))/1e6
        comparisons.update(deaths=[sum(not r["win"] for r in d.values()) for d in (left,right)],
            both_survive=len(survivors),survivor_cpu_ms_delta=fmean(cost(new)-cost(old) for old,new in survivors),
            mean_actions=[fmean(r["actions"] for r in d.values()) for d in (left,right)])
        summaries[a+"/"+b]=comparisons
        print(a,b,comparisons, "minimum 120 seconds",y["complete_120s"][:1],flush=True)
    return dict(jobs={name:value[0] for name,value in runs.items()},pairs=summaries)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name")
    cli.add_argument("--pair",nargs=2,action="append",required=True)
    args=cli.parse_args()
    assert all(s.isascii() and s.replace("-", "").isalnum() for s in (args.name,*(name for pair in args.pair for name in pair)))
    save(ROOT/(args.name+".json"),compare(args.pair))

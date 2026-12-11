"""Summarize published Job phases with the existing fixed-window metrics."""
from runpy import run_path
from statistics import median
from run import HERE, PREVIOUS, ROOT, read, save

upstream=run_path(str(HERE.with_name("throughput-4")/"metrics.py"))
measure=upstream["one"]


def main():
    results={}
    for folder in sorted(ROOT.iterdir()):
        if not (folder/"launch.json").is_file() or not (folder/"result.json").is_file():
            continue
        row=measure(folder)
        results[folder.name]=row
        phase=row["phases"][0]
        stats=phase["stages"]["cpu_cycles"]
        cores=[w["core_busy"] for w in phase["windows"] if w["core_busy"]]
        n=phase["complete"]
        print(folder.name,n,round(phase["rate"],2),round(row["job_rate"],2),round(phase["cpu_per_battle"]*1000,1),
              {k:round(v["cpu_s"]*1000/n,1) for k,v in stats.items()},
              round(row.get("pool",{}).get("process_cpu_ns",0)/n/1e6,1),
              {k:round(median(x[k] for x in cores),2) for k in cores[0]} if cores else {},
              row["minimum_120s"],flush=True)
    assert results
    save(ROOT/"metrics.json",results)
    pairs={}
    archived=read(PREVIOUS/"final-metrics.json")["capacity-a"]
    for name, base, pool in (("capacity","capacity-a","capacity-p"),("reverse","reverse-a","reverse-p")):
        if base not in results or pool not in results:
            continue
        a,p=results[base],results[pool]
        assert a["panel_pin"]==p["panel_pin"] and a["included_case_ids"]==p["included_case_ids"]
        assert a["panel_pin"]==archived["panel_pin"]
        old_ids=set(archived["included_case_ids"])
        matched=set(a["included_case_ids"])
        assert matched==old_ids if name=="capacity" else matched < old_ids
        ap,pp=(row["phases"][0] for row in (a,p))
        assert ap["stages"]["short"]==pp["stages"]["short"]
        pairs[name]=dict(cases=a["completed"],warm_ratio=pp["rate"]/ap["rate"],job_ratio=p["job_rate"]/a["job_rate"])
    if pairs:
        save(ROOT/"pairs.json",pairs)
        ordered=sorted((row for key,row in results.items() if not key.startswith("probe")),key=lambda row:row["phases"][0]["start"])
        phases=[dict(row["phases"][0],mode="A" if row["native_mode"]=="baseline" else "S") for row in ordered]
        probes=[dict(probe,phase=i) for i,row in enumerate(ordered) for probe in row["probes"]]
        topology=read(ROOT/ordered[0]["name"]/"environment.json")["topology"]
        upstream["figures"](dict(phases=phases,probes=probes),"capacity",topology,ROOT,study="THROUGHPUT-4.1",
                            series_labels={"A":"EK+S+D","S":"原生池+S+D"})


if __name__=="__main__":
    main()

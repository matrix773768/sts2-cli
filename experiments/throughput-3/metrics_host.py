"""Summarize FULL, host profiling, and actual publication from each completed Job."""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter
from pathlib import Path
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("throughput-1.1")))
from stability_entry import ASSET, read, save
from summarize import figures, load_rows, q

ROOT=ASSET/"experiment-logs/throughput-3"
measure=run_path(str(HERE.with_name("throughput-2")/"metrics.py"))["run"]
NS=10**9


def one(folder):
    result=measure(folder)
    rows=load_rows(folder)[0]
    phase=read(folder/"result.json")["phases"][0]
    cutoff=min(lane["end"] for lane in phase["lanes"])
    published=sorted(row["end"] for row in rows)
    warm=[(bisect_left(published,t+60*NS)-bisect_left(published,t))/60
          for t in range(phase["start"]+60*NS,cutoff-60*NS+1,10*NS)]
    result["steady_60s_sliding"]=dict(starts=len(warm),step_s=10,quantiles=q(warm))
    cpu,wall,ops=Counter(),Counter(),Counter()
    profilings=[]
    writes=[]
    for row in rows:
        if "host_profile" in row:
            profile=row["host_profile"]
            cpu.update(profile["cpu"])
            wall.update(profile["wall"])
            ops.update(profile["ops"])
            profilings.append(profile["thread_total_ns"])
        if "writer" in row:
            writes.append(row["writer"])
    if profilings:
        journal=Counter()
        for lane in phase["lanes"]:
            journal.update(lane.get("publication_profile",{}))
        result["profile"]=dict(cases=len(profilings),cpu_ns=dict(cpu),wall_ns=dict(wall),ops=dict(ops),
                                total_thread_ns=sum(profilings),exclusive_total_ns=sum(cpu.values()),publication_journal=dict(journal))
    if writes:
        publisher=[lane["publisher"] for lane in phase["lanes"]]
        assert sum(stat["committed"] for stat in publisher)==len(writes)==len(rows)
        assert all(s["peak_depth"]<=s["capacity"] for s in publisher)
        result["async"]=dict(capacity=publisher[0]["capacity"],committed=len(writes),
                            amp_peak_bytes=max(s["peak_bytes"] for s in publisher),
                            lane_peak_depth=max(s["peak_depth"] for s in publisher),
                            drain_max=max(s["drain_ns"] for s in publisher)/NS,
                            writer_cpu=sum(w["cpu_ns"] for w in writes)/NS,
                            queue_ms=q([w["queue_ns"]/1e6 for w in writes]),
                            publish_latency_ms=q([w["latency_ns"]/1e6 for w in writes]),
                            backpressure=sum(s["backpressure"] for s in publisher),
                            backpressure_ms=sum(s["backpressure_ns"] for s in publisher)/1e6)
    return result


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name")
    cli.add_argument("prefixes",nargs="+")
    cli.add_argument("--figure",action="store_true")
    cli.add_argument("--reference",default="A")
    args=cli.parse_args()
    assert args.name.isascii() and args.name.replace("-", "").isalnum()
    findings={}
    for folder in sorted(ROOT.iterdir()):
        if folder.name.startswith(tuple(args.prefixes)) and (folder/"result.json").is_file():
            findings[folder.name]=one(folder)
    save(ROOT/(args.name+".json"),findings)
    for name,record in findings.items():
        phase=record["phases"][0]
        cpu=phase["stages"]["cpu_cycles"]["host"]["cpu_s"]
        print(name,phase["complete"],round(phase["rate"],3),round(phase["cpu_per_battle"],4),
              round(cpu/phase["complete"],4),record.get("async",{}).get("backpressure",0),flush=True)
    if args.figure and findings:
        ordered=sorted(findings.values(),key=lambda row:row["phases"][0]["start"])
        phases=[]
        probes=[]
        for index, record in enumerate(ordered):
            series="A" if record["native_mode"]==args.reference else "S"
            phases.append(dict(record["phases"][0],mode=series))
            probes.extend(dict(probe,phase=index) for probe in record["probes"])
        topology=read(ROOT/ordered[0]["name"]/"environment.json")["topology"]
        second=next((r["native_mode"] for r in ordered if r["native_mode"]!=args.reference),"候选")
        figures(dict(phases=phases,probes=probes),args.name,topology,ROOT,study="THROUGHPUT-3",
                series_labels={"A":args.reference,"S":second})


if __name__=="__main__":
    main()

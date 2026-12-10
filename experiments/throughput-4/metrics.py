"""Produce comparable capacity statistics from the original FULL receipt clock."""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter, defaultdict
from runpy import run_path

from state import HERE, ROOT, open_pin, read, save
from summarize import figures, load_rows, q

measure = run_path(str(HERE.with_name("throughput-2")/"metrics.py"))["run"]
NS = 10**9


def one(folder):
    result_file=read(folder/"result.json")
    result = measure(folder,collector_mask=result_file.get("native_p_mask"))
    phases = result_file["phases"]
    lane_cutoff=min(lane["end"] for lane in phases[0]["lanes"])
    data = load_rows(folder)[0]
    stamps = sorted(row["end"] for row in data)
    sliding=[(bisect_left(stamps,start+60*NS)-bisect_left(stamps,start))/60
             for start in range(phases[0]["start"]+60*NS,lane_cutoff-60*NS+1,10*NS)]
    states = Counter()
    score = Counter()
    wire = Counter()
    writers = []
    by_class = defaultdict(Counter)
    for row in data:
        kind = by_class[f'{row["act"]}/{row["tier"]}']
        kind.update(count=1, native_cpu=row["collector_cpu_cycles"][0], host_cpu=row["host_cpu_cycles"][0],
                    verifier_cpu=row["verifier_cpu_cycles"][0], native_wall=row["stages"]["native"], o96_ns=row["o96_ns"])
        if "pool" in row:
            states.update({k:v for k,v in row["pool"].items() if k!="host"})
            wire.update(row["pool"]["host"])
        score.update(row.get("shared_score",{}))
        if "writer" in row:
            writers.append(row["writer"])
    if states:
        result["pool"] = dict(live=read(folder/"pool-control.json"),battle=dict(states),
                              pipe_host=dict(wire), per_case_cpu_ns=states["cpu_ns"]/len(data))
        span=[(lane["collector_begin"][0],lane["collector_end"][0])
              for lane in phases[0]["lanes"] if "collector_begin" in lane]
        if span and all(x is not None for pair in span for x in pair):
            result["pool"]["process_cpu_ns"]=max(b for _,b in span)-min(a for a,_ in span)
    if score:
        result["score"] = dict(service=read(folder/"score-service.json"),battle=dict(score))
    if writers:
        publisher=[lane["publisher"] for lane in phases[0]["lanes"]]
        assert sum(p["committed"] for p in publisher)==len(data)==len(writers)
        result["publication"] = dict(capacity=max(p["capacity"] for p in publisher),
             peak_depth=max(p["peak_depth"] for p in publisher),peak_bytes=max(p["peak_bytes"] for p in publisher),
             backpressure=sum(p["backpressure"] for p in publisher),
             max_drain_ms=max(p["drain_ns"] for p in publisher)/1e6,writer_cpu_s=sum(w["cpu_ns"] for w in writers)/NS,
             queue_ms=q([w["queue_ns"]/1e6 for w in writers]),latency_ms=q([w["latency_ns"]/1e6 for w in writers]))
    result.update(rolling=dict(starts=len(sliding),quantiles=q(sliding)),costs=dict(by_class),
                  panel_pin=result_file["panel"])
    return result


def verify_production(results):
    pairs = (("production-a-first", "production-pool-first"),
             ("production-a-last", "production-pool-last"), ("capacity-a", "capacity-pool"))
    absent = {name for pair in pairs for name in pair} - results.keys()
    if absent:
        return
    for baseline, candidate in pairs:
        left, right = results[baseline], results[candidate]
        assert left["panel_pin"] == right["panel_pin"]
        assert left["included_case_ids"] == right["included_case_ids"]
        assert left["phases"][0]["stages"]["short"] == right["phases"][0]["stages"]["short"]
    first, last, capacity = (results[name] for name in ("production-a-first", "production-a-last", "capacity-a"))
    assert first["included_case_ids"] == last["included_case_ids"] and first["panel_pin"] == capacity["panel_pin"]
    assert set(first["included_case_ids"]).isdisjoint(capacity["included_case_ids"])
    roster = read(open_pin(first["panel_pin"]))["menus"]
    def ancestry(result):
        cases = set(result["included_case_ids"])
        return {row["group"][0]["menu"]["seed"] for row in roster if any(c["id"] in cases for c in row["group"])}
    sustained, held_out = ancestry(first), ancestry(capacity)
    assert sustained.isdisjoint(held_out)
    return dict(sustained_ancestors=len(sustained), capacity_ancestors=len(held_out), overlap=0,
                same_frozen_case_ids=[list(pair) for pair in pairs])


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name")
    cli.add_argument("prefixes",nargs="+")
    cli.add_argument("--figure",action="store_true")
    args=cli.parse_args()
    assert args.name.isascii() and args.name.replace("-", "").isalnum()
    results={path.name:one(path) for path in sorted(ROOT.iterdir()) if path.name.startswith(tuple(args.prefixes))
             and (path/"result.json").is_file() and (path/"launch.json").is_file()}
    assert results
    roster = verify_production(results)
    if roster is not None:
        save(ROOT/(args.name+"-rosters.json"),roster)
    save(ROOT/(args.name+".json"),results)
    for name,row in results.items():
        ph=row["phases"][0]
        print(name,row["native_mode"],row["completed"],round(ph["rate"],3),round(row["job_rate"],3),round(ph["cpu_per_battle"],4),
              row.get("minimum_120s"),flush=True)
    if args.figure:
        ordered=sorted(results.values(),key=lambda r:r["phases"][0]["start"])
        plots=[dict(row["phases"][0],mode="A" if row["native_mode"]=="baseline" else "S") for row in ordered]
        probes=[dict(probe,phase=i) for i,row in enumerate(ordered) for probe in row["probes"]]
        topology=read(ROOT/ordered[0]["name"]/"environment.json")["topology"]
        selected=next((r["native_mode"] for r in ordered if r["native_mode"]!="baseline"), "pool")
        figures(dict(phases=plots,probes=probes),args.name,topology,ROOT,study="THROUGHPUT-4",
                series_labels={"A":"EK+S+D","S":selected})


if __name__=="__main__":
    main()

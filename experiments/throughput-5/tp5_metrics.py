"""Measure critical-path latency, stage occupancy, and fixed-mask FULL rates."""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter, defaultdict
from runpy import run_path
from statistics import mean

from tp5_config import HERE, PREVIOUS, ROOT, read, save
from summarize import load_rows, q
from bench import p

upstream=run_path(str(HERE.with_name("throughput-4")/"metrics.py"))
NS=10**9


def cuts(intervals):
    values=[v/1e6 for v in intervals]
    return dict(mean=mean(values),quantiles=q(values)) if values else None


def run(folder):
    data=upstream["one"](folder)
    phase=data["phases"][0]
    roster=read(folder/"result.json")
    rows=load_rows(folder)[0]
    stages=defaultdict(list)
    buckets=defaultdict(list)
    o96=defaultdict(Counter)
    score_profile=defaultdict(lambda:defaultdict(Counter))
    busy=Counter()
    counts=Counter()
    pipeline=Counter()
    for row in rows:
        tier=f'{row["act"]}/{row["tier"]}'
        buckets[tier].append(row)
        o96[tier].update(row.get("o96_profile",{}))
        for model,cost in row.get("score_profile",{}).items():
            score_profile[tier][model].update(cost)
        waits=row.get("unified",{})
        shared=row.get("pool",{})
        stages["collection"].append(row["collected"]-row["start"])
        stages["independent_and_queue"].append(row["verified"]-row["collected"])
        stages["publish_and_digest"].append(row["end"]-row["verified"])
        for name in ("native_queue_ns","host_request_queue_ns","host_request_service_ns","proof_admission_ns",
                     "proof_queue_ns","proof_service_ns"):
            if name in waits:
                stages[name].append(waits[name])
        if shared:
            stages["rust_wall_busy"].append(shared["run_ns"])
            stages["rust_suspended"].append(shared["wait_ns"])
        busy.update(waits.get("score_cpu_ns",{}))
        counts.update(waits.get("score_calls",{}))
        for key in ("proof_admission_ns","proof_queue_ns","proof_service_ns","host_request_service_ns"):
            pipeline[key]+=waits.get(key,0)
    data.update(stage_ms={k:cuts(v) for k,v in stages.items()},
                by_room={k:dict(cases=len(v),elapsed_ms=cuts([x["end"]-x["start"] for x in v]),
                                collection_ms=cuts([x["collected"]-x["start"] for x in v]),
                                o96=sum(x["o96_roots"] for x in v),short=sum(x["short"] for x in v),
                                profile=dict(o96[k]),score_profile={m:dict(c) for m,c in score_profile[k].items()},
                                score_cpu_ns=sum(x.get("unified",{}).get("score_cpu_ns",{}).get("JB",0) for x in v))
                         for k,v in sorted(buckets.items())},score_cpu_ns=dict(busy))
    warm_ns=phase["end"]-phase["start"]
    if "pool" in data:
        control=data["pool"]["live"]["summary"]
        data["collector_usage"]=dict(peak_live=control["max_live"],slots=control["slots"],workers=control["workers"],
             mean_host_observed_live=sum(x["collected"]-x["start"] for x in rows)/warm_ns,
             continuation_busy_fraction=data["pool"]["battle"]["cpu_ns"]/(warm_ns*control["workers"]))
    if "unified_slots" in roster:
        data["unified_lanes"]=[lane["unified"] for lane in roster["phases"][0]["lanes"]]
        data["pipeline_usage"]=dict(average_tasks={key:value/warm_ns for key,value in pipeline.items()},
                                    score_requests_per_s={key:value*NS/warm_ns for key,value in counts.items()})
    data["initial_120s_act2"]=sum(row["act"]==2 and row["end"]<phase["start"]+120*NS for row in rows) if warm_ns>=120*NS else None
    return data


def summarize(figure):
    data={path.name:run(path) for path in sorted(ROOT.iterdir())
          if (path/"result.json").is_file() and (path/"resources.json").is_file()}
    assert data
    for name,row in data.items():
        phase=row["phases"][0]
        print(name,phase["complete"],round(phase["rate"],2),round(row["job_rate"],2),
              round(phase["cpu_per_battle"],4),row["minimum_120s"],
              row.get("collector_usage",{}),row["ac_states"],flush=True)
    save(ROOT/"metrics.json",data)
    pair_names=(("production-p-first","production-u-first"),("production-p-last","production-u-last"),
                ("capacity-p","capacity-u"),("diag-p-first","diag-u12-first"),("diag-p-last","diag-u12-last"),
                ("profile-p","profile-u"))
    comparisons={}
    for before,after in pair_names:
        if before not in data or after not in data:
            continue
        a,b=data[before],data[after]
        assert a["panel_pin"]==b["panel_pin"] and a["included_case_ids"]==b["included_case_ids"]
        if before=="capacity-p":
            historical=read(PREVIOUS/"final-metrics.json")["capacity-a"]
            assert historical["included_case_ids"]==a["included_case_ids"] and historical["panel_pin"]==a["panel_pin"]
        ap,bp=(row["phases"][0] for row in (a,b))
        comparable=("short","o96_roots")
        assert all(ap["stages"][key]==bp["stages"][key] for key in comparable)
        comparisons[after]=dict(reference=before,cases=ap["complete"],power=a["ac_states"],comparison_power=b["ac_states"],
             warm_rate_ratio=bp["rate"]/ap["rate"],job_rate_ratio=b["job_rate"]/a["job_rate"],
             cpu_ratio=bp["cpu_per_battle"]/ap["cpu_per_battle"],proof_short=ap["stages"]["short"])
    if comparisons:
        save(ROOT/"paired-metrics.json",comparisons)
    if figure:
        ordered=sorted((r for name,r in data.items() if name.startswith(("production-","capacity-","long-"))),
                       key=lambda row:row["phases"][0]["start"])
        if ordered:
            phases=[dict(row["phases"][0],mode="A" if row["native_mode"]=="pool" else "S") for row in ordered]
            probes=[dict(probe,phase=i) for i,row in enumerate(ordered) for probe in row["probes"]]
            topology=read(ROOT/ordered[0]["name"]/"environment.json")["topology"]
            upstream["figures"](dict(phases=phases,probes=probes),"production",topology,ROOT,
                                study="THROUGHPUT-5",series_labels={"A":"P","S":"统一调度"})


def dynamic(arrivals,width,window):
    """Open-loop model-ready arrivals with a serial-work and ideal-batch envelope."""
    result={}
    for model in ("arrival_only","serial_work_in_batch","ideal_parallel_forward"):
        widths,waiting,completed=[],[],[]
        active=0
        position=0
        while position<len(arrivals):
            a=arrivals[position]["ready"]
            last=min(len(arrivals)-1,position+width-1)
            next_release=a+window
            if last-position+1==width:
                next_release=min(next_release,arrivals[last]["ready"])
            start=max(active,next_release)
            take=position
            while take<=last and arrivals[take]["ready"]<=start:
                take+=1
            batch=arrivals[position:take]
            assert batch
            works=[item["forward_ns"] for item in batch]
            elapsed={"arrival_only":0,"serial_work_in_batch":sum(works),"ideal_parallel_forward":max(works)}
            active=start+elapsed[model]
            for item in batch:
                waiting.append(start-item["ready"])
                completed.append(active-item["ready"])
            widths.append(take-position)
            position=take
        result[model]=dict(
            mean_width=mean(widths),distribution=dict(Counter(widths)),waiting_ms=cuts(waiting),
            completed_ms=cuts(completed),service_elapsed_s=(active-arrivals[0]["ready"])/NS)
    return result


def replay(names):
    results={}
    for name in names:
        events=defaultdict(list)
        for path in sorted((ROOT/name).glob("requests-*.jsonl")):
            with path.open("rb") as stream:
                for line in stream:
                    assert line.endswith(b"\n"),path
                    row=p.orjson.loads(line)
                    events[row["model"]].append(row)
        assert events,name
        for model,rows in events.items():
            rows.sort(key=lambda row:row["ready"])
            span=(rows[-1]["ready"]-rows[0]["ready"])/NS
            seen=defaultdict(set)
            shared=sampled=0
            for row in rows:
                for h in row.get("sampled_row_hashes") or ():
                    shared+=bool(seen[h]-{row["case"]})
                    sampled+=1
                    seen[h].add(row["case"])
            starts=[r["ready"] for r in rows]
            bursts=q([bisect_left(starts,t+1_000_000)-i for i,t in enumerate(starts)])
            trials={f"{width}/{wait}":dynamic(rows,width,int(wait*1e6))
                    for width in (8,16,32,64) for wait in (.35,1,3,5)}
            entry=dict(requests=len(rows),rate=len(rows)/span if span>0 else None,span_s=span,
                 burst_within_1ms=bursts,input_bytes=q([r["bytes"] for r in rows]),
                 candidates=q([r["candidates"] for r in rows]),forward_ms=cuts([r["forward_ns"] for r in rows]),
                 cpu_seconds_per_trace_second=sum(r["cpu_ns"] for r in rows)/(span*NS) if span>0 else None,
                 workload_by_parent=dict(Counter(r["root_kind"] for r in rows)),input_rows_sampled=sampled,
                 prior_rows_in_other_battles=shared,trials=trials)
            results.setdefault(name,{})[model]=entry
            print(name,model,len(rows),round(entry["rate"] or 0,1),
                  [round(trials[f"16/{wait}"]["ideal_parallel_forward"]["mean_width"],2) for wait in (.35,1,3,5)],flush=True)
    save(ROOT/"request-replay.json",results)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--replay",nargs="+")
    cli.add_argument("--figure",action="store_true")
    args=cli.parse_args()
    if args.replay:
        replay(args.replay)
    else:
        summarize(args.figure)

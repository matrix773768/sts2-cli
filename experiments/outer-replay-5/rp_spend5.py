"""Summarize finalized Job receipts only. No extrapolation from child CPU into this total."""
from rp_tables5 import *
from datetime import datetime
from itertools import pairwise


def group(module,args):
    suffix=module.removeprefix("rp_").removesuffix("5")
    if suffix in ("watch","meter"):
        return "guard"
    if suffix in ("scan","water","links","copies","cache","prelim","classify","catalog","map","store","storage",
                  "tree","sparse","morecopies","gaps","locate"):
        return "storage"
    if suffix in ("expand","folds","resume","coverage") or (suffix=="phase" and "future" in args):
        return "fresh"
    if suffix in ("grow","growth_results","forward","harvest","context","points","compare","paths","bridge","inherit"):
        return "growth"
    if suffix in ("panels","diagnostics","history","mechanism","queen","face","target","hold","policy","duel","belt"):
        return "tactical"
    if suffix in ("proof","recheck","index","limits"):
        return "audit"
    if suffix in ("batch","scores","profiles","fit","labels","pick","slices","forecast","calibration","misses","phase"):
        return "strength"
    return "engineering"


def date(t):
    return datetime.fromtimestamp(t,START.tzinfo).isoformat(timespec="seconds")


def collect_cost(strict=True):
    items=[]
    spans=[]
    power=[]
    free=[]
    peak=[]
    mem=[]
    gaps=[]
    income=Counter()
    other=[]
    for f in sorted((JOB/"tasks").iterdir()):
        jobs=list(f.glob("jobs/*.json"))
        if not jobs:
            other.append(f.name)
            continue
        file,=jobs
        v=read(file)
        mod=v["module"]
        args=v["args"]
        samples=v["samples"]
        assert v["stop"]<=DRAIN.timestamp()+1 and v["active_after"]==0
        assert all(s["power"]["ac"]==1 for s in samples)
        power.extend([s["epoch"] for s in samples])
        free.extend([s["free_bytes"] for s in samples])
        mem.extend([s["mem"]["load"] for s in samples])
        spans.append([v["start"],v["stop"]])
        peak.extend([(v["start"],v["peak_mb"]),(v["stop"],-v["peak_mb"])])
        category=group(mod,args)
        income[category]+=v["cpu"]
        larger=min((s["free_bytes"] for s in samples),default=None)
        events=[v["start"],*[s["epoch"] for s in samples],v["stop"]]
        gap=max(b-a for a,b in pairwise(events))
        gaps.append(gap)
        log=f/v["log"]
        stamp=pin(file)
        items.append(dict(task=f.name,group=category,module=mod,args=" ".join(args),cpu=v["cpu"],wall=v["stop"]-v["start"],
               start=date(v["start"]),end=date(v["stop"]),peak_mb=v["peak_mb"],samples=len(samples),largest_gap=gap,free_min=larger,
               exit=v["exit"],forced=v["forced"],final=v["active_after"],before=v["active_before_drain"],
               deadline=v["deadline_fired"],filename=file.name,sha256=stamp["sha256"],job_size=stamp["bytes"],
               log_sha256=sha(log),code_sha256=sha(f/"code.json") if (f/"code.json").exists() else None,
               launch_source=read(f/"code.json").get(mod+".py") if (f/"code.json").exists() else None))
    if strict:
        assert not other,other
    gauges=[]
    for path in sorted((JOB/"meters").glob("*.jsonl")):
        with path.open("rb") as f:
            gauges.extend(orjson.loads(l) for l in f if l.endswith(b"\n"))
    gauges.sort(key=lambda t:t["epoch"])
    assert all(t["ac"] for t in gauges)
    rise=[(v["logical"]-u["logical"])/(v["epoch"]-u["epoch"]) for u,v in pairwise(gauges) if v["epoch"]-u["epoch"]>5]
    free.extend([t["free"] for t in gauges])
    power.extend(t["epoch"] for t in gauges)
    peak_upper=sim=0.
    for t,change in sorted(peak):
        sim+=change
        peak_upper=max(peak_upper,sim)
    used=0
    last=START.timestamp()
    for a,b in sorted(spans):
        used+=max(0,b-max(a,last))
        last=max(last,b)
    report=dict(jobs=len(items),outstanding=other,cpu_s=sum(income.values()),hours=sum(income.values())/3600,
             job_cpu=income,union_wall=used,began=date(min(a for a,b in spans)),drain=date(last),
             failures=[t["task"] for t in items if t["exit"]],forced=[t["task"] for t in items if t["forced"]],
             deadline=[t["task"] for t in items if t["deadline"]],max_job_peak_mb=max(t["peak_mb"] for t in items),
             overlapping_peak_bound_mb=peak_upper,peak_system_load=max(mem),ac_checks=len(power),
             ac_first=date(min(power)),ac_last=date(max(power)),ac_gap=max(b-a for a,b in pairwise(sorted(power))),
             job_gap=max(gaps),gauge_gap=max(b["epoch"]-a["epoch"] for a,b in pairwise(gauges)),
             gauge_count=len(gauges),peak_written=max(t["logical"] for t in gauges),
             last_meter=gauges[-1]["logical"],peak_allocation_bound=max(t["logical"]+4096*t["files"] for t in gauges),
             volume_min=min(free),max_net_per_s=max(rise),volume_start=read(JOB/"limits.json")["first_free"],
             gpu="none",active_after=max(t["final"] for t in items))
    return items,report


if __name__=="__main__":
    strict=sys.argv[1:]==["sealed"]
    jobs,summary=collect_cost(strict)
    if strict:
        table("cost/jobs",jobs)
        small("cost/resources.json",summary)
    print(summary)

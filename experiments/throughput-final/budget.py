"""Reconcile the four original 5,760-task Jobs and evaluate common-supply ceilings."""
from collections import Counter, defaultdict
from statistics import fmean
from common import Archive, ASSET, HERE, TP8, write


def budget():
    archive = Archive()
    perf = archive.get(TP8/"capacity-mixed-performance.json")["jobs"]
    audit = archive.get(TP8/"capacity-mixed-validation.json")
    runs = {}
    for name, old in perf.items():
        record = audit["records"][name]
        status = archive.get(ASSET/record["job"]["path"])
        summary = archive.get(ASSET/record["result"]["path"])
        labels = archive.get(ASSET/record["manifest"]["path"])["rows"]
        n = len(labels)
        phase, = summary["phases"]
        assert status["active_after"]==0 and status["exit"]==0
        assert n==len({r["id"] for r in labels})==old["n"]==phase["completed"]==5760
        roles = dict(collector=fmean(r["collector_ns"] for r in labels)/1e6,
                     online_and_proof_host=fmean(r["host_ns"]-r["writer_ns"] for r in labels)/1e6,
                     verifier=fmean(r["proof_ns"] for r in labels)/1e6,
                     writer=fmean(r["writer_ns"] for r in labels)/1e6)
        warm_ms=phase["cpu_s"]*1000/n
        supply=phase["cpu_s"]/(phase["wall_ns"]/1e9)
        roles["other_and_meter_difference"] = warm_ms-sum(roles.values())
        assert abs(warm_ms*old["warm_rate"]/1000-supply)<1e-6
        job_ms=status["cpu"]*1000/n
        rooms=defaultdict(list)
        for r in labels:
            rooms[f"{r['act']}/{r['tier']}"].append(r)
        by_room={}
        for room,rows in rooms.items():
            by_room[room]=dict(n=len(rows),cpu_ms={k:fmean(r[k] for r in rows)/1e6 for k in
                ("collector_ns","host_ns","proof_ns","writer_ns")},work={k:sum(r["metrics"].get(k,0) for r in rows)
                for k in ("roots","transitions","endpoints","b_samples","c_samples","b_transitions","c_transitions")},
                actions=sum(r["actions"] for r in rows),gzip_bytes=sum(r["file"]["bytes"] for r in rows))
        io=archive.get(TP8/name/"job-io.json")
        runs[name]=dict(n=n,arm=old["arm"],roles_ms=roles,warm_ms=warm_ms,job_ms=job_ms,
            cold_and_drain_ms_per_battle=job_ms-warm_ms,supply=supply,available_ms_at_100=supply*10,
            job_rate=old["job_rate"],warm_rate=old["warm_rate"],low120=old["complete_120s"][0],
            extra_wall_s=old["job_s"]-old["warm_s"],tail_s=old["tail_s"],peak_mib=status["peak_mb"],
            backpressure=old["publication"]["backpressure"],job_io=io,room=by_room,
            demand_at_100=warm_ms/10,necessary_fraction_removed=1-supply*10/warm_ms)
    meters=archive.get(TP8/"fixed-o96/tp8-validated.json.gz")["rows"]
    counts=Counter()
    for r in meters:
        counts.update(r["counters"])
    fixed={k:v/len(meters)/(1e6 if k.endswith("_ns") else 1) for k,v in counts.items()}
    jobs=list(runs.values())
    scenarios={}
    for arm in ("o96","o64"):
        pair=[r for r in jobs if r["arm"]==arm]
        # Each hypothetical multiplier applies only to a disjoint role of the same Job.
        # The combined host group here includes its writer. No bandwidth increase.
        rows=[]
        for r in pair:
            c,h,v,w,q=r["roles_ms"].values()
            scenarios_for_run={}
            for name,cost in dict(as_built=c+h+v+w+q, free_collector=h+v+w+q, free_host=c+v+q,
                     free_verifier=c+h+w+q, free_writer=c+h+v+q,
                     collector_host_2x=c/2+h/2+v+w+q,collector_host_3x=c/3+h/3+v+w+q,
                     collector_host_4x=c/4+h/4+v+w+q).items():
                scenarios_for_run[name]=dict(cpu_ms=cost, modeled_warm_rate=r["supply"]*1000/cost)
            scenarios_for_run["required_joint_speedup"]=(c+h)/(10*r["supply"]-v-w-q)
            rows.append(scenarios_for_run)
        scenarios[arm]=rows
    return dict(capacity=runs,scenarios=scenarios,fixed_144_meter_means=fixed,
        additional_old_reader=dict(n=sum(r["n"] for r in jobs),worker_cpu_s=audit["cpu_s"],wall_s=audit["wall_s"],
            ms_per_fight=audit["cpu_s"]*1000/sum(r["n"] for r in jobs)),
        sources=list(archive.checked.values()))


if __name__=="__main__":
    write(HERE/"budget.json",budget())

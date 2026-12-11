"""Seal and verify the local evidence inventory after all active production exits."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
import orjson

from rl_backend import ASSET, HERE, JOB, POLICY, open_pin, pin, read


def main():
    import sys
    sys.path.insert(0,str(HERE))
    from analyze import write
    refs=[]
    stats=Counter()
    lock_files=0
    job_rows=[]
    tech=[]
    peak_bytes=0
    min_free=None
    peak_mb=cpu=0.
    for file in sorted(JOB.rglob("*")):
        if not file.is_file():
            continue
        assert not file.name.endswith(".writing"),file
        section=file.relative_to(JOB).parts[0]
        stats[section]+=file.stat().st_size
        # Windows denies reads of the byte held by the active postrun lock.
        # Control locks count toward disk usage and contain no study evidence.
        if section=="locks":
            lock_files+=1
            continue
        refs.append(pin(file))
        if file.name.endswith(".receipt.json"):
            record=read(file)
            assert record["full"] and open_pin(record["file"]).is_file()
            if not record["resolved"]:
                tech.append(dict(seed=record["seed"],block=record["spec"]["block"],status=record["status"]))
        if file.parent.name=="jobs" and file.suffix==".json":
            j=read(file)
            assert j["active_after"]==0, file
            cpu+=j["cpu"]
            peak_mb=max(peak_mb,j["peak_mb"])
            for s in j["samples"]:
                free=s["free_bytes"]
                min_free=free if min_free is None else min(free,min_free)
                peak_bytes=max(peak_bytes,s["tree_bytes"])
            job_rows.append(dict(pid=j["pid"],block=j["args"][-1],exit=j["exit"],active_after=j["active_after"],
                    start=j["start"],stop=j["stop"],peak_mb=j["peak_mb"],cpu=j["cpu"]))
    index=HERE/"external-index.json.gz"
    write(index,refs)
    stable=sum(stats.values())
    host=[orjson.loads(line) for line in (JOB/"host.jsonl").read_bytes().splitlines()]
    peak_bytes=max(peak_bytes,max(r["bytes"] for r in host))
    min_free=min(min_free,min(r["free"] for r in host))
    assert max(peak_bytes,stable)<10_000_000_000
    checkpoints={f.stem:read(f) for f in (JOB/"checkpoints").glob("*.json")}
    identity=read(POLICY)
    for ref in (identity["engine"],identity["jb"],identity["b40"],*identity["outside"].values()):
        open_pin(ref)
    for name,record in checkpoints.items():
        open_pin(record["checkpoint"])
        open_pin(record["parent"])
    for name in ("production-freeze","start","backend","acceptance","action-witness","input-witness","resume-witness","selected","extension-decision"):
        if (JOB/(name+".json")).is_file():
            write(HERE/(name+".json"),read(JOB/(name+".json")))
    write(HERE/"boss-witness.json",read(JOB/"terminal-witness/result.json"))
    write(HERE/"reward-witness.json.gz",read(JOB/"reward-witness.json.gz"))
    write(HERE/"checkpoints.json",checkpoints)
    panels={}
    for folder in (JOB/"panels").iterdir():
        if not folder.is_dir():
            continue
        plan=read(folder/"plan.json")
        result=read(folder/"result.json")
        assert result["n"]==len(plan["seeds"]) and result["full"]==result["n"]
        panels[folder.name]=dict(assigned=result["n"],full=result["full"],resolved=result["resolved"],
            first=plan["seeds"][0],last=plan["seeds"][-1],model=plan["spec"]["checkpoint"],
            wall_s=result["wall_s"],proof_s=result["proof_s"],bytes=result["bytes"])
    write(HERE/"panels.json",panels)
    start=datetime.fromisoformat(read(JOB/"start.json")["start"])
    write(HERE/"archive.json",dict(job=JOB.name,root=JOB.relative_to(ASSET).as_posix(),base=read(JOB/"start.json")["base"],
        start=start.isoformat(),sealed=datetime.now(start.tzinfo).isoformat(),elapsed_s=datetime.now().timestamp()-start.timestamp(),
        bytes=stable,bytes_by_directory=stats,measured_peak_bytes=max(peak_bytes,stable),lowest_c_free=min_free,
        c_volume_high_water_delta=read(JOB/"start.json")["free_bytes"]-min_free,
        job_cpu_s=cpu,max_job_mb=peak_mb,resource_scope="supervised natural jobs; build, PPO and analysis outside Job CPU sum",
        fit_cpu_measured_s=sum(v.get("process_cpu_s",0) for v in checkpoints.values()),
        fit_cpu_coverage=[n for n,v in checkpoints.items() if "process_cpu_s" in v],
        host_samples=len(host),host_ac_values=sorted({(r["power"] or {}).get("ac",-1) for r in host}),
        files=len(refs),excluded_control_locks=lock_files,index_sha256=sha256(index.read_bytes()).hexdigest(),policy_sha256=sha256(POLICY.read_bytes()).hexdigest(),
        physical_full=sum(v["full"] for v in panels.values()),effective_full=sum(v["resolved"] for v in panels.values()),
        technical=tech,jobs=job_rows,
        retained="archives, optimizer states, build and failure witnesses; worker temporary directories released"))
    assert read(HERE/"archive.json")["policy_sha256"]==read(JOB/"start.json")["policy"]
    import runpy
    runpy.run_path(str(HERE/"verify_lineage.py"),run_name="__main__")
    runpy.run_path(str(HERE/"resource_report.py"),run_name="__main__")
    runpy.run_path(str(HERE/"overview.py"),run_name="__main__")


if __name__=="__main__":
    main()

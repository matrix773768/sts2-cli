"""Check final lineage and resources after all native panels finish."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
import time
import orjson

from orl_job import JOB, HERE, START, END, read, pin, verify_backend, ASSET
from orl_measure import aggregate, write
from audit_run import run


def verify_series(panels,selection):
    groups = {}
    seeds = set()
    for name,entry in panels.items():
        domain = set(range(entry["first"],entry["last"]+1))
        assert len(domain)==entry["families"]
        spec = entry["spec"]
        assert spec["name"]==name
        if name.startswith("wave"):
            assert not domain & seeds
            seeds |= domain
            if name.startswith("wave2"):
                assert spec["model"]==pin(JOB/"models/camp.json")
            else:
                assert spec["model"] is None
        else:
            group = name.split("-")[0]
            if group in ("pilot4","parity"):
                group = "engineering"
            assert groups.setdefault(group,domain)==domain
            if group in ("confirm","dev"):
                arm = name.split("-",1)[1]
                if arm=="legacy":
                    assert spec["mode"]=="legacy" and spec["model"] is None
                else:
                    assert spec["model"]==pin(JOB/"models"/(arm+".json"))
                    if group=="confirm":
                        assert spec["model"]==selection["models"][arm]
                if group=="confirm":
                    assert (JOB/"panels"/name/"plan.json").stat().st_mtime >= (JOB/"selection.json").stat().st_mtime
    if "ablation" in groups:
        if "replicate" in groups:
            second = groups.pop("replicate")
            assert not second & groups["ablation"]
            assert second | groups["ablation"] == groups["confirm"]
            assert panels["replicate"]["spec"]["model"]==panels["ablation"]["spec"]["model"]
        assert groups.pop("ablation")<=groups["confirm"]
        assert read(JOB/"ablation-plan.json")["locked_at"] < (JOB/"panels/confirm-legacy/result.json").stat().st_mtime
    for domain in groups.values():
        assert not seeds & domain
        seeds |= domain
    assert len(groups["confirm"])==selection["n"] and len(groups["dev"])==384
    for model in ("joint","updated"):
        m = read(JOB/"models"/(model+".json"))
        digest = sha256()
        count = 0
        for name in m["source"]["panels"]:
            p = panels[name]
            count += p["counts"]["contrasts"]
            for seed in range(p["first"],p["last"]+1):
                ref = read(JOB/"panels"/name/f"{seed}.receipt.json")
                digest.update(bytes.fromhex(ref["file"]["sha256"]))
        assert digest.hexdigest()==m["source"]["experience_sha256"]
        assert count==sum(a["n"] for s in m["diagnostics"].values() for a in s.values())
    return dict(unique_current_seeds=len(seeds),paired_domains={k:len(s) for k,s in groups.items()})


def main():
    assert (JOB/"final-paired.json").exists()
    run()
    panels = {p.stem:read(p) for p in (JOB/"audit").glob("*.json")}
    assert set(panels)=={p.name for p in (JOB/"panels").iterdir()}
    selection = read(JOB/"selection.json")
    lineage = verify_series(panels,selection)
    stats = {}
    for name in panels:
        if name.startswith(("confirm-","dev-")) or name in ("ablation","replicate"):
            rows,summary = aggregate(name)
            assert summary["experience_sha256"]==panels[name]["digest"]
            stats[name] = summary
    write(HERE/"panels.json",panels)
    write(HERE/"capability.json",stats)
    write(HERE/"models.json",{p.stem:dict(file=pin(p),parameters=read(p)) for p in (JOB/"models").glob("*.json")})
    for name in ("start","selection","parity","second-parent","development","final-paired",
                 "ablation-plan","ablation-dose","ablation-paired","replication-plan","replication"):
        src = JOB/(name+".json")
        if src.exists():
            write(HERE/src.name,read(src))
    verify_backend()
    (JOB/"monitor.done").touch(exist_ok=True)
    time.sleep(5)
    host = [orjson.loads(line) for line in (JOB/"host.jsonl").read_bytes().splitlines()]
    jobs = []
    for job in sorted((JOB/"panels").glob("*/jobs/*.json")):
        row = read(job)
        assert row["active_after"]==0
        jobs.append({k:row[k] for k in ("start","stop","exit","forced","pid","cpu","peak_mb","active_after","args")})
    size = 0
    index = []
    for path in sorted(JOB.rglob("*")):
        if not path.is_file():
            continue
        assert path.suffix not in (".writing",".partial")
        size += path.stat().st_size
        if path.parent.name!="locks":
            index.append(pin(path))
    write(HERE/"external-index.json.gz",index)
    peak = max(size,max(r["bytes"] for r in host))
    assert peak<10_000_000_000 and all(r["power"]["ac"]==1 for r in host)
    elapsed = time.time()-START.timestamp()
    assert time.time()<END.timestamp()
    counts = sum((Counter(p["counts"]) for p in panels.values()),Counter())
    archive = dict(job=JOB.relative_to(ASSET).as_posix(),files=len(index),stable_bytes=size,peak_bytes=peak,
        min_free=min(r["free"] for r in host),host_samples=len(host),elapsed=elapsed,
        start=START.isoformat(),end=datetime.now(END.tzinfo).isoformat(),jobs=jobs,counts=counts,
        index_sha256=sha256((HERE/"external-index.json.gz").read_bytes()).hexdigest(),
        host_cpu_mean=sum(r.get("cpu",0) for r in host)/len(host),max_memory_load=max(r["mem"]["load"] for r in host),
        native_cpu_s=sum(r["cpu"] for r in jobs),peak_mb=max(r["peak_mb"] for r in jobs),lineage=lineage)
    write(HERE/"archive.json",archive)
    print(counts,elapsed,peak,len(index),flush=True)


if __name__=="__main__":
    main()

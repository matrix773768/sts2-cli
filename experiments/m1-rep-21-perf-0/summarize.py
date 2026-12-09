"""Summarize archived jobs without mixing worker-service and whole-machine clocks."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import fmean, median

HERE = Path(__file__).resolve().parent
ASSET = HERE.parents[2] / "sts2-assets"


def read(path):
    return json.loads(path.read_bytes())


def stats(items):
    xs = sorted(items)
    return dict(n=len(xs),mean=fmean(xs),median=median(xs),p95=xs[ceil(.95*len(xs))-1],max=xs[-1]) if xs else {}


def resource(job):
    samples = job["samples"]
    memory = [s["ram_mb"] for s in samples if s["ram_mb"] is not None]
    gpu = [g for s in samples for g in s["gpus"] or []]
    clocks = [s["system_cpu"] for s in samples if s["system_cpu"] is not None]
    start, stop = (clocks[0],clocks[-1]) if len(clocks)>=2 else (None,None)
    total = stop[1]-start[1] if start and stop else 0
    occupied = 1-(stop[0]-start[0])/total if total else None
    vals = lambda key:[s[key] for s in gpu if s[key] is not None]
    return dict(wall_s=job["stop"]-job["start"],cpu_s=job["cpu"],peak_mb=job["peak_mb"],
        system_cpu_fraction=occupied,min_available_ram_mib=min(memory,default=None),
        gpu_sample_utilization=stats(vals("utilization_pct")),max_gpu_used_mib=max(vals("used_mb"),default=None),
        samples=len(samples),exit=job["exit"],forced=job["forced"],active_after=job["active_after"],
        active_before=job["active_before_drain"],args=job["args"])


def native(result):
    group = defaultdict(list)
    for row in result["rows"]:
        for receipt in row["receipts"]:
            group[receipt.get("variant",row["tier"])].append((row,receipt))
    groups = {}
    for key, cases in group.items():
        total = Counter()
        host = Counter()
        native_clock = Counter()
        searches = Counter()
        lanes = defaultdict(Counter)
        batches = defaultdict(list)
        status = Counter()
        parity = Counter()
        for _,r in cases:
            total.update({k:v for k,v in r.items() if type(v) in (float,int)})
            status[r["status"]] += 1
            parity.update({k:1 for k,match in r["match"].items() if not match})
            host.update({k:v for k,v in r["host"].items() if type(v) in (int,float)})
            native_clock.update(r["native"] or {})
            searches.update({("legacy_combined_legal_count" if k=="legal" else k):v for k,v in r["searches"].items()})
            for lane, fields in r["host"]["C_score"].items():
                lanes[lane].update(fields)
                for n, width, channels, count in r["C_shapes"][lane]:
                    batches[lane].extend([n]*count)
                    lanes[lane]["encoded_candidate_slot_count"] += n*width*count
        top = {**dict(total),"status":status,"parity_mismatch":parity,"host":host,"native":native_clock,
               "search":searches,"evaluators":{k:dict(v,batch_size=stats(batches[k]),samples=sum(batches[k])) for k,v in lanes.items()},
               "service_s":stats(r["seconds"] for _,r in cases),"live":stats(r["live_s"] for _,r in cases),
               "cold_setup":stats(row["setup_s"] for row,r in cases if row["cold"]),
               "warm_service_s":stats(r["seconds"] for row,r in cases if not row["cold"])}
        groups[key] = top
    return {k:v for k,v in result.items() if k!="rows"} | {"groups":groups,"verified_per_s":result["verified"]/result["wall_s"]}


def aggregate(root):
    output = {}
    for folder in sorted(root.iterdir()):
        if not folder.is_dir():
            continue
        jobs = list(folder.glob("jobs/*.json"))
        if not jobs:
            continue
        assert len(jobs)==1,folder
        record = dict(job=resource(read(jobs[0])))
        output[folder.name] = record
        result = folder / "result.json"
        if not result.exists():
            continue
        result = read(result)
        panel = result["panel"]
        if panel in {"battle","run","build","stress"}:
            data = native(result)
            if "execution_epoch" in result:
                job = read(jobs[0])
                first,last = result["execution_epoch"]
                clipped = [sample for sample in job["samples"] if first <= sample["epoch"] <= last]
                if len(clipped) >= 2:
                    interval = clipped[-1]["epoch"]-clipped[0]["epoch"]
                    cpu = clipped[-1]["job_cpu"]-clipped[0]["job_cpu"]
                    data["execution_sampled"] = dict(covered_wall_s=interval,cpu_s=cpu,
                        mean_logical_threads=cpu/interval,resources=resource(job | dict(
                            samples=clipped,cpu=cpu,start=clipped[0]["epoch"],stop=clipped[-1]["epoch"])))
        elif panel == "menus":
            groups = defaultdict(list)
            for row in result["rows"]:
                groups[row["arm"]+"/"+row["mode"]].append(row)
            data = dict(menus=result["menus"], verified=result["verified"], groups={key:dict(
                latency=stats(row["seconds"] for row in rows),total_s=sum(r["seconds"] for r in rows),
                mean_components_s={k:fmean(r["timing"][k] for r in rows) for k in rows[0]["timing"]})
                for key,rows in groups.items()})
        elif panel == "audit":
            data = result["proof"] | {"environment":read(folder / "environment.json"),
                                      "official":result["official"],"archive_io":result["archive_io"]}
        else:
            data = result
        record["result"] = data
    return output


def inventory(root):
    rows = []
    for path in sorted(root.rglob("*")):
        if path.is_file():
            digest = sha256()
            with path.open("rb") as f:
                for block in iter(lambda:f.read(1 << 20),b""):
                    digest.update(block)
            rows.append(dict(path=path.relative_to(ASSET).as_posix(),bytes=path.stat().st_size,sha256=digest.hexdigest()))
    return rows


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--output",type=Path)
    cli.add_argument("--index",type=Path)
    args = cli.parse_args()
    root = ASSET / "experiment-logs/rep21-perf-0"
    data = aggregate(root)
    if args.output:
        with args.output.open("x",encoding="utf8") as stream:
            stream.write(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    if args.index:
        assert all(row["job"]["active_after"]==0 for row in data.values())
        assert all(path.parent.name in data for path in root.glob("*/worker-*.log")), "a Job receipt is still missing"
        index = inventory(root)
        with args.index.open("x",encoding="utf8") as stream:
            stream.write(json.dumps(index,ensure_ascii=False,indent=2)+"\n")
    for key,row in data.items():
        job = row["job"]
        result = row.get("result",{})
        print(key, f'wall={job["wall_s"]:.2f}s cpu={job["cpu_s"]:.2f}s', "exit",job["exit"],
              "live workers",job["active_after"], "verified", result.get("verified"), "exact",result.get("exact"),
              "timed wall", round(result.get("wall_s",0),2))

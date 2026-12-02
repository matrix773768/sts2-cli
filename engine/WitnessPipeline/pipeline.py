"""Production entry. Input gzip JSON contains [{root,model,source,job}, ...]."""
import argparse
import json
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

from build import EXE
from archive import FORMAT, dump, index, record
import common
from common import assets, read

clock = time.perf_counter
OUT = assets.resolve("experiment-logs/rep9b1-p1-v1")


def batches(tasks, workers):
    groups = defaultdict(list)
    for pos, task in enumerate(tasks):
        groups[task["root"]["id"]].append((pos,task))
    lanes = list(groups.values())
    for i in range(0,len(lanes),workers):
        yield lanes[i:i+workers]


def collect(workers, lanes, resident):
    for lane, tasks in enumerate(lanes):
        jobs = [dict(task["job"],witness=True,effect_events=True,resident=resident)
                for _,task in tasks]
        if any(j["task"] != "C" or not j["eval"] for j in jobs):
            raise ValueError("witness plans require frozen combat evaluation")
        folder = workers.dirs[lane]
        (folder/"jobs.json").write_text(json.dumps(jobs,separators=(",",":")),encoding="utf8")
        workers.send(lane,"run")
    for lane, tasks in enumerate(lanes):
        if workers.processes[lane].stdout.readline().strip() != "done":
            raise RuntimeError("native collector failed")
        raw = (workers.dirs[lane]/"episodes.json").read_bytes()
        rows = json.loads(raw)
        for local,((pos,task),row) in enumerate(zip(tasks,rows,strict=True)):
            j = task["job"]
            if (row["seed"],row["rng"]) != (j["seed"],j["rng"]) or not row["valid"]:
                raise ValueError(("invalid combat",pos,row["status"]))
            yield pos,task,row,len(raw) if local==0 else 0


def produce(tasks, destination, resident=True, n=8, arm="production", design=None, ordinary_labels=False, scratch=None):
    if not tasks or destination.exists():
        raise ValueError("provide a nonempty plan and a new destination")
    start = clock()
    native = assets.sha(EXE)
    destination.parent.mkdir(parents=True,exist_ok=True)
    by_model = defaultdict(list)
    for pos,task in enumerate(tasks):
        root, job = task["root"], task["job"]
        if any(root[k] != job[k] for k in ("seed","prefix","boss","enc","act","floor","room")):
            raise ValueError(("root and execution job differ",root["id"]))
        if bool(root.get("assist")) != bool(job.get("assist")):
            raise ValueError("HP assistance differs from root provenance")
        if job["pct"] and root["room"] != "Boss":
            raise ValueError("this native entry HP intervention requires a Boss room")
        by_model[task["model"]].append((pos,task))
    stats = Counter()
    order = [None]*len(tasks)
    locations = {}
    with tempfile.TemporaryDirectory(dir=destination.parent,prefix=".p1-") as stage:
        directory = Path(stage)/"collection"
        directory.mkdir()
        for model, indexed in by_model.items():
            tick = clock()
            with common.pool(model,"collect",exe=EXE,n=n,work=scratch or OUT/"scratch") as workers:
                stats["publish_s"] += clock()-tick
                for lanes in batches([task for pos,task in indexed],n):
                    name = f"shard-{int(stats['shards']):05d}.json.gz"
                    block = []
                    tick = clock()
                    for pos,task,row,size in collect(workers,lanes,resident):
                        stats["prefix"] += row["prefix_transitions"]
                        stats["hits"] += int(row["resident_hit"])
                        stats["decisions"] += row["steps"]
                        stats["raw_bytes"] += size
                        item = record(task["root"],model,task["source"],task["job"],row,native)
                        if "arm" in task:item["arm"] = task["arm"]
                        eid = item["episode"]["id"]
                        if eid in locations:
                            raise ValueError(("duplicate witness identity",eid))
                        order[indexed[pos][0]] = eid
                        locations[eid] = [name,len(block)]
                        block.append(item)
                    stats["collect_pack_s"] += clock()-tick
                    tick = clock()
                    dump(directory/name,block)
                    stats["archive_s"] += clock()-tick
                    stats["shards"] += 1
        dump(directory/"manifest.json.gz",dict(format=FORMAT,native=native,labels="rep9b1-ordinary-events-v1" if ordinary_labels else "rep9b-v01",
             episodes={eid:locations[eid] for eid in order}))
        tick = clock()
        index(directory,arm,design,ordinary_labels)
        stats["index_s"] = clock()-tick
        directory.rename(destination)
    stats.update(battles=len(tasks),roots=len({t["root"]["id"] for t in tasks}))
    stats["wall"] = clock()-start
    return dict(stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("asset_name")
    parser.add_argument("--workers",type=int,default=8)
    args = parser.parse_args()
    if Path(args.asset_name).name!=args.asset_name or not args.asset_name.startswith("rep9b-"):
        parser.error("use a new rep9b- asset name")
    if args.workers<1:parser.error("workers must be positive")
    plan = read(args.plan)
    design = plan.get("verification_design") if isinstance(plan,dict) else None
    tasks = plan["tasks"] if isinstance(plan,dict) else plan
    print(json.dumps(produce(tasks,assets.resolve("experiment-logs/"+args.asset_name),
                             n=args.workers,design=design),indent=2))

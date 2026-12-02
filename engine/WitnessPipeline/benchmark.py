"""Run one cold-worker P1 trial on the locked P0 panel. No model updates."""
import argparse
import json
from pipeline import OUT, produce
from common import assets, fight, read
P0 = assets.resolve("experiment-logs/rep9b1-p0-v1")


def plan(k=2,count=144):
    panel = read(P0/"panel.json.gz")
    tasks = []
    for r in panel[:count]:
        for i in range(k):
            j = fight(r,0,r["seed"]+((i+1 if i else 0)<<32),bool(i))
            if i>=2:j["temperature"]=(0.75,2.0)[i%2]
            label = ("reference","sample")[i] if i<2 else f"branch-{i}"
            tasks.append(dict(model="latest",source=label,root=r,job=j))
    return tasks


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--branches",type=int,default=2)
    parser.add_argument("--roots",type=int,default=144)
    parser.add_argument("--repeat-prefix",action="store_true")
    args = parser.parse_args()
    stats = produce(plan(args.branches,args.roots),OUT/args.name,
                    resident=not args.repeat_prefix,arm="profile")
    (OUT/(args.name+".json")).write_text(json.dumps(stats,indent=2))
    print(args.name,stats,flush=True)

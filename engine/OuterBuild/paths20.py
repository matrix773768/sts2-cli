"""Frozen live policy, experiment paths, and the Windows supervision entry."""
from datetime import datetime
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("ChanceRoute")))
from paths22 import ASSET, REPO, ROUTE, isolation, open_pin, pin, read, save, sha

OUT = REPO / "experiments/m1-rep-20-outer-0"
RAW = ASSET / "experiment-logs/rep20-outer-0/first"
BUILD = ASSET / "engine-builds/rep20-outer-0"
CLOCK = read(OUT / "clock.json")
BASE = "4897df6420d84c41fad1a6bfb2288e06fb6592ab"
DOMAINS = {"engineering": (4022100000, 24), "inventory": (4022110000, 512),
           "counterfactual": (4022120000, 512), "coverage": (4022130000, 256)}
POLICY = REPO / "configs/rep-battle-official.json"


def deadline(phase):
    return datetime.fromisoformat(CLOCK[phase]).timestamp()


def sources():
    prior = isolation()
    previous = {**prior["excluded"], **prior["new"]}
    for role, (start, size) in DOMAINS.items():
        for name, (base, count) in {**previous, **DOMAINS}.items():
            if name != role:
                assert start + size <= base or base + count <= start, (role, name)
    return dict(domains=DOMAINS, previous=previous, identity="Act I source world seed")


if __name__ == "__main__":
    import guard
    module, *args = sys.argv[1:]
    assert module in {"official20", "build20", "study20", "safety20", "mechanism20", "smith20"}
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    os.environ["FAST1_DEADLINE"] = CLOCK["hard"]
    raise SystemExit(guard.supervise(module, args))

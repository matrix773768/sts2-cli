"""OUTER-2 identities, partitions, and Windows Job entry."""
from datetime import datetime
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("BuildValue")))
from bv_paths import ASSET, OUT as BV, POLICY, PRIOR, REPO, open_pin, pin, read, save, sha

OUT = REPO / "experiments/m1-rep-20-outer-2"
RAW = ASSET / "experiment-logs/rep20-outer-2/first"
BUILD = ASSET / "engine-builds/rep20-outer-2"
WEIGHTS = ASSET / "checkpoints/rep20-outer-2/first"
BASE = "dfc743e97c7ba49b35089bd44f60803571431be7"
DOMAINS = {"train": (4022300000, 8192), "dev": (4022310000, 256), "confirm": (4022311000, 512)}
DOCUMENTS = ("m1-rep-20-outer-design-notes", "m1-rep-20-outer-0-contract", "m1-rep-20-outer-0-results",
             "m1-rep-20-outer-1-contract", "m1-rep-20-outer-1-architecture", "m1-rep-20-outer-1-results",
             "m1-rep-11a-architecture", "m1-rep-11b-results", "m1-rep-11c-results", "m1-rep-11d-results")


def deadline(phase):
    return datetime.fromisoformat(read(OUT / "clock.json")[phase]).timestamp()


def lineage():
    from bv_paths import isolation
    prior = isolation()
    reserved = {**prior["excluded"], **{"outer1:" + k: v for k, v in prior["reserved"].items()}}
    for name, (start, count) in DOMAINS.items():
        for other, (lo, width) in {**reserved, **DOMAINS}.items():
            assert name == other or start + count <= lo or lo + width <= start, (name, other)
    assert all(0 < start < start + count < 2**32 for start, count in DOMAINS.values())
    seal = read(BV / "model-sealed.json")
    assert seal["best"] == 3072 and seal["policy"] == sha(POLICY)
    open_pin(seal["weights"])
    return dict(base=BASE, domains=DOMAINS, excluded=prior, policy=sha(POLICY), bv64=seal["weights"],
                docs={name: sha(REPO / "docs" / (name + ".md")) for name in DOCUMENTS})


if __name__ == "__main__":
    import guard
    module, *args = sys.argv[1:]
    assert module in {"ov_native", "ov_collect", "ov_labels", "ov_train", "ov_eval", "ov_check", "ov_inventory", "ov_census"}
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    os.environ["FAST1_DEADLINE"] = read(OUT / "clock.json")["hard"]
    raise SystemExit(guard.supervise(module, args))

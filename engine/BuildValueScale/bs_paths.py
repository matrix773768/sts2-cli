"""Immutable upstream pins, fresh world ranges, and supervised OUTER-3 commands."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("OuterValue")))
from ov_paths import ASSET, BV, OUT as OV, POLICY, REPO, open_pin, pin, read, save, sha

OUT = REPO / "experiments/m1-rep-20-outer-3"
RAW = ASSET / "experiment-logs/rep20-outer-3/first"
BUILD = ASSET / "engine-builds/rep20-outer-3"
WEIGHTS = ASSET / "checkpoints/rep20-outer-3/first"
BASE = "5390d3d0cbbda469f47233f9a878276c2f1a5f9d"
ARM = "B2-NBC"
CHINA = timezone(timedelta(hours=8))
DOMAINS = {"dev": (4022400000, 256), "confirm": (4022401000, 512), "marginal": (4022402000, 256),
           "new_train": (4022410000, 65536)}


def deadline(phase):
    return datetime.fromisoformat(read(OUT / "clock.json")[phase]).timestamp()


def initialize():
    if (OUT / "clock.json").exists():
        raise FileExistsError("OUTER-3 has an existing execution clock")
    status = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    assert status == BASE
    assert subprocess.check_output(["git", "branch", "--show-current"], cwd=REPO, text=True).strip() == "research/m1-rep-9d2a"
    prior = read(OV / "archive.json")
    assert prior["active_job_members"] == 0 and prior["formal_policy_sha256"] == sha(POLICY)
    assert prior["external_index_sha256"] == sha(OV / "external-index.json.gz")
    seal = read(OV / "model-sealed.json")
    bv = read(BV / "model-sealed.json")
    assert bv["best"] == 3072 and seal["policy"] == bv["policy"] == sha(POLICY)
    open_pin(bv["weights"])
    open_pin(seal["best"])
    frozen = read(OV / "lineage.json")
    excl = {**frozen["excluded"]["excluded"], **{"bv:"+k:v for k,v in frozen["excluded"]["reserved"].items()},
            **{"ov:"+k:v for k,v in frozen["domains"].items()}}
    for name, (start, count) in DOMAINS.items():
        for other, (s, n) in {**excl, **DOMAINS}.items():
            assert name == other or start+count <= s or s+n <= start, (name, other)
    basis = dict(base=BASE, policy=bv["policy"], reference=bv["weights"], ov_model=seal["best"],
                 ov_end=prior["at"], ov_archive=sha(OV / "archive.json"), ov_inventory=sha(OV / "inventory-train.json"),
                 old_training=sha(BV / "plan-train.json.gz"), earlier_world_ranges=excl, domains=DOMAINS)
    now = datetime.now(CHINA)
    ceiling = "2026-12-09T10:00:00+08:00"
    assert now < datetime.fromisoformat(ceiling)
    save(OUT / "lineage.json", basis)
    save(OUT / "clock.json", dict(started=now.isoformat(), data_latest="2026-12-09T08:45:00+08:00",
        only_if_proven_latest="2026-12-09T09:00:00+08:00", fitting="2026-12-09T09:32:00+08:00",
        scoring="2026-12-09T09:42:00+08:00", recovery="2026-12-09T09:45:00+08:00", hard=ceiling))
    print("OUTER-3 start", now.isoformat(), "hard cutoff", ceiling, flush=True)


if __name__ == "__main__":
    module, *args = sys.argv[1:]
    if module == "initialize":
        initialize()
    else:
        import guard
        assert module in {"bs_native", "bs_reuse", "bs_collect", "bs_plans", "bs_worlds", "bs_train", "bs_analysis"}
        guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
        os.environ["FAST1_DEADLINE"] = read(OUT / "clock.json")["hard"]
        raise SystemExit(guard.supervise(module, args))

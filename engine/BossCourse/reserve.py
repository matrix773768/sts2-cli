"""Validate the new training partition against actual training, development and sealed seed lists."""
import sys
from common import *
sys.path.insert(0,str(REPO/"engine/NightResults"))
from confirm import NIGHT, groups_for, read_checkpoint

def main(extra=False):
    groups=groups_for(read_checkpoint(NIGHT/"latest.pt")["state"],final_bank=True)
    all_roots=[r for encs in groups.values() for rs in encs.values() for r in rs]
    parent={r["id"]:r.get("donor_parent") for r in all_roots}
    write(WORK/"parents.json.gz",parent)
    excluded={r["seed"] for r in all_roots}
    lib=json.loads((REPO/"experiments/m1-rep-7b/library.json").read_bytes())["worlds"]
    for worlds in lib.values():excluded.update(worlds)
    lock=json.loads(assets.resolve("experiment-logs/rep7b1-night-final-01/lock.json").read_bytes())
    excluded.update(lock["donors"]+lock["full"])
    for part in ("panel","panel-rare"):
        excluded.update(r["seed"] for r in read(REPO/f"experiments/m1-rep-6b/{part}.json.gz"))
    seeds=list(range(3700904096,3700916384)) if extra else list(range(3700900000,3700904096))
    assert not excluded.intersection(seeds)
    write(WORK/("reservation-extra.json.gz" if extra else "reservation.json.gz"),dict(seeds=seeds,excluded_count=len(excluded),
          modes="absolute index modulo four; 0 direct, 1–3 elite/boss pre-init assisted"))
if __name__=="__main__":main("--extra" in sys.argv)

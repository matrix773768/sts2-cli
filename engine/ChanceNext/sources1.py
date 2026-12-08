"""Prepare natural entrances under the independently replayed frozen J-B/O96 source policy."""
from collections import Counter
from pathlib import Path

from paths1 import FRESH, OUT, PREVIOUS, RAW, REPO, ROOMS, cutoff, read, runtime_paths, save, sha
import chance_online as online


def main():
    start, count = FRESH
    history = read(PREVIOUS / "seed-disjoint.json")
    old = set()
    for name in ("development-plan.json.gz", "independent-plan.json.gz"):
        old.update(r["job"]["seed"] for r in read(PREVIOUS / name)["roots"])
    previous_online = read(PREVIOUS / "online-plan.json.gz")
    old.update(int(Path(r["path"]).name.split(".")[0]) for r in previous_online["sources"])
    old.update(int(Path(r["path"]).name.split(".")[0]) for r in read(PREVIOUS / "online-cost.json")["sources"])
    for first, size in history["named_history_ranges"].values():
        assert start+count <= first or start >= first+size
    assert not old.intersection(range(start,start+count))
    save(OUT/"source-contract.json",dict(domain=FRESH,exclude=sha(PREVIOUS/"seed-disjoint.json"),
         previous_worlds=len(old),producer="frozen J-B + O96, U5313, independent actual tape replay",
         selection="consecutive source waves; hash-ranked entrances within each room, no intervention outcome",
         natural_target={"Ordinary":512,"Elite":512,"Boss":512}))
    runtime_paths()
    online.RAW, online.cutoff = RAW, cutoff
    entries, receipts, errors = online.sources(list(range(start,start+count)), 6, "fresh", 512)
    assert not old.intersection(x["job"]["seed"] for x in entries)
    counts=Counter(online.room(e["job"]) for e in entries)
    save(OUT/"source-pool.json.gz",dict(entries=entries,sources=receipts,errors=errors,counts=counts))
    print("Fresh natural source pool:",len(receipts),counts,len(errors),flush=True)


if __name__=="__main__":
    main()

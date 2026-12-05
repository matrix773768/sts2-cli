"""Produce natural greedy-source worlds and freeze a blind, balanced Hard panel."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
import sys
from datetime import datetime
import time

from hard_paths import FIRST, LANES, MAX_WORLDS, OUT, QUOTA, RAW, REPO, ROOMS, bind, clock, delta, pinned, read, save, sha

def main(natural=False):
    from pipeline import p
    p.native.LOG = p.wire.LOG = RAW
    pins = read(REPO / "experiments/m1-rep-12h-night/protocol.json")
    exe = pinned(pins["assets"]["greedy"])
    for name in ("combat", "card_rewards", "outside", "outside_metadata"):
        pinned(pins["assets"][name])
    old_splits = pins["splits"].values()
    origin=FIRST+10000 if natural else FIRST
    limit=64 if natural else MAX_WORLDS
    assert all(origin >= start+n or origin+limit <= start for start,n in old_splits)
    assert origin > 4294810016
    end = datetime.fromisoformat(os.environ["HARD_RESEARCH_END"]).timestamp()
    spec = dict(base="c812daf", first=FIRST, maximum=MAX_WORLDS, quota=QUOTA, wave=112, shard=8,
                source=pins["assets"]["greedy"], combat=pins["assets"]["combat"],
                outside={k:pins["assets"][k] for k in ("card_rewards","outside","outside_metadata")},
                selection="stop at first complete 112-world wave with both quotas; select lowest SHA256 of domain/room/world/entry_step within each room; only realized naturally settled encounters",
                natural="A10 Ironclad Act I full natural distribution")
    stem="natural-panel" if natural else "panel"
    if natural:
        spec.update(first=origin,maximum=limit,quota=None,
                    selection="all naturally settled encounters from these 64 predetermined worlds")
    path = OUT / f"{stem}-policy.json"
    if path.exists():
        assert read(path) == spec
    else:
        save(path, spec)
    if (OUT/f"{stem}.json").exists():
        raise FileExistsError("Panel already frozen")
    counts = Counter()
    candidates = {"Natural":[]} if natural else {r: [] for r in ROOMS}
    groups = []
    statuses = Counter()

    def block(first):
        dest = RAW / "sources" / f"{first}.json.gz"
        if not dest.exists():
            worlds = p.sim([p.full(seed,infer=True,extended=True) for seed in range(first,min(first+8,origin+limit))],
                           exe,p.native.scorer())
            compact = [p.native.compact(w) for w in worlds]
            proof = p.tape_audit.verify(compact,p.AUDIT)
            assert len(compact)==len(proof)
            save(dest,dict(first=first,worlds=compact,proof=proof))
        return dest, read(dest)
    begin = clock()
    with ThreadPoolExecutor(LANES) as pool:
        for wave in range(origin,origin+limit,112):
            assert time.time()+30 < end, "Source quota not reached before research cutoff"
            starts = range(wave,min(wave+112,origin+limit),8)
            for path, record in pool.map(block, starts):
                groups.append(bind(path))
                assert [w["world"] for w in record["worlds"]]==list(range(record["first"],min(record["first"]+8,origin+limit)))
                for w,a in zip(record["worlds"],record["proof"],strict=True):
                    seed = w["world"]
                    assert seed==a["world"]
                    statuses[w["status"]] += 1
                    counts["worlds"] += 1
                    for f in w["settled"]:
                        room = f["room"]
                        counts[room] += 1
                        if room not in ROOMS and not natural:
                            continue
                        step=f["entry_step"]
                        job=p.full(seed,task="C",prefix=w["tape"][:step],floor=f["floor"],act=1,
                                   enc=f["enc"],room=room,boss=f["boss"],pct=0,measure_prefix=True)
                        candidates["Natural" if natural else room].append(dict(job=job,entry=f["entry"],before=f["before"],
                            deck=[w["cards"][k] for k in f["deck"]],source=path.name))
            print("Panel source",dict(counts),flush=True)
            if all(counts[r]>=QUOTA for r in ROOMS):
                break
    assert natural or all(counts[r]>=QUOTA for r in ROOMS), counts

    def rank(row):
        j=row["job"]
        return hashlib.sha256(f"REP12I-hard-v1/{j['room']}/{j['seed']}/{len(j['prefix'])}".encode()).digest()
    panels=candidates if natural else {r:sorted(candidates[r],key=rank)[:QUOTA] for r in ROOMS}
    for room,rows in panels.items():
        assert len({(x["job"]["seed"],len(x["job"]["prefix"])) for x in rows})==len(rows)
    receipt=dict(policy_sha256=sha(path), counts=dict(counts),
                 statuses=dict(statuses),sources=groups,panels=panels,cost=delta(begin,clock()))
    save(OUT/f"{stem}.json",receipt)

if __name__ == "__main__":
    main("--natural" in sys.argv)

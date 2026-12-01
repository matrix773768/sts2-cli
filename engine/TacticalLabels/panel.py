"""Frozen donor selection; no tactic, policy score, or search result enters the draw."""
import gzip
import json
import random
from collections import defaultdict
from build import REPO, WORK

def load(path):
    with gzip.open(path) as f:
        return json.load(f)

def panel():
    archive = REPO / "experiments/m1-rep-6b"
    rng = random.Random(70701)
    entries = load(archive / "train-extra.json.gz")
    by_world = defaultdict(list)
    for entry in entries:
        by_world[entry["seed"]].append(entry)
    walks = {}
    for fights in by_world.values():
        fights.sort(key=lambda r: len(r["prefix"]))
        for a, b in zip(fights, fights[1:]):
            n = len(a["prefix"])
            assert b["prefix"][:n] == a["prefix"]
            walks[a["id"]] = b["prefix"][n:n + rng.randrange(13)]
    jobs = [dict(r, walk=walks.get(r["id"], []), split="train", panel="natural")
            for r in rng.sample(entries, 512)]
    # Existing REP-6B holdout worlds are never fed to the auxiliary loader.
    for r in rng.sample(load(archive / "confirm-roots.json.gz"), 64):
        jobs.append(dict(r, walk=[], split="confirm", panel="holdout"))
    for r in entries:
        if r["act"] == 3 and all(j["id"] != r["id"] for j in jobs):
            jobs.append(dict(r, walk=[], split="diagnostic", panel="act3"))
    for path in sorted((REPO / "experiments/m1-rep-4c/homogeneous").glob("*.gz")):
        for line in gzip.open(path, "rb"):
            r = json.loads(line)
            if r["arm"] != "BB" or r["sample"] or r["seed"] != 84700000:
                continue
            tape = [a[0] for a in r["trace"]]
            for pos, act, enc, room, *_ in r["fights"]:
                if enc == "RUBY_RAIDERS_NORMAL":
                    for offset, fixture, name in [(9, False, "raider-turn3"), (12, False, "raider-turn4"), (0, True, "five-card")]:
                        jobs.append(dict(seed=r["seed"], act=act, enc=enc, room=room,
                                         prefix=tape[:pos+offset], walk=[], fixture=fixture,
                                         split="diagnostic", panel=name, id=name))
    history = load(REPO / "experiments/m1-rep-6/mechanisms.json.gz")
    for job, case in zip(jobs[-3:], history):
        job["prescribed"] = case["forced"]
    assert len({r["id"] for r in jobs}) == len(jobs)
    assert not ({r["seed"] for r in jobs if r["split"] == "train"} &
                {r["seed"] for r in jobs if r["split"] == "confirm"})
    return jobs

if __name__ == "__main__":
    jobs = panel()
    (WORK / "panel.json").write_text(json.dumps(jobs))
    (WORK / "test.json").write_text(json.dumps([dict(j,verify=True) for j in jobs[:4]+jobs[-3:]]))

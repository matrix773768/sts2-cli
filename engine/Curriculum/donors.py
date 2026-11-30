"""Produce a training-only A10 root bank from full natural runs of frozen FW5 A."""
from pathlib import Path
import gzip
import json
import random
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO/"experiments/m1-core-fw5"))
from run import ENGINE, Runner, init, runjobs, digest

OUT = REPO/"experiments/m1-rep-4a/roots.json.gz"
SOURCE = REPO/"experiments/m1-core-fw5/A/latest.pt"
FIRST = 94000000

def generate(first, worlds, directory, workers=4, batch_size=32):
    model, _, _ = init(SOURCE)
    runner = Runner(ENGINE, directory, workers)
    model.export(runner.weights)
    rng = random.Random(4701)
    roots = []
    for offset in range(0, worlds, batch_size):
        rows, _ = runner.collect(runjobs(first+offset, min(batch_size, worlds-offset), "stochastic", "A"))
        for row in rows:
            assert not row.get("skips") and row["task"] == "A"
            by_group = {}
            for pos, floor, act, room, boss, encounter in row["roots"]:
                if act >= 2 or room in ("Elite", "Boss") or boss:
                    by_group.setdefault((act, room, boss), []).append((pos, floor, encounter))
            for (act, room, boss), choices in sorted(by_group.items()):
                pos, floor, encounter = rng.choice(choices)
                roots.append(dict(seed=row["seed"], prefix=row["actions"][:pos], act=act,
                                  floor=floor, room=room, boss=boss, enc=encounter))
    return roots

def main():
    roots = generate(FIRST, 512, REPO.parent/"rep4a-build/donors")
    assert roots and any(r["act"] >= 2 for r in roots)
    payload = dict(donor=digest(SOURCE), engine=digest(ENGINE), first=FIRST, worlds=512, roots=roots)
    if OUT.exists():
        with gzip.open(OUT, "rt", encoding="utf8") as f:
            if json.load(f) != payload:
                raise ValueError("regenerated roots differ from frozen bank")
    else:
        OUT.write_bytes(gzip.compress(json.dumps(payload).encode(), mtime=0))
    print(len(roots), flush=True)

if __name__ == "__main__":
    main()

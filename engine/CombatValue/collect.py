"""Natural-world producer. Raw actions replay from the seed with the complete native tape."""

import argparse, concurrent.futures, gzip, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
import orjson

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ActOneScale"))
from train_scale import model_from, learning, assets, np, torch
from produce import full, OUTSIDE, W, REPO

ROOT = assets.resolve("trajectories/rep12a-v1")
LOG = assets.resolve("experiment-logs/rep12a-v1")
EXE = assets.resolve("engine-builds/rep12a-v1/target/release/rep12a.exe")
OUT = REPO / "experiments/m1-rep-12a"
PINS = json.loads((REPO / "experiments/m1-rep-11d/model-index.json").read_bytes())
TRAIN = 4200000000
DEV = 4210000000
CONF = 4220000000


def scorer():
    model = model_from(assets.verify(PINS["frozen_best"]), "cpu")

    def predict(q):
        fam = learning.Family(q["cards"], q["maps"])
        states = [fam.state(s) for s in q["states"]]
        fam.finish()
        return int(np.argmax(learning.probability(model, [(fam, s) for s in states], "cpu")))

    return predict


def simulate(jobs, score, exe=EXE, extra=None):
    LOG.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=LOG) as tmp:
        d = Path(tmp)
        for n in ["capacity.bin", "capacity.json"]:
            shutil.copyfile(W / n, d / n)
        (d / "jobs.json").write_bytes(orjson.dumps(jobs))
        with (d / "err").open("wb") as err:
            with subprocess.Popen(
                [exe, "collect", REPO / "experiments", d],
                cwd=REPO,
                env=dict(os.environ, REP6B_OUTSIDE=str(OUTSIDE)),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=err,
            ) as p:
                try:
                    for line in p.stdout:
                        if line.startswith(b"{"):
                            q = orjson.loads(line)
                            answer = extra(q) if "c_menu" in q else score(q)
                            p.stdin.write(f"{answer}\n".encode())
                            p.stdin.flush()
                    if p.wait():
                        import uuid

                        ident = uuid.uuid4().hex[:12]
                        (LOG / f"failure-{ident}.json").write_bytes(orjson.dumps(jobs))
                        shutil.copyfile(d / "err", LOG / f"failure-{ident}.txt")
                        raise RuntimeError(f"native failure archived: {ident}")
                finally:
                    if p.poll() is None:
                        p.kill()
        return orjson.loads((d / "episodes.json").read_bytes())


def compact(r):
    cards = r["cards"]
    table = {orjson.dumps(c, option=orjson.OPT_SORT_KEYS): i for i, c in enumerate(cards)}

    def intern(c):
        key = orjson.dumps(c, option=orjson.OPT_SORT_KEYS)
        if key not in table:
            table[key] = len(cards)
            cards.append(c)
        return table[key]

    for f in r["settled"]:
        for step, b in f["cs"]:
            assert b["hp"] > 0 and b["terminal"] is None and b["phase"] == "PlayerTurnStart"
            for zone in ["hand", "play", "discard", "exhaust", "top", "bottom"]:
                b[zone] = [intern(c) for c in b[zone]]
            b["bag"] = [[intern(c), n] for c, n in b["bag"]]
    return {
        k: r[k]
        for k in ("world", "cards", "settled", "tape", "hash", "status", "picks", "unsupported")
    }


def produce(split, first, n, score):
    path = ROOT / split / f"{first}.json.gz"
    if path.exists():
        return
    rows = simulate([full(w, infer=True, extended=True) for w in range(first, first + n)], score)
    assert [r["world"] for r in rows] == list(range(first, first + n))
    data = orjson.dumps([compact(r) for r in rows])
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".writing")
    tmp.write_bytes(gzip.compress(data, compresslevel=1))
    tmp.replace(path)


def worker(lane, lanes, extension=0):
    torch.set_num_threads(1)
    score = scorer()
    shards = (
        [("dev", DEV + i) for i in range(0, 512, 8)]
        + [("confirm", CONF + i) for i in range(0, 512, 8)]
        + [("train", TRAIN + i) for i in range(0, 16384, 8)]
    )
    if extension:
        shards = [("train", TRAIN + i) for i in range(16384, 38000, 8)]
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        for _ in pool.map(lambda x: produce(*x, 8, score), shards[lane::lanes]):
            pass


if __name__ == "__main__":
    if sys.argv[1] == "worker":
        worker(*map(int, sys.argv[2:]))
    elif sys.argv[1] in ("all", "extend"):
        jobs = [
            subprocess.Popen(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    __file__,
                    "worker",
                    str(i),
                    "4",
                    str(int(sys.argv[1] == "extend")),
                ]
            )
            for i in range(4)
        ]
        sys.exit(max(p.wait() for p in jobs))
    else:
        produce("pilot", 4199999990, 2, scorer())

"""Evaluation-only native runners and append-only panel blocks."""

import os, sys, time, collections, gzip, concurrent.futures
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "CombatValue"))
import collect as native, panel
from cross_value import Value, old, OUT, LOG, MODELS
from collect import assets, orjson, np, torch, REPO, full

native.LOG = LOG
DATA = assets.resolve("trajectories/rep12a1-v1")
native.ROOT = DATA
EXE = assets.resolve("engine-builds/rep12a1-v1/target/release/rep12a1.exe")
PINNED = assets.resolve("engine-builds/rep12a-search2-v1/target/release/rep12a_search.exe")
SPLITS = {
    "dev": (4240000000, 64),
    "confirm": (4250000000, 256),
    "replacement": (4260000000, 256),
    "cost": (4270000000, 128),
}


def read(p):
    return orjson.loads(gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes())


def write(p, v):
    p.parent.mkdir(exist_ok=True, parents=True)
    data = orjson.dumps(v, option=orjson.OPT_NON_STR_KEYS | orjson.OPT_SERIALIZE_NUMPY)
    tmp = p.with_suffix(".writing")
    tmp.write_bytes(gzip.compress(data, 1) if p.suffix == ".gz" else data)
    tmp.replace(p)


def produce(split):
    start, n = SPLITS[split]
    score = native.scorer()
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda x: native.produce(split, x, 8, score), range(start, start + n, 8)))


def roots(split, nworlds):
    data = []
    for p in sorted((DATA / split).glob("*.gz")):
        for w in read(p):
            if w["world"] >= SPLITS[split][0] + nworlds:
                return data
            for f in w["settled"]:
                j = full(
                    w["world"],
                    prefix=w["tape"][: f["entry_step"]],
                    floor=f["floor"],
                    act=1,
                    enc=f["enc"],
                    room=f["room"],
                    boss=f["boss"],
                    pct=0,
                    measure_prefix=True,
                )
                j["task"] = "C"
                data.append((j, dict(f, deck_def=[w["cards"][i] for i in f["deck"]])))
    return data


class Score(panel.Scorer):
    def __init__(self, new=False, tag="best"):
        if not new:
            super().__init__(262144)
            return
        state = torch.load(MODELS / f"cross-{tag}.pt", map_location="cpu", weights_only=False)
        self.model = Value().eval()
        self.model.load_state_dict(state["model"])


def run(batch, arm, score=None, salt=129, prefer=None, pinned=False, deployment=False):
    enabled = arm != "A"
    open_ = arm in ("C", "E")
    records = []

    def pick(q):
        ts = time.perf_counter_ns()
        ends = [o["end"] for o in q["c_menu"]]
        ws = score.values(ends, q["deck"]) if score else [0.0] * len(ends)
        legal = [
            i for i, b in enumerate(ends) if b.get("terminal") is not True or b["hp"] > 0
        ] or list(range(len(ends)))
        i = max(legal, key=ws.__getitem__) if prefer is None else min(prefer, len(ws) - 1)
        records.append((ws, i, time.perf_counter_ns() - ts))
        return i

    started = time.perf_counter()
    jobs = [dict(j, search=enabled, open=open_, salt=salt) for j, _ in batch]
    binary = PINNED if pinned else EXE
    if deployment:
        binary = assets.resolve(
            "engine-builds/rep12a1-default-v1/target/release/rep12a1_default.exe"
        )
        if open_:
            for job in jobs:
                job.pop("open")
    worlds = native.simulate(
        jobs,
        None,
        exe=binary,
        extra=pick,
    )
    rows = []
    for (j, base), w in zip(batch, worlds):
        (f,) = w["settled"]
        menus = w["search_log"]
        states = []
        ids = {}
        for m in menus:
            if "chosen" in m or "score_only" in m:
                ws, idx, ns = records.pop(0)
                assert idx == m.get("chosen", m.get("score_only"))
                m.update(w=ws, inference_ns=ns)
            for o in m.get("options", []):
                b = o.pop("end")
                key = orjson.dumps(b)
                if key not in ids:
                    ids[key] = len(states)
                    states.append(b)
                o["state"] = ids[key]
        if arm == "A" or prefer == 0:
            assert (base["hp"], [a[1] for a in base["actions"]]) == (
                f["hp"],
                [a[1] for a in f["actions"]],
            ), (j["seed"], j["floor"])
        rows.append(
            dict(
                world=j["seed"],
                entry_step=len(j["prefix"]),
                floor=j["floor"],
                enc=j["enc"],
                room=j["room"],
                entry=f["entry"],
                hp=f["hp"],
                win=f["win"],
                potions=f["potions"],
                belt=base["before"][3],
                deck=base["deck_def"],
                actions=f["actions"],
                C_steps=[c[0] for c in f["cs"]],
                states=states,
                menus=menus,
            )
        )
    assert not records
    return dict(seconds=time.perf_counter() - started, rows=rows)


def open_fights(batch, evaluator="old"):
    """Search restored natural fights on the shipped default-open native interface."""
    if evaluator not in ("old", "cross"):
        raise ValueError("evaluator must be old or cross")
    cross = evaluator == "cross"
    return run(batch, "E" if cross else "C", Score(cross), deployment=True)


def execute(split, n, arms, stage, transition_limit=None):
    roots_ = roots(split, n)
    assert roots_
    if transition_limit is not None:
        roots_ = [(dict(j, transition_limit=transition_limit), f) for j, f in roots_]
    for arm in arms:
        dest = LOG / stage / arm
        dest.mkdir(parents=True, exist_ok=True)
        if (dest / "clock.json").is_file():
            continue
        score = Score(arm in "DE") if arm != "A" else None
        started = time.time()
        chunks = [roots_[i : i + 4] for i in range(0, len(roots_), 4)]

        def one(i):
            p = dest / f"{i:05}.json.gz"
            if not p.exists():
                write(p, run(chunks[i], arm, score))

        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            list(pool.map(one, range(len(chunks))))
        write(
            dest / "clock.json",
            dict(seconds=time.time() - started, fights=len(roots_), worlds=n, arm=arm),
        )
        print(stage, arm, len(roots_), time.time() - started, flush=True)


if __name__ == "__main__":
    torch.set_num_threads(1)
    if sys.argv[1] == "produce":
        produce(sys.argv[2])
    else:
        execute(sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5])

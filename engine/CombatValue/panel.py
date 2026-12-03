"""Native same-entry fights with a fixed top-four, depth-eight candidate generator."""

import collections, concurrent.futures, threading
import collect as producer
from collect import *
from encode import Inventory, card_table

# ActOneScale also imports a module named train, so load the local evaluator by path.
import importlib.util

spec = importlib.util.spec_from_file_location("rep12_value", HERE / "train.py")
value = importlib.util.module_from_spec(spec)
spec.loader.exec_module(value)
STRICT = os.environ.get("REP12_STRICT") == "1"
SEARCH = assets.resolve(
    f"engine-builds/rep12a-search{'2' if STRICT else ''}-v1/target/release/rep12a_search.exe"
)


def raw_features(inv, b, deck):
    bykey = {}
    cards = []

    def intern(c):
        k = orjson.dumps(c, option=orjson.OPT_SORT_KEYS)
        if k not in bykey:
            bykey[k] = len(cards)
            cards.append(c)
        return bykey[k]

    b = dict(b)
    for z in ["hand", "play", "discard", "exhaust", "top", "bottom"]:
        b[z] = list(map(intern, b[z]))
    b["bag"] = [(intern(c), n) for c, n in b["bag"]]
    de = [intern(c) for c in deck]
    return inv.board(b, de, card_table(cards))


class Scorer:
    def __init__(self, n):
        self.n = n
        state = torch.load(
            assets.resolve(f"checkpoints/rep12a-v1/n{n}.pt"), map_location="cpu", weights_only=False
        )
        self.model = value.Value().eval()
        self.model.load_state_dict(state["model"])

    @torch.inference_mode()
    def values(self, cs, deck):
        inv = Inventory()
        rows = []
        where = []
        scores = []
        for i, b in enumerate(cs):
            scores.append(float(b["hp"]))
            if b.get("terminal") is not True:
                rows.append(raw_features(inv, b, deck))
                where.append(i)
        if rows:
            t = torch.tensor(inv.table, dtype=torch.float32)
            arr = torch.zeros((len(rows), max(map(len, rows))), dtype=torch.int32)
            for i, row in enumerate(rows):
                arr[i, : len(row)] = torch.tensor(row)
            pred = self.model(t, arr, int(t[:, 0].max().item()) + 1).tolist()
            for i, x in zip(where, pred):
                scores[i] -= x
        return scores


def roots(split, worlds):
    total = 0
    for p in sorted((ROOT / split).glob("*.gz")):
        for w in orjson.loads(gzip.decompress(p.read_bytes())):
            for f in w["settled"]:
                if not f["before"][3]:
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
                    yield j, dict(f, public_deck=[w["cards"][i] for i in f["deck"]])
            total += 1
            if total == worlds:
                return


def run_batch(batch, scorer=None, salt=129, enabled=True, random_choice=False, force_rank=None):
    records = []
    ts = time.time()

    def pick(q):
        t = time.perf_counter_ns()
        scores = (
            scorer.values([x["end"] for x in q["c_menu"]], q["deck"])
            if scorer
            else [0] * len(q["c_menu"])
        )
        eligible = [
            i
            for i, x in enumerate(q["c_menu"])
            if not (x["end"].get("terminal") is True and x["end"]["hp"] == 0)
        ] or list(range(len(scores)))
        chosen = (
            len(scores) - 1
            if random_choice
            else (max(eligible, key=scores.__getitem__) if scorer else 0)
        )
        if force_rank is not None:
            chosen = min(force_rank, len(scores) - 1)
        records.append(dict(w=scores, chosen=chosen, inference_ns=time.perf_counter_ns() - t))
        return chosen

    result = simulate(
        [dict(j, search=enabled, salt=salt) for j, f in batch], None, exe=SEARCH, extra=pick
    )
    rows = []
    for (j, base), w in zip(batch, result):
        (f,) = w["settled"]
        if not enabled or (scorer is None and not random_choice and force_rank is None):
            assert f["hp"] == base["hp"] and f["win"] == base["win"]
            assert [a[1] for a in base["actions"]] == [a[1] for a in f["actions"]]
        menus = w["search_log"]
        for m in menus:
            if m["count"] >= 2:
                rec = records.pop(0)
                assert rec["chosen"] == m["chosen"]
                m.update(rec)
        rows.append(
            dict(
                world=j["seed"],
                floor=j["floor"],
                enc=j["enc"],
                entry_step=len(j["prefix"]),
                deck=base["public_deck"],
                entry=f["entry"],
                hp=f["hp"],
                win=f["win"],
                potions=f["potions"],
                baseline_hp=base["hp"],
                actions=f["actions"],
                menus=menus,
            )
        )
    assert not records
    return dict(seconds=time.time() - ts, rows=rows)


def acceptance():
    batch = list(roots("dev", 12))
    baseline = run_batch(batch, enabled=False)
    reference = run_batch(batch)
    first = run_batch(batch, random_choice=True)
    second = run_batch(batch, salt=929991, random_choice=True)

    def essential(r):
        return [
            [
                x["world"],
                x["floor"],
                x["hp"],
                x["actions"],
                [(m["step"], m["count"], m.get("options")) for m in x["menus"]],
            ]
            for x in r["rows"]
        ]

    assert essential(first) == essential(second)
    n = sum(m["count"] >= 2 for x in first["rows"] for m in x["menus"])
    assert n > 0
    (LOG / "acceptance.json.gz").write_bytes(
        gzip.compress(orjson.dumps([baseline, reference, first, second]), 1)
    )
    value.save(
        OUT / "search-acceptance.json",
        dict(
            fights=len(batch), dev_worlds=12, distinct_salt_match=True, greedy_exact=True, menus=n
        ),
    )


def panel(ns, nworlds):
    batch = list(roots("confirm2" if STRICT else "confirm", nworlds))
    allrows = {}
    for tag in [0, *ns]:
        dest = LOG / f"live{'2' if STRICT else ''}-{tag}.json.gz"
        if dest.exists():
            raise FileExistsError(dest)
        scorer = Scorer(tag) if tag else None
        chunks = [batch[i : i + 8] for i in range(0, len(batch), 8)]
        started = time.time()
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            blocks = list(
                pool.map(lambda chunk: run_batch(chunk, scorer, enabled=bool(tag)), chunks)
            )
        result = dict(seconds=time.time() - started, blocks=blocks)
        dest.write_bytes(gzip.compress(orjson.dumps(result), 1))
        print(tag, len(batch), result["seconds"], flush=True)


if __name__ == "__main__":
    torch.set_num_threads(1)
    if sys.argv[1] == "accept":
        acceptance()
    else:
        panel(list(map(int, sys.argv[3:])), int(sys.argv[2]))

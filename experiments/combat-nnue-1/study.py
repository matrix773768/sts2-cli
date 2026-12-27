"""Exercise the original SOLVE-10 menus and recursion at fixed seeds and matched work."""

from env1 import *
import csv, collections, subprocess, time, gzip
import numpy as np
from contextlib import ExitStack

MODES = ("full", "lazy", "eager", "snapshot")
FIELDS = "winner key initial initial_nodes initial_ends first_ns first_pool_ns nodes edges ends added fresh extra_ns left discover trials cuts decisions revised inner_add inner_won net_calls net_ns walks actions turns events forced tail_nodes tail_edges cache".split()
PREV = REPO / "docs/combat-solve-10"
STUDENT = OUT / "combat2/study"
GENERAL = OUT / "data/study"


def lock(d, build):
    guard()
    files = [
        PREV / "POOL.csv",
        PREV / "WEIGHTS.txt",
        build / "experiment.rs",
        *(build / (m + ".exe") for m in MODES),
    ]
    freeze = {}
    for loc, kind in [(GENERAL, "C"), (STUDENT, "P")]:
        winner = read(loc / "pick.json")["pick"]
        freeze[kind] = winner
        files.append(loc / "pick.json")
        for arm in "ABC":
            f = loc / (arm + ".bin")
            x = f.read_bytes()
            assert sha(x) == read(loc / (arm + ".json"))["sha"] and x[:5] == b"NN01" + arm.encode()
            tagged = d / (kind + arm + ".bin")
            write(tagged, b"NN1" + kind.encode() + x[4:])
            files.extend([f, tagged, loc / (arm + ".pt"), loc / (arm + ".json")])
    write(
        d / "frozen.json",
        dict(
            pick=freeze,
            build=build.name,
            pins={str(f.relative_to(REPO.parent)): pin(f) for f in files},
            policy="E0 E1 E2 / 24 outer, 4 inner. Matched F,V. Resource / 8 slots, same 400 nodes. Four rotated blocks.",
        ),
    )
    print(freeze)


def panel():
    p = collections.defaultdict(list)
    with (PREV / "POOL.csv").open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["space"] == "shift" and row["room"] == "Normal":
                p[row["rank"]].append(row)
    assert len(p) == 28 and sum(map(len, p.values())) == 268
    for rank, rows in p.items():
        j = read(S10 / "admission" / f"{rank}.json")
        assert j["meta"]["rank"] == rank and j["meta"]["donor"] == rows[0]["donor"]
        assert j["state"][124] == 0 and j["meta"]["room"] == "Normal"
        assert [int(r["i"]) for r in rows] == list(range(len(rows)))
        # Only the already public code and opening go across the policy boundary.
        yield rank, " ".join(map(str, j["code"] + j["state"])), rows


def paths(rows):
    words = [bytes(map(int, r["path"].split())) for r in rows]
    return [(int.from_bytes(w, "little"), len(w)) for w in words]


class Engine:
    def __init__(self, folder, mode, arm="", old=False):
        info = read(folder / "frozen.json")
        build = OUT / info["build"]
        model = folder / ("P" + (arm or info["pick"]["P"]) + ".bin")
        exe = build / (mode + ".exe")
        for f in [exe, model]:
            assert pin(f) == info["pins"][str(f.relative_to(REPO.parent))]
        self.p = subprocess.Popen(
            [exe, model], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
        )
        if old:
            self.lines("old " + (PREV / "WEIGHTS.txt").read_text().strip())

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.p.stdin.close()
        self.p.stdout.close()
        assert self.p.wait(timeout=10) == 0

    def lines(self, msg):
        self.p.stdin.write(msg + "\n")
        self.p.stdin.flush()
        out = []
        while True:
            s = self.p.stdout.readline()
            if not s:
                raise RuntimeError("math worker failed")
            if s.strip() == "end":
                return out
            out.append(s.split())

    def price(self, wire, choices, depth, flags=0, kind=1, n=24, salt=0x64CB5):
        cfg = [2, 3, 5, 6, 400, 4, n, depth, 3, 4, kind, salt, len(choices)]
        msg = " ".join(map(str, [*cfg, *sum((list(t) for t in choices), [])]))
        t = time.perf_counter_ns()
        rows = self.lines(f"price {wire} {flags} {msg}")
        wall = time.perf_counter_ns() - t
        assert rows[-1][0] == "Z" and rows[-2][0] == "Q"
        stats = dict(zip(FIELDS, map(int, rows[-2][1:]), strict=True))
        stats.update(
            dict(zip(["ns", "carry", "front", "offer"], map(int, rows[-1][1:]), strict=True)),
            wall=wall,
        )
        vals = [int(r[2]) for r in rows if r[0] == "V"]
        plan = {(r[1], r[2]): r[3:] for r in rows if r[0] == "D"}
        bills = [list(map(int, r[1:])) for r in rows if r[0] == "R"]
        assert len(vals) == len(choices) and min(vals) >= 0 and stats["cuts"] == 0
        if flags & 2:
            assert len(plan) == stats["cache"] and len(bills) == stats["net_calls"]
            assert all(k >= 0 and v >= 0 for k, v in bills)
        return dict(stats=stats, raw=vals, values=[v / (1000 * n) for v in vals]), plan, bills

    def dump(self, wire, choices):
        msg = " ".join(map(str, [len(choices), *sum((list(t) for t in choices), [])]))
        rows = self.lines(f"features {wire} 2 {msg}")
        assert len(rows) == len(choices) + 1
        return [list(map(float, r[1:])) for r in rows[:-1]]

    def generate(self, wire):
        out = self.lines("expand " + wire + " 0")
        sets = [[tuple(map(int, r[2:])) for r in out if r[:2] == ["M", i]] for i in ("0", "1")]
        assert len(sets[0]) == len(sets[1]) > 0
        union = list(dict.fromkeys(sum(sets, [])))
        prices = [self.price(wire, union, 0, kind=0, n=96, salt=s)[0] for s in [128117, 791129]]
        return dict(
            menus=[[union.index(t) for t in l] for l in sets],
            paths=union,
            estimates=prices,
            work=list(map(int, out[0][1:])),
        )


def same(a, b):
    assert a["raw"] == b["raw"]
    for k in [
        "winner",
        "trials",
        "decisions",
        "revised",
        "net_calls",
        "walks",
        "actions",
        "tail_nodes",
        "tail_edges",
        "cache",
    ]:
        assert a["stats"][k] == b["stats"][k], k


def compare(d, dest, pilot):
    # Warmup is included in numerical checks, never used for hyperparameter tuning.
    records = {}
    with ExitStack() as stack:
        engines = {m: stack.enter_context(Engine(d, m)) for m in MODES}
        old = stack.enter_context(Engine(d, "full", old=True))
        extra = {
            k: stack.enter_context(Engine(d, "full", k))
            for k in "ABC"
            if k != read(d / "frozen.json")["pick"]["P"]
        }
        for rank, wire, rows in panel():
            if pilot and len(records) >= 2:
                break
            ch = paths(rows)
            out = dict(dump=engines["full"].dump(wire, ch), arms={}, ref=rows)
            for depth in (0, 1, 2):
                k = f"E{depth}"
                orig = old.price(wire, ch, depth)[0]
                assert (
                    np.max(abs(np.array(orig["values"]) - [float(r[k]) for r in rows])) < 1.0e-5
                ), (rank, k, orig["values"])
                base, plan, bills = engines["full"].price(wire, ch, depth, 2)
                recon, allplan, _ = engines["full"].price(wire, ch, depth, 3)
                assert (
                    base["raw"] == recon["raw"]
                    and base["stats"]["winner"] == recon["stats"]["winner"]
                )
                assert all(allplan.get(s) == v for s, v in plan.items())
                for m in MODES[1:]:
                    test, p, b = engines[m].price(wire, ch, depth, 2)
                    same(base, test)
                    assert p == plan and b == bills
                out["arms"][k] = dict(
                    selected=base,
                    old=orig,
                    noprune=recon,
                    zeros=sum(y == 0 for _, y in bills),
                    proof=sha(json.dumps([sorted(plan.items()), bills]).encode()),
                    alternatives={a: e.price(wire, ch, depth)[0] for a, e in extra.items()},
                )
            # Fixed continuation after the chosen inner decisions, two fresh shifts.
            out["self"] = [
                [
                    engines["full"].price(wire, ch, depth, kind=2 if depth else 0, n=72, salt=s)[0]
                    for s in (0x3917F, 0xD41E9)
                ]
                for depth in (0, 1, 2)
            ]
            out["proposals"] = engines["full"].generate(wire)
            write(dest / (rank + ".gz"), gzip.compress(json.dumps(out).encode(), mtime=0))
            records[rank] = pin(dest / (rank + ".gz"))
            print(
                rank, len(ch), base["stats"]["net_calls"], base["stats"]["tail_edges"], flush=True
            )
    write(dest / "complete.json", records)


def benchmark(d, dest, blocks):
    # Keep every payload in its own binary. No per-quote tracing or cross-check in timed regions.
    allrows = list(panel())
    records = []
    with ExitStack() as stack:
        engines = [stack.enter_context(Engine(d, m)) for m in MODES]
        for e in engines:
            for _, wire, rows in allrows[:2]:
                e.price(wire, paths(rows), 2)
        for n in range(blocks):
            order = np.random.default_rng(12979 + n).permutation(len(allrows))
            block = []
            for j in order:
                rank, wire, rows = allrows[j]
                ch = paths(rows)
                runs = {}
                for a in range(4):
                    i = (int(j) + n + a) % 4
                    runs[MODES[i]] = engines[i].price(wire, ch, 2)[0]
                for run in runs.values():
                    same(run, runs["full"])
                block.append(dict(rank=rank, order=list(runs), runs=runs))
            write(dest / f"block{n}.json", block)
            records += block
            print(
                n,
                {
                    m: round(np.mean([x["runs"][m]["stats"]["ns"] for x in block]) / 1e6, 3)
                    for m in MODES
                },
                flush=True,
            )
    write(dest / "complete.json", dict(blocks=blocks, roots=len(records)))


if __name__ == "__main__":
    guard()
    folder = OUT / sys.argv[1]
    op = sys.argv[2]
    if op == "lock":
        lock(folder, OUT / sys.argv[3])
    elif op in ("pilot", "compare", "bench"):
        dest = folder / sys.argv[3]
        dest.mkdir(exist_ok=False)
        if op == "bench":
            benchmark(folder, dest, int(sys.argv[4]))
        else:
            compare(folder, dest, op == "pilot")

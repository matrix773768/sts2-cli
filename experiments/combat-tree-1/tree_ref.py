"""Small independent reference for a finite public decision tree. Python 3.9+."""
import argparse
import csv
import json
from fractions import Fraction as F
from functools import lru_cache
from itertools import product


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def hp(x):
    v = F(str(x))
    require(v >= 0, "negative cost or mass")
    return v


def solve(graph, depth, opened=None):
    """Return (root value, action, per-action values). None selects uniform depth.
    An explicit opened set contains (public node, action) pairs for a tree with
    complete local expansions. All edges go to public decisions or terminal.
    """
    require(isinstance(depth, int) and depth >= 0, "bad depth")
    nodes = graph["nodes"]

    @lru_cache(None)
    def visit(s, d):
        by_name = {}
        for a in nodes[s]:
            name = a["name"]
            require(name not in by_name, "duplicate action name")
            c = hp(a["paid"])
            leaf = hp(a["leaf"])
            branches = a["branches"]  # [] is terminal, all cost already paid
            if not branches:
                require(leaf == 0, "terminal with continuation price")
                by_name[name] = c
                continue
            mass = sum(hp(b[1]) for b in branches)
            require(mass == 1, "partial chance expansion or invalid mass")
            seen = {}
            for obs, p, edge_cost, t in branches:
                require(hp(p) > 0, "drop zero-mass records")
                hp(edge_cost)
                require(t is None or t in nodes, "unknown public decision")
                require(seen.setdefault(obs, t) == t,
                        "one observation maps to conflicting decisions")
            if d == 0 or (opened is not None and (s, name) not in opened):
                by_name[name] = c + leaf
            else:
                by_name[name] = c + sum(
                    hp(p) * (hp(loss) + (visit(t, d - 1)[0] if t is not None else 0))
                    for _, p, loss, t in branches
                )
        require(bool(by_name), "empty decision menu")
        winner = min(by_name, key=by_name.get)  # insertion order breaks ties
        return by_name[winner], winner, by_name

    return visit(graph["root"], depth)


def done(name, paid):
    return dict(name=name, paid=paid, leaf=0, branches=[])


def toy():
    # Illustrative prices only. The root names are not historical move IDs.
    return {"root": "start", "nodes": {
        "start": [done("A", 4),
                  dict(name="B", paid=1, leaf=5,
                       branches=[["red", "1/2", 0, "R"], ["blue", "1/2", 0, "S"]])],
        "R": [dict(name="attack", paid=0, leaf=0, branches=[["next", 1, 0, "X"]]),
              done("block", 8)],
        "S": [done("attack", 8), done("block", 4)],
        "X": [done("strike", 6), done("wait", 9)]
    }}


def display(g, max_depth):
    for d in range(max_depth + 1):
        value, name, quotes = solve(g, d)
        print("D%d" % d, "choice", name, "cost", str(value),
              "quotes", {a: str(v) for a, v in quotes.items()})


def self_test():
    g = toy()
    for d, winner, b in [(0, "A", 6), (1, "B", 3), (2, "A", 6), (3, "A", 6)]:
        v, a, q = solve(g, d)
        require((v, a, q) == (min(4, b), winner, {"A": 4, "B": b}), "bad backup")
    first = {("start", "B")}
    second = first | {("R", "attack")}
    for opened, d in [(set(), 0), (first, 1), (second, 2)]:
        require(solve(g, 2, opened) == solve(g, d), "partial tree has wrong value")
    # The same public state receives probability from two mutually exclusive branches.
    g = toy()
    g["nodes"]["start"][1]["branches"] = [
        ["red", "1/6", 1, "R"], ["red", "1/3", 1, "R"], ["blue", "1/2", 0, "S"]]
    require(solve(g, 1)[2]["B"] == F(7, 2), "mass or transition payment counted twice")
    require(solve(g, 2)[2]["B"] == F(13, 2), "shared child contribution missing")
    g["nodes"]["start"][1]["branches"] = [
        ["done", "1/4", 2, None], ["red", "3/4", 1, "R"]]
    require(solve(g, 1)[2]["B"] == F(9, 4), "terminal on chance edge")
    for edges in [[["red", "1/2", 1, "R"]],
                  [["same", "1/2", 0, "R"], ["same", "1/2", 0, "S"]]]:
        g["nodes"]["start"][1]["branches"] = edges
        try:
            solve(g, 1)
        except ValueError:
            pass
        else:
            raise RuntimeError("bad chance support accepted")
    # Without a reveal, one action is required across both hidden worlds.
    costs = [(0, 8), (8, 4)]
    with_info = 1 + sum(F(min(pair), 2) for pair in costs)
    no_info = 1 + min(sum(F(v, 2) for v in col) for col in zip(*costs))
    require((with_info, no_info) == (3, 5), "choice not conditioned on public information")
    # Independent selection and re-pricing in a two-action toy problem.
    draws = list(product([0, 8], repeat=2))
    selected = sum(F(min(x), len(draws)) for x in draws)
    repriced = sum(F(y[x.index(min(x))], len(draws) ** 2) for x in draws for y in draws)
    require((selected, repriced) == (2, 4), "min of noisy samples")
    print("PASS: backups, partial expansion, mass, hidden information, costs, rescore")
    display(toy(), 2)
    print("Public reveal vs hidden:", str(with_info), str(no_info))
    print("Selected estimates vs fresh evaluation:", str(selected), str(repriced))


def history(path):
    """Check a frozen historical summary, not game rules or tree optimality."""
    with open(path, encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    only = [r for r in rows if r["room"] == "Weak" and r["d"] in ("0", "1", "2")
            and r["optimal"] and r["chosen_cost"]]
    tab = {(r["rank"], int(r["d"])): r for r in only}
    require(len(only) == len(tab), "duplicate rows")
    roots = sorted({r for r, _ in tab if all((r, d) in tab for d in range(3))})
    require(len(roots) == 27, "expected 27 complete historical Weak roots")
    cols = ("optimal", "chosen_cost")
    for d, expected in enumerate([(6.187, 8.177), (5.588, 6.723), (5.425, 6.066)]):
        means = [sum(F(tab[r, d][col]) for r in roots) / len(roots) for col in cols]
        require([round(float(m), 3) for m in means] == list(expected), "historical mean")
        print("Weak", d, *("%.6f" % float(m) for m in means))
        row = tab["21585", d]
        diff = F(row["chosen_cost"]) - F(row["optimal"])
        require(diff == F(["0", "2.5091947", "4.2961883"][d]), "21585 mismatch")
        print("21585", d, row["path"], "gap %.7f" % float(diff))
    print("PASS: historical table only")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--opt-csv", help="path to the frozen SOLVE-10 OPT.csv")
    ap.add_argument("--tree", help="one finite tree in the example JSON format")
    ap.add_argument("--depth", type=int, default=2)
    args = ap.parse_args()
    self_test()
    if args.opt_csv:
        history(args.opt_csv)
    if args.tree:
        with open(args.tree, encoding="utf-8-sig") as stream:
            graph = json.load(stream, parse_float=str)
        display(graph, args.depth)

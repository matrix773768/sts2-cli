"""Cold audit from external rows, public table facts and raw root prices. No training imports."""

from env1 import *
import csv, gzip, orjson, subprocess, collections, itertools
import numpy as np
import torch
from public_memory import PublicDelta
from encode import Inventory, card_table


def project(board, deck):
    # Deliberately avoid the collecting inventory and its global id cache.
    table = list(deck)
    mapping = dict(board)
    for z in ("discard", "top", "exhaust", "hand", "play", "bottom"):
        mapping[z] = list(range(len(table), len(table) + len(board[z])))
        table.extend(board[z])
    mapping["bag"] = []
    for c, n in board["bag"]:
        mapping["bag"].append((len(table), n))
        table.append(c)
    inv = Inventory()
    ix = inv.board(mapping, list(range(len(deck))), card_table(table))
    return np.array([inv.table[i] for i in ix], dtype="f4")


def audit_c(z):
    loc = OUT / "data"
    cold = z / "boards64"
    obs = np.load(loc / "menus.npz")
    bank = obs["bank"]
    idx = obs["idx"]
    roots = obs["roots"]
    data = read(loc / "menus.json")
    tab = list(csv.DictReader((cold / "records.csv").open()))
    arm = read(z / "frozen.json")["pick"]["C"]
    out = np.fromfile(cold / (arm + ".out"), "<f4").reshape(-1, 4)
    teacher = np.load(loc / "features.npz")
    assert all(
        pin(loc / k) == read(loc / "teacher.json")[v]
        for k, v in [("features.npz", "features"), ("stem.bin", "stem")]
    )
    assert not any(np.isnan(out).flatten())
    cursor = 0
    audit = collections.Counter()
    ngains = collections.defaultdict(list)
    prev = None
    for rec in tab:
        j = int(rec["root"])
        m = data["menus"][j]
        if prev != m["src"]:
            path, h = data["sources"][m["src"]]
            raw = (LOG / path).read_bytes()
            assert sha(raw) == h
            rows = orjson.loads(gzip.decompress(raw))["rows"]
            prev = m["src"]
        row = rows[m["row"]]
        assert row["verified"] and row["seed"] == m["seed"] and split(row["seed"]) == 2
        root = row["group"]["public"]["board"]
        assert np.array_equal(project(root, row["deck"]), bank[roots[j][roots[j] > 0]])
        last = root
        n = m["n"]
        pos = m["start"]
        fee = []
        for k, i in enumerate(m["which"]):
            b = row["group"]["menu"]["options"][i]["end"]
            assert b["phase"] == "PlayerTurnStart" and not b["terminal"]
            fee.append(-b["hp"])
            patch = PublicDelta.between(root, b)
            assert patch.apply(root) == b and patch.apply(b, True) == root
            assert PublicDelta.between(last, b).apply(last) == b
            last = b
            fact = project(b, row["deck"])
            ids = idx[pos + k]
            assert np.array_equal(fact, bank[ids[ids > 0]])
            audit["checked"] += 1
            audit["fields"] += len(patch.updates)
            audit["ordered"] += int(bool(b["top"] or b["bottom"]))
        t = teacher["y"][pos : pos + n] + fee
        student = out[cursor : cursor + n, 1] + fee
        best, chosen = t.argmin(), student.argmin()
        assert best == int(rec["best"]) and chosen == int(rec["chosen"])
        assert abs(t[chosen] - t[best] - float(rec["regret"])) < 0.00002
        if m["pair"]:
            gains = []
            for number, (i, ys) in enumerate(m["pair"]):
                r = row["group"]["mix"]["routes"][number]
                raw = row["group"]["menu"]["options"][i]
                assert (
                    raw["actions"] == r["path"] and r["endpoint"] == raw["end"] and r["native"] == i
                )
                values = [
                    a["fight"]["hp"] if a["fight"]["win"] else 0
                    for a in row["group"]["labels"]
                    if a["candidate"] == r["id"] and a["verified"]
                ]
                assert values == ys and len(ys) == int(rec["pair_n"])
                gains.append(np.mean(ys))
            both = [m["which"].index(i) for i, _ in m["pair"]]
            delta = gains[student[both].argmin()] - gains[t[both].argmin()]
            assert delta == float(rec["gain"])
            ngains[m["arm"]].append(delta)
        cursor += n
    assert cursor == len(out)
    assert len(tab) == sum(m["split"] == 2 for m in data["menus"])
    return dict(audit, paired={k: [len(v), float(sum(v))] for k, v in ngains.items()})


def path_audit(z):
    # Recompute the unnormalized network from its frozen tensors with an
    # independent batch implementation, then reprice E0 in milli-HP.
    loc = OUT / "combat2"
    which = read(z / "frozen.json")["pick"]["P"]
    state = torch.load(loc / "study" / (which + ".pt"), map_location="cpu", weights_only=True)[
        "state"
    ]

    def layer(name, v):
        return v @ state[name + ".weight"].T + state[name + ".bias"]

    a = collections.Counter()
    raw = []
    unseen = 0
    for rank, h in read(z / "panel/complete.json").items():
        path = z / "panel" / f"{rank}.gz"
        assert pin(path) == h
        r = read_gz(path)
        row = r["ref"]
        for candidate, ref, v in zip(
            r["dump"], row, r["arms"]["E0"]["selected"]["raw"], strict=True
        ):
            spent = candidate[0]
            assert spent == int(ref["paid"])
            if len(candidate) == 1:
                a["terminal"] += 1
                assert v == int(spent) * 24000
            else:
                raw.append(candidate)
                assert v == (int(spent) * 1000 + int(candidate[2])) * 24
        for k in ("E0", "E1", "E2"):
            pair = r["arms"][k]
            checked = pair["selected"]
            allmoves = pair["noprune"]
            a[k + "_actions"] += len(row)
            assert allmoves["raw"] == checked["raw"]
            assert allmoves["stats"]["winner"] == checked["stats"]["winner"]
            a[k + "_saved_calls"] += allmoves["stats"]["net_calls"] - checked["stats"]["net_calls"]
            a[k + "_saved_trials"] += allmoves["stats"]["trials"] - checked["stats"]["trials"]
            a[k + "_bills"] += checked["stats"]["net_calls"]
            a[k + "_zero"] += pair["zeros"]
            for m in [
                checked,
                allmoves,
                pair["old"],
                *pair["alternatives"].values(),
                *sum(r["self"], []),
            ]:
                assert min(m["raw"]) >= 0 and m["stats"]["cuts"] == 0
            assert (
                max(abs(v / 24000 - float(b[k])) for v, b in zip(pair["old"]["raw"], row)) < 0.00001
            )
        unseen += len(set(r["proposals"]["menus"][1]) - set(r["proposals"]["menus"][0]))
    assert len(raw) == 265 and a["terminal"] == 3
    x0 = torch.tensor(raw, dtype=torch.float32)
    actual = x0[:, 3:]
    x = ((actual - state["mean"]) * state["inv"]).clip(-8, 8)
    h = layer("player", torch.cat((x[:, 40:104], x[:, 341:]), 1))
    c = layer("static", x[:, :40])
    if which != "A":
        gain, bias = layer("mix", c.relu()).split(32, dim=-1)
        h = h * (1 + gain.clip(-2, 2) / 4) + bias
    else:
        h = h + c
    if which == "C":
        w = layer("query", x[:, 341:]).clip(-2, 2)
        h += layer("cross", torch.einsum("brq,bq->br", x[:, 104:136].reshape(-1, 8, 4), w))
    h = h.relu()
    parts = []
    for e in range(5):
        u = layer("enemy", torch.cat([x[:, 136 + 40 * e : 176 + 40 * e], h], 1)).relu()
        parts.append(u * actual[:, 336 + e, None])
    y = torch.cat([h, sum(parts), torch.stack(parts).max(0).values, x[:, 341:]], 1)
    output = layer("value", layer("head", y).relu()).flatten() * 8.0
    err = (output - x0[:, 1]).abs().max().item()
    assert err < 0.001 and (output.relu() * 1000 - x0[:, 2]).abs().max().item() < 0.65
    # With a signed continuation the first partial sum would incorrectly exclude option 2.
    assert 7 >= 3 + 3 and 7 - 5 < 3 + 3
    # Exhaust all 2x2 nonnegative price matrices on a small integer grid including ties.
    for costs in itertools.product(range(7), repeat=4):
        first = costs[0] + costs[1]
        pick = 0 if first == 0 or costs[2] >= first else int(costs[2] + costs[3] < first)
        assert pick == int(sum(costs[2:]) < first)
    return dict(a, max_error=err, new=unseen, negative_before_projection=int((x0[:, 1] < 0).sum()))


def read_gz(f):
    return orjson.loads(gzip.decompress(f.read_bytes()))


def check_clock(z):
    base = z / "timing"
    modes = ["full", "lazy", "eager", "snapshot"]
    orders = collections.defaultdict(set)
    for b in range(4):
        data = read(base / f"block{b}.json")
        assert len(data) == 28
        for rec in data:
            ref = read_gz(z / "panel" / (rec["rank"] + ".gz"))["arms"]["E2"]["selected"]
            for mode in modes:
                orders[mode, rec["rank"]].add(rec["order"].index(mode))
                v = rec["runs"][mode]
                assert ref["raw"] == v["raw"]
                for k in (
                    "winner",
                    "net_calls",
                    "tail_edges",
                    "cache",
                    "walks",
                    "trials",
                    "revised",
                    "decisions",
                ):
                    assert ref["stats"][k] == v["stats"][k]
    assert len(orders) == 112 and all(len(s) == 4 for s in orders.values())
    return dict(paired=len(orders) * 4)


def reject_cross_load(z):
    for cmd in ([z / "boards2/board.exe", z / "PC.bin"], [OUT / "build4/full.exe", z / "CA.bin"]):
        r = subprocess.run(cmd, input=b"", stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert r.returncode and b"objective" in r.stderr


if __name__ == "__main__":
    z = OUT / sys.argv[1]
    for token, h in read(z / "frozen.json")["pins"].items():
        assert pin(REPO.parent / token) == h
    proof = {}
    if "clock" in sys.argv:
        proof = check_clock(z)
        write(z / "clock-audit.json", proof)
    else:
        torch.set_num_threads(1)
        proof["math"] = path_audit(z)
        reject_cross_load(z)
        proof["public"] = audit_c(z)
        write(z / "cold-audit.json", proof)
    print(proof)

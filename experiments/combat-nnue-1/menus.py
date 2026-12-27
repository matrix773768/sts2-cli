"""Project verified production menus to the exact observation format used by J-B."""

from env1 import *
import gzip, orjson, collections, time
from encode import Inventory, card_table, np


class Public(Inventory):
    def __init__(self):
        super().__init__()
        self.cards, self.ids = [], {}

    def card(self, c):
        key = orjson.dumps(c, option=orjson.OPT_SORT_KEYS)
        if key not in self.ids:
            self.ids[key] = len(self.cards)
            self.cards.extend(card_table([c]))
        return self.ids[key]

    def project(self, b, deck):
        v = b.copy()
        for k in ("hand", "play", "top", "bottom", "discard", "exhaust"):
            v[k] = list(map(self.card, b[k]))
        v["bag"] = [(self.card(c), n) for c, n in v["bag"]]
        return self.board(v, deck, self.cards)


def rule(b):
    es = b["enemies"]
    atk = [a * h for e in es for a, h in [e["attack"] or (0, 0)]]
    # Absolute public resources. Enemy binding lives in the separate entity groups.
    return [
        b["hp"] / 80,
        b["block"] / 20,
        b["energy"] / 4,
        dict(b["powers"]).get("Strength", 0) / 5,
        sum(e["hp"] for e in es) / 60,
        min(e["hp"] for e in es) / 40,
        len(es) / 3,
        sum(e["block"] for e in es) / 20,
        sum(atk) / 30,
        max(atk) / 20,
        sum(dict(e["powers"]).get("Vulnerable", 0) for e in es) / 4,
        sum(dict(e["powers"]).get("Weak", 0) for e in es) / 4,
        sum(n for c, n in b["bag"]) / 15,
        len(b["discard"]) / 15,
        len(b["top"]) / 4,
        len(b["potions"]) / 3,
    ]


def sources():
    for f in sorted((LOG / "rep14-loop-1/first/production/FIX").glob("??/*.json.gz")):
        yield "FIX", f
    for j in range(1, 4):
        for f in sorted(
            (LOG / f"rep14-loop-2-large/first/production/gen-{j:02}").glob("wave-????/*.json.gz")
        ):
            yield f"G{j}", f


def paired(g, opts):
    # Only audited, fully observed continuations matched by action and endpoint.
    labels = collections.defaultdict(list)
    for l in g["labels"]:
        if not l.get("verified") or l["status"] not in ("BattleVictory", "BattleDefeat"):
            return []
        labels[l["candidate"]].append(l["fight"]["hp"] if l["fight"]["win"] else 0)
    out = []
    for t in g["mix"]["routes"]:
        i = t["native"]
        if (
            t["family"] != "D"
            or t["budget"] != 96
            or t["id"] not in labels
            or i not in opts
            or t["endpoint"] != opts[i]["end"]
            or t["path"] != opts[i]["actions"]
        ):
            return []
        out.append([i, labels[t["id"]]])
    return out if len(out) == 2 and len(out[0][1]) == len(out[1][1]) else []


def dataset(name, small=False):
    guard()
    inv = Public()
    files, boards, meta, rules, roots = [], [], [], [], []
    stats = collections.Counter()
    start = time.time()
    for j, (tag, f) in enumerate(sources()):
        if small and j % 200 >= 4:
            continue
        buf = f.read_bytes()
        files.append([str(f.relative_to(LOG)), sha(buf)])
        for n, r in enumerate(orjson.loads(gzip.decompress(buf))["rows"]):
            g = r.get("group")
            if not g or r["room"] not in ("Normal", "Weak"):
                continue
            assert r["verified"] and r["deck"] == g["public"]["deck"]
            deck = list(map(inv.card, r["deck"]))
            m = g["menu"]
            opts = {i: t for i, t in enumerate(m["options"]) if not t["end"]["terminal"]}
            if len(opts) < 2:
                stats["short"] += 1
                continue
            root = g["public"]["board"]
            a = len(boards)
            for i, t in opts.items():
                b = t["end"]
                assert b["phase"] == "PlayerTurnStart" and b["enemies"] and len(b["enemies"]) <= 5
                boards.append(inv.project(b, deck))
                rules.append(rule(b))
            roots.append(inv.project(root, deck))
            pair = paired(g, opts)
            stats[tag] += 1
            stats["paired"] += int(bool(pair))
            stats["states"] += len(opts)
            meta.append(
                dict(
                    src=len(files) - 1,
                    row=n,
                    arm=tag,
                    seed=r["seed"],
                    split=split(r["seed"]),
                    room=r["room"],
                    start=a,
                    n=len(opts),
                    which=list(opts),
                    pair=pair,
                    historic=[m["scores"][i] for i in opts] if tag == "FIX" else None,
                )
            )
        if j % 200 == 0:
            print(j, len(meta), len(boards), round(time.time() - start, 1), flush=True)
    assert boards

    def packed(rows):
        x = np.zeros((len(rows), max(map(len, rows))), dtype="i4")
        for i, row in enumerate(rows):
            x[i, : len(row)] = row
        return x

    loc = OUT / name
    loc.mkdir(exist_ok=False)
    np.savez(
        loc / "menus.npz",
        bank=np.array(inv.table, "f4"),
        idx=packed(boards),
        roots=packed(roots),
        rules=np.array(rules, "f4"),
    )
    write(loc / "menus.json", dict(sources=files, menus=meta, counts=stats))
    print(stats, len(inv.table), len(inv.cards), round(time.time() - start, 1))


if __name__ == "__main__":
    dataset(sys.argv[1], "smoke" in sys.argv)

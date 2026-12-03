"""World-cluster paired errors, combat outcomes and common-menu rankings."""

import collections, gzip, json, itertools
import numpy as np
from encode import ASSETS, OUT, DATA

LOG = ASSETS / "experiment-logs/rep12a-v1"
SIZES = [4096, 16384, 65536, 262144]


def read(p):
    raw = p.read_bytes()
    return json.loads(gzip.decompress(raw) if p.suffix == ".gz" else raw)


def save(name, obj):
    (OUT / name).write_text(
        json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=1), encoding="utf8"
    )


def clustered(world, values):
    keys, ix = np.unique(world, return_inverse=True)
    n = np.bincount(ix)
    v = np.bincount(ix, weights=values)
    rng = np.random.default_rng(12012)
    draws = rng.integers(len(n), size=(3000, len(n)))
    lo, hi = np.quantile(v[draws].sum(1) / n[draws].sum(1), [0.025, 0.975])
    return dict(
        mean=float(v.sum() / n.sum()), ci95=[float(lo), float(hi)], worlds=len(n), n=int(n.sum())
    )


def offline():
    data = read(LOG / "confirm-predictions.json.gz")
    meta = data["meta"]
    y = np.array(data["target"])
    world = np.array([r[0] for r in meta])
    errors = {k: np.array(v) - y for k, v in data["pred"].items()}
    builds = {}
    for path in sorted((DATA / "confirm").glob("*.gz")):
        for w in read(path):
            for f in w["settled"]:
                deck = [w["cards"][cid] for cid in f["deck"]]
                upgrades = sum(c["level"] > 0 for c in deck)
                powers = sum(c["card_type"] == "Power" for c in deck)
                builds[w["world"], f["entry_step"]] = (
                    f"upgrade_count/{min(3,upgrades)}",
                    f"power_cards/{min(2,powers)}",
                )
    buckets = collections.defaultdict(list)
    for i, (w, f, s, room, enc, h, t, d, drinks, belt) in enumerate(meta):
        if not drinks and not belt:
            buckets["empty_entry_and_no_drink"].append(i)
        for key in (
            *builds[w, f],
            "all",
            "room/" + ("ordinary" if room in ("Normal", "Weak") else room),
            "potions/" + ("used" if drinks else "unused"),
            "belt/" + ("present" if belt else "empty"),
            "deck/" + ("<=12" if d <= 12 else "13-16" if d <= 16 else "17+"),
            "turn/" + ("2-3" if t <= 3 else "4-6" if t <= 6 else "7+"),
            "hp/" + ("<=25" if h <= 25 else "26-50" if h <= 50 else "51+"),
            "enc/" + enc,
        ):
            buckets[key].append(i)
    result = {}
    for name, indices in buckets.items():
        by = {}
        for k, e in errors.items():
            err = e[indices]
            by[k] = dict(
                mae=float(abs(err).mean()),
                rmse=float(np.sqrt((err**2).mean())),
                bias=float(err.mean()),
            )
        result[name] = dict(n=len(indices), models=by)
        if name in ("all", "potions/unused", "belt/empty"):
            result[name]["mae_large_minus_small"] = clustered(
                world[indices], np.abs(errors["262144"][indices]) - np.abs(errors["4096"][indices])
            )
    save("offline-strata.json", result)


def summarize(blocks):
    rows = [r for b in blocks for r in b["rows"]]
    world = [r["world"] for r in rows]
    win = [r["win"] for r in rows]
    menus = [m for r in rows for m in r["menus"]]
    competing = [m for m in menus if m["count"] >= 2]
    k = len(competing)
    return dict(
        worlds=len(set(world)),
        fights=len(rows),
        wins=sum(win),
        deaths=len(rows) - sum(win),
        win_rate=np.mean(win),
        loss_hp=np.mean([r["entry"] - r["hp"] for r in rows]),
        hp=np.mean([r["hp"] for r in rows]),
        drinks=sum(r["potions"] for r in rows),
        decision_actions=sum(len(r["actions"]) for r in rows),
        attempted_menus=len(menus),
        menu_counts=dict(collections.Counter(m["count"] for m in menus)),
        competitive=k,
        changed=sum(m["chosen"] != 0 for m in competing),
        candidate_rank_counts=dict(
            collections.Counter(m["options"][m["chosen"]]["rank"] for m in competing)
        ),
        counters=np.sum([m["counters"] for m in menus], axis=0).tolist() if menus else [],
        gen_seconds=sum(m["generation_ns"] for m in menus) / 1e9,
        infer_seconds=sum(m["inference_ns"] for m in competing) / 1e9,
    )


def search():
    arms = {}
    for tag in (0, 4096, 262144):
        result = read(LOG / f"live2-{tag}.json.gz")
        arms[tag] = [r for b in result["blocks"] for r in b["rows"]]
    clean = {(r["world"], r["entry_step"]) for r in arms[0] if r["potions"] == 0}
    for rr in arms.values():
        clean &= {(r["world"], r["entry_step"]) for r in rr if r["potions"] == 0}
    summary = {}
    audit = []
    for name, cond in [
        ("primary", lambda w: w < 4230000256),
        ("replication", lambda w: w >= 4230000256),
        ("pooled", lambda w: True),
        ("no_drinks_all_arms", lambda w: True),
    ]:
        by = {
            a: [
                r
                for r in group
                if cond(r["world"])
                and (name != "no_drinks_all_arms" or (r["world"], r["entry_step"]) in clean)
            ]
            for a, group in arms.items()
        }
        stats = {a: summarize([{"rows": rr}]) for a, rr in by.items()}
        for a, rr in by.items():
            assert [(r["world"], r["entry_step"]) for r in rr] == [
                (r["world"], r["entry_step"]) for r in by[0]
            ]
        pairs = {}
        for a, b in ((4096, 0), (262144, 0), (262144, 4096)):
            hp = [x["hp"] - y["hp"] for x, y in zip(by[a], by[b])]
            wins = [int(x["win"]) - int(y["win"]) for x, y in zip(by[a], by[b])]
            w = [r["world"] for r in by[a]]
            pairs[f"{a}-{b}"] = dict(
                hp=clustered(w, hp),
                wins=clustered(w, wins),
                better=sum(x > 0 for x in hp),
                worse=sum(x < 0 for x in hp),
                tied=hp.count(0),
                rescue=wins.count(1),
                extra_death=wins.count(-1),
            )
        summary[name] = dict(arms=stats, pairs=pairs)
    for sm, lg in zip(arms[4096], arms[262144]):

        def mapping(r):
            actions = [x[1] for x in r["actions"]]
            return {tuple(actions[: m["step"]]): m for m in r["menus"] if m["count"] >= 2}

        small, large = mapping(sm), mapping(lg)
        for k in small.keys() & large.keys():
            x, y = small[k], large[k]
            assert x["options"] == y["options"]
            audit.append(
                dict(
                    world=sm["world"],
                    entry_step=sm["entry_step"],
                    prefix=k,
                    small=x["w"],
                    large=y["w"],
                    first=x["chosen"],
                    second=y["chosen"],
                )
            )
    (LOG / "common-menu-ranks.json.gz").write_bytes(gzip.compress(json.dumps(audit).encode(), 1))
    summary["common_menus"] = dict(
        n=len(audit), changed=sum(a["first"] != a["second"] for a in audit)
    )
    summary["wall_seconds"] = {a: read(LOG / f"live2-{a}.json.gz")["seconds"] for a in arms}
    save("search-stats.json", summary)


if __name__ == "__main__":
    offline()
    search()

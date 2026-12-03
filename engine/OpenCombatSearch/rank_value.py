"""Evaluate models on exactly the same native-replayed menus and frozen-continuation terminal HP."""

from collections import defaultdict
from itertools import combinations
from runner import *
from statistics_value import clustered


def main(stage, split, n):
    torch.set_num_threads(1)
    oldscore, newscore = Score(), Score(True)
    decks = {(j["seed"], len(j["prefix"])): f["deck_def"] for j, f in roots(split, n)}
    groups = defaultdict(list)
    ledger = []
    max_repro = 0.0
    for path in sorted((LOG / (stage + "-replay")).glob("*.gz")):
        by = defaultdict(list)
        for m in read(path)["rows"]:
            by[m["world"], m["entry"]].append(m)
        for root, menus in by.items():
            states = {}
            for m in menus:
                for o in m["options"]:
                    states.setdefault(orjson.dumps(o["end"]), o["end"])
            keys = list(states)
            values = {}
            for j in range(0, len(keys), 64):
                chunk = keys[j : j + 64]
                boards = [states[k] for k in chunk]
                v = [model.values(boards, decks[root]) for model in (oldscore, newscore)]
                values.update(zip(chunk, zip(*v)))
            for m in menus:
                opts = m["options"]
                if len(opts) < 2:
                    continue
                for o in opts:
                    o["pair"] = values[orjson.dumps(o["end"])]
                    for a, s in o["scores"].items():
                        max_repro = max(max_repro, abs(s - o["pair"][int(a in "DE")]))
                st = {"union": opts, "live_only": [o for o in opts if not o["end"].get("terminal")]}
                for name, arms in (("original", "BD"), ("open", "CE")):
                    st[name] = [
                        o for o in opts if any(a in arms for a in o.get("arms", o["scores"]))
                    ]
                for name, subset in st.items():
                    if len(subset) < 2:
                        continue
                    gap = [[], []]
                    acc = [[], []]
                    h = [o["hp"] for o in subset]
                    for x, y in combinations(subset, 2):
                        delta = x["hp"] - y["hp"]
                        for i in range(2):
                            pred = x["pair"][i] - y["pair"][i]
                            gap[i].append(pred - delta)
                            if delta:
                                sign = pred * delta
                                acc[i].append(1 if sign > 0 else 0.5 if sign == 0 else 0)
                    result = dict(
                        world=root[0], options=len(h), pairs=len(gap[0]), non_ties=len(acc[0])
                    )
                    for i, model in enumerate(("old", "new")):
                        chosen = max(range(len(h)), key=lambda j: subset[j]["pair"][i])
                        err = np.asarray(gap[i])
                        result[model] = dict(
                            mae=float(abs(err).mean()),
                            mse=float((err**2).mean()),
                            regret=max(h) - h[chosen],
                            accuracy=float(np.mean(acc[i])) if acc[i] else None,
                        )
                    groups[name].append(result)
                ledger.append(
                    dict(
                        world=root[0],
                        entry=root[1],
                        prefix=m["prefix"],
                        scores=[dict(path=o["path"], actual=o["hp"], w=o["pair"]) for o in opts],
                    )
                )
    summary = {}
    for name, rows in groups.items():
        d = dict(
            menus=len(rows),
            options=sum(r["options"] for r in rows),
            pairs=sum(r["pairs"] for r in rows),
            unequal_HP_pairs=sum(r["non_ties"] for r in rows),
        )
        for metric in ("mae", "mse", "regret", "accuracy"):
            valid = [r for r in rows if r["old"][metric] is not None]
            for model in ("old", "new"):
                v = np.mean([r[model][metric] for r in valid])
                d[model + "_" + ("rmse" if metric == "mse" else metric)] = float(
                    np.sqrt(v) if metric == "mse" else v
                )
            if metric != "mse":
                d["delta_" + metric] = clustered(
                    [r["world"] for r in valid],
                    [r["new"][metric] - r["old"][metric] for r in valid],
                )
        summary[name] = d
    write(LOG / (stage + "-common-scores.json.gz"), ledger)
    write(OUT / (stage + "-ranking.json"), dict(groups=summary, max_rebatch_drift=max_repro))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))

"""Score the archived diagnostic menus only after development choices are sealed."""

from panel import *


def main():
    sealed = json.loads((OUT / "sealed.json").read_bytes())
    models = {n: Scorer(n) for n in map(int, sealed["models"])}
    source = LOG / "case-menus.json.gz"
    menus = orjson.loads(gzip.decompress(source.read_bytes()))
    report = {}
    for turn in (1, 4, 5):
        group = [m for m in menus if m["turn"] == turn]
        k = len(group)
        summary = []
        for i, m in enumerate(group):
            b = m["board"]
            summary.append(
                dict(
                    id=i,
                    plan=m["plan"],
                    physical=m["physical"],
                    hp=b["hp"],
                    block=b["block"],
                    powers=b["powers"],
                    enemies=[
                        {k: e[k] for k in ("kind", "hp", "powers", "visible_intents", "attack")}
                        for e in b["enemies"]
                    ],
                    settled_reference=m["terminal_hp"],
                    zone_counts={
                        z: len(b[z])
                        for z in ("hand", "top", "bottom", "discard", "exhaust", "play")
                    },
                    unseen=sum(n for c, n in b["bag"]),
                    w={},
                    rank={},
                )
            )
        for n, model in models.items():
            ws = model.values([m["board"] for m in group], group[0]["deck"])
            assert all(m["deck"] == group[0]["deck"] for m in group)
            for i, w in enumerate(ws):
                summary[i]["w"][n] = w
                summary[i]["rank"][n] = 1 + sum(x > w for x in ws)
        report[turn] = {
            "legal": k,
            "unique_public_boards": len(
                {orjson.dumps(m["board"], option=orjson.OPT_SORT_KEYS) for m in group}
            ),
            "rows": summary,
        }
    value.save(
        OUT / "case-review.json",
        dict(
            seed=4015134112,
            entry_hp=81,
            settled_hp=18,
            original_actions=35,
            source=assets.entry(source),
            turns=report,
        ),
    )


if __name__ == "__main__":
    main()

"""Content-addressed natural experience index and independent deterministic tape replay."""

import concurrent.futures, collections
from collect import *
from encode import simple_draw, card_table


def resource_pack(paths):
    split = paths[0].parent.name
    dest = assets.resolve("trajectories/rep12a-v1") / "resources" / split / (paths[0].name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    worlds = [w for p in paths for w in orjson.loads(gzip.decompress(p.read_bytes()))]
    if dest.exists():
        replays = orjson.loads(gzip.decompress(dest.read_bytes()))
    else:
        replays = simulate(
            [dict(seed=w["world"], restore_resources=True, physical=w["tape"]) for w in worlds],
            None,
            exe=EXE.with_name("rep12a_resources.exe"),
        )
        tmp = dest.with_suffix(".writing")
        tmp.write_bytes(gzip.compress(orjson.dumps(replays), 1))
        tmp.replace(dest)
    counts = collections.Counter()
    diffs = []
    for w, q in zip(worlds, replays):
        assert q["world"] == w["world"]
        assert q["settled"] == [[f["actions"][-1][0], f["hp"], f["win"]] for f in w["settled"]]
        last_settled = q["settled"][-1][0] if q["settled"] else -1
        complete = [row for row in q["cs"] if row[0] <= last_settled]
        counts["unresolved_C_excluded"] += len(q["cs"]) - len(complete)
        assert complete == [[s, b["hp"]] for f in w["settled"] for s, b in f["cs"]]
        cs = collections.defaultdict(list)
        for step, n in q["draws"]:
            cs[step].append(n)
        cards = card_table(w["cards"])
        resources = dict(q["events"])
        now = resources[0]
        for f in w["settled"]:
            counts["fights"] += 1
            counts[f["room"]] += 1
            counts["empty_entry"] += not f["before"][3]
            counts["zero_drinks"] += not f["potions"]
            counts["death"] += not f["win"]
            counts["C"] += len(f["cs"])
            for s, b in f["cs"]:
                counts["negative_labels"] += b["hp"] < f["hp"]
                if simple_draw(b, f["deck"], cards):
                    counts["simple_exact"] += 1
                    if cs[s] != [5]:
                        counts["draw_mismatch"] += 1
                        if len(diffs) < 3:
                            diffs.append((w["world"], s, cs[s]))
                idx = max(k for k in resources if k <= s)
                deck = [q["cards"][i] for i in resources[idx]["deck"]]
                if deck != [w["cards"][i] for i in f["deck"]]:
                    counts["deck_changed_before_c"] += 1
        counts["worlds"] += 1
        counts["unsettled"] += int(w["status"] not in ("Death", "Boss1Clear"))
        counts["unsupported_card_menus"] += w["unsupported"]
    return dict(
        split=split,
        shards=[assets.entry(p) for p in paths],
        resource=assets.entry(dest),
        counts=counts,
        differences=diffs,
    )


def main():
    batches = []
    extension = "--confirm2" in sys.argv
    for split in ["confirm2"] if extension else ("pilot", "dev", "train", "confirm"):
        paths = sorted((ROOT / split).glob("*.gz"))
        batches.extend(paths[i : i + 4] for i in range(0, len(paths), 4))
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        runs = list(pool.map(resource_pack, batches))
    summary = {}
    for r in runs:
        counts = summary.setdefault(r["split"], collections.Counter())
        counts.update(r["counts"])
    index = OUT / ("search2-experience-index.json.gz" if extension else "experience-index.json.gz")
    index.write_bytes(gzip.compress(orjson.dumps(runs), 4))
    (OUT / ("search2-inventory.json" if extension else "inventory.json")).write_bytes(
        orjson.dumps(summary)
    )
    print(summary)


if __name__ == "__main__":
    main()

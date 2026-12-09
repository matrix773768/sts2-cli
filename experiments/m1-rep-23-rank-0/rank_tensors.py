"""Pack only complete native menus and publish compact, keyed panel indices."""
from argparse import ArgumentParser
from collections import Counter
from time import perf_counter

import numpy as np

from rank_job import ROOT, read, pin, save, output
from rank_inventory import read_gzip
from rank_model import CONDITIONS, FEATURES, SCHEMA, context
from rank_native import SETS
from bv_features import Codec

ARRAYS = ("ids", "group", "tags", "nums", "rt", "rn", "res")
MEASURES = ("Y", "death", "potions", "fairy", "lizard", "seconds", "actions")


def aggregates(item, mode):
    folds, width = SETS[item["role"]]
    tiers = ("Boss",) if item["role"] == "boss" else CONDITIONS[:2]
    counts = Counter()
    groups = np.zeros((folds, len(tiers), 4, len(MEASURES)), dtype=np.float64)
    keys = set()
    for row in item["scenarios"]:
        scenario = row["scenario"]
        if scenario["mode"] != mode:
            continue
        fold, name, index = (scenario[k] for k in ("fold", "tier", "index"))
        axis = tiers.index(name)
        assert (fold, name, index) not in keys
        keys.add((fold, name, index))
        counts[fold, axis] += 1
        expected_h = item["source"]["max" if mode == "full" else "hp"]
        assert len(row["options"]) == 4
        assert all(x["h"] == expected_h and x["L"] == x["h"]-x["Y"] for x in row["options"])
        groups[fold, axis] += [[x[name] for name in MEASURES] for x in row["options"]]
    assert len(keys) == folds*len(tiers)*width and set(counts.values()) == {width}
    groups /= width
    if len(tiers) == 1:
        return np.repeat(groups, len(CONDITIONS), axis=1)
    mixed = (2*groups[:, 0:1] + groups[:, 1:2])/3
    return np.concatenate((groups, mixed), axis=1)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+")
    args = parser.parse_args()
    started = perf_counter()
    results = [ROOT/name/"result.json" for name in args.runs]
    runs = [read(path) for path in results]
    role = runs[0]["role"]
    assert all(run["role"] == role and run["plan"] == runs[0]["plan"] for run in runs)
    seal = runs[0].get("weight_seal")
    assert all(run.get("weight_seal") == seal for run in runs)
    all_records = sorted((r for run in runs for r in run["records"]), key=lambda r: r["index"])
    assert len({r["index"] for r in all_records}) == len(all_records)
    codec = Codec()
    indices, public, actual, groups, hp_groups, hp_modes, h, old, lines = ([] for _ in range(9))
    for record in all_records:
        if not record["valid"]:
            continue
        item = read_gzip(record["menu"])
        menu = item["menu"]
        before = item["source"]
        assert record["id"] == menu["id"] and record["valid"] == item["valid_full"]
        branches = item["alternatives"]
        indices.append([codec.add_build(s) for s in branches])
        public.extend(context(s, s["max"]) for s in branches)
        actual.extend(context(s, s["hp"]) for s in branches)
        full = aggregates(item, "full")
        groups.append(full)
        hp_modes.append(item["valid_actual"])
        hp_groups.append(aggregates(item, "actual") if item["valid_actual"] else np.full_like(full, np.nan))
        h.append(before["max"])
        old.append(menu["bxl"])
        lines.append(dict(index=record["index"], id=menu["id"], seed=menu["seed"], act=menu["act"], stage=menu["stage"],
                          region=before["region"], floor=menu["floor"], before_hp=before["hp"], max_hp=before["max"],
                          cohort=menu["cohort"], review_case=menu.get("review_case"), bxl=menu["bxl"],
                          cards=[c and c["kind"] for c in menu["cards"]], defense=menu["defense"],
                          defense_count=menu["defense_count"], actual=item["valid_actual"],
                          compact=record["menu"], proof=record["proof"]))
    assert lines, f"No complete menus in {role}"
    stats = np.asarray(groups, dtype=np.float32)
    target = stats[..., 0] - np.asarray(h, dtype=np.float32)[:, None, None, None]
    path = output()/"panel.npz"
    np.savez_compressed(path, **dict(zip(ARRAYS, codec.build_arrays(), strict=True)),
                        indices=np.asarray(indices, dtype=np.int32), context=np.asarray(public, dtype=np.float32),
                        context_actual=np.asarray(actual, dtype=np.float32), bxl=old, target=target, stats=stats,
                        stats_actual=np.asarray(hp_groups, dtype=np.float32), actual_mask=np.asarray(hp_modes, dtype=bool))
    index = output()/"index.json.gz"
    save(index, lines)
    totals = Counter(f'{r["act"]}/{r["stage"]}/{r["cohort"]}/defense={any(r["defense"])}' for r in lines)
    save(output()/"result.json", dict(role=role, schema=SCHEMA, features=FEATURES, conditions=CONDITIONS,
         measures=MEASURES, native=[pin(path) for path in results], panel=pin(path), index=pin(index), weight_seal=seal,
         planned=len(all_records), valid=len(lines), actual=sum(hp_modes), coverage=totals,
         masked=[r for r in all_records if not r["valid"]], seconds=perf_counter()-started))
    print(role, "packed", len(lines), "actual", sum(hp_modes), "shape", target.shape, flush=True)


if __name__ == "__main__":
    main()

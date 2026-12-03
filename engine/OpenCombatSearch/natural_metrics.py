"""World-cluster natural-C confirmation at identical steps, dev selection and measured optimizer time."""

import collections, gzip, json, sys
from cross_value import *
import encode
from statistics_value import clustered


def evaluate(split, root, tags, partial=False):
    encode.DATA = root
    inv = Inventory()
    ds = dataset(load(split, inv, 1000000))
    xs, ys, meta, fights = ds
    tab = tensor(np.asarray(inv.table, np.float32))
    gs = 1 + int(tab[:, 0].max())
    results = {}
    ledger = {}
    err = {}
    bins = collections.defaultdict(list)
    for i, (w, e, s, room, enc, hp, turn, d, used, belt) in enumerate(meta):
        for k in (
            "all",
            "room/" + ("ordinary" if room in ("Normal", "Weak") else room),
            "enc/" + enc,
            "hp/" + ("<=25" if hp <= 25 else "26-50" if hp <= 50 else "51+"),
            "deck/" + ("<=12" if d <= 12 else "13-16" if d <= 16 else "17+"),
            "turn/" + ("2-3" if turn <= 3 else "4-6" if turn <= 6 else "7+"),
            "potions/" + ("used" if used else "unused"),
            "entry/" + ("belt" if belt else "empty"),
        ):
            bins[k].append(i)
    for k, typ, path in tags:
        m = typ().to(old.DEVICE)
        st = torch.load(path, map_location=old.DEVICE, weights_only=False)
        m.load_state_dict(st["model"])
        residual = errors(m, tab, gs, ds)
        err[k] = residual
        results[k] = dict(
            step=st["step"], metrics={b: metrics(residual[ix]) for b, ix in bins.items()}
        )
        ledger[k] = (residual + ys.cpu().numpy()).tolist()
    worlds = np.array([m[0] for m in meta])
    pairs = {}
    for l, r in [
        ("cross-best", "old-best"),
        ("cross-20736", "old-best"),
        ("time-cross", "time-old"),
    ]:
        if l not in err or r not in err:
            continue
        pairs[f"{l}/{r}"] = {
            k: clustered(worlds[ix], np.abs(err[l][ix]) - np.abs(err[r][ix]))
            for k, ix in bins.items()
            if k in ("all", "potions/unused")
        }
    key = "natural-" + ("time" if partial else "main") + "-" + split
    p = LOG / (key + ".json.gz")
    p.write_bytes(
        gzip.compress(
            json.dumps(dict(meta=meta, labels=ys.cpu().tolist(), predictions=ledger)).encode(), 1
        )
    )
    save(
        OUT / (key + ".json"),
        dict(worlds=len(set(worlds)), fights=len(fights), C=len(meta), models=results, pairs=pairs),
    )


def main():
    tags = [
        ("old-best", old.Value, old.MODELS / "n262144.pt"),
        ("cross-best", Value, MODELS / "cross-best.pt"),
        ("cross-20736", Value, MODELS / "cross-20736.pt"),
        ("cross-final", Value, MODELS / "cross-21760.pt"),
    ]
    time_control = "--time" in sys.argv
    if time_control:
        tags = [
            ("time-old", old.Value, MODELS / "time-control-old.pt"),
            ("time-cross", Value, MODELS / "time-control-cross.pt"),
        ]
    split = "replacement" if "--replacement" in sys.argv else "confirm"
    evaluate(split, old.ASSETS / "trajectories/rep12a1-v1", tags, time_control)


if __name__ == "__main__":
    main()

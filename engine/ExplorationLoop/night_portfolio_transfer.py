"""Measure whether label differences change choices on already opened 3A roots."""
from collections import Counter

import numpy as np

from night_portfolio_paths import JB, OUT, RAW, checked, read, save
from pipeline import Lane, p
from scale_portfolio_stats import Design


def root_label_contrasts(labels, design, names):
    cc = labels[:, 0] - labels[:, 1]
    means = cc.mean(axis=-1)
    result = {}
    for i, name in enumerate(names[:2]):
        delta = cc[:, 2] - cc[:, i]
        observed = delta.mean(axis=1)
        se = delta.std(axis=1, ddof=1) / np.sqrt(delta.shape[1])
        strict_flip = means[:, 2] * means[:, i] < 0
        clear_flip = strict_flip & (np.abs(means[:, 2]) >= 0.5) & (np.abs(means[:, i]) >= 0.5)
        result[name] = dict(mean_cc_shift=design.summary(observed),
                            observed_rms=float(np.sqrt(design.mean(observed ** 2))),
                            paired_se_rms=float(np.sqrt(design.mean(se ** 2))),
                            strict_flips=int(strict_flip.sum()), clear_flips=int(clear_flip.sum()))
    return result


def run():
    p.torch.set_num_threads(1)
    cache = p.torch.load(RAW / "3c" / "learning-cache.pt", map_location="cpu", weights_only=False)["dev"]
    rows = cache["rows"]
    labels = np.asarray([r["labels"] for r in rows], dtype=np.float64)
    plan = {r["id"]: r for r in read(OUT / "diagnosis-plan.json")["roots"]}
    fit = read(OUT / "fit-index.json")
    names = tuple(fit["arms"])
    assert names[:2] == ("J", "B") and len(names) == 3
    points = {arm + "/" + str(v["dose"]): v["weight"] for arm, seq in fit["arms"].items() for v in seq}
    points[JB] = read(OUT / "teachers.json")["policies"][JB]["weight"]
    design = Design(rows)
    lane = Lane("O96", "compact")
    predicted = {}
    choices = {}
    with p.torch.inference_mode():
        for point, ref in points.items():
            lane.sc.model.load_state_dict(p.torch.load(checked(ref)[0], map_location="cpu", weights_only=False)["model"])
            values = []
            picked = []
            for r in rows:
                root = plan[r["id"]]
                lane.clock = Counter()
                menu = [dict(actions=c["path"], end=c["endpoint"]) for c in root["routes"]]
                ix, scores = lane.score(dict(c_menu=menu, deck=root["deck"]))
                values.append(scores)
                picked.append(ix)
            predicted[point] = values
            choices[point] = np.asarray(picked)
    ix = np.arange(len(rows))
    view = {}
    combo = names[2]
    for dose in (1, 2, 4, 8):
        left = choices.get(f"{combo}/{dose}")
        if left is None:
            continue
        for arm in (*names[:2], JB):
            opponent = arm if arm == JB else f"{arm}/{dose}"
            if opponent not in choices:
                continue
            other = choices[opponent]
            report = {}
            for i, name in enumerate(names):
                x = labels[ix, left, i]
                y = labels[ix, other, i]
                report[name] = dict(gain=design.summary((x-y).mean(axis=1)),
                                    rescue=int(((x>0)&(y==0)).sum()), added=int(((x==0)&(y>0)).sum()))
            view[f"{combo}/{dose} vs {opponent}"] = dict(changed=int((left!=other).sum()), targets=report)
    save(OUT / "transfer-diagnostics.json", dict(roots=len(rows), ids=[r["id"] for r in rows],
         selection=names, paired_label_cc=root_label_contrasts(labels, design, names),
         predictions=predicted, choices={k: v.tolist() for k,v in choices.items()}, comparisons=view))
    print("3C fixed-menu CPU comparison", len(rows), "roots", len(view), "direct comparisons", flush=True)


if __name__ == "__main__":
    run()

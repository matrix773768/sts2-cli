"""Summarize the frozen Act II prediction, paired fight, and paired world estimands."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations
from statistics import fmean

import numpy as np

from act2_adapt_job import ROOT, TIERS, open_pin, output, pin, read, save

ARMS = ("Old", "Adapt")


def mean(rows):
    return fmean(rows) if rows else None


def interval(rows, seed=22122510):
    """Percentile bootstrap across natural ancestor worlds, retaining within-world pairing."""
    by_source = defaultdict(list)
    for key, value in rows:
        by_source[key].append(float(value))
    centers = np.asarray([fmean(v) for v in by_source.values()], dtype=np.float64)
    if not centers.size:
        return None
    rng = np.random.default_rng(seed)
    boot = np.concatenate([centers[rng.integers(len(centers), size=(1000, len(centers)))].mean(axis=1)
                           for _ in range(20)])
    return dict(mean=float(centers.mean()), ci95=np.quantile(boot,[.025,.975]).tolist(), sources=len(centers))


def arm_fight(rows, key):
    data = [row["arms"][key] for row in rows]
    win = [x for x in data if x["win"]]
    counters = ("Y", "entry", "potions", "actions", "search_steps", "b_quotes", "b_applied", "c_forward_ns", "service_s", "run_s")
    delays = [q for x in data for q in x["terminal"]]
    return dict(n=len(data), wins=len(win), deaths=len(data)-len(win), win_rate=len(win)/len(data) if data else None,
                survived_loss=mean([x["entry"]-x["hp"] for x in win]),
                **{n: mean([x[n] for x in data]) for n in counters},
                fairies=sum(x.get("revive", {}).get("fairy",0) for x in data),
                tails=sum(x.get("revive", {}).get("lizard",0) for x in data),
                win_declines=sum(x["delays"] for x in delays), max_decline=max((x["longest"] for x in delays), default=0),
                forced_endings=sum(x["forced"] for x in delays))


def paired_by(rows, fn):
    return interval([(row["seed"], fn(row["arms"]["Adapt"],row["arms"]["Old"])) for row in rows])


def natural(report, plan):
    records = [r for p in report["parts"] for r in p["rows"]]
    recovered = {(r["seed"],r.get("room")):r for p in report.get("repair_parts",[]) for r in p["rows"]}
    records = [r if r["certified"] else recovered.get((root["seed"],root["room"]),r)
               for root,r in zip(plan["roster"][:len(records)],records,strict=True)]
    assigned = Counter(r["room"] for r in plan["roster"])
    result = {}
    for tier in TIERS:
        tier_rows = [r for r in records if r.get("room") == tier]
        rows = [r for r in tier_rows if r["certified"]]
        selected = {k: arm_fight(rows,k) for k in ARMS}
        improve = sum(r["arms"]["Adapt"]["win"] and not r["arms"]["Old"]["win"] for r in rows)
        worsen = sum(r["arms"]["Old"]["win"] and not r["arms"]["Adapt"]["win"] for r in rows)
        missing = assigned[tier]-len(rows)
        result[tier] = dict(assigned=assigned[tier], evaluated=len(tier_rows), qualified=len(rows), unknown=missing,
            arms=selected, rescue=improve, new_death=worsen, win_bounds=[(improve-worsen+x*missing)/assigned[tier] for x in (-1,1)],
            differences={k: paired_by(rows,lambda x,y: float(x[k])-float(y[k]))
                         for k in ("win", "Y", "potions", "actions", "search_steps", "b_applied", "c_forward_ns", "run_s", "service_s")},
            encounter={enc: {k: arm_fight([r for r in rows if r["encounter"]==enc],k) for k in ARMS}
                       for enc in sorted({r["encounter"] for r in rows})})
    result["errors"] = [r for r in records if not r["certified"]]
    return result


def victory_examples(report):
    """Attach a natural FULL victory witness per Hive Boss to the progress evidence."""
    import sys
    from act2_adapt_job import REPO

    sys.path.insert(0, str(REPO/"engine/BuildValue"))
    from bv_hive import OBJECTIVES, boss_progress

    found = {}
    for part in [*report["parts"],*report.get("repair_parts",[])]:
        if not any(r.get("room")=="Boss" and r["certified"] and any(a["win"] for a in r["arms"].values())
                   for r in part["rows"]):
            continue
        for row in read(open_pin(part["raw"])):
            if not row["certified"] or row["root"]["room"] != "Boss":
                continue
            enc = row["root"]["encounter"]
            if enc in found:
                continue
            for arm, result in row["arms"].items():
                if not result["summary"]["win"]:
                    continue
                assert result["proof"]["status"] == "verified" and result["proof"]["win"]
                start = result["world"]["audit_root_public"]["board"]["enemies"]
                opening = [[e["kind"].removeprefix('MonsterId("').removesuffix('")'), e["hp"], e["max_hp"]] for e in start]
                found[enc] = dict(seed=row["root"]["seed"], arm=arm, opening=opening, h=result["summary"]["Y"],
                                  Z=boss_progress(enc, opening, [], "BattleVictory"), raw=part["raw"])
                break
        if set(found)==set(OBJECTIVES):
            break
    return found


def two_act(report):
    records = [r for p in report["parts"] for r in p["rows"]]
    proved = [r for r in records if r["certified"]]
    rows = [r for r in proved if all(v["status"] in ("Boss2Clear","Death") for v in r["arms"].values())]
    results = {}
    for key in ARMS:
        arms = [r["arms"][key] for r in rows]
        eligible = [r for r in arms if r["entered"]]
        reached = [r for r in arms if r["reached"]]
        win = sum(r["win"] for r in arms)
        results[key] = dict(n=len(arms), first=sum(r["first"] for r in arms), entered=len(eligible), reached=len(reached),
             wins=win, win_rate=win/len(arms), boss_given_entry=len(reached)/len(eligible), win_given_boss=win/len(reached),
             win_given_entry=win/len(eligible), deaths=dict(Counter(r["death"] or "other" for r in arms if r["status"]=="Death")),
             fights=dict(sum((Counter(r["fights"]) for r in eligible), Counter())), losses=mean([r["losses"] for r in eligible]),
             potions=mean([r["potions"] for r in eligible]), terminal_deck=mean([len(r["resources"]["deck"]) for r in eligible]),
             terminal_maxhp=mean([r["resources"]["max"] for r in eligible]), terminal_gold=mean([r["resources"]["gold"] for r in eligible]),
             terminal_relics=mean([len(r["resources"]["relics"]) for r in eligible]), run_s=mean([r["timing"] for r in arms]))
    unknown = report["assigned"]-len(rows)
    res = sum(r["arms"]["Adapt"]["win"] and not r["arms"]["Old"]["win"] for r in rows)
    loss = sum(r["arms"]["Old"]["win"] and not r["arms"]["Adapt"]["win"] for r in rows)
    return dict(assigned=report["assigned"], certified=len(proved), technical=unknown, judged=len(rows), arms=results,
        more_wins=res, lost_wins=loss, win_bounds=[(res-loss+x*unknown)/report["assigned"] for x in (-1,1)],
        differences={k: paired_by(rows,lambda x,y: float(x[k])-float(y[k])) for k in ("first","entered","reached","win","losses","potions")},
        errors=[r for r in records if not r["certified"]],
        technical_status=[dict(seed=r["seed"], status={k: a["status"] for k,a in r["arms"].items()})
                          for r in proved if any(v["status"] not in ("Boss2Clear","Death") for v in r["arms"].values())])


def root_view(root):
    pool = {c["id"]: c for c in root["candidates"]}
    folds = root["folds"]
    truth = {k: [fmean(row["Y"] for row in folds[fold][k]) for fold in ("f1","f2")] for k in pool}
    pairs = list(combinations(pool,2))
    near = [a for a,b in pairs if abs(pool[a]["b40"]-pool[b]["b40"]) <= 1]
    scores = {}
    for name in ("b40", "adapt"):
        preds = {k: c[name] for k,c in pool.items()}
        abs_e = [abs(preds[k]-fmean(truth[k])) for k in pool]
        abs_cross = [(preds[k]-truth[k][0])*(preds[k]-truth[k][1]) for k in pool]
        pair_e, pair_cross, good, close = [], [], [], []
        for a,b in pairs:
            y1,y2 = (truth[a][i]-truth[b][i] for i in range(2))
            d = preds[a]-preds[b]
            pair_e.append(abs(d-(y1+y2)/2))
            pair_cross.append((d-y1)*(d-y2))
            if min(abs(y1),abs(y2)) > 1 and y1*y2 > 0:
                correct = .5 if d==0 else float(d*y1 > 0)
                good.append(correct)
                if abs(pool[a]["b40"]-pool[b]["b40"]) <= 1:
                    close.append(correct)
        scores[name] = dict(absolute_MAE=fmean(abs_e), absolute_cross_MSE=fmean(abs_cross), delta_MAE=fmean(pair_e),
                            delta_cross_MSE=fmean(pair_cross), direction=good, near_direction=close)
    old, new = [root["selectors"][k] for k in ("b40", "adapt")]
    lift = {}
    for field in ("Y","win","potions"):
        d = []
        for fold in ("f1","f2"):
            a,b = folds[fold][new],folds[fold][old]
            assert [v["key"] for v in a] == [v["key"] for v in b]
            d.extend(float(x[field])-float(y[field]) for x,y in zip(a,b,strict=True))
        lift[field] = fmean(d)
    return dict(seed=root["seed"], room=root["room"], encounter=root["encounter"], scores=scores, lift=lift,
                changed=old!=new, near_pairs=len(near), pairs=len(pairs), candidates=len(pool), proofs=root["proofs"])


def root_summary(report):
    eligible = [root_view(x) for x in report["results"] if x["certified"]]
    result = {}
    for label in ("overall", *TIERS, *sorted({r["encounter"] for r in eligible})):
        roots = eligible if label == "overall" else [r for r in eligible if label in (r["room"], r["encounter"])]
        if not roots:
            continue
        metrics = {}
        for k in ("b40","adapt"):
            panels = [r["scores"][k] for r in roots]
            metrics[k] = {m: fmean(r[m] for r in panels) for m in ("absolute_MAE", "absolute_cross_MSE", "delta_MAE", "delta_cross_MSE")}
            for m in ("direction", "near_direction"):
                samples = [v for r in panels for v in r[m]]
                metrics[k][m] = dict(n=len(samples), rate=mean(samples))
        result[label] = dict(qualified=len(roots), pairs=sum(r["pairs"] for r in roots),
            near_pairs=sum(r["near_pairs"] for r in roots), changes=sum(r["changed"] for r in roots), metrics=metrics,
            delta_cross_MSE=interval([(r["seed"],r["scores"]["adapt"]["delta_cross_MSE"]-
                                       r["scores"]["b40"]["delta_cross_MSE"]) for r in roots]),
            lift={k: interval([(r["seed"],r["lift"][k]) for r in roots]) for k in ("Y","win","potions")})
    return dict(assigned=report["assigned"], passed=report["certified"], panels=result,
        outer=sum(f["full"] for r in eligible for f in r["proofs"].values()),
        inner=sum(f["nested"] for r in eligible for f in r["proofs"].values()),
        technical=[r for r in report["results"] if not r["certified"]])


def historical(index):
    parts = index["parts"]
    fights, deaths, exposure = Counter(), Counter(), Counter()
    negative = 0
    for key, n in index["coverage"].items():
        if key.startswith("fights/"):
            _, split, tier, enc, win, valid = key.split("/")
            if valid == "True":
                fights[tier] += n
                if win == "False":
                    deaths[tier] += n
        if key.startswith("end/"):
            _, split, tier, _ = key.split("/")
            exposure[tier] += n
    for part in parts:
        with np.load(open_pin(part["tensors"])) as shard:
            negative += int(np.count_nonzero(shard["loss"] < 0))
    return dict(seeds=sum(len(p["seeds"]) for p in parts), fights=dict(fights), deaths=dict(deaths), C=dict(exposure),
                negative_loss=negative, masks=index["masks"], source_bytes=index["source_bytes"], L1_bytes=index["L1_bytes"],
                total_l1_s=index["wall_s"], reused_receipts=index["historical_receipts"])


def main():
    parser = ArgumentParser(description=__doc__)
    for key in ("natural","two-act","same-root","inventory"):
        parser.add_argument("--"+key)
    cfg = parser.parse_args()
    results = {}
    ancestry = {}
    for name, study in vars(cfg).items():
        if study is None:
            continue
        path = ROOT/study/"result.json"
        report = read(path)
        plan = read(open_pin(report["plan"]))
        if name == "natural":
            row = natural(report,plan)
            row["progress_victories"] = victory_examples(report)
            ancestry[name] = {r["seed"] for r in plan["roster"]}
        elif name == "two_act":
            row = two_act(report)
            ancestry[name] = set(plan["roster"])
        elif name == "same_root":
            row = root_summary(report)
            ancestry[name] = {r["seed"] for r in plan["roots"]}
        else:
            row = historical(report)
            ancestry["historical_train"] = set(plan["split"]["train"])
            ancestry["historical_dev"] = set(plan["split"]["dev"])
        results[name] = dict(result=row, source=pin(path))
    for (name, group), (other, different) in combinations(ancestry.items(),2):
        assert group.isdisjoint(different), (name,other)
    results["ancestor_worlds"] = {name: len(group) for name,group in ancestry.items()}
    save(output()/"result.json", results)


if __name__ == "__main__":
    main()

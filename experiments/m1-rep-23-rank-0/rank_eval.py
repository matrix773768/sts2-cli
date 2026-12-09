"""Evaluate sealed scalar choices against independent native payoff folds."""
from argparse import ArgumentParser
from collections import Counter
from time import perf_counter

import numpy as np
import torch

from rank_job import ROOT, open_pin, output, pin, read, save
from rank_inventory import read_gzip
from rank_model import ARMS, CONDITIONS, PAIRS, SCHEMA, Scalar, Panel
from rank_tensors import MEASURES
from infer_bv import Predictor

BOOTSTRAP = 20000
BASELINES = ("B-XL", "Skip")


def sample_interval(values, seeds, seed):
    if len(values) == 0:
        return dict(n=0)
    unique, inverse = np.unique(seeds, return_inverse=True)
    value = float(np.mean(values))
    if len(unique) == 1:
        return dict(n=len(values), ancestors=1, mean=value, ci=None)
    sums = np.zeros(len(unique))
    np.add.at(sums, inverse, values)
    counts = np.bincount(inverse)
    draws = np.random.default_rng(seed).integers(len(unique), size=(BOOTSTRAP, len(unique)))
    effects = sums[draws].sum(1) / counts[draws].sum(1)
    return dict(n=len(values), ancestors=len(unique), mean=value,
                ci=np.percentile(effects, [2.5, 97.5]).tolist())


def choice_for(score, bxl, fold_count):
    chosen = score.argmax(-1)
    fallback = np.broadcast_to(bxl[:, None], chosen.shape)
    ties = np.take_along_axis(score, fallback[..., None], -1).squeeze(-1) == score.max(-1)
    best = np.where(ties, fallback, chosen)
    return np.broadcast_to(best[:, None, :], (len(score), fold_count, 3)).copy()


def choice_value(values, chosen):
    return np.take_along_axis(values, chosen[..., None, None], 3).squeeze(3)


def directions(score, truth, seeds, take, mode, only_pairs=None):
    if truth.shape[1] != 2:
        return {}
    diff = truth[..., PAIRS[0]] - truth[..., PAIRS[1]]
    predictions = score[..., PAIRS[0]] - score[..., PAIRS[1]]
    report = {}
    for index, label in enumerate(CONDITIONS):
        fold = diff[:, :, index]
        sign = np.sign(fold.mean(1))
        stable = (np.sign(fold[:, 0]) == np.sign(fold[:, 1])) & (sign != 0)
        clear = stable & (np.abs(fold) > 1).all(1)
        close = stable & (np.abs(fold.mean(1)) <= 3.)
        draws = {}
        for kind, pairs in (("clear", clear), ("near", close)):
            ok = np.sign(predictions[:, index]) == sign
            where = pairs & take[:, None]
            if only_pairs is not None:
                where &= only_pairs
            selected_rows = np.where(where)[0]
            estimate = sample_interval(ok[where], seeds[selected_rows], 9466+index)
            draws[kind] = estimate
        report[label] = draws
    if mode == "Absolute":
        report["absolute_rmse_hp"] = float(np.sqrt(((score[take]-truth[take].mean(1))**2).mean()))
    if mode in ("Absolute", "Delta"):
        report["delta_rmse_hp"] = float(np.sqrt(((predictions[take]-diff[take].mean(1))**2).mean()))
    return report


def transfer_counts(full, actual, choice, bxl, take):
    selected = choice_value(full[take], choice[take]) - choice_value(full[take], bxl[take])
    realized = choice_value(actual[take], choice[take]) - choice_value(actual[take], bxl[take])
    near_loss = realized[:, :, 2].mean(1)
    return dict(menu_count=int(take.sum()),
                gain_to_loss_over_one_hp=int(((selected[:, :, 2, 0].mean(1) > 1) & (near_loss[:, 0] < -1)).sum()),
                actual_death_risk_up_12_5pp=int((near_loss[:, 1] >= .125).sum()))


def selected_metrics(values, chosen, bxl, seeds, def_flags, take):
    if not take.any():
        return {}
    arr = values[take]
    ids = seeds[take]
    choice = chosen[take]
    old = bxl[take]
    avg = choice_value(arr, choice)
    before = choice_value(arr, old)
    skip = arr[:, :, :, 3]
    defense = np.take_along_axis(np.broadcast_to(def_flags[take, None, None, :], (*choice.shape, 4)),
                                 choice[..., None], axis=-1)[..., 0]
    result = {}
    for index, label in enumerate(CONDITIONS):
        outcomes = {name: float(avg[:, :, index, field].mean()) for field, name in enumerate(MEASURES)}
        diffs = {name: float((avg[:, :, index, field]-before[:, :, index, field]).mean())
                 for field, name in enumerate(MEASURES) if name not in {"Y", "seconds", "actions"}}
        result[label] = dict(
            gain_vs_bxl=sample_interval((avg-before)[:, :, index, 0].mean(1), ids, 110+index),
            gain_vs_skip=sample_interval((avg-skip)[:, :, index, 0].mean(1), ids, 110+index),
            fold_gain=(avg-before)[:, :, index, 0].mean(0).tolist(), outcomes=outcomes,
            resource_diff_vs_bxl=diffs, changed=float((choice[:, :, index] != old[:, :, index]).mean()),
            defense_rate=float(defense[:, :, index].mean()), skip_rate=float((choice[:, :, index] == 3).mean()))
    return result


def coverage(lines):
    act = np.array([r["act"] for r in lines])
    role = np.array([r["cohort"] for r in lines])
    ndef = np.array([r["defense_count"] for r in lines])
    opportunity = np.array([any(r["defense"]) for r in lines])
    return {"all": np.ones(len(lines), dtype=bool), "Act1": act == 1, "Hive": act == 2,
            "natural": role == "confirm-random", "defense_enriched": role == "confirm-defense",
            "defense_thin": opportunity & (ndef <= 2), "defense_established": opportunity & (ndef > 2)}


def scoring_checkpoints(seal, panel):
    # CPU inference follows the deployment implementation and does not compete with the training GPU.
    index = torch.arange(len(panel))
    result, costs = {}, {}
    for arm in ARMS:
        net = Scalar().eval()
        checkpoint = torch.load(open_pin(seal["best"][arm]["checkpoint"]), map_location="cpu", weights_only=False)
        assert checkpoint["step"] == seal["best"][arm]["step"] and checkpoint["schema"] == SCHEMA
        net.load_state_dict(checkpoint["state"], strict=True)
        start = perf_counter()
        with torch.inference_mode():
            score = torch.cat([panel.predict(net, part) for part in index.split(32)]).numpy()
            elapsed = perf_counter() - start
            actual = torch.cat([panel.predict(net, part, actual=True) for part in index.split(32)]).numpy()
        result[arm] = (score, actual)
        costs[arm] = dict(total_s=elapsed, menu_ms=1000*elapsed/len(panel), device="cpu",
                          parameters=sum(p.numel() for p in net.parameters()))
    return result, costs


def legacy_scores(lines, role):
    model = Predictor()
    score = np.full((len(lines), len(CONDITIONS), 4), np.nan, dtype=np.float64)
    actual = score.copy()
    elapsed = 0.
    supported = 0
    for index, entry in enumerate(lines):
        if entry["act"] != 1:
            continue
        started = perf_counter()
        item = read_gzip(entry["compact"])
        pool = item["pool"]
        ordinary = "weak" if item["source"]["monster_visits"] < 3 else "normal"
        supported += 1
        for mode, dest in (("max", score), ("hp", actual)):
            if mode == "hp" and not entry["actual"]:
                continue
            for option, public in enumerate(item["alternatives"]):
                keys = sorted(pool[ordinary])+sorted(pool["elite"]) if role != "boss" else [pool["boss"]]
                maxhp = public[mode]
                prediction = model.score(public, [dict(encounter=k, hp=maxhp) for k in keys])
                values = np.array([r["expected_terminal_hp"] for r in prediction])
                if role == "boss":
                    dest[index, :, option] = values[0]
                else:
                    n = values[:len(pool[ordinary])].mean()
                    e = values[len(pool[ordinary]):].mean()
                    dest[index, :, option] = n, e, (2*n+e)/3
        elapsed += perf_counter()-started
    return (score, actual), dict(total_s=elapsed, menus=supported, menu_ms=1000*elapsed/max(supported, 1),
                                 device="cpu", domain="certified Act I only")


def defense_reference(values, defenses, subsets, seeds):
    if values.shape[1] != 2:
        return {}
    physical = values[:, :, 2, :, 0]
    training = physical[:, ::-1]
    scores_def = np.where(defenses[:, None, :], training, -np.inf)
    scores_other = np.where(~defenses[:, None, :], training, -np.inf)
    best_def, best_other = scores_def.argmax(-1), scores_other.argmax(-1)
    def_value = np.take_along_axis(physical, best_def[..., None], -1)[..., 0]
    other_value = np.take_along_axis(physical, best_other[..., None], -1)[..., 0]
    result = {}
    for subset in ("defense_thin", "defense_established", "defense_enriched"):
        take = subsets[subset] & defenses.any(1)
        result[subset] = sample_interval((def_value-other_value)[take].mean(1), seeds[take], 8700)
    return result


def main():
    parse = ArgumentParser(description=__doc__)
    parse.add_argument("panel")
    parse.add_argument("models")
    args = parse.parse_args()
    begin = perf_counter()
    torch.set_num_threads(1)
    panel_ref = ROOT/args.panel/"result.json"
    seal_ref = ROOT/args.models/"result.json"
    panel = read(panel_ref)
    seal = read(seal_ref)
    assert panel["schema"] == seal["schema"] == SCHEMA
    assert panel["role"] in {"confirm", "dev", "boss", "witness"}
    if panel["role"] in {"confirm", "boss"}:
        assert panel["weight_seal"] == pin(seal_ref)
    lines = read_gzip(panel["index"])
    panel_path = open_pin(panel["panel"])
    model_input = Panel(panel_path, "cpu")
    with np.load(panel_path, allow_pickle=False) as data:
        stats, actual, actual_mask = data["stats"], data["stats_actual"], data["actual_mask"]
    scoring, timing = scoring_checkpoints(seal, model_input)
    scoring["BV64"], timing["BV64"] = legacy_scores(lines, panel["role"])
    take_sets = coverage(lines)
    seeds = np.array([r["seed"] for r in lines])
    defenses = np.array([r["defense"] for r in lines])
    thresholds = np.array([r["max_hp"] for r in lines])
    bxl = np.array([r["bxl"] for r in lines])
    chosen_old = np.broadcast_to(bxl[:, None, None], stats.shape[:3]).copy()
    methods = {"B-XL": chosen_old, "Skip": np.full(stats.shape[:3], 3, dtype=np.int64)}
    condition_specific = set(scoring)
    for label, (score, low_score) in scoring.items():
        methods[label] = choice_for(score, bxl, stats.shape[1])
        if panel["role"] != "boss":
            methods[label+" M deploy"] = np.broadcast_to(methods[label][:, :, 2:], stats.shape[:3]).copy()
    if stats.shape[1] == 2:
        methods["cross-fold reference"] = stats[:, ::-1, :, :, 0].argmax(-1)
    report = {}
    for label, choices in methods.items():
        base_name = label.removesuffix(" M deploy")
        admitted = (np.array([r["act"] for r in lines]) == 1) if base_name == "BV64" else take_sets["all"]
        groups = {k: selected_metrics(stats, choices, chosen_old, seeds, defenses, take & admitted)
                  for k, take in take_sets.items()}
        row = dict(groups={k: v for k, v in groups.items() if v})
        if label in condition_specific:
            row["diagnostic"] = directions(scoring[label][0], stats[..., 0]-thresholds[:, None, None, None],
                                            seeds, admitted, label) if admitted.any() and panel["role"] != "boss" else {}
            mixed_defense = defenses[:, PAIRS[0]] != defenses[:, PAIRS[1]]
            thin = take_sets["defense_thin"] & admitted
            if thin.any() and panel["role"] != "boss":
                row["thin_defense_direction"] = directions(scoring[label][0], stats[..., 0], seeds, thin,
                                                          "direction_only", mixed_defense)
        if (actual_mask & admitted).any() and label != "cross-fold reference":
            valid = actual_mask & admitted
            row["actual_hp_frozen_choice"] = selected_metrics(actual, choices, chosen_old, seeds, defenses, valid)
            row["full_hp_same_subset"] = selected_metrics(stats, choices, chosen_old, seeds, defenses, valid)
            row["transfer_counts_M"] = transfer_counts(stats, actual, choices, chosen_old, valid)
            if label in condition_specific:
                actual_choice = choice_for(scoring[label][1], bxl, stats.shape[1])
                row["actual_hp_inputs"] = selected_metrics(actual, actual_choice, chosen_old, seeds, defenses, valid)
                row["actual_input_choice_agreement_M"] = float((choices[valid, :, 2] == actual_choice[valid, :, 2]).mean())
        report[label] = row
    differences = {}
    if stats.shape[1] == 2:
        selected = {name: choice_value(stats, methods[name])[..., 0] for name in (*ARMS, "BV64")}
        comparisons = [(a, b, take_sets["all"]) for a, b in
                       (("Rank", "Absolute"), ("Delta", "Absolute"), ("Rank", "Delta"))]
        comparisons.extend((arm, "BV64", take_sets["Act1"]) for arm in ARMS)
        for a, b, take in comparisons:
            gain = (selected[a]-selected[b]).mean(1)
            differences[f"{a} vs {b}"] = {
                cond: sample_interval(gain[take, idx], seeds[take], 7800+idx)
                for idx, cond in enumerate(CONDITIONS)}
    details = []
    for i, entry in enumerate(lines):
        scores = {label: full[i].tolist() for label, (full, _) in scoring.items() if np.isfinite(full[i]).all()}
        details.append(dict(**entry, scores=scores,
            scores_actual={label: low[i].tolist() for label, (_, low) in scoring.items()
                           if entry["actual"] and np.isfinite(low[i]).all()},
            choices={label: choices[i].tolist() for label, choices in methods.items()
                     if label.removesuffix(" M deploy") not in scoring or label.removesuffix(" M deploy") in scores},
            y_by_fold=stats[i, ..., 0].tolist(),
            native_loss_by_fold=(entry["max_hp"]-stats[i, ..., 0]).tolist(), stats=stats[i].tolist(),
            stats_actual=actual[i].tolist() if entry["actual"] else None))
    path = output()/"per-menu.json.gz"
    save(path, details)
    save(output()/"result.json", dict(role=panel["role"], input=pin(panel_ref), weight_seal=pin(seal_ref),
         methods=report, paired_method_differences=differences, timing=timing, menus=len(lines),
         actual=int(actual_mask.sum()), details=pin(path),
         measure_order=MEASURES, coverage=dict(Counter(f'{r["act"]}/{r["cohort"]}' for r in lines)),
         defense_reference=defense_reference(stats, defenses, take_sets, seeds) if panel["role"] != "boss" else {},
         bootstrap=BOOTSTRAP, wall_s=(perf_counter()-begin)))
    print(panel["role"], len(lines), {a: round(r["groups"]["all"]["M"]["gain_vs_bxl"]["mean"], 4)
                                     for a, r in report.items() if "all" in r["groups"]}, flush=True)


if __name__ == "__main__":
    main()

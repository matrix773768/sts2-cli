"""Independent prediction metrics, inexpensive references, and world-clustered IPS."""
from collections import Counter, defaultdict
from argparse import ArgumentParser
import gzip
import os
from time import perf_counter

import numpy as np
import torch

from ov_paths import OUT, POLICY, RAW, open_pin, pin, read, save, sha
from ov_features import HORIZONS, RESOURCE_SCALE, ROOM, query_lock
from ov_model import OV64, Panel, readout

PROBABILITY = (0, 1, 2, 5)
BASE_NAMES = ("OV64", "cheap", "conditional")
ENCOUNTERS = query_lock()


def numpy(value):
    return value.detach().cpu().numpy()


def design(panel, ix, augmented):
    d = panel.data
    scope = numpy(d["scalars"][ix])
    action = numpy(d["kind"][ix])
    action = np.eye(5, dtype=np.float32)[action, 1:]
    x = np.column_stack((scope, action, scope[:, 1]**2, scope[:, 10]**2,
                         scope[:, 10]*scope[:, 1], scope[:, 0]*scope[:, 1]))
    if not augmented:
        return x
    old = d["original"][ix]
    new = d["projected"][ix]
    values = numpy(d["bv"][old])[:, :, :, [0, 2]] / [1, 100]
    projected = numpy(d["bv"][new])[:, :, 0, [0, 2]] / [1, 100]
    m = numpy(d["graphs"][d["graph"][ix]])[:, :, len(ROOM):2*len(ROOM)]
    return np.column_stack((x, values.reshape(len(x), -1), projected.reshape(len(x), -1),
                            m[:, 0], m[:, 1:4].mean(1), m[:, 4:].mean(1)))


def ridge(x, y, binary=False):
    mean = x.mean(0)
    scale = x.std(0).clip(.05)
    x = np.column_stack((np.ones(len(x)), (x - mean)/scale))
    prior = np.eye(x.shape[1]) * max(1., len(x) * .002)
    prior[0, 0] = 1.e-5
    if binary:
        q = np.zeros(x.shape[1], np.float64)
        prob = np.clip(y.mean(), 1.e-4, 1-1.e-4)
        q[0] = np.log(prob / (1-prob))
        linear = x @ q
        def loss(beta, logits):
            return float(np.sum(np.logaddexp(0., logits)-y*logits) + .5*(beta@prior@beta))
        value = loss(q, linear)
        for _ in range(32):
            fitted = 1 / (1 + np.exp(-np.clip(linear, -45, 45)))
            curvature = np.clip(fitted*(1-fitted), 1.e-9, None)
            gradient = x.T @ (fitted-y)+prior @ q
            change = np.linalg.solve(x.T @ (curvature[:, None]*x)+prior, gradient)
            decrease = float(gradient @ change)
            if decrease <= 1.e-8:
                break
            step = 1.
            direction = x @ change
            while step >= 2**-18:
                proposed = q-step*change
                predictions = linear-step*direction
                new_value = loss(proposed, predictions)
                if new_value <= value-1.e-4*step*decrease:
                    q, linear, value = proposed, predictions, new_value
                    break
                step /= 2
            else:
                raise ArithmeticError("Penalized logistic reference failed its descent check")
        assert np.isfinite(q).all()
    else:
        q = np.linalg.solve(x.T @ x + prior, x.T @ y)
    return mean, scale, q, binary


def predict_linear(x, coeff):
    mean, scale, q, binary = coeff
    values = q[0] + ((x-mean)/scale) @ q[1:]
    return 1 / (1 + np.exp(-np.clip(values, -12, 12))) if binary else values


def references(train, confirm, seen, evaluate):
    y, masks, growth, gmask = map(numpy, train.targets(seen))
    prediction = []
    coefficients = []
    for rich in (False, True):
        x, new = design(train, seen, rich), design(confirm, evaluate, rich)
        fitted = []
        for i in range(y.shape[-1]):
            a = masks[:, i]
            base = np.zeros(len(x)) if i < 6 else x[:, 14+(i-6)%4]
            observed = y[a, i] - base[a]
            fitted.append(ridge(x[a], observed, i in PROBABILITY))
        output = np.column_stack([predict_linear(new, p) for p in fitted])
        output[:, 6:] += np.tile(new[:, 14:18], (1, 3))
        output[:, 3:5] = np.clip(output[:, 3:5], 0., 1.)
        prediction.append(output)
        coefficients.append(fitted)
    x, new = design(train, seen, True), design(confirm, evaluate, True)
    q = numpy(train.data["query"][train.data["original"][seen]])
    qnew = numpy(confirm.data["query"][confirm.data["original"][evaluate]])
    trainbv = numpy(train.data["bv"][train.data["original"][seen]])[:, :, 0, :]
    testbv = numpy(confirm.data["bv"][confirm.data["original"][evaluate]])[:, :, 0, :]
    out = np.zeros((len(new), 3, 5, 2))
    growth_parameters = []
    for h in range(len(HORIZONS)):
        row, query = np.nonzero(gmask[:, h])
        gn = np.column_stack((new[:, None, :].repeat(5, axis=1).reshape(len(new)*5, -1),
                              testbv.reshape(-1, 3) / [1, 20, 100], np.eye(len(ENCOUNTERS))[qnew.ravel()]))
        gx = np.column_stack((x[row], trainbv[row, query] / [1, 20, 100], np.eye(len(ENCOUNTERS))[q[row, query]]))
        fit = ridge(gx, growth[row, h, query])
        out[:, h] = predict_linear_matrix(gn, fit).reshape(len(new), 5, 2)
        growth_parameters.append(fit)
    return (*prediction, out), [*coefficients, growth_parameters]


def predict_linear_matrix(x, coeff):
    mean, scale, q, _ = coeff
    return q[0] + ((x-mean)/scale) @ q[1:]


def regression(y, pred):
    if len(y) == 0:
        return dict(n=0)
    error = pred-y
    return dict(n=len(y), mean=float(y.mean()), prediction=float(pred.mean()),
                mae=float(abs(error).mean()), rmse=float(np.sqrt(np.mean(error**2))), bias=float(error.mean()))


def calibration(y, pred):
    out = regression(y, pred)
    if len(y) == 0:
        return out
    pc = np.clip(pred, 1.e-6, 1-1.e-6)
    bce = -(y*np.log(pc)+(1-y)*np.log1p(-pc)).mean()
    bins = np.minimum((10*pc).astype(int), 9)
    pieces = []
    for i in range(10):
        present = bins == i
        if present.any():
            pieces.append(dict(bin=i, n=int(present.sum()), observed=float(y[present].mean()),
                               predicted=float(pc[present].mean())))
    return out | dict(bce=float(bce), brier=out["rmse"]**2, bins=pieces,
                      ece=sum(abs(r["observed"]-r["predicted"])*r["n"] for r in pieces)/len(y))


def ordinary_metrics(y, mask, predicted, subset):
    fields = ["survive_1", "survive_3", "survive_5", "remaining_floors", "boss_progress", "real_win"]
    fields.extend(f"{kind}_{h}" for h in HORIZONS for kind in ("hp", "max_hp", "gold", "potions"))
    scale = [1, 1, 1, 1, 1, 1, *RESOURCE_SCALE*3]
    out = {}
    for i, name in enumerate(fields):
        ix = subset & mask[:, i]
        fn = calibration if i in PROBABILITY else regression
        out[name] = {arm: fn(y[ix, i]*scale[i], values[ix, i]*scale[i]) for arm, values in predicted.items()
                     if arm != "persistence" or i >= 6}
    return out


def growth_metrics(current, query, mask, target, prediction, survivor):
    result = {}
    for index, horizon in enumerate(HORIZONS):
        now = current[:, :, [0, 2]]
        for name in ("All", "Ordinary", "Elite", "Boss", *(e[0] for e in ENCOUNTERS)):
            if name == "All":
                eligible = np.ones_like(query, dtype=bool)
            else:
                eligible = np.isin(query, [i for i, (e, _, tier) in enumerate(ENCOUNTERS)
                                           if name == e or name == tier or (name == "Ordinary" and tier in ("Weak", "Normal"))])
            chosen = mask[:, index] & eligible
            sub = {}
            for j, label in enumerate(("death_probability", "expected_HP")):
                scale = 1 if j == 0 else 20
                ref = now[..., j][chosen]
                realized = target[:, index, :, j][chosen]*scale
                packed = {}
                for arm, values in prediction.items():
                    got = values[:, index, :, j][chosen]*scale
                    active = abs(realized) > (1.e-4 if j == 0 else .01)
                    packed[arm] = dict(delta=regression(realized, got), future=regression(ref+realized, ref+got),
                                       direction=float((np.sign(realized[active]) == np.sign(got[active])).mean())
                                       if active.any() else None, directional_n=int(active.sum()))
                sub[label] = dict(current=float(ref.mean()) if len(ref) else None,
                                  current_std=float(ref.std()) if len(ref) else None,
                                  delta_std=float(realized.std()) if len(ref) else None,
                                  delta_mean_abs=float(abs(realized).mean()) if len(ref) else None,
                                  methods=packed)
            denom = int((eligible & survivor[:, index, None]).sum())
            result[f"{horizon}/{name}"] = dict(common=int(chosen.sum()), current_eligible_in_survivors=denom,
                                                coverage=float(chosen.sum()/denom) if denom else None, **sub)
    return result


def bootstrap(values, tag):
    if len(values) <= 1:
        return None
    from hashlib import sha256
    seed = int.from_bytes(sha256(tag.encode()).digest()[:8], "little")
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(values), (4000, len(values)))
    return np.quantile(values[draws].mean(1), [.025, .975]).tolist()


def paired_errors(meta, y, valid, estimates, target, gmask, growth):
    seeds = [r["seed"] for r in meta]
    unique, group = np.unique(seeds, return_inverse=True)
    rng = np.random.default_rng(2026120871)
    sample = rng.integers(0, len(unique), (4000, len(unique)))

    def compare(rows, observed, proposed, reference, metric):
        if not len(rows):
            return dict(n=0)
        ids = group[rows]
        n = np.bincount(ids, minlength=len(unique))
        if metric == "BCE":
            def cost(p):
                p = np.clip(p, 1.e-6, 1-1.e-6)
                return -(observed*np.log(p)+(1-observed)*np.log1p(-p))
            combine = lambda cost, count: cost / count
        else:
            def cost(p):
                return (p-observed)**2
            combine = lambda cost, count: np.sqrt(cost / count)
        a, b = (np.bincount(ids, weights=cost(pred), minlength=len(unique)) for pred in (proposed, reference))
        frequency = n[sample].sum(1)
        present = frequency > 0
        ci = (combine(a[sample].sum(1)[present], frequency[present]) -
              combine(b[sample].sum(1)[present], frequency[present]))
        return dict(n=len(rows), worlds=int(np.count_nonzero(n)), metric=metric,
                    difference=float(combine(a.sum(), n.sum())-combine(b.sum(), n.sum())),
                    CI=np.quantile(ci, [.025,.975]).tolist())

    ordinary = {}
    for i in range(y.shape[1]):
        key = (f"survive_{HORIZONS[i]}" if i < 3 else ("remaining_floors","boss_progress","real_win")[i-3]
               if i < 6 else f"{('hp','max_hp','gold','potions')[(i-6)%4]}_{HORIZONS[(i-6)//4]}")
        ids = np.where(valid[:,i])[0]
        scale = 1 if i < 6 else RESOURCE_SCALE[(i-6)%4]
        if i == 3:
            scale = np.array([meta[r]["total"] for r in ids])
        refs = ("conditional", "persistence") if i >= 6 else ("conditional", "cheap")
        ordinary[key] = {name: compare(ids, y[ids,i]*scale, estimates["OV64"][ids,i]*scale,
                                       estimates[name][ids,i]*scale, "BCE" if i in PROBABILITY else "RMSE")
                         for name in refs}
    abilities = {}
    for i, k in enumerate(HORIZONS):
        ids, query = np.nonzero(gmask[:,i])
        for j, label in enumerate(("death_probability", "expected_HP")):
            scale = 20 if j else 1
            abilities[f"{k}/{label}"] = {name: compare(ids, target[ids,i,query,j]*scale, growth["OV64"][ids,i,query,j]*scale,
                                      growth[name][ids,i,query,j]*scale, "RMSE") for name in ("conditional", "zero")}
    return dict(ordinary=ordinary, growth=abilities, unit="independent source world", resamples=len(sample))


def ips(roots):
    owners = sorted({r["seed"] for r in roots})
    assert len(owners) == len(roots)
    n = len(owners)
    if not n:
        return dict(n=0)
    y = np.asarray([r["I"] for r in roots], dtype=float)
    z = np.asarray([r["Z"] if r["has_Z"] else np.nan for r in roots], dtype=float)
    moves = np.asarray([r["visited"] for r in roots])
    probability = np.asarray([r["p"] for r in roots])
    outputs = {}
    weights = {}
    for method in ("baseline", "win", "mix"):
        equal = moves == [r[method] for r in roots]
        weight = equal / probability
        weights[method] = weight
        out = y*weight
        outputs[method] = dict(IPS=float(out.mean()), CI=bootstrap(out, method+str(owners[0])),
                               matched=int(equal.sum()), match_rate=float(equal.mean()),
                               ESS=float(weight.sum()**2/(weight@weight)) if equal.any() else 0.,
                               weight_mean=float(weight.mean()), weight_max=float(weight.max()),
                               match_weight_quantiles=np.quantile(weight[equal], [.1,.5,.9,.99]).tolist() if equal.any() else [],
                               SNIPS=float(out.sum()/weight.sum()) if equal.any() else None,
                               progress_IPS=float((z*weight).mean()) if np.isfinite(z).all() else None)
    diffs = {}
    for a, b in (("win", "baseline"), ("mix", "baseline"), ("mix", "win")):
        delta = (weights[a]-weights[b])*y
        diffs[a+"-"+b] = dict(IPS=float(delta.mean()), CI=bootstrap(delta, a+b+str(owners[0])),
                               changed=sum(r[a]!=r[b] for r in roots))
    return dict(n=n, arms=outputs, paired=diffs, epsilon=Counter(r["epsilon"] for r in roots))


def actions(panel, estimates, growth, query, y, mask):
    by_root = {}
    selected = set()
    for i, row in enumerate(panel.metadata):
        key = row["seed"], row["step"]
        val = estimates[i]
        if "alt" not in row:
            if not row["eligible"]:
                continue
            assert key not in by_root
            by_root[key] = group = dict(seed=row["seed"], step=row["step"], epsilon=row["epsilon"],
                kind=row["kind"], visited=row["actual"], baseline=row["base"], p=row["p"],
                I=float(y[i,5]), F=float(y[i,3]), Z=float(y[i,4]), has_Z=bool(mask[i,4]), n=len(row["ids"]),
                used_for_ips=False, predictions=[])
            unique = row["seed"], row["kind"]
            if row["epsilon"] and unique not in selected:
                group["used_for_ips"] = True
                selected.add(unique)
            action = row["actual"]
        else:
            group = by_root[key]
            action = row["alt"]
        group["predictions"].append(dict(id=action, action=row["action"], predictions=val.tolist(),
                                          query_ids=query[i].tolist(), growth=growth[i].tolist(),
                                          q_win=float(val[5]), q_mix=float(val[3]+val[4]+2*val[5])))
    for root in by_root.values():
        a = root["predictions"]
        assert len(a) == root["n"]
        for mode in ("win", "mix"):
            ranked = sorted(a, key=lambda v: (-v["q_"+mode], v["id"]))
            root[mode] = ranked[0]["id"]
            root[mode+"_ranking"] = [v["id"] for v in ranked]
            root[mode+"_spread"] = ranked[0]["q_"+mode]-ranked[-1]["q_"+mode]
    groups = {}
    for k in ("route", "card", "rest", "smith"):
        roots = [r for r in by_root.values() if r["kind"] == k]
        sample = [r for r in roots if r["used_for_ips"]]
        groups[k] = dict(all_roots=len(roots), candidates=sum(r["n"] for r in roots),
                         win_spread=float(np.mean([r["win_spread"] for r in roots])) if roots else None,
                         mix_spread=float(np.mean([r["mix_spread"] for r in roots])) if roots else None,
                         positive_support=ips(sample),
                         by_epsilon={e: ips([r for r in sample if r["epsilon"] == e]) for e in (20, 50)})
    return groups, list(by_root.values())


def stratification(rows):
    sets = defaultdict(list)
    for i, r in enumerate(rows):
        sets[f'epsilon/{r["epsilon"]}'].append(i)
        sets[f'stage/{min(r["stage"] // 4, 3)}'].append(i)
        band = "low" if r["hp"] <= 20 else "medium" if r["hp"] <= 50 else "high"
        sets[f"HP/{band}"].append(i)
        sets[f'action/{r["kind"]}'].append(i)
        sets[f'boss/{r["boss"]}'].append(i)
        if r["kind"] == "route":
            sets[f'route/{r["room"]}'].append(i)
            if band == "low" and r["room"] == "Elite":
                sets["route/Elite_low_HP"].append(i)
        if r["status"] == "Death" and not r["boss_reached"]:
            sets["end/Boss_before_death"].append(i)
        if {"Hemokinesis", "Bloodletting"} & set(r["cards"]):
            sets["build/self_damage"].append(i)
        if {"FeelNoPain", "DarkEmbraceCard", "Corruption"} & set(r["cards"]):
            sets["build/exhaust"].append(i)
    return sets


def assay_observations(records):
    values = defaultdict(list)
    unresolved = Counter()
    for record in records:
        boss = record["terminal_boss"] or {}
        if record["status"] != "Death":
            continue
        if "z" not in boss:
            unresolved[str(record.get("boss_issue") or "missing")[:300]] += 1
            continue
        world = record["world"]
        values[world["boss"]].append((world["end"]["floor"], boss["z"], boss["win"]))
        if not world["reached"]:
            values["before_boss"].append((world["end"]["floor"], boss["z"], boss["win"]))
        values["all"].append((world["end"]["floor"], boss["z"], boss["win"]))
    return dict(values), unresolved


def summarize_assays(values, unresolved):
    summary = {}
    for k, v in values.items():
        a = np.asarray(v)
        floors = defaultdict(list)
        for f, z, _ in v:
            floors[f].append(z)
        parts = {f: dict(n=len(z), min=min(z), mean=float(np.mean(z)), max=max(z)) for f, z in floors.items()}
        summary[k] = dict(n=len(v), z_mean=float(a[:,1].mean()), z_sd=float(a[:,1].std()),
                          z_q=np.quantile(a[:,1], [.1,.5,.9]).tolist(), assay_wins=int(a[:,2].sum()),
                          by_failure_floor=parts)
    return dict(assays=summary, missing=unresolved)


def assay_summary(records):
    return summarize_assays(*assay_observations(records))


def early_growth_examples(meta, query, delta, valid):
    early = np.asarray([r["stage"] <= 2 for r in meta])
    preboss_death = np.asarray([r["status"] == "Death" and not r["boss_reached"] for r in meta])
    eligible = valid[:,1] & early[:,None]
    result = {}
    for name in ("Ordinary", "Elite", "Boss"):
        ids = [i for i, (_, _, tier) in enumerate(ENCOUNTERS) if tier == name or
               (name == "Ordinary" and tier in ("Weak", "Normal"))]
        region = eligible & np.isin(query, ids)
        points = delta[:,1,:,1]*20
        if not region.any():
            continue
        threshold = float(np.quantile(points[region], .90))
        high = region & (points >= threshold)
        early_group = high & preboss_death[:,None]
        eligible_worlds = {meta[i]["seed"] for i in np.where(high.any(1))[0]}
        example_workers = {}
        for row, q in sorted(zip(*np.nonzero(early_group)), key=lambda ij: -points[ij]):
            info = meta[row]
            example_workers.setdefault(info["seed"], dict(seed=info["seed"], step=info["step"],
                root_floor=info["stage"], completed_before_death=info["floor"],
                encounter=ENCOUNTERS[query[row,q]][0], bv64_delta_HP=float(points[row,q])))
        result[name] = dict(threshold=threshold, selected_worlds=len(eligible_worlds),
                            preboss_deaths=len(example_workers), examples=list(example_workers.values())[:5])
    return result


@torch.inference_mode()
def neural(model, panel):
    parts = []
    for ii in torch.arange(panel.rows, device=panel.device).split(1024):
        parts.append(tuple(map(numpy, readout(model(*panel.inputs(ii))))))
    return tuple(np.concatenate(items) for items in zip(*parts, strict=True))


def lists(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, tuple):
        return [lists(item) for item in value]
    if isinstance(value, list):
        return [lists(item) for item in value]
    if isinstance(value, dict):
        return {k: lists(v) for k, v in value.items()}
    return value


def go(reference_audit=False):
    begin = perf_counter()
    torch.set_num_threads(1)
    seal = read(OUT / "model-sealed.json")
    assert seal["policy"] == sha(POLICY)
    weights = torch.load(open_pin(seal["best"]), weights_only=True, map_location="cpu")
    assert weights["step"] == seal["best_step"] and weights["freeze"] == seal["freeze"]
    train = Panel("train", "cpu")
    full = Panel("confirm", "cpu", metadata=True)
    assert not set(full.data["world_id"].unique().tolist()) & set(train.data["world_id"].unique().tolist())
    model = OV64(full.build_dim).eval()
    model.load_state_dict(weights["weights"], strict=True)
    actual = torch.tensor([i for i, r in enumerate(full.metadata) if "alt" not in r])
    all_rows = torch.arange(full.rows)
    all_f, _, _, _ = map(numpy, full.targets(all_rows))
    estimates, growth = neural(model, full)
    q = numpy(full.data["query"][full.data["original"]])
    all_mask = numpy(full.data["mask"])
    action_summary, rankings = actions(full, estimates, growth, q, all_f, all_mask)
    evaluation = RAW / ("evaluation-reference-stable" if reference_audit else "evaluation")
    rank_path = evaluation / "candidate-readouts.json.gz"
    save(rank_path, rankings)
    print("sealed neural model and independent candidate rankings", full.rows, flush=True)
    seen = torch.arange(train.rows)
    truth, mask, g, gmask = map(numpy, full.targets(actual))
    refs, coefficients = references(train, full, seen, actual)
    coeff_path = evaluation / "reference-models.json.gz"
    save(coeff_path, lists(coefficients))
    del train
    meta = [full.metadata[i] for i in actual.tolist()]
    estimate = estimates[numpy(actual)]
    baseline = dict(zip(BASE_NAMES, (estimate, *refs[:2]), strict=True))
    baseline["persistence"] = estimate.copy()
    scope = numpy(full.data["scalars"][actual])
    baseline["persistence"][:, 6:] = np.tile(scope[:, 10:14], (1, 3))
    d = full.data
    original = numpy(d["bv"][d["original"][actual]])[:, :, 0]
    query = q[numpy(actual)]
    g_pred = {"OV64": growth[numpy(actual)], "conditional": refs[2], "zero": np.zeros_like(g)}
    pred_path = evaluation / "observed-predictions.npz"
    from ov_labels import store_arrays
    store_arrays(pred_path, dict(y=truth, mask=mask, growth=g, gmask=gmask, current=original, query=query,
                                  ov=estimate, cheap=refs[0], conditional=refs[1], ov_growth=g_pred["OV64"],
                                  conditional_growth=g_pred["conditional"]))
    result = dict(ordinary=ordinary_metrics(truth, mask, baseline, np.ones(len(meta), bool)),
                  growth=growth_metrics(original, query, gmask, g, g_pred, truth[:, :3].astype(bool)),
                  candidate=action_summary, confirm_actions=len(estimate), parameters=sum(x.numel() for x in model.parameters()),
                  prediction=pin(pred_path), fractions=pin(coeff_path), rankings=pin(rank_path),
                  seal=sha(OUT / "model-sealed.json"), strata={})
    for k, pop in stratification(meta).items():
        include = np.zeros(len(meta), bool)
        include[pop] = True
        result["strata"][k] = ordinary_metrics(truth, mask, baseline, include)
    totals = np.asarray([r["total"] for r in meta])
    selected = mask[:, 3]
    result["actual_remaining_floors"] = {k: regression(truth[selected,3]*totals[selected], x[selected,3]*totals[selected])
                                          for k, x in baseline.items() if k != "persistence"}
    assets = read(OUT / "production-confirm.json")["pins"]
    result["confirm_assay"] = assay_summary(read(open_pin(r["file"])) for r in assets)
    result["early_growth"] = early_growth_examples(meta, query, g, gmask)
    result["paired_errors"] = paired_errors(meta, truth, mask, baseline, g, gmask, g_pred)
    result.update(seconds=perf_counter()-begin, independent_worlds=len({r["seed"] for r in meta}),
                  reference_solver="penalized logistic Newton updates with loss-decreasing line search")
    save(OUT / ("confirmation-reference-stable.json" if reference_audit else "confirmation-analysis.json"), result)
    print("confirmation complete", result["independent_worlds"], len(estimate), round(result["seconds"],2), flush=True)


def publish_reference_audit():
    initial_file = OUT / "confirmation-analysis.json"
    revised_file = OUT / "confirmation-reference-stable.json"
    initial, revised = read(initial_file), read(revised_file)
    assert initial["seal"] == revised["seal"] == sha(OUT / "model-sealed.json")
    assert initial["candidate"] == revised["candidate"]
    with np.load(open_pin(initial["prediction"]), allow_pickle=False) as left:
        with np.load(open_pin(revised["prediction"]), allow_pickle=False) as right:
            for key in ("y", "mask", "growth", "gmask", "current", "query", "ov", "ov_growth"):
                assert np.array_equal(left[key], right[key]), key
    assert gzip.decompress(open_pin(initial["rankings"]).read_bytes()) == gzip.decompress(open_pin(revised["rankings"]).read_bytes())
    copy = OUT / "confirmation-first-reference.json"
    assert not copy.exists()
    copy.write_bytes(initial_file.read_bytes())
    published = initial_file.with_suffix(".publish.writing")
    published.write_bytes(revised_file.read_bytes())
    os.replace(published, initial_file)
    save(OUT / "reference-fit-audit.json", dict(model=initial["seal"], prior=sha(copy), current=sha(initial_file),
        prior_assets={k:initial[k] for k in ("prediction", "fractions", "rankings")},
        training_objective_unchanged=True, public_inputs_unchanged=True, scores_equal=True, ranks_equal=True,
        solver=revised["reference_solver"], initial_k1_BCE=initial["ordinary"]["survive_1"]["conditional"]["bce"],
        revised_k1_BCE=revised["ordinary"]["survive_1"]["conditional"]["bce"]))


if __name__ == "__main__":
    parser = ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--reference-audit", action="store_true")
    modes.add_argument("--publish-reference-audit", action="store_true")
    args = parser.parse_args()
    publish_reference_audit() if args.publish_reference_audit else go(args.reference_audit)

"""Two-fold reference evaluation, nested doses, and a development-only policy lock."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations
from math import sqrt
from pathlib import Path
from statistics import fmean, pvariance

import numpy as np

from paths2 import OUT, open_pin, read, save, sha
from chance_analyze import clustered, error, mean
from chance_design import rank
from sources2 import mechanism, phase

DOSES = (1, 2, 4, 8, 16)
MARGINS = (0, 1, 2)
ONLINE = ("P-A/K2/m1", "P-A/K2/m2", "P-A/K4/m1", "P-A/K4/m2")
RESAMPLE = np.random.default_rng(18022026).integers(16, size=(2000, 16))


def load(stage, name):
    lookup = index(stage, name)
    return {r["id"]: r for ref in lookup.values() if "error" not in (r := read(open_pin(ref)))}


def index(stage, name):
    file = OUT/f"{stage}-{name}.json"
    if not file.is_file():
        return {}
    plan = read(file)
    rejected = {r["ref"]["path"] for r in plan["errors"]}
    return {Path(ref["path"]).name.removesuffix(".json.gz"):ref
            for ref in plan["files"] if ref["path"] not in rejected}


def grouped(table, id_):
    return {fold:{a: sorted((r for r in obj["rows"] if r["candidate"] == a), key=lambda r: r["i"])
                   for a in id_} for fold,obj in table["data"].items()}


def complete(rows, n=16):
    return [r["i"] for r in rows[:n]] == list(range(n)) and all(r.get("verified") for r in rows[:n])


def distinct_mechanism(design):
    return mechanism(design["root"]["census"])


def population(stage):
    frozen = read(OUT/f"{stage}-menus.json")["frozen"]
    full = index(stage, "full")
    extra = index(stage, "extended")
    short = index(stage, "short")
    roots = []
    for d in frozen:
        ident = d["id"]
        key = ident.replace(":", "-")
        ids = [a["id"] for a in d["ranked"][:4]]
        if key not in full:
            continue
        quantities = grouped(read(open_pin(full[key])), ids)
        assert set(quantities) == {"selection", "holdout"}
        if not all(complete(rs) for rows in quantities.values() for rs in rows.values()):
            continue
        short_rows = grouped(read(open_pin(short[key])), ids) if key in short else {}
        extra_ids = [a["id"] for a in d["ranked"][4:d["coverage"]]]
        hs = {k:{a:fmean(r["hp"] for r in rs) for a,rs in f.items()} for k,f in quantities.items()}
        for fold, table in quantities.items():
            assert all([r["key"] for r in rs] == d["keys"][fold] for rs in table.values())
        for table in short_rows.values():
            assert all([r["key"] for r in rs] == d["keys"]["short"] for rs in table.values())
        selection, holdout = hs["selection"], hs["holdout"]
        reference = max(ids, key=selection.__getitem__)
        stable = max(ids, key=holdout.__getitem__) == reference
        paired = np.array([x["hp"]-f["hp"] for x,f in zip(quantities["holdout"][reference],
                           quantities["holdout"]["F"], strict=True)])
        interval = np.quantile(paired[RESAMPLE].mean(axis=1), [.025, .975]).tolist()
        expanded = None
        if key in extra:
            observations = grouped(read(open_pin(extra[key])), extra_ids)
            if all(complete(rs) for rows in observations.values() for rs in rows.values()):
                alt = {k: hs[k] | {a:fmean(r["hp"] for r in rs) for a,rs in f.items()}
                       for k,f in observations.items()}
                choice = max(ids+extra_ids, key=alt["selection"].__getitem__)
                expanded = dict(n=len(ids+extra_ids), choice=choice, core=reference,
                                gain=alt["holdout"][choice]-holdout["F"],
                                incremental=alt["holdout"][choice]-holdout[reference])
        bucket = "calibration" if rank("chance2-dev-split", d["seed"])[0] < 171 else "validation"
        compact_short = {p:{a:[{k:r[k] for k in ("i","quote","verified") if k in r} for r in rs]
                            for a,rs in table.items()} for p,table in short_rows.items()}
        compact_hold = {a:[bool(r["terminal"]["win"]) for r in rs] for a,rs in quantities["holdout"].items()}
        roots.append(dict(id=ident, seed=d["seed"], room=d["room"], mechanism=distinct_mechanism(d),
                     phase=phase(d["root"]["census"]), legal=len(d["ranked"]), retained=len(ids),
                     split=bucket, holds=compact_hold, held=holdout, initial=selection,
                     variance={a:pvariance(r["hp"] for r in rs) for a,rs in quantities["holdout"].items()},
                     reference=reference, stable=stable, reference_ci=interval, quotes=compact_short,
                     expanded=expanded))
    return roots, dict(locked=len(frozen), complete_reference=len(roots),
                       loaded_full=len(full), short_loaded=len(short),
                       rooms=Counter(r["room"] for r in roots))


def outcomes(root, choice):
    wins = list(zip(root["holds"][choice], root["holds"]["F"], strict=True))
    return (root["held"][choice]-root["held"]["F"],
            sum(a and not f for a,f in wins), sum(f and not a for a,f in wins))


def tally(results):
    switched = [r for r in results if r["picked"] != "F"]
    return dict(gain=clustered([(r["seed"], r["gain"]) for r in results]), switched=len(switched),
                rescued=sum(r["rescued"] for r in results), added_deaths=sum(r["added"] for r in results),
                low_gain=sum(r["gain"] < 0 for r in switched),
                wrong_loss=sum(min(r["gain"], 0) for r in switched),
                large_wrong=sum(r["gain"] <= -5 for r in switched),
                best_alternative_optimism=mean([r["optimism"] for r in results if r.get("optimism") is not None]),
                samples=sum(r.get("cost", 0) for r in results))


def labeled(root, choice):
    gain, rescued, added = outcomes(root, choice)
    return dict(id=root["id"], seed=root["seed"], picked=choice, gain=gain, rescued=rescued, added=added)


def reference(rows):
    info = tally([labeled(r, r["reference"]) for r in rows])
    info.update(confirmed=sum(r["reference_ci"][0] > 0 for r in rows),
                negative=sum(r["reference_ci"][1] < 0 for r in rows),
                stable=sum(r["stable"] for r in rows), legal_histogram=Counter(r["legal"] for r in rows),
                retained_histogram=Counter(r["retained"] for r in rows),
                label_gap=error(r["initial"][a]-hold for r in rows for a,hold in r["held"].items()),
                sample_sd=mean([sqrt(v) for r in rows for v in r["variance"].values()]))
    return info


def price(rows, k):
    return fmean(r["quote"] for r in rows[:k])


def measure(rows, policy, k, margin, two=False, first_two=False):
    result, absolute, diffs = [], [], []
    for root in rows:
        quotes = root["quotes"].get(policy)
        if quotes is None:
            continue
        if first_two:
            quotes = dict(list(quotes.items())[:2])
        core = {a:price(rs, 2 if two else k) for a,rs in quotes.items() if complete(rs, 2 if two else k)}
        cost = len(quotes)*(2 if two else k)
        alternatives = [a for a in core if a != "F"]
        best = max(alternatives, key=core.__getitem__) if alternatives else None
        if two and best is not None and "F" in core:
            cost += 2*(k-2)
            core = {a:price(quotes[a], k) for a in ("F", best) if complete(quotes[a], k)}
        available = "F" in core and best is not None and best in core
        picked = best if available and core[best]-core["F"] > margin else "F"
        held = root["held"]
        absolute.extend(p-held[a] for a,p in core.items())
        diffs.extend((core[a]-core[b])-(held[a]-held[b]) for a,b in combinations(core, 2))
        result.append(dict(**labeled(root, picked), available=available,
                           reference_loss=held[root["reference"]]-held[picked],
                           optimism=(core[best]-core["F"])-(held[best]-held["F"]) if available else None,
                           cost=cost))
    report = tally(result)
    report.update(available=sum(r["available"] for r in result), absolute_error=error(absolute),
                  pair_error=error(diffs), reference_loss=clustered([(r["seed"],r["reference_loss"]) for r in result]),
                  trials=result)
    return report


def competition(rows):
    eligible = [r for r in rows if r["retained"]>=3 and "P-A" in r["quotes"]]
    result = {}
    for dose in (1,2,4,8,16):
        for margin in (1,2):
            narrow = measure(eligible,"P-A",dose,margin,first_two=True)
            broad = measure(eligible,"P-A",dose,margin)
            paired = list(zip(narrow.pop("trials"),broad.pop("trials"),strict=True))
            assert all(a["id"]==b["id"] for a,b in paired)
            diffs = [(a["seed"],b["gain"]-a["gain"]) for a,b in paired]
            error = [(a["seed"],b["optimism"]-a["optimism"]) for a,b in paired
                     if a["optimism"] is not None and b["optimism"] is not None]
            result[f"K{dose}/m{margin}"] = dict(narrow=narrow,broad=broad,
                     incremental_gain=clustered(diffs), incremental_selected_gap_error=clustered(error))
    return result


def all_configurations(rows):
    report = {}
    for policy in ("P-A", "P-S", "P-H"):
        for k in DOSES:
            for margin in MARGINS:
                report[f"{policy}/K{k}/m{margin}"] = measure(rows, policy, k, margin)
    for k in (4, 8):
        for m in (1, 2):
            report[f"P-A/2to{k}/m{m}"] = measure(rows, "P-A", k, m, two=True)
    return report


def dose_contrasts(configurations):
    comparisons = (("K2","K1"),("K4","K2"),("2to4","K2"),("2to4","K4"),
                   ("K8","K4"),("2to8","K2"),("2to8","K8"),("K16","K8"))
    evidence = {}
    for x,y in comparisons:
        a,b = [configurations[f"P-A/{z}/m1"]["trials"] for z in (x,y)]
        assert [r["id"] for r in a]==[r["id"] for r in b]
        paired = list(zip(a,b,strict=True))
        evidence[x+"-"+y] = dict(
            gain=clustered([(r["seed"],r["gain"]-s["gain"]) for r,s in paired]),
            different=sum(r["picked"]!=s["picked"] for r,s in paired),
            quote_samples_delta=sum(r["cost"]-s["cost"] for r,s in paired))
    return evidence


def subsets(rows):
    groups = {"all": rows, "Hard": [r for r in rows if r["room"] != "Ordinary"],
              "multicandidate": [r for r in rows if r["retained"] > 1]}
    for criterion in ("room", "mechanism", "phase", "split", "retained"):
        by = defaultdict(list)
        for row in rows:
            by[str(row[criterion])].append(row)
        groups.update({criterion+"/"+name: v for name,v in by.items()})
    return groups


def safety():
    info = load("dev", "engineering")
    expected = read(OUT/"dev-engineering.json")
    pairs = [p for r in info.values() for p in r["pairs"]]
    perturbations = [p for r in info.values() for p in r["perturbations"]]
    negative = [p for r in info.values() for p in r["rejected"]]
    events = Counter(e[1] for p in pairs for e in p["cached"].get("events", []))
    multiples = sum(sum(e[1] in ("unknown_draw","mechanism_rng") for e in p["cached"].get("events", [])) > 1
                    for p in pairs)
    valid = len(info) == expected["planned"] and len(pairs)>0 and bool(negative) and not (
        any(not p["equal"] or not p["cached"]["verified"] or not p["reference"]["verified"] for p in pairs)
        or any(not p["equal"] for p in perturbations)
        or any(n["status"] != "crossed_first_c" or not n["exact_board"] for n in negative))
    return dict(passed=valid, roots=len(info), pairs=len(pairs), perturbations=len(perturbations),
                crossed_rejected=len(negative), multiple_reveal_witnesses=multiples, events=events,
                files=expected["files"])


def analyze(stage, references_only):
    rows, coverage = population(stage)
    groups = subsets(rows)
    refs = {scope:reference(subset) for scope,subset in groups.items()}
    detail = [{k:v for k,v in r.items() if k not in ("holds", "quotes")} for r in rows]
    coverage_ = [r["expanded"] | {"id":r["id"], "seed":r["seed"]} for r in rows if r["expanded"] is not None]
    data = dict(stage=stage, coverage=coverage, references=refs, root_details=detail,
                expanded=coverage_, extra_gain=clustered([(r["seed"],r["incremental"]) for r in coverage_]))
    if references_only:
        save(OUT/f"{stage}-reference-analysis.json", data)
        return
    engineering = safety() if stage == "dev" else None
    configs = all_configurations(rows)
    by_scope = {scope:{c:measure(subset, *parse(c)) for c in ONLINE}
                for scope,subset in groups.items()}
    matched = [r for r in rows if set(r["quotes"]) == {"P-A","P-S","P-H"}]
    matched_policies = {f"{p}/K{k}/m1":measure(matched,p,k,1) for p in ("P-A","P-S","P-H")
                        for k in (2,4,16)} if matched else {}
    data.update(configurations=configs, online_scopes=by_scope, engineering=engineering,
                matched_competition=competition(rows), matched_short_policies=matched_policies,
                paired_doses=dose_contrasts(configs))
    if stage == "dev":
        sub = by_scope.get("split/calibration", {})
        key = lambda c: (sub[c]["gain"]["mean"] if sub[c]["gain"]["mean"] is not None else float("-inf"),
                         -parse(c)[1], parse(c)[2])
        chosen = max(ONLINE, key=key)
        validation = by_scope.get("split/validation", {}).get(chosen)
        low = lambda x: x["gain"]["ci"][0] is not None and x["gain"]["ci"][0] > 0
        conditions = dict(engineering=engineering["passed"], reference=low(refs["all"]),
                          held_positive=bool(validation and low(validation)),
                          eight_switches=bool(validation and validation["switched"] >= 8),
                          no_net_added_deaths=bool(validation and validation["rescued"] >= validation["added_deaths"]))
        lock = dict(chosen=chosen, conditions=conditions, passed=all(conditions.values()),
                    config=dict(zip(("policy", "k", "margin"),parse(chosen))),
                    calibration=sub[chosen], validation=validation,
                    source=sha(OUT/"dev-menus.json"), reference=sha(OUT/"dev-reference-analysis.json"))
        if (OUT/"online-gate.json").exists():
            assert read(OUT/"online-gate.json") == lock
        else:
            save(OUT/"online-gate.json", lock)
        if not lock["passed"]:
            natural = read(OUT/"census-analysis.json")
            save(OUT/"zero-intervention.json",dict(
                gate=sha(OUT/"online-gate.json"), failed=[k for k,v in conditions.items() if not v],
                strategy="C class online intervention disabled, frozen native Actor fallback",
                c_search_arms_opened=0, census=sha(OUT/"census-analysis.json"),
                natural_queries={k:v["exact_population"] for k,v in natural["scopes"].items()}))
        data["online_gate"] = lock
    else:
        data["previously_frozen_gate"] = sha(OUT/"online-gate.json")
    save(OUT/f"{stage}-analysis.json", data)


def parse(config):
    policy,k,m = config.split("/")
    return policy,int(k[1:]),int(m[1:])


def precision():
    stage = "ind"
    path = OUT/"precision-all-lock.json"
    frozen = read(path if path.exists() else OUT/"precision-lock.json")
    menus = {r["id"]:r for r in read(OUT/"ind-menus.json")["frozen"]}
    original, added = index(stage,"full"),index(stage,"precision")
    gate = read(OUT/"online-gate.json")
    shortlisted = {r["id"]:r["picked"] for r in read(OUT/"ind-analysis.json")["configurations"][
        gate["chosen"]]["trials"]}
    root_data = []
    for root in frozen["roots"]:
        key = root.replace(":","-")
        if key not in original or key not in added or root not in menus:
            continue
        order = [x["id"] for x in menus[root]["ranked"][:4]]
        old,new = (grouped(read(open_pin(p[key])),order) for p in (original,added))
        if not all(complete(rows) for x in (old,new) for fold in x.values() for rows in fold.values()):
            continue
        for f,b in new.items():
            assert all([r["key"] for r in rs]==frozen["added_keys"][root][f] for rs in b.values())
        labels_16 = {f:{a:fmean(r["hp"] for r in rs) for a,rs in oo.items()} for f,oo in old.items()}
        labels_32 = {f:{a:fmean(r["hp"] for r in old[f][a]+new[f][a]) for a in order} for f in old}
        first = max(order,key=labels_16["selection"].__getitem__)
        second = max(order,key=labels_32["selection"].__getitem__)
        held = labels_32["holdout"]
        short = shortlisted[root]
        root_data.append(dict(id=root, seed=menus[root]["seed"], initial_choice=first, precise_choice=second,
                              old_gain=labels_16["holdout"][first]-labels_16["holdout"]["F"],
                              old_on32=held[first]-held["F"], precise_gain=held[second]-held["F"],
                              incremental=held[second]-held[first], frozen_short=short,
                              short_gain=held[short]-held["F"],
                              short_regret=held[second]-held[short]))
    stat = {k:clustered([(r["seed"],r[k]) for r in root_data]) for k in (
        "old_gain","old_on32","precise_gain","incremental","short_gain","short_regret")}
    save(OUT/"precision-analysis.json",dict(planned=len(frozen["roots"]),complete=len(root_data),
          changed=sum(r["initial_choice"]!=r["precise_choice"] for r in root_data),
          studies=stat,rows=root_data,short_config=gate["chosen"]))


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("stage", choices=("dev", "ind"))
    cli.add_argument("--references-only", action="store_true")
    cli.add_argument("--precision", action="store_true")
    args = cli.parse_args()
    if args.precision:
        assert args.stage=="ind"
        precision()
    else:
        analyze(args.stage, args.references_only)

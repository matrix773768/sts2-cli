"""Stratified paired effects, common-world interaction, and source growth summaries."""
from collections import Counter, defaultdict
from math import comb
from statistics import mean

import numpy as np

from ceiling02_paths import OUT, RAW, checked, read, save
from ceiling1_panel import BOSSES
from ceiling1_stats import intervals, outcome_cell
from ceiling2_pair import sn_independently_settled

METRICS = ("win_difference", "hp_difference", "potions_difference")
ORIGINS = ("JB", "SN")
TERMINAL = {"native_win", "native_death"}
ROOM_METRICS = ("ordinary_visits","elite_visits","event_visits","shop_visits","rest_visits","event_combat_visits",
                "rests","explicit_upgrades","explicit_removals","combat_loss_before_boss",
                "potions_used_before_boss","potions_discarded_before_boss","card_slates_taken","card_slates_skipped")


def optional_mean(values):
    return mean(values) if values else None


def effect(a,b):
    return int(b["win"])-int(a["win"]), b["hp"]-a["hp"], b["potions"]-a["potions"]


def outcome(record, mode):
    raw = record.get("result") or {}
    if mode == "sn":
        solo = record.get("sn_solo") or {}
        if sn_independently_settled(raw):
            return raw["attempts"][mode]["terminal"]
        if solo.get("verified"):
            return solo["outcome"]
        return None
    t = raw.get("attempts",{}).get(mode,{})
    return t["terminal"] if t.get("status") in TERMINAL else None


def main_pairs(panel):
    indexed = {}
    for entry in sorted(OUT.glob("started-formal-*.json")):
        start = read(entry)
        path = RAW/start["directory"]
        for spec in start["specs"]:
            receipt = path/spec["origin"]/str(spec["seed"])/"result.json"
            if receipt.exists():
                key = spec["origin"],spec["seed"]
                assert key not in indexed, key
                indexed[key] = read(receipt)
    rows = []
    for spec in panel["formal"]:
        key = spec["origin"],spec["seed"]
        record = indexed.get(key,{})
        a,b = outcome(record,"jb"), outcome(record,"sn")
        valid = bool(record.get("paired"))
        if valid:
            assert a is not None and b is not None and all(q["win"] or q["hp"]==0 for q in (a,b))
        rows.append({**spec, "paired":valid,"attempted":bool(record),"jb":a,"sn":b,"receipt":record})
    return rows


def paired_groups(rows, rng):
    result = {}
    for origin in ORIGINS:
        samples, groups = {}, {}
        for boss in BOSSES:
            assigned = [r for r in rows if r["origin"]==origin and r["encounter"]==boss]
            accepted = [r for r in assigned if r["paired"]]
            pairs = [(r["jb"],r["sn"]) for r in accepted]
            lower = upper = 0
            for row in assigned:
                a,b = row["jb"],row["sn"]
                lower += (int(b["win"]) if b is not None else 0) - (int(a["win"]) if a is not None else 1)
                upper += (int(b["win"]) if b is not None else 1) - (int(a["win"]) if a is not None else 0)
            wins = [(a,b) for a,b in pairs if a["win"] and b["win"]]
            groups[boss] = {
                "assigned":len(assigned),"attempted":sum(r["attempted"] for r in assigned),"verified":len(pairs),
                "cells":Counter(outcome_cell(a,b) for a,b in pairs),
                "hp_jb":optional_mean([a["hp"] for a,b in pairs]),"hp_sn":optional_mean([b["hp"] for a,b in pairs]),
                "potions_jb":sum(a["potions"] for a,b in pairs),"potions_sn":sum(b["potions"] for a,b in pairs),
                "common_wins":len(wins),"hp_delta_common_wins":optional_mean([b["hp"]-a["hp"] for a,b in wins]),
                "sensitivity":[lower/len(assigned),upper/len(assigned)] if assigned else None,
            }
            samples[boss] = [effect(a,b) for a,b in pairs]
        stratified, whole = intervals(samples,rng)
        totals = Counter()
        for boss,g in groups.items():
            g["paired"] = stratified[boss]
            totals.update(g["cells"])
        positive = totals["JB_death_SN_win"]
        negative = totals["JB_win_SN_death"]
        discordant = positive + negative
        exact_sign_p = min(1.0, 2*sum(comb(discordant,k) for k in range(min(positive,negative)+1))/2**discordant)
        result[origin] = {
            "by_boss":groups,"equal_boss":whole,"cells":totals,"verified":sum(v["verified"] for v in groups.values()),
            "assigned":sum(v["assigned"] for v in groups.values()),
            "discordant_wins":discordant,"pooled_exact_sign_p_diagnostic":exact_sign_p,
            "equal_sensitivity":[mean(g["sensitivity"][i] for g in groups.values()) for i in range(2)]
                     if all(g["sensitivity"] is not None for g in groups.values()) else None,
        }
    return result


def interaction(rows, rng):
    sources = defaultdict(dict)
    for row in rows:
        if row["paired"]:
            sources[row["seed"]][row["origin"]] = row
    samples = {boss: [] for boss in BOSSES}
    records, different_boss = [], []
    for seed,pair in sources.items():
        if set(pair)!=set(ORIGINS):
            continue
        a,b = pair["JB"],pair["SN"]
        if a["encounter"]!=b["encounter"]:
            different_boss.append({"seed":seed,"bosses":[a["encounter"],b["encounter"]]})
            continue
        delta_jb, delta_sn = effect(a["jb"],a["sn"]), effect(b["jb"],b["sn"])
        crossed = tuple(y-x for x,y in zip(delta_jb,delta_sn,strict=True))
        samples[a["encounter"]].append(crossed)
        records.append({"seed":seed,"encounter":a["encounter"],"effect_jb_origin":delta_jb,"effect_sn_origin":delta_sn,
                        "interaction":crossed})
    stats, total = intervals(samples,rng)
    return {"worlds":len(records),"different_boss":different_boss,"counts":{b:len(v) for b,v in samples.items()},
            "by_boss":stats,"equal_boss":total,"records":records}


def source_stats(panel, rows):
    assigned = set(panel["common_assigned"])
    books = {origin:{r["seed"]:r for r in read(OUT/f"{origin.lower()}-formal.json")["results"]} for origin in ORIGINS}
    summary = {}
    for k,book in books.items():
        arrivals = {seed for seed, row in book.items() if row["end"]["status"]=="boss_entrance"}
        summary[k] = {"assigned":len(assigned), "recorded":len(book),"status":Counter(r["end"]["status"] for r in book.values()),
                      "natural_boss_arrivals":len(arrivals),"by_boss":Counter(book[s]["end"]["encounter"] for s in arrivals),
                      "independent_at_source_production":sum(bool(r["cold_verified"]) for r in book.values())}
        if k=="JB":
            summary[k]["full_act_rust_clears"] = sum(r["act1_status"]=="Boss1Clear" for r in book.values())
            summary[k]["full_act_rust_deaths"] = sum(r["act1_status"]=="Death" for r in book.values())
            independent = {r["seed"]:"boss1_clear" if r["jb"]["win"] else "death"
                           for r in rows if r["origin"]=="JB" and r["jb"] is not None}
            reserve = OUT/"jb-reserve-native-proofs.json"
            if reserve.is_file():
                for rec in read(reserve)["results"]:
                    status = rec["status"]
                    if status in {"native_win","native_death","verified_source_death"}:
                        independent[rec["seed"]] = "boss1_clear" if status=="native_win" else "death"
            complete = Counter(independent.values())
            complete["unresolved"] = len(assigned)-len(independent)
            summary[k]["independent_full_act"] = complete
        else:
            terminal = [r["sn"] for r in rows if r["origin"]=="SN" and r["sn"] is not None]
            summary[k]["verified_selected_boss_wins"] = sum(q["win"] for q in terminal)
            summary[k]["verified_selected_boss_deaths"] = sum(not q["win"] for q in terminal)
            summary[k]["unresolved_full_act"] = len(assigned) - len(terminal) - sum(r["cold_verified"] and r["end"]["status"]=="death" for r in book.values())
    reach = Counter()
    for seed in assigned:
        states = [books[o].get(seed,{}).get("end",{}).get("status") for o in ORIGINS]
        if None in states or any(s not in {"boss_entrance","death"} for s in states):
            reach["unresolved"] += 1
        else:
            reach["/".join("arrive" if s=="boss_entrance" else "death" for s in states)] += 1
    full = OUT/"full-sn-status.json"
    if full.is_file():
        counts = Counter(r["status"] for r in read(full)["results"])
        summary["SN"]["independent_full_act"] = {k:counts[k] for k in ("boss1_clear","death","unresolved")}
        summary["SN"]["unresolved_full_act"] = counts["unresolved"]
    return {"origins":summary,"common_reach_cells_jb_then_sn":reach}


def resource_vector(record):
    inv, m = record["inventory"], record["metrics"]
    return {"entry_hp":inv["hp"],"max_hp":inv["max_hp"],"gold":inv["gold"],
            "deck_size":len(inv["deck"]),"upgraded_cards":sum(level>0 for _,level in inv["deck"]),
            "relic_count":len(inv["relics"]),"potion_count":len(inv["potions"]),
            **{key:m.get(key,0) for key in ROOM_METRICS}}


def construction(rows):
    dirs = {orig:OUT/f"construction-{orig.lower()}-formal.json" for orig in ORIGINS}
    if not all(p.is_file() for p in dirs.values()):
        return {}
    books = {orig:{r["seed"]:r for r in read(path)["results"] if r["status"]=="boss_entrance" and r["inventory"]}
             for orig,path in dirs.items()}
    pairs = sorted(set(books["JB"]) & set(books["SN"]))
    verified = defaultdict(set)
    for row in rows:
        if row["paired"]:
            verified[row["seed"]].add(row["origin"])

    def show(groups):
        if not groups or not groups["JB"] or not groups["SN"]:
            return {"worlds":0}
        nums = {o:[resource_vector(r) for r in seq] for o,seq in groups.items()}
        out = {"worlds":len(nums["JB"]), "means":{o:{k:mean(x[k] for x in values) for k in values[0]} for o,values in nums.items()},
               "mean_difference_sn_minus_jb":{k:mean(b[k]-a[k] for a,b in zip(nums["JB"],nums["SN"],strict=True)) for k in nums["JB"][0]}}
        composition = {}
        for label in ("deck","relics","potions"):
            cnt = {}
            for orig, seq in groups.items():
                cnt[orig] = Counter(name for row in seq for name in
                                    ([k for k,_ in row["inventory"][label]] if label=="deck" else row["inventory"][label]))
            composition[label] = {"counts":cnt,
                                  "sn_minus_jb_per_world":{k:(cnt["SN"][k]-cnt["JB"][k])/out["worlds"] for k in sorted(cnt["JB"].keys() | cnt["SN"].keys())}}
        out["composition"] = composition
        return out

    qualified = [seed for seed in pairs if books["SN"][seed]["source_certified"]]
    same_boss_paired = {seed for seed in qualified if books["JB"][seed]["encounter"]==books["SN"][seed]["encounter"]
                        and verified[seed]==set(ORIGINS)}
    return {"common_natural_arrivals":show({o:[b[s] for s in qualified] for o,b in books.items()}),
            "both_boss_pairs_verified":show({o:[b[s] for s in sorted(same_boss_paired)] for o,b in books.items()}),
            "common_sources":qualified,"both_verified_sources":sorted(same_boss_paired),
            "separate_unpaired":{o:len(b) for o,b in books.items()}}


def costs_and_failures(rows):
    costs = {}
    failures = {}
    for origin in ORIGINS:
        subset = [r for r in rows if r["origin"]==origin]
        modes = defaultdict(list)
        misses = Counter()
        collected = []
        for r in subset:
            q = r["receipt"]
            attempts = (q.get("result") or {}).get("attempts",{})
            if r["paired"]:
                for mode,obj in attempts.items():
                    modes[mode].append(obj)
                if q.get("jb_takeover"):
                    collected.append(read(checked(q["jb_takeover"])[0]))
            else:
                if q.get("failure"):
                    misses["Rust continuation: "+q["failure"]] += 1
                elif not r["attempted"]:
                    misses["not attempted or interrupted"] += 1
                else:
                    flagged = False
                    for mode,obj in attempts.items():
                        if obj["status"] not in TERMINAL:
                            misses[mode+": "+obj["status"]] += 1
                            flagged = True
                    if not flagged:
                        misses["root or independent action proof mismatch"] += 1
        mode_values = {}
        for mode, runs in modes.items():
            times = [record.get("timing",{}) for record in runs]
            menu_seconds = sum(t.get("sn_infer_s",0) for t in times)
            menu_calls = sum(t.get("sn_infer_calls",0) for t in times)
            mode_values[mode] = {"n":len(runs),"mean_wall_s":mean(r["wall_s"] for r in runs),
                "mean_original_combat_action_s":mean(t.get("combat_execute_s",0) for t in times),
                "mean_restoration_s":mean(t.get("restoration_s",0) for t in times),
                "infer_s":menu_seconds,"infer_calls":menu_calls,
                "mean_infer_ms":1000*menu_seconds/menu_calls if menu_calls else None}
        costs[origin] = {"modes":mode_values,
                         "jb_native_continuation": {"n":len(collected),"mean_s":optional_mean([r["wall_s"] for r in collected]),
                            "mean_search_generation_s":optional_mean([r["search_prep_ns"]/1e9 for r in collected])}}
        failures[origin] = misses
    return costs, failures


def stats():
    panel = read(OUT/"panel.json")
    rows = main_pairs(panel)
    rng = np.random.default_rng(162114)
    source = source_stats(panel, rows)
    pair = paired_groups(rows,rng)
    groups = interaction(rows,rng)
    growth = construction(rows)
    costs, failure_categories = costs_and_failures(rows)
    review, failure = [], []
    for row in rows:
        if not row["paired"]:
            failure.append(row)
            continue
        a,b = row["jb"],row["sn"]
        tags = []
        if a["win"]!=b["win"]:
            tags.append(outcome_cell(a,b))
        if a["win"] and b["win"] and abs(a["hp"]-b["hp"])>=10:
            tags.append("common_win_hp_gap_ge_10")
        if abs(a["potions"]-b["potions"])>=1:
            tags.append("potion_gap_ge_1")
        if abs(a["rounds"]-b["rounds"])>=3:
            tags.append("rounds_gap_ge_3")
        if tags:
            review.append({**row,"tags":tags})
    stages = [read(path) for path in sorted(OUT.glob("pair-formal-*.json"))]
    end = {"source":source,"origin_arms":pair,"interaction":groups,"construction":growth,
           "pair_wall_s":stages[-1]["completed_s"] if stages else None,
           "cost":costs,"failure_categories":failure_categories,
           "resampling":{"seed":162114,"replicates":20000,"strata":BOSSES,"unit":"paired source world"},
           "verified":sum(row["paired"] for row in rows),"attempted":sum(row["attempted"] for row in rows),
           "assigned":len(rows),"review_counts":Counter(tag for r in review for tag in r["tags"])}
    save(OUT/"statistics.json",end)
    save(OUT/"outcome-index.json",[{k:v for k,v in row.items() if k!="receipt"} for row in rows])
    save(OUT/"unverified.json",failure)
    save(OUT/"review-index.json",review)
    print("pairing",end["verified"],end["attempted"],end["assigned"],"interaction",groups["worlds"])
    for origin,x in pair.items():
        print(origin,x["equal_boss"])


if __name__ == "__main__":
    stats()

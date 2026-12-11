"""Summarize matched workloads, paired ancestor CPU estimates and QPC intervals."""
from bisect import bisect_left
from collections import Counter, defaultdict
from itertools import pairwise
import json
from random import Random
from runpy import run_path
from statistics import mean, median

from tp6_config import HERE, ROOT, open_pin, read, save
from tp6_production import compare
from summarize import load_rows


NS = 10**9
ROLES = ("collector_cpu_cycles", "host_cpu_cycles", "verifier_cpu_cycles")
STAMP = ("request_ready", "queued", "send_start", "host_received", "host_taken",
         "score_start", "score_end", "reply_start", "reply_received", "resume_queued", "resumed")
SPAN = ("hand_off", "to_dispatcher", "request_wire_read", "host_reader_queue", "public_decode",
        "host_service", "reply_encode", "reply_wire_read", "to_ready_queue", "to_executor")
MATCHED = (("production-p-first", "production-x-first"), ("production-p-last", "production-x-last"),
           ("capacity-p", "capacity-x"), ("retest-p", "retest-x"), ("holdout-p", "holdout-x"))


def minimum_window(rows, start, end, seconds):
    stamps = sorted(row["end"] for row in rows)
    width = seconds * NS
    if end-start < width:
        return None
    starts = [start, end-width, *(stamp+1 for stamp in stamps if start <= stamp < end-width)]
    return min((bisect_left(stamps, t+width)-bisect_left(stamps, t))/seconds for t in starts)


def detail(folder, measure):
    result = measure(folder)
    rows = load_rows(folder)[0]
    n = len(rows)
    phase = result["phases"][0]
    counters = Counter()
    per_room = defaultdict(Counter)
    score = defaultdict(Counter)
    maxima = Counter()
    for row in rows:
        scope = per_room[f'{row["act"]}/{row["tier"]}']
        scope.update(cases=1, short=row["short"], roots=row["o96_roots"], o96_wall_ns=row["o96_ns"])
        for role in ROLES:
            scope[role] += row[role][0]
        profile = row.get("o96_profile", {})
        scope.update(profile)
        counters.update(profile)
        for key in ("tp6_max_payload", "tp6_max_entries", "tp6_condition_peak_worlds"):
            maxima[key] = max(maxima[key], profile.get(key, 0))
        for model, costs in row.get("score_profile", {}).items():
            score[model].update(costs)
    result.update(cases=n, profiles=dict(counters), memory_maxima=dict(maxima),
                  per_room=dict(per_room), score_profile=dict(score),
                  exact_minimum_120s=minimum_window(rows, phase["start"], phase["end"], 120),
                  role_cpu_ms={role: sum(row[role][0] for row in rows)/n/1e6 for role in ROLES},
                  steady_windows=result["rolling"]["quantiles"])
    return result


def paired_cpu(left, right, by_id):
    pairs = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    for a, b in zip(sorted(left, key=lambda row: row["id"]), sorted(right, key=lambda row: row["id"]), strict=True):
        assert a["id"] == b["id"] and a["digest"] == b["digest"]
        ancestor = by_id[a["id"]]["menu"]["seed"]
        for population in ("all", f'{a["act"]}/{a["tier"]}'):
            for role in (*ROLES, "total_roles"):
                x = a[role][0] if role != "total_roles" else sum(a[k][0] for k in ROLES)
                y = b[role][0] if role != "total_roles" else sum(b[k][0] for k in ROLES)
                cluster = pairs[population, role][ancestor]
                cluster[0] += x
                cluster[1] += y
                cluster[2] += 1
    random = Random(623045)
    estimates = defaultdict(dict)
    for (population, role), ancestors in pairs.items():
        clusters = list(ancestors.values())
        original, new, count = map(sum, zip(*clusters, strict=True))
        differences = []
        for _ in range(2000):
            drawn = random.choices(clusters, k=len(clusters))
            delta = sum(y-x for x, y, _ in drawn)
            differences.append(delta / sum(size for _, _, size in drawn) / 1e6)
        differences.sort()
        estimates[population][role] = dict(cases=count, ancestors=len(clusters), original_ms=original/count/1e6,
             candidate_ms=new/count/1e6, reduction_fraction=1-new/original, delta_ms=(new-original)/count/1e6,
             interval_ms=[differences[49], differences[1949]])
    return estimates


def lifecycle(folder):
    totals = defaultdict(lambda: defaultdict(list))
    battles = 0
    for path in sorted(folder.glob("tp6-lifecycle-*.jsonl")):
        with path.open(encoding="utf8") as stream:
            read_warm = next(stream)
            assert read_warm.endswith("\n")
            for line in stream:
                battle = json.loads(line)
                battles += 1
                scale = 1_000 / battle["qpc_hz"]
                for request in battle["requests"]:
                    scope = totals[request["type"]]
                    scope["bytes"].append(request["bytes"])
                    ticks = [request[key] for key in STAMP]
                    assert 0 < ticks[0] and ticks == sorted(ticks)
                    for name, (left, right) in zip(SPAN, pairwise(ticks), strict=True):
                        scope[name].append((right-left)*scale)
                    scope["round_trip"].append((ticks[-1]-ticks[0])*scale)
    assert battles == read(folder/"result.json")["completed"]
    return dict(battles=battles, types={typ: dict(count=len(v["round_trip"]),
        mean={stage: mean(values) for stage, values in v.items()}, median_ms=median(v["round_trip"]),
        p95_ms=sorted(v["round_trip"])[(95*len(v["round_trip"])-1)//100]) for typ, v in sorted(totals.items())})


def main():
    meter = run_path(str(HERE.with_name("throughput-4")/"metrics.py"))["one"]
    metrics = {folder.name: detail(folder, meter) for folder in sorted(ROOT.iterdir())
               if (folder/"result.json").is_file() and (folder/"resources.json").is_file()}
    save(ROOT/"metrics.json", metrics)
    comparisons = {}
    rosters = {}

    def ancestor_roster(name):
        if name not in metrics:
            return {}
        panel = open_pin(metrics[name]["panel_pin"])
        if panel not in rosters:
            data = read(panel)
            cases = data["cases"] if "cases" in data else [battle for group in data["menus"] for battle in group["group"]]
            rosters[panel] = {x["id"]: x for x in cases}
        return rosters[panel]

    for left, right in MATCHED:
        if left not in metrics or right not in metrics:
            continue
        compare(left, right)
        a, b = metrics[left], metrics[right]
        by_id = ancestor_roster(left)
        p, x = a["phases"][0], b["phases"][0]
        assert p["stages"]["short"] == x["stages"]["short"] and p["stages"]["o96_roots"] == x["stages"]["o96_roots"]
        comparisons[right] = dict(reference=left, matched=p["complete"], warm_ratio=x["rate"]/p["rate"],
             job_ratio=b["job_rate"]/a["job_rate"], job_cpu_ratio=x["cpu_per_battle"]/p["cpu_per_battle"],
             paired_cpu=paired_cpu(load_rows(ROOT/left)[0], load_rows(ROOT/right)[0], by_id),
             ancestors=sorted({by_id[i]["menu"]["seed"] for i in a["included_case_ids"]}))
    if all(name in comparisons for name in ("production-x-first", "production-x-last", "capacity-x")):
        p, q2, c = [set(comparisons[name]["ancestors"]) for name in ("production-x-first", "production-x-last", "capacity-x")]
        assert p == q2 and p.isdisjoint(c), (p & c)
    if "retest-x" in comparisons:
        assert comparisons["retest-x"]["ancestors"] == comparisons["capacity-x"]["ancestors"]
    ancestors = {}
    for name in ("p-profile", "holdout-p", "production-p-first", "capacity-p"):
        by_id = ancestor_roster(name)
        if by_id:
            seen = {by_id[i]["menu"]["seed"] for i in metrics[name]["included_case_ids"]}
            assert all(seen.isdisjoint(other) for other in ancestors.values()), name
            ancestors[name] = sorted(seen)
    save(ROOT/"panel-ancestry.json", ancestors)
    save(ROOT/"comparisons.json", comparisons)
    save(ROOT/"lifecycle-summary.json", {name: lifecycle(ROOT/name) for name in metrics if name.startswith("lifecycle-")})
    for name, data in metrics.items():
        phase = data["phases"][0]
        print(name, data["cases"], round(phase["rate"], 2), round(data["job_rate"], 2),
              round(phase["cpu_per_battle"], 4), data["exact_minimum_120s"], data["ac_states"], flush=True)


if __name__ == "__main__":
    main()

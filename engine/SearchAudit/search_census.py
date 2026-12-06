"""Census of verified development trajectories and prospective root selection."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
from time import perf_counter, time
import traceback

from search_study import BASELINE, HARD, LEARN, OUT, RAW, cutoff, open_pin, pin, pinned, read, save
from runtime_audit import PANELS, Runtimes, digest, identity, physical_id, specs
from guard import cpu

ROOMS = ("Elite", "Boss")
GROUPS = ("no_reference_with_candidates", "immediate_active", "later_barrier", "few_candidates")
LIMIT = 96


def sources():
    for panel, (filename, names) in specs().items():
        rows = read(HARD / filename)["panels"]
        archived = read(LEARN / f"dev-{panel}-J-B-2048-O96.json")
        keys = {physical_id(x["job"]): x for name in names for x in rows[name]}
        for reference in archived["files"]:
            rec = read(pinned(reference))["records"]
            for actual in rec:
                obj = keys.pop(f"{actual['seed']}:{actual['offset']}")
                assert actual["verified"]
                yield panel, obj, actual
        assert not keys


def one(runtime, panel, entry, historic):
    job = entry["job"]
    w, menu, timing = runtime.run(job)
    if len(w["settled"]) != 1:
        raise ValueError(w["status"])
    f, = w["settled"]
    for k in ("entry", "hp", "win", "potions", "after"):
        assert f[k] == historic[k], k
    assert (f["actions"], f["cs"], w["status"]) == (historic["steps"], historic["C"], historic["status"])
    assert digest([(choice, values) for _, choice, values in menu]) == historic["scores"]
    logs = w["search_log"]
    assert len(logs) == historic["menus"]["all_menus"] and sum(m["count"] for m in logs) == historic["menus"]["all_candidates"]
    rows = []
    for m in logs:
        stats, count = m["stats"], m["count"]
        assert sum(stats["stops"].values()) == stats["attempts"]
        assert stats["chance"] == sum("event" in p for p in m["prefixes"])
        assert stats["unknown_draw"] == stats["stops"].get("unknown_draw", 0)
        assert count == stats["stops"].get("C", 0) + stats["stops"].get("terminal", 0) - stats["duplicates"]
        step = m["step"]
        actor = m["actor"]
        real = f["actions"][step][1]
        if "chosen" in m:
            path = m["options"][m["chosen"]]["actions"]
            assert [a[1] for a in f["actions"][step:step+len(path)]] == path
            why = "chosen"
        else:
            assert actor == real
            why = "no_reference" if not m["has_reference"] else "singleton_or_empty"
        records = [p for p in m["prefixes"] if "event" in p]
        barriers = Counter(f"{p['event']}/{p['binding']['kind']}/{'later' if p['prefix'] else 'immediate'}" for p in records)
        reference = next((p for p in records if p["reference"]), None)
        active = any(not p["prefix"] and p["binding"]["kind"] == "card" for p in records)
        later = any(p["prefix"] for p in records)
        rows.append(dict(step=step, turn=m["turn"], legal=m["legal"], count=count,
                         stats=stats, has_reference=m["has_reference"], choice=m.get("chosen"), actor=actor,
                         baseline_binding=m["baseline_binding"], actual=f["actions"][step], fallback=why,
                         pending=m["pending_root"], barriers=barriers, reference_barrier=reference,
                         immediate_active=active, later_barrier=later,
                         generation_ns=m["generation_ns"], menu_digest=digest(m["options"]),
                         score_digest=digest(m.get("scores"))))
    return dict(panel=panel, job=job, actions=historic["actions"], score_identity=historic["scores"],
                native_steps=len(f["actions"]), timing=timing, rows=rows)


def rank(*args):
    return hashlib.blake2b(repr(args).encode(), person=b"REP13SEARCH0", digest_size=16).digest()


def root(fight, row, panel, reason):
    job = fight["job"]
    step = row["step"]
    prefix = job["prefix"] + fight["actions"][:step]
    return dict(id=f"{phy(fight)}:{step}", panel=panel, stratum=reason, job=dict(job, prefix=prefix),
                entry_size=len(job["prefix"]), source_panel=fight["panel"], census=row,
                tape=fight["actions"][step:])


def phy(fight):
    return physical_id(fight["job"])


def select(fights):
    # Stable hash order over natural queries, at most one representative query per battle.
    hard = [f for f in fights if f["panel"] == "Hard" and f.get("rows")]
    rep = defaultdict(list)
    targeted = defaultdict(list)
    used = set()
    for room in ROOMS:
        items = [f for f in hard if f["job"]["room"] == room]
        items.sort(key=lambda f: rank("entrance", phy(f)))
        for f in items[:96]:
            r = min(f["rows"], key=lambda q: rank("query", phy(f), q["step"]))
            out = root(f, r, "representative", "hash_query")
            rep[room].append(out)
            used.add(out["id"])
        possible = [(f,r) for f in items[96:] for r in f["rows"]]
        for group in GROUPS:
            for f, r in sorted(possible, key=lambda pair: rank(group, phy(pair[0]), pair[1]["step"])):
                include = {
                    "no_reference_with_candidates": not r["has_reference"] and r["count"] >= 2,
                    "immediate_active": r["immediate_active"],
                    "later_barrier": r["later_barrier"] and r["reference_barrier"] is not None,
                    "few_candidates": r["count"] < 2,
                }[group]
                if not include:
                    continue
                out = root(f, r, "targeted", group)
                if out["id"] in used or any(phy(f) == v["id"].rsplit(":",1)[0] for v in targeted[room]):
                    continue
                targeted[room].append(out)
                used.add(out["id"])
                if sum(z["stratum"] == group for z in targeted[room]) == 8:
                    break
    # 24 prospective pilot roots: 8 per representative room and one of each directed stratum per room.
    pilot = [z for room in ROOMS for z in rep[room][:8]]
    pilot += [next(z for z in targeted[room] if z["stratum"] == group)
              for group in GROUPS for room in ROOMS if any(z["stratum"] == group for z in targeted[room])]
    pilot_ids = {z["id"] for z in pilot}
    remainder = []
    for i in range(96):
        remainder.extend(r[i] for r in rep.values() if i < len(r) and r[i]["id"] not in pilot_ids)
        if i < 32:
            # Round robin through diagnostic groups so all retain independent replication.
            for room in ROOMS:
                group = GROUPS[i % len(GROUPS)]
                subset = [z for z in targeted[room] if z["stratum"] == group and z["id"] not in pilot_ids]
                if i // len(GROUPS) < len(subset):
                    remainder.append(subset[i//len(GROUPS)])
    assert len(pilot + remainder) == len(used)
    return pilot, remainder


def counters(fights):
    result = defaultdict(Counter)
    for f in fights:
        if "failure" in f:
            result[f["panel"]]["battle_error"] += 1
            continue
        panel, j = f["panel"], f["job"]
        room = j["room"] if j["room"] in ROOMS else "Ordinary"
        labels = [panel, f"{panel}/{room}", f"{panel}/enc/{j['enc']}"]
        for label in labels:
            result[label]["battles"] += 1
        for r in f["rows"]:
            st, ref = r["stats"], r["reference_barrier"]
            metrics = Counter(menus=1, transitions=st["steps"], cap=int(st["steps"] == LIMIT),
                              budget_frontier_menus=int(st["budget_frontiers"] > 0),
                              complete_after_native_dedup=r["count"], native_duplicates=st["duplicates"],
                              complete_before_native_dedup=r["count"]+st["duplicates"],
                              uncertain_kept=st["uncertain_kept"], no_reference=int(not r["has_reference"]),
                              score_only=int(not r["has_reference"] and r["count"] >= 2),
                              no_reference_with_one=int(not r["has_reference"] and r["count"] == 1),
                              zero_candidates=int(r["count"] == 0), actor_fallback=int(r["fallback"]!="chosen"),
                              pending_root=int(r["pending"]), pending_visits=st["pending_visits"],
                              frontier_pending=st["frontier_pending"], attempts=st["attempts"],
                              budget_frontiers=st["budget_frontiers"], invalid=st["invalid"],
                              menus_any_rng=int(bool(r["barriers"])), generation_ns=r["generation_ns"])
            metrics["deploy/"+r["fallback"]] += 1
            metrics["reference_stop/"+st["reference_stop"]] += 1
            if ref:
                metrics["reference_barrier/"+ref["event"]+"/"+ref["binding"]["kind"]] += 1
            for kind,n in r["barriers"].items():
                metrics["branch_barrier/"+kind] += n
                metrics["menu_barrier/"+kind] += 1
            for kind,n in st["stops"].items():
                metrics["branch_stop/"+kind] += n
            for label in labels + [f"{c}/turn/{r['turn']}" for c in labels]:
                result[label].update(metrics)
    return result


def run(lanes, smoke):
    now, used = perf_counter(), cpu()
    runtime = Runtimes()
    items = list(sources())
    if smoke:
        items = [next(x for x in items if x[0] == panel and x[1]["job"]["room"] == room)
                 for panel, room in (("Hard","Elite"),("Hard","Boss"),("Natural","Weak"))]
    blocks = [(i//12, items[i:i+12]) for i in range(0,len(items),12)]
    directory = RAW / ("census-smoke" if smoke else "census")
    def block(b):
        i, records = b
        path = directory / f"{i:04}.json.gz"
        if path.is_file():
            return read(path), pin(path)
        out = []
        for panel, entry, old in records:
            if time()+12 >= cutoff():
                break
            try:
                out.append(one(runtime,panel,entry,old))
            except Exception:
                out.append(dict(panel=panel,job=entry["job"],failure=traceback.format_exc()))
                runtime.reset()
        if len(out) != len(records):
            return out, None
        save(path,out)
        return out,pin(path)
    census, refs = [], []
    try:
        with ThreadPoolExecutor(lanes) as pool:
            for first in range(0,len(blocks),2*lanes):
                for res in as_completed([pool.submit(block,x) for x in blocks[first:first+2*lanes]]):
                    rows, ref = res.result()
                    census.extend(rows)
                    if ref: refs.append(ref)
                if time()+12 >= cutoff(): break
    finally:
        runtime.close()
    result = dict(allocated=len(items), returned=len(census), failed=sum("failure" in x for x in census),
                  wall=perf_counter()-now,cpu=cpu()-used, files=sorted(refs,key=lambda x:x["path"]),
                  coverage=counters(census), identity=runtime.identity)
    save(OUT/("census-smoke.json" if smoke else "census.json"),result)
    print("census",result["returned"],"failures",result["failed"],"wall",result["wall"],flush=True)
    if smoke:
        assert result["failed"] == 0, [x.get("failure") for x in census]
    else:
        pilot, rest = select(census)
        save(OUT/"roots.json",dict(identity=BASELINE,rule="stable BLAKE2b entrance/query order, no terminal labels used; one root per battle within each panel/room",
                                  pilot=pilot, remainder=rest, targets=dict(representative=192,targeted=64)))
        print("fixed roots",len(pilot),len(rest),flush=True)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--lanes", type=int, default=12)
    parser.add_argument("--smoke", action="store_true")
    args=parser.parse_args()
    run(args.lanes,args.smoke)

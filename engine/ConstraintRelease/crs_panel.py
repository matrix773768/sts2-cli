"""Paired battle panels with independent full-tape proof and physical cost accounting."""

import itertools
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from contract import ASSET, HERE, OUT, RAW, RESERVE, bindings, check_worlds, read, write
from crs_runtime import Policy, endpoint_signature, menu_data, verify_battles

_paths = list(sys.path)
sys.path.insert(0, str(HERE.parent / "CombatValue"))
from statistics_value import clustered
sys.path[:] = _paths
sys.path.insert(1, str(HERE.parents[1] / "tools"))
from training_manager import windows as win
from ctypes import byref, sizeof


def cpu_seconds():
    data = win.JobAccounting()
    win.checked(win.query_job(None, 1, byref(data), sizeof(data), None))
    return sum(data.times[:2]) / 10_000_000


def panel(stage, entries, configs, keep_detail=False):
    assert entries and time.time() < RESERVE
    check_worlds([q for q, _ in entries])
    sc = Policy()
    sc.policy("K")
    paths = []
    for label, arm, cap in configs:
        directory = RAW / stage / label
        if time.time() >= RESERVE:
            break

        engine = (read(OUT/'build.json')['executable'] if arm in ('J','R') else sc.open_curve_pin if arm=='O'
                  else sc.contract['frozen']['open' if arm=='A' else 'k_engine'])
        identity=dict(arm=arm,cap=cap,engine=engine['sha256'])

        def batch(unit):
            chunk, batch = unit
            path = directory / f"{chunk:04}.json.gz"
            if path.exists():
                data=read(path)
                assert data['policy']==identity,path
                return data
            jobs = [dict(q, detail=keep_detail) for q, _ in batch]
            if time.time() >= RESERVE - 10:
                raise RuntimeError("No time left for a new battle shard")
            try:
                start = time.perf_counter()
                results, clock, views = sc.run_arm(arm, jobs, cap, keep_detail)
                simulated = time.perf_counter() - start
                start = time.perf_counter()
                verify_battles(jobs, results)
                verified = time.perf_counter() - start
            except Exception as error:
                write(OUT / f"{stage}-{label}-{chunk}-failure.json", dict(error=repr(error), jobs=jobs))
                raise
            rows = []
            for (q, baseline), w in zip(batch, results, strict=True):
                fight, = w["settled"]
                assert (fight["entry"], fight["enc"]) == (baseline["entry"], q["enc"])
                totals, menus = menu_data(w, compact=True)
                states = set()
                for log in w["search_log"]:
                    candidates = log["options"]
                    projected = {endpoint_signature(c["end"]) for c in candidates if not c["end"].get("terminal")}
                    states.update((log["turn"], key) for key in projected)
                    totals.update(projected_C_per_query=len(projected), candidate_C_routes=sum(not c["end"].get("terminal") for c in candidates),
                                  deployable_routes=len(candidates) if "chosen" in log else 0,
                                  choice_blocked_by_reference=int(len(candidates)>=2 and not log.get("has_reference")),
                                  eligible_queries=int("chosen" in log))
                    if arm in ("J", "R"):
                        assert "actual_reveal" not in log and "committed_replan" not in log, q["seed"]
                        assert log["stats"]["actor_forwards"]==1 and log["stats"]["steps"]<=cap
                        assert all(log["stats"].get(stat,0)<=log["limits"][key] for stat,key in
                                   (("logic_nodes","logical"),("hypotheses_generated","generated"),("hypotheses_attempted","attempted")))
                        totals.update({"exit_"+k:n for k,n in log["exits"].items()})
                totals["projected_C_per_turn"] += len(states)
                rows.append(dict(world=q["seed"], offset=len(q["prefix"]), floor=q["floor"], room=q["room"],enc=q["enc"],
                                 entry=fight["entry"], hp=fight["hp"], win=fight["win"], drinks=fight["potions"],
                                 actions=[x[1] for x in fight["actions"]], C=[x[0] for x in fight["cs"]],
                                 ending=fight["after"], cost=dict(totals), menus=menus if keep_detail else None,
                                 replay=q["prefix"] if keep_detail else None,states=w["rows"] if keep_detail else None,
                                 full_search=w["search_log"] if keep_detail else None))
            ledger = dict(rows=rows, execution=simulated, audit=verified, clock=clock, all_native=True,
                          actor_outputs=views if keep_detail else None, policy=identity)
            write(path, ledger)
            return ledger

        units = [(i // 6, entries[i:i+6]) for i in range(0,len(entries),6)]
        earlier=sum((directory / f"{i:04}.json.gz").is_file() for i,_ in units)
        cpu0 = cpu_seconds()
        time0 = time.perf_counter()
        with ThreadPoolExecutor(min(16,len(units))) as workers:
            blocks = list(workers.map(batch,units))
        rows = [r for block in blocks for r in block["rows"]]
        assert [(r["world"],r["offset"]) for r in rows] == [(q["seed"],len(q["prefix"])) for q,_ in entries]
        artifact = RAW / stage / f"{label}-index.json"
        write(artifact, dict(rows=len(rows), blocks=[bindings(directory / f"{i:04}.json.gz") for i,_ in units],
                             policy=identity, all_native=True))
        measurement = dict(cpu=cpu_seconds()-cpu0, wall=time.perf_counter()-time0,
                           simulation_worker_s=sum(b["execution"] for b in blocks), audit_worker_s=sum(b["audit"] for b in blocks),
                           prior_shards=earlier, workload=dict(sum((Counter(b["clock"]) for b in blocks),Counter())))
        paths.append((label, rows, measurement, bindings(artifact)))
        write(OUT / (stage + ".json"), summarize(paths))
        print(stage,label,len(rows),mean(r["hp"] for r in rows),measurement["wall"],flush=True)


def summarize(data):
    arms = {}
    keys = [(r["world"],r["offset"]) for r in data[0][1]]
    worlds = [w for w,_ in keys]
    for label,rows,cost,artifact in data:
        total = sum((Counter(r["cost"]) for r in rows),Counter())
        n = len(rows)
        groups = {"all":rows}
        for room in ("ordinary","Elite","Boss"):
            groups[room] = [r for r in rows if (r["room"] if r["room"] in ("Elite","Boss") else "ordinary")==room]
        health = {k:dict(hp=mean(x["hp"] for x in v), battles=len(v), death=sum(not x["win"] for x in v),
                         net_loss=mean(x["entry"]-x["hp"] for x in v), potions=mean(x["drinks"] for x in v))
                  for k,v in groups.items() if v}
        arms[label] = dict(groups=health, costs=cost, workload=dict(total), artifact=artifact,
                           transitions_per_battle=total["steps"]/n, C_per_100=100*total["projected_C_per_turn"]/max(total["steps"],1),
                           deployable_routes_per_100=100*total["deployable_routes"]/max(total["steps"],1))
    pairs = {}
    for (left,a,*_),(right,b,*_) in itertools.combinations(data,2):
        assert keys == [(r["world"],r["offset"]) for r in b]
        groups = {"all":list(range(len(a)))}
        for room in ("ordinary","Elite","Boss"):
            groups[room] = [i for i,r in enumerate(a) if (r["room"] if r["room"] in ("Elite","Boss") else "ordinary")==room]
        pairs[right+"-"+left] = {
            name:dict(hp=clustered([worlds[i] for i in ids],[b[i]["hp"]-a[i]["hp"] for i in ids]),
                      win=clustered([worlds[i] for i in ids],[int(b[i]["win"])-int(a[i]["win"]) for i in ids]),
                      rescues=sum(b[i]["win"] and not a[i]["win"] for i in ids),
                      new_deaths=sum(a[i]["win"] and not b[i]["win"] for i in ids))
            for name,ids in groups.items() if ids}
    return dict(worlds=len(set(worlds)),battles=len(keys),arms=arms,pairs=pairs, all_native=True)

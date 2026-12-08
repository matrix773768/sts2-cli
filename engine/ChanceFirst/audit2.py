"""Replay the source census and verify archived evidence identities and drained jobs."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from time import perf_counter, time

import numpy as np

from paths2 import ASSET, CLOCK, DOMAINS, HERE, OUT, PREVIOUS, RAW, REPO, cutoff, open_pin, pin, read, save, sha
from chance_archive import references, verify
from chance_analyze import clustered
from chance_design import room
from chance_runtime import p as policies
from guard import win
from runtime_audit import identity
from sources2 import is_c, mechanism, phase, verify_domains
from protocol2 import make_keys


def natural_census():
    source, = OUT.glob("source-census-*.json.gz")
    plan = read(source)
    population, action_counts = defaultdict(Counter), defaultdict(Counter)
    available, repeated = defaultdict(Counter), defaultdict(Counter)
    for ref in plan["sources"]:
        d = read(open_pin(ref))
        if "error" in d:
            continue
        for battle in d["fights"]:
            area = room(battle["job"])
            for r in battle["rows"]:
                for scope in ("all",area):
                    population[scope]["queries"] += 1
                    population[scope]["C"] += is_c(r)
                    if is_c(r):
                        action_counts[scope][r["legal"]] += 1
                        available[scope][mechanism(r)] += 1
                        repeated[scope][phase(r)] += 1
            for scope in ("all",area):
                population[scope]["battles"] += 1
                population[scope]["all_physical_actions"] += len(battle["actions"])
    estimates = {}
    for scope in ("all", "Ordinary", "Elite", "Boss"):
        roots = [r for r in plan["roots"] if scope=="all" or room(r["job"])==scope]
        estimates[scope] = dict(empty=clustered([(r["job"]["seed"],is_c(r["census"])) for r in roots]),
             multi=clustered([(r["job"]["seed"],is_c(r["census"]) and r["census"]["legal"]>1) for r in roots]),
             exact_population=population[scope], mechanisms=dict(available[scope]),
             action_histogram=action_counts[scope], phases=repeated[scope])
    save(OUT/"census-analysis.json",dict(frozen_sample=len(plan["roots"]),source_worlds=len(plan["sources"]),
          source=sha(source),failed=len(plan["errors"]),scopes=estimates))


def isolation():
    contract = verify_domains()
    previous = {}
    exact = set()
    old = REPO/"experiments"

    def manifest(rel):
        p = old/rel
        previous[rel] = sha(p)
        return read(p)

    def source_ids(rows):
        return {int(Path(r["path"]).name.split(".")[0]) for r in rows}

    for filename in ("development-plan.json.gz","independent-plan.json.gz","online-plan.json.gz","online-cost.json"):
        past = manifest("m1-rep-18-chance-0/"+filename)
        exact |= source_ids(past.get("sources",[]))
        exact |= {r["job"]["seed"] for field in ("roots","representative","entries") for r in past.get(field,[])}
    exact |= source_ids(manifest("m1-rep-18-chance-1/source-pool.json.gz")["sources"])
    for filename in ("panel.json","natural-panel.json"):
        exact |= {r["job"]["seed"] for rows in manifest("m1-rep-12i-hard/"+filename)["panels"].values() for r in rows}
    jb = manifest("m1-rep-12j-hard-learn/first/train-source-progress.json")
    for first in source_ids(jb["sources"]):
        exact.update(range(first,first+8))
    exact |= set(manifest("m1-rep-17-capacity-1e/first/act1-route-plan.json")["seeds"])
    cache = manifest("m1-rep-12-temp-2b/first/cache-index.json")
    folder = ASSET/"experiment-logs/rep12-temp-2b/first"
    for shard in cache["files"]:
        with np.load(folder/shard["file"],allow_pickle=False) as data:
            exact.update(np.unique(data["meta"][:,2]).tolist())
    for shard in manifest("m1-rep-17-capacity-1e/first/ordinary-freeze.json")["files"]:
        with np.load(open_pin(shard),allow_pickle=False) as data:
            exact.update(np.unique(data["meta"][:,2]).tolist())
    spans = manifest("m1-rep-17-capacity-1/first/source-freeze.json")["spans"]
    for start,count in DOMAINS.values():
        assert all(start+count<=a or start>=a+b for a,b in spans.values())
        assert not exact.intersection(range(start,start+count))

    worlds = {}
    for file in sorted(OUT.glob("source-*.json.gz")):
        d = read(file)
        active = source_ids(d["sources"])
        start,n = DOMAINS[d["stage"]]
        assert all(start<=s<start+n for s in active)
        assert all(active.isdisjoint(c) for c in worlds.values())
        assert all(r["job"]["seed"] in active for key in ("roots","entries") for r in d.get(key,[]))
        if d["stage"] in ("dev","ind"):
            assert len({r["job"]["seed"] for r in d["roots"]}) == len(d["roots"])
        worlds[d["stage"]] = active
    later = OUT/"late-census-3.json.gz"
    if later.exists():
        active = source_ids(read(later)["sources"])
        start,n = DOMAINS["late"]
        assert all(start<=s<start+n for s in active) and all(active.isdisjoint(c) for c in worlds.values())
        worlds["late"] = active
    keys = []
    for stage in ("dev","ind"):
        m = OUT/f"{stage}-menus.json"
        if m.exists():
            keys.extend(k for d in read(m)["frozen"] for stream in d["keys"].values() for k in stream)
    precision = OUT/"precision-all-lock.json"
    if not precision.exists():
        precision = OUT/"precision-lock.json"
    if precision.exists():
        keys.extend(k for r in read(precision)["added_keys"].values() for stream in r.values() for k in stream)
    assert len(keys) == len(set(keys))
    return dict(**contract, audited_exact_old=len(exact), checked_keys=len(keys), earlier_manifests=previous,
                worlds={k:len(s) for k,s in worlds.items()})


def freeze_precision(all_roots=False):
    source, = OUT.glob("source-ind-*.json.gz")
    roots = read(source)["roots"]
    if not all_roots:
        roots = roots[:64]
    lock = dict(stage="ind",source=sha(source),roots=[r["id"] for r in roots],additional_per_fold=16,
                added_keys={r["id"]:{f:make_keys(r,f,32)[16:] for f in ("selection","holdout")} for r in roots})
    if all_roots:
        assert not (OUT/"ind-analysis.json").exists()
        first = read(OUT/"precision-lock.json")
        assert lock["roots"][:len(first["roots"])]==first["roots"]
        assert all(lock["added_keys"][i]==kk for i,kk in first["added_keys"].items())
        lock["original_prefix_lock"] = sha(OUT/"precision-lock.json")
    path = OUT/("precision-all-lock.json" if all_roots else "precision-lock.json")
    if path.exists():
        assert read(path)==lock
    else:
        save(path,lock)


def menus():
    reports = {}
    for stage in ("dev","ind"):
        path = OUT/f"{stage}-menus.json"
        plan = read(path)
        rows = {}
        for r in plan["frozen"]:
            assert len(r["ranked"]) == r["root"]["census"]["legal"]
            assert r["ranked"][0]["id"] == "F"
            rows[r["id"]] = [dict(**a, disposition="core" if j<4 else "extended" if j<r["coverage"] else "omitted",
                                   decision_reason="ranked outside the maximum retained menu" if j>=r["coverage"]
                                   else "retained under the frozen public candidate ordering")
                              for j,a in enumerate(r["ranked"])]
        reports[stage] = dict(input=sha(path),roots=rows)
    save(OUT/"menu-admission.json.gz",reports)


def acceptance():
    data = {}
    for stage,expected in (("dev",128),("ind",256)):
        presentation = read(OUT/f"{stage}-analysis.json")
        status = presentation["coverage"]
        assert status["locked"]==status["complete_reference"]==status["short_loaded"]==expected, stage
        labels = {}
        for kind in ("full","short"):
            records = read(OUT/f"{stage}-{kind}.json")
            assert records["completed"]==expected and not records["errors"] and records["trials"]==records["verified"]
            labels[kind] = records["verified"]
        data[stage] = dict(roots=expected,labels=labels)
    online = read(OUT/"online-gate.json")
    assert read(OUT/"ind-analysis.json")["previously_frozen_gate"]==sha(OUT/"online-gate.json")
    assert bool(online["conditions"]["engineering"])
    if not online["passed"]:
        zero = read(OUT/"zero-intervention.json")
        assert zero["gate"]==sha(OUT/"online-gate.json") and zero["c_search_arms_opened"]==0
        assert not (OUT/"live-live.json").exists()
    data["online_C_opened"] = online["passed"]
    factor = OUT/"factor-live.json"
    if factor.exists():
        r = read(factor)
        data["factor"] = dict(planned=r["planned"],completed=r["completed"],failures=len(r["failures"]))
    precision = OUT/"precision-analysis.json"
    if precision.exists():
        r = read(precision)
        run = read(OUT/"ind-precision.json")
        data["precision"] = dict(planned=r["planned"],complete=r["complete"],labels=run["verified"],
                                 failed_labels=run["trials"]-run["verified"])
    return data


def archive():
    t = perf_counter()
    assert time()<cutoff("absolute")
    local = [p for p in sorted(OUT.iterdir()) if p.is_file() and p.name not in ("archive.json","external-index.json.gz")]
    code = [p for p in sorted(HERE.iterdir()) if p.is_file()]
    docs = [REPO/"docs"/f"m1-rep-18-chance-2-{s}.md" for s in ("contract","results")]
    external = []
    jobs = []
    receipts = []
    for file in sorted((OUT/"jobs").glob("*.json")):
        r = read(file)
        assert r["active_after"] == 0 and win.process_identity(r["pid"]) != r["process_identity"], file
        assert r["deadline"] == cutoff("hard"), file
        fields = ("module","args","pid","deadline","process_identity","exit","forced","deadline_fired",
                  "active_before_drain","active_after","cpu","peak_mb","start","stop")
        log = pin(RAW/r["log"])
        external.append(log)
        receipts.append(file)
        jobs.append(dict(**{k:r[k] for k in fields},log=log,workspace=file.relative_to(REPO).as_posix(),sha256=sha(file)))
    assert not list(RAW.glob("tmp*"))
    for file in local:
        if file.name.endswith((".json",".json.gz")):
            external.extend(references(read(file)))
    external.extend(references(identity()))
    external.extend(references(read(REPO/"experiments/m1-rep-17-capacity-1e/first/act1-route-policy.json")))
    external.extend([pin(policies.native.OUTSIDE/name) for name in ("capacity.bin","capacity.json")])
    external.extend(references(policies.native.PINS["frozen_best"]))
    checked = verify(external)
    for path in sorted(RAW.rglob("*.json.gz")):
        ref = pin(path)
        assert ref["path"] not in checked or checked[ref["path"]]["sha256"] == ref["sha256"]
        checked[ref["path"]] = ref
    for path in sorted(RAW.glob("*.log")):
        ref = pin(path)
        checked.setdefault(ref["path"],ref)
    index = OUT/"external-index.json.gz"
    save(index,sorted(checked.values(),key=lambda r:r["path"]))
    workspace = local+code+docs+[index]+receipts
    status = dict(clock=CLOCK, archived=datetime.now().astimezone().isoformat(), jobs=jobs,
                  processes_remaining=0, training_updates=0, source_isolation=isolation(), checks=acceptance(),
                  external_files=len(checked), external_bytes=sum(r.get("bytes",0) for r in checked.values()),
                  external_sha256=sha(index), workspace={p.relative_to(REPO).as_posix():sha(p) for p in workspace},
                  workspace_lf={p.relative_to(REPO).as_posix():sha256(
                      p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                      for p in workspace if p.suffix in (".md",".py",".rs",".json")},
                  cpu_s=sum(j["cpu"] for j in jobs), peak_mb=max(j["peak_mb"] for j in jobs),
                  failed_jobs=sum(j["exit"]!=0 for j in jobs), archive_seconds=perf_counter()-t)
    save(OUT/"archive.json",status)
    print(len(jobs), "drained jobs,",len(checked),"external pins,",round(status["archive_seconds"],1),"seconds")


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("phase",choices=("census","isolation","precision-lock","precision-all-lock","menus","archive"))
    phase_ = cli.parse_args().phase
    if phase_=="census":
        natural_census()
    elif phase_=="isolation":
        save(OUT/"isolation.json",isolation())
    elif phase_=="precision-lock":
        freeze_precision()
    elif phase_=="precision-all-lock":
        freeze_precision(all_roots=True)
    elif phase_=="menus":
        menus()
    else:
        archive()

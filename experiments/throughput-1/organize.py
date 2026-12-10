"""Measure lossless evidence shards and summarize archived, matched experiments."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import os
from statistics import mean
from time import perf_counter_ns as clock

import numpy as np

from bench import digest, groups
from client import JSON
from tp1_entry import ROOT, open_pin, output, pin, read, save
from analysis import ntfs


def canonical(value):
    return JSON.dumps(value, option=JSON.OPT_SORT_KEYS)


def fingerprint(value):
    return sha256(canonical(value)).hexdigest()


def register(registry, value):
    key = fingerprint(value)
    assert registry.setdefault(key, value) == value
    return key


def pack(items):
    shared = {}
    records = []
    labels = []
    for idx, item in items:
        proof = item["proof"]
        entry = proof["entry"]
        actual = proof["actual_proof"]
        assert entry == actual["outer_root"]
        query = proof["query"]
        src = register(shared, entry["source"])
        prefix = register(shared, query["prefix"])
        source_less = {k: v for k, v in entry.items() if k != "source"}
        query_less = {k: v for k, v in query.items() if k != "prefix"}
        actual_less = {k: v for k, v in actual.items() if k != "outer_root"}
        trimmed = proof | dict(entry=source_less, query=query_less, actual_proof=actual_less)
        records.append(dict(id=idx, source=src, prefix=prefix, checksum=fingerprint(item), evidence=item | {"proof": trimmed}))
        labels.append(dict(id=idx, source=src, prefix=prefix, seed=proof["seed"], query=query_less,
                           terminal=proof["status"], hp=proof["hp"] if proof["win"] else 0,
                           short=proof["short_verified"], evidence=item["digest"]))
    return dict(version=1, shared=shared, records=records), dict(version=1, shared=shared, labels=labels)


def restore(shard):
    assert shard["version"] == 1
    shared = shard["shared"]
    assert all(fingerprint(v) == sig for sig, v in shared.items())
    found = {}
    for row in shard["records"]:
        item = row["evidence"]
        proof = item["proof"]
        entry = proof["entry"] | {"source": shared[row["source"]]}
        query = proof["query"] | {"prefix": shared[row["prefix"]]}
        actual = proof["actual_proof"] | {"outer_root": entry}
        rebuilt = item | {"proof": proof | dict(entry=entry, query=query, actual_proof=actual)}
        assert row["id"] not in found and fingerprint(rebuilt) == row["checksum"]
        assert rebuilt["proof"]["verified"] and digest(rebuilt["proof"]) == item["digest"]
        found[row["id"]] = rebuilt
    return found


def write(path, value):
    start = clock()
    raw = canonical(value)
    serial = clock() - start
    start = clock()
    body = gzip.compress(raw, compresslevel=1, mtime=0)
    compress = clock() - start
    path.parent.mkdir(exist_ok=True)
    partial = path.with_suffix(path.suffix + ".writing")
    start = clock()
    with partial.open("xb") as stream:
        stream.write(body)
    partial.rename(path)
    written = clock() - start
    return dict(raw=len(raw), gzip=len(body), allocated=ntfs(path), serial_ns=serial,
                compress_ns=compress, write_ns=written, file=pin(path))


def inventory(run, phase):
    result = read(ROOT / run / "result.json")
    panel = read(open_pin(result["panel"]))
    cases = groups(panel["cases"], 1, "cohort")[0]
    refs = {x["id"]: x["file"] for x in result["rows"] if x["phase"] == phase}
    assert len(refs) == 144
    records = []
    for n in (8, 32):
        rows = []
        for i in range(0, len(cases), n):
            ids = [x["id"] for x in cases[i:i+n]]
            sources = [open_pin(refs[idx]) for idx in ids]
            expected = [(idx, read(file)) for idx, file in zip(ids, sources, strict=True)]
            start = clock()
            evidence, compact = pack(expected)
            build_ns = clock() - start
            measures = dict(count=len(ids), registry_items=len(evidence["shared"]), pack_ns=build_ns,
                            separate_gzip=sum(file.stat().st_size for file in sources),
                            separate_allocated=sum(ntfs(file) for file in sources))
            efile = output() / f"w{n}-full" / f"{i//n:02d}.json.gz"
            tfile = output() / f"w{n}-labels" / f"{i//n:02d}.json.gz"
            measures["full"] = write(efile, evidence)
            measures["labels"] = write(tfile, compact)
            start = clock()
            assert restore(read(efile)) == dict(expected)
            labels = read(tfile)
            assert labels == compact and [r["id"] for r in labels["labels"]] == ids
            measures["verified_readback_ns"] = clock() - start
            rows.append(measures)
        records.append(dict(width=n, shards=rows))
    save(output() / "inventory.json", dict(source=pin(ROOT / run / "result.json"), phase=phase, runs=records))


def recovery(run):
    path = ROOT / run
    assert path.resolve(strict=True).parent == ROOT.resolve(strict=True)
    accepted = {}
    corrupt = []
    for source in path.glob("p??-???.json.gz"):
        try:
            item = read(source)
            if not item["proof"]["verified"] or digest(item["proof"]) != item["digest"]:
                raise ValueError("FULL or semantic digest mismatch")
            accepted[source.name] = pin(source)
        except (OSError, ValueError, KeyError, EOFError) as err:
            corrupt.append([source.name, str(err)])
    receipt = [read(p) for p in sorted((path / "jobs").glob("*.json"))]
    launch = read(path / "launch.json")
    from guard import win
    supervisor = launch.get("supervisor")
    live = bool(supervisor and win.process_identity(supervisor["pid"]) == supervisor)
    result = dict(job=run, launch=launch, jobs=receipt, supervisor_live=live, accepted=accepted,
                  pending=[p.name for p in path.glob("*.writing")], corrupt=corrupt)
    print(JSON.dumps({k: len(v) if k == "accepted" else v for k, v in result.items() if k != "jobs"}).decode())
    if "THROUGHPUT_OUTPUT" in os.environ:
        save(output() / "recovery.json", result)


def summarize_run(path):
    data = read(path / "result.json")
    phases = []
    for phase, meta in enumerate(data["phases"]):
        rows = [r for r in data["rows"] if r["phase"] == phase]
        counts = defaultdict(Counter)
        by_case = defaultdict(list)
        battle_keys = ("native_ns", "proof_ns", "evidence_serialize_ns", "evidence_compress_ns", "evidence_write_index_ns",
                       "evidence_raw", "evidence_gzip", "validate_digest_ns", "short", "o96_queries", "o96_ns")
        by_tier = defaultdict(list)
        for row in rows:
            case = Counter({k: row[k] for k in battle_keys})
            for group, metrics in (("host_proof",row["host_proof"]),("o96",row.get("o96_native")),
                                   ("collector",row.get("collector_profile"))):
                if metrics:
                    counts[group].update({k: v for k, v in metrics.items() if type(v) is int})
            host_case = Counter()
            for rpc in row["meters"]:
                for group, metrics in rpc.items():
                    if metrics:
                        valid = {k: v for k, v in metrics.items() if type(v) is int}
                        counts[group].update(valid)
                        if group == "host":
                            host_case.update(valid)
            case["proof_rpc_ns"] = host_case["roundtrip_ns"]
            case["proof_req_bytes"] = host_case["request_file_bytes"] + host_case["request_pipe_bytes"]
            case["proof_res_bytes"] = host_case["result_file_bytes"] + host_case["response_pipe_bytes"]
            case["proof_host_exclusive_ns"] = row["proof_ns"] - case["proof_rpc_ns"]
            case["proof_requests"] = len(row["meters"])
            case["full_battle_service_ns"] = sum(case[k] for k in battle_keys if k.endswith("_ns") and k != "o96_ns")
            counts["case"].update(case)
            for k, v in case.items():
                by_case[k].append(v)
            by_tier[f'{row["act"]}/{row["tier"]}'].append(case)
        totals = {k: dict(c) for k, c in counts.items()}
        n = len(rows)
        phases.append(meta | dict(full_s=n*1e9/meta["wall_ns"], cpu_per_case=meta.get("cpu_s",0)/n, sums=totals,
            means={g: {k: v/n for k, v in row.items()} for g, row in totals.items()},
            quantiles={k: np.quantile(v, [.5,.95,.99]).tolist() for k,v in by_case.items()},
            strata={k:dict(n=len(v), means={m:mean(c[m] for c in v) for m in ("native_ns","proof_ns","short")})
                    for k,v in by_tier.items()},
            proofs=sum(m["host"]["jobs"] for r in rows for m in r["meters"])))
    jobs = [read(x) for x in (path/"jobs").glob("*.json")]
    assert len(jobs) == 1 and jobs[0]["active_after"] == 0
    samples = jobs[0]["samples"]
    intervals = []
    for earlier, later in zip(samples, samples[1:]):
        idle, total = (y-x for x,y in zip(earlier["system_cpu"], later["system_cpu"], strict=True))
        if total > 0:
            intervals.append(dict(system=(total-idle)/total, job=(later["job_cpu"]-earlier["job_cpu"])*1e7/total))
    return dict(file=pin(path/"result.json"), workers=data["workers"], warm=data["warm"],
                arrangement=data["arrangement"], fresh=data.get("fresh_check",False), phases=phases, case_count=data["distinct"],
                job_cpu_s=jobs[0]["cpu"], peak_mb=jobs[0]["peak_mb"], loads=intervals,
                cpu_mhz=[s["cpu_current_mhz"] for s in samples if "cpu_current_mhz" in s],
                job_io=read(path/"job-io.json"))


def freeze_configuration(static_run, dynamic_run):
    sources = [ROOT / run / "result.json" for run in (static_run, dynamic_run)]
    data = [read(p) for p in sources]
    assert all(r["distinct"] == 144 for r in data)
    assert data[0]["panel"] == data[1]["panel"]
    rates = {}
    tail_shares = {}
    hits = Counter()
    for result in data:
        per_arm = defaultdict(list)
        tails = defaultdict(list)
        for row in result["phases"]:
            assert row["completed"] == 144
            per_arm[row["mode"]].append(144e9/row["wall_ns"])
            tails[row["mode"]].append(row["latest_lane_tail_ns"]/row["wall_ns"])
        rates[result["arrangement"]] = {k: mean(v) for k,v in per_arm.items()}
        tail_shares[result["arrangement"]] = {k: mean(v) for k,v in tails.items()}
        if result["arrangement"] == "dynamic":
            for row in result["rows"]:
                hits[row["mode"]] += sum(m.get("native",{}).get("ancestor_hits",0) for m in row["meters"])
    scores = rates["dynamic"]
    winner = "T" if hits["T"] > hits["S"] and scores["T"] >= 1.03*scores["S"] else "S"
    arrangement = "dynamic" if tail_shares["dynamic"][winner] < tail_shares["cohort"][winner] else "cohort"
    selection = dict(mode=winner, arrangement=arrangement, rates=rates, tail_shares=tail_shares, hits=dict(hits),
                     basis=[pin(p) for p in sources],
                     rule="Choose 32 only if it has more hits and is at least 3% faster within the dynamic panel. "
                          "Use the schedule with the smaller lane-tail fraction for the selected arm; report paired throughput within each run.",
                     verifier=read(ROOT/"verifier-bound/artifact.json")["binary"],
                     holdout=pin(ROOT/"holdout-panel/panel.json"))
    save(output()/"selection.json",selection)
    print("frozen holdout configuration", winner, arrangement, flush=True)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("inventory", "recovery", "summarize", "select"))
    cli.add_argument("runs", nargs="+")
    cli.add_argument("--phase", type=int, default=0)
    args = cli.parse_args()
    if args.action == "inventory":
        inventory(args.runs[0], args.phase)
    elif args.action == "recovery":
        recovery(args.runs[0])
    elif args.action == "select":
        freeze_configuration(*args.runs)
    else:
        result = {name: summarize_run(ROOT/name) for name in args.runs}
        save(output()/"summary.json",result)
        print("summarized", list(result), flush=True)


if __name__ == "__main__":
    main()

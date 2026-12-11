"""Reclaim this study's temporary replicas and verify the external evidence index."""
from argparse import ArgumentParser
from hashlib import sha256
from runpy import run_path
import shutil

from tp6_config import ASSET, BASE, CAP, HERE, POLICY, ROOT, START, now, open_pin, pin, read, save, sha
from pipeline import p


helper = run_path(str(HERE.with_name("throughput-1.2")/"seal.py"))
allocated_size, ordinary = helper["allocated_size"], helper["ordinary"]
ARCHIVE, INDEX = HERE/"archive.json", HERE/"external-index.json.gz"


def checked(path):
    ordinary(path)
    assert path.resolve(strict=True) == path and path.is_relative_to(ROOT), path


def jobs():
    records = {}
    for path in sorted(ROOT.glob("*/jobs/*.json")):
        name = path.parent.parent.name
        item = path.parent.parent
        assert name not in records and (item/"launch.json").exists() != (item/"audit-launch.json").exists()
        data = read(path)
        assert data["active_after"] == 0
        launch = (item/"launch.json") if (item/"launch.json").exists() else item/"audit-launch.json"
        cases = 0
        if "cases" in read(launch) and not data["exit"]:
            cases = read(item/"result.json")["completed"]
            assert cases == read(launch)["cases"] == read(item/"resources.json")["cases"]
        records[name] = dict(receipt=pin(path), launch=pin(launch), cases=cases, exit=data["exit"],
                             forced=data["forced"], wall_s=data["stop"]-data["start"], cpu_s=data["cpu"],
                             peak_mb=data["peak_mb"], min_free=min((s["free_bytes"] for s in data["samples"]), default=None),
                             peak_counted=max((s.get("tree_bytes",0) for s in data["samples"]), default=0))
    return records


def inputs(records):
    study = read(ROOT/"study.json")
    assert study["base"] == BASE and study["policy"] == sha(POLICY)
    refs = list(study["upstream"].values())
    for source in ("ek", "d", "pool"):
        refs.append(read(open_pin(study["upstream"][source]))["binary"])
    identity = read(POLICY)
    refs.extend([identity[k] for k in ("jb", "b40", "engine")]+list(identity["outside"].values()))
    refs.extend(pin(p.native.W/name) for name in ("capacity.json", "capacity.bin"))
    refs.extend(read(ROOT/name/"result.json")["panel"] for name, row in records.items() if row["cases"])
    for folder in ("native-v2", "native-trace"):
        artifact = ROOT/folder/"artifact.json"
        data = read(artifact)
        refs.extend([pin(artifact), data["binary"], *data["source"]])
    verified = {}
    for ref in refs:
        path = open_pin(ref)
        normalized = dict(path=ref["path"], sha256=ref["sha256"], bytes=path.stat().st_size)
        assert normalized["bytes"] == ref.get("bytes", normalized["bytes"])
        assert verified.setdefault(ref["path"], normalized) == normalized
    return list(verified.values())


def reclaim():
    assert ROOT.resolve(strict=True) == ASSET.resolve(strict=True)/"experiment-logs/throughput-6"
    copies, empty = [], []
    expected = {name: sha(p.native.W/name) for name in ("capacity.bin", "capacity.json")}
    for folder in ROOT.glob("*/tmp/native-pool"):
        checked(folder)
        for name, fingerprint in expected.items():
            replica = folder/name
            if not replica.exists():
                continue
            checked(replica)
            assert sha(replica) == fingerprint
            copies.append(dict(file=pin(replica), allocated=allocated_size(replica)))
            replica.unlink()
    for temp in ROOT.glob("*/tmp"):
        for item in sorted([temp, *temp.rglob("*")], key=lambda path: len(path.parts), reverse=True):
            checked(item)
            if item.is_dir() and not any(item.iterdir()):
                empty.append(item.relative_to(ROOT).as_posix())
                item.rmdir()
    build = ROOT/"cargo-target"
    files = {}
    if build.exists():
        checked(build)
        for item in build.rglob("*"):
            checked(item)
            if item.is_file():
                state = item.stat()
                files[(state.st_dev, state.st_ino)] = state.st_size
        shutil.rmtree(build)
    return dict(copies=copies, empty=empty, target="cargo-target", target_files=len(files),
                target_logical_bytes=sum(files.values()))


def sources():
    repo = HERE.parents[1]
    edited = ("engine/ComboNight/exact_score.py", "engine/InfraFast1/pipeline.py", "engine/InfraFast1/score_rows.py",
              "experiments/throughput-4/pool_bridge.py", "experiments/throughput-4/direct_pipe.py")
    files = [*HERE.glob("*.py"), *HERE.glob("*.rs"), *(repo/name for name in edited)]
    return {file.relative_to(repo).as_posix(): sha256(file.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for file in sorted(files)}


def seal():
    assert not ARCHIVE.exists() and not INDEX.exists()
    records = jobs()
    audits = [ROOT/"full-audit-output/results.json", ROOT/"reverse-audit-output/results.json"]
    targets = {key: item["cases"] for key, item in records.items() if item["cases"]}
    assert {row["job"]: row["cases"] for audit in audits for row in read(audit)["jobs"]} == targets
    for first, later in (("capacity-x", "retest-x"), ("capacity-p", "retest-p")):
        a = read(audits[0].parent/(first+".json.gz"))["labels"]
        b = read(audits[1].parent/(later+".json.gz"))["labels"]
        digest = lambda labels: {row["id"]: row["full_proof"] for row in labels}
        assert digest(a) == digest(b), (first, later)
    refs = inputs(records)
    cleanup = ROOT/"cleanup.json"
    if not cleanup.exists():
        save(cleanup, reclaim())
    index = []
    allocated = evidence = full = 0
    for path in sorted(ROOT.rglob("*")):
        checked(path)
        if not path.is_file():
            continue
        assert not path.name.endswith(".writing"), path
        index.append(pin(path))
        size = allocated_size(path)
        allocated += size
        if path.parent.name in targets and path.match("p00-[0-9][0-9][0-9][0-9][0-9].json.gz"):
            evidence += size
            full += 1
    assert full == sum(targets.values()) and allocated < CAP
    save(INDEX, index)
    end = now()
    save(ARCHIVE, dict(base=BASE, policy=sha(POLICY), upstream=refs, sources=sources(), index=sha(INDEX), files=len(index),
         allocated=allocated, logical=sum(ref["bytes"] for ref in index), full=full, evidence_allocated=evidence,
         jobs=records, audits=[pin(audit) for audit in audits], cleanup=pin(cleanup), disk_start=read(ROOT/"study.json")["free"],
         disk_end=shutil.disk_usage(ASSET).free, end=end.isoformat(), elapsed_s=(end-START).total_seconds()))


def verify():
    manifest = read(ARCHIVE)
    records = jobs()
    assert manifest["index"] == sha(INDEX) and manifest["policy"] == sha(POLICY)
    assert manifest["sources"] == sources() and manifest["upstream"] == inputs(records)
    assert manifest["jobs"] == records
    refs = read(INDEX)
    assert len(refs) == manifest["files"]
    for ref in refs:
        assert open_pin(ref).stat().st_size == ref["bytes"]
    print(len(refs), "verified files;", manifest["full"], "FULL executions;", len(records), "drained Windows Jobs", flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "verify"))
    if cli.parse_args().action == "seal":
        seal()
    verify()

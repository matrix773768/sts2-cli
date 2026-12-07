"""Seal new receipts and independently verify their files after the Jobs drain."""
from argparse import ArgumentParser
from datetime import datetime
import hashlib

from capacity_paths import ASSET, HERE, OUT, RAW, REPO, BASE, read, receipt, save, sha
from guard import win
from study_paths import OUT as TEMP


def file_pin(path):
    payload = path.read_bytes()
    return dict(path=path.relative_to(REPO).as_posix(), bytes=len(payload),
                sha256=hashlib.sha256(payload).hexdigest(),
                lf_sha256=hashlib.sha256(payload.replace(b"\r\n",b"\n")).hexdigest())


def paths_in(obj):
    if isinstance(obj,dict):
        if "path" in obj and "sha256" in obj and (ASSET/obj["path"]).is_file():
            yield obj
        for child in obj.values():
            yield from paths_in(child)
    elif isinstance(obj,list):
        for child in obj:
            yield from paths_in(child)


def verify_entry(path, expected, *, local=False):
    value = sha(path)
    if value == expected["sha256"]:
        assert path.stat().st_size == expected["bytes"]
        return
    if local and path.suffix in (".py",".md",".json") and file_pin(path)["lf_sha256"] == expected["lf_sha256"]:
        return
    raise ValueError(f"Asset changed: {path}")


def verify(archive):
    for section, root in (("external",ASSET),("historical",ASSET),("local",REPO)):
        for pin in archive[section]:
            verify_entry(root/pin["path"],pin,local=section=="local")
    for pin in archive["jobs"]:
        job = read(REPO/pin["path"])
        assert job["active_after"] == 0 and (RAW/job["log"]).is_file()
        assert not job.get("process_identity") or win.process_identity(job["pid"]) != job["process_identity"]
    print("Verified",len(archive["external"]),"new external files,",
          len(archive["historical"]),"historical assets and",len(archive["jobs"]),"drained Jobs")


def inventory(target):
    if target.exists():
        raise FileExistsError(target)
    output_paths = [p for p in sorted(OUT.rglob("*")) if p.is_file()]
    local = output_paths+list(sorted(HERE.glob("*.py")))+[
        OUT.parent/"README.md", REPO/"docs/m1-rep-17-capacity-0-contract.md",
        REPO/"docs/m1-rep-17-capacity-0-results.md"]
    jobs = []
    for path in sorted((OUT/"jobs").glob("*.json")):
        job = read(path)
        assert job["active_after"] == 0
        jobs.append(dict(file_pin(path), args=job["args"], exit=job["exit"], forced=job["forced"],
                         active_after=job["active_after"]))
    assert jobs
    local_evidence = [read(p) for p in output_paths if p.suffix==".json" and p.parent.name!="jobs"]
    conditional_plan = RAW/"conditional"/"plan.json.gz"
    if conditional_plan.is_file():
        local_evidence.append(read(conditional_plan)["source"])
    history = {}
    external = []
    for path in sorted(RAW.rglob("*")):
        if path.is_file():
            external.append(receipt(path))
    ext = {p["path"]:p for p in external}
    for pin in paths_in(local_evidence):
        path = ASSET/pin["path"]
        observed = ext.get(pin["path"],history.get(pin["path"]))
        if observed is None:
            observed = history[pin["path"]] = receipt(path)
        assert observed["sha256"] == pin["sha256"], path
    cache_data = read(TEMP/"cache-index.json")
    if (OUT/"corpus.json").is_file():
        assert read(OUT/"corpus.json")["index"] == sha(TEMP/"cache-index.json")
        for pin in cache_data["files"]:
            path = ASSET/"experiment-logs/rep12-temp-2b/first"/pin["file"]
            observed = receipt(path)
            assert observed["sha256"] == pin["sha256"], path
            history[observed["path"]] = observed
    archive = dict(base=BASE, sealed_at=datetime.now().astimezone().isoformat(), jobs=jobs,
                   active_after=sum(p["active_after"] for p in jobs), external=external,
                   historical=list(history.values()), local=[file_pin(p) for p in local])
    verify(archive)
    save(target,archive)


if __name__=="__main__":
    cli = ArgumentParser()
    cli.add_argument("--verify", action="store_true")
    args = cli.parse_args()
    file = OUT/"archive.json"
    if args.verify:
        verify(read(file))
    else:
        inventory(file)

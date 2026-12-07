"""Verify complete CAPACITY-1 file and Windows Job evidence before Git commit."""
from argparse import ArgumentParser
from datetime import datetime
import hashlib

from capacity_study import ASSET,BASE,HERE,OUT,PILOT,RAW,REPO,read,receipt,save,sha,verify_asset
from guard import win
from study_paths import OUT as HIST


def local_file(path):
    data=path.read_bytes()
    return dict(path=path.relative_to(REPO).as_posix(),bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest(),lf=hashlib.sha256(data.replace(b"\r\n",b"\n")).hexdigest())


def references(value):
    if isinstance(value,dict):
        if "path" in value and "sha256" in value and (ASSET/value["path"]).is_file():
            yield value
        for obj in value.values():
            yield from references(obj)
    if isinstance(value,list):
        for obj in value:
            yield from references(obj)


def check_job(path):
    job=read(path)
    assert job["active_after"]==0 and (RAW/job["log"]).is_file()
    assert win.process_identity(job["pid"])!=job["process_identity"] or not job["process_identity"]
    return dict(path=path.relative_to(REPO).as_posix(),exit=job["exit"],args=job["args"],start=job["start"],
                forced=job["forced"],deadline=job["deadline"],stop=job["stop"],active_after=job["active_after"])


def verify(record):
    for item in (*record["external"],*record["historical"]):
        verify_asset(item)
    for item in record["local"]:
        found=local_file(REPO/item["path"])
        assert found["sha256"]==item["sha256"] or ((REPO/item["path"]).suffix in (".md",".py",".json") and found["lf"]==item["lf"]),item["path"]
    for item in record["jobs"]:
        assert check_job(REPO/item["path"])==item
    print(len(record["external"]),"external",len(record["historical"]),"historic",len(record["jobs"]),"drained Jobs")


def inventory():
    new=[receipt(p) for p in sorted(RAW.rglob("*")) if p.is_file()]
    hashes={a["path"]:a for a in new}
    historical={}
    local=list(p for p in sorted(OUT.rglob("*")) if p.is_file())
    jobs=[check_job(p) for p in sorted((OUT/"jobs").glob("*.json"))]
    for path in local:
        if path.suffix!=".json" or path.parent.name=="jobs":
            continue
        for pin in references(read(path)):
            item=hashes.get(pin["path"]) or historical.get(pin["path"])
            if item is None:
                item=historical[pin["path"]]=receipt(ASSET/pin["path"])
            assert item["sha256"]==pin["sha256"],pin
    for item in read(HIST/"cache-index.json")["files"]:
        p=ASSET/"experiment-logs/rep12-temp-2b/first"/item["file"]
        observed=receipt(p)
        assert observed["sha256"]==item["sha256"]
        historical[observed["path"]]=observed
    local.extend(sorted(HERE.glob("*.py")))
    local.extend((OUT.parent/"README.md",*sorted((REPO/"docs").glob("m1-rep-17-capacity-1-*.md"))))
    result=dict(base=BASE,job_count=len(jobs),jobs=jobs,active_after=0,external=new,
                external_bytes=sum(i["bytes"] for i in new),historic_cache_sha256=sha(HIST/"cache-index.json"),
                historical=list(historical.values()),local=[local_file(f) for f in local],
                pilot_archive_sha256=sha(PILOT/"archive.json"),at=datetime.now().astimezone().isoformat())
    return result


if __name__=="__main__":
    cmd=ArgumentParser()
    cmd.add_argument("--verify",action="store_true")
    opt=cmd.parse_args()
    dest=OUT/"archive.json"
    if opt.verify:
        verify(read(dest))
    else:
        assert not dest.exists()
        result=inventory()
        verify(result)
        save(dest,result)

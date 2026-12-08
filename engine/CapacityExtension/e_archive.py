"""Seal each separate CAPACITY-1E branch after Job drain and hash verification."""
from argparse import ArgumentParser
from datetime import datetime
from importlib.util import module_from_spec,spec_from_file_location

from e_paths import ASSET,MODE,NIGHT,OUT,RAW,REPO,HERE,read,receipt,save,sha,verify_asset
from guard import win

primary_spec=spec_from_file_location("capacity1_primary_archive",HERE.with_name("CapacityStudy")/"archive.py")
primary_archive=module_from_spec(primary_spec)
primary_spec.loader.exec_module(primary_archive)
local_file,references=primary_archive.local_file,primary_archive.references


def verify(record):
    for pin in record["archive_files"]+record["references"]:
        verify_asset(pin)
    for obj in record["local"]:
        current=local_file(REPO/obj["path"])
        assert current["sha256"]==obj["sha256"] or ((REPO/obj["path"]).suffix in (".md",".py",".json") and current["lf"]==obj["lf"]),obj
    for ref in record["jobs"]:
        obj=read(REPO/ref)
        assert not obj["active_after"] and (RAW/obj["log"]).is_file()
        assert not obj["process_identity"] or win.process_identity(obj["pid"])!=obj["process_identity"]
    print("Independent archive verified",MODE,len(record["archive_files"]),len(record["references"]),len(record["jobs"]),flush=True)


def inventory():
    assets=[receipt(p) for p in sorted(RAW.rglob("*")) if p.is_file()]
    seen={v["path"]:v for v in assets}
    paths=[p for p in sorted(OUT.rglob("*")) if p.is_file()]
    other={}
    for path in paths:
        if path.suffix==".json" and path.parent.name!="jobs":
            for pin in references(read(path)):
                entry=seen.get(pin["path"]) or other.get(pin["path"])
                if entry is None:
                    entry=other[pin["path"]]=receipt(ASSET/pin["path"])
                assert entry["sha256"]==pin["sha256"]
    local=paths+sorted(HERE.glob("*.py"))+[
        OUT.parent/"README.md", REPO/"docs/m1-rep-17-capacity-1e-contract.md", REPO/"docs/m1-rep-17-capacity-1e-results.md"]
    jobs=[p.relative_to(REPO).as_posix() for p in sorted((OUT/"jobs").glob("*.json"))]
    return dict(mode=MODE,at=datetime.now().astimezone().isoformat(),archive_files=assets,references=list(other.values()),
                local=[local_file(p) for p in local],jobs=jobs,active_after=0,
                total_new_external_B=sum(a["bytes"] for a in assets),historical_n4_sha=sha(NIGHT/"ordinary/index.json"))


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--verify",action="store_true")
    cmd=cli.parse_args()
    dest=OUT/"archive.json"
    if cmd.verify:
        verify(read(dest))
    else:
        assert not dest.exists()
        data=inventory()
        verify(data)
        save(dest,data)

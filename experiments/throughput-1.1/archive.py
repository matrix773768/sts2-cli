"""Seal results, retaining the original evidence and removing empty owned scratch folders."""
from argparse import ArgumentParser
import ctypes
from datetime import datetime
import msvcrt
import shutil

from stability_entry import ASSET,BASE,HERE,POLICY,REPO,ROOT,TP0,TP1,open_pin,pin,read,save,sha,tree_size


def ordinary(path):
    assert not path.lstat().st_file_attributes & 0x400,path


def jobs():
    found=[]
    for run in sorted(p for p in ROOT.iterdir() if p.is_dir()):
        receipts=list((run/"jobs").glob("*.json"))
        assert len(receipts)==1,(run,receipts)
        receipt,=receipts
        doc=read(receipt)
        assert doc["active_after"]==0,run
        found.append(dict(job=run.name,ref=pin(receipt),exit=doc["exit"],forced=doc["forced"],
                          wall_s=doc["stop"]-doc["start"],cpu_s=doc["cpu"],peak_mb=doc["peak_mb"],
                          free_min=min((s["free_bytes"] for s in doc["samples"]),default=None),
                          tree_max=max((s.get("tree_bytes",0) for s in doc["samples"]),default=0)))
    return found


class FileStandardInfo(ctypes.Structure):
    _fields_ = [("allocation", ctypes.c_int64), ("eof", ctypes.c_int64), ("links", ctypes.c_uint32),
                ("delete_pending", ctypes.c_ubyte), ("directory", ctypes.c_ubyte)]


def allocated_size(path):
    get_file_info = ctypes.windll.kernel32.GetFileInformationByHandleEx
    get_file_info.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32)
    get_file_info.restype = ctypes.c_int
    info = FileStandardInfo()
    with path.open("rb") as file:
        if not get_file_info(msvcrt.get_osfhandle(file.fileno()), 1, ctypes.byref(info), ctypes.sizeof(info)):
            raise ctypes.WinError()
    assert not info.directory and info.links == 1, path
    return info.allocation


def inputs():
    upstream=read(REPO/"experiments/throughput-1/archive.json")
    fixed=read(TP0/"panel/panel.json")
    production=read(ROOT/"freeze-v2/panel.json.gz")
    candidate=read(TP1/"frozen-choice/selection.json")["verifier"]
    observer=read(TP1/"o96-build-v3/artifact.json")["binary"]
    assert candidate==production["candidate"] and sha(POLICY)==fixed["policy"]==upstream["policy"]==production["policy"]
    assert (production["proof"],production["binary"])==(fixed["proof"],fixed["binary"])
    for ref in production["ledgers"]:
        open_pin(ref)
    for menu in production["menus"]:
        for entry in menu["refs"]:
            for ref in entry.values():
                open_pin(ref)
    extension=ROOT/"freeze-extension/panel.json.gz"
    if extension.exists():
        other=read(extension)
        assert other["excluded"]==pin(ROOT/"freeze-v2/panel.json.gz")
        assert {m["seeds"] for m in other["menus"]}.isdisjoint(m["seeds"] for m in production["menus"])
        for menu in other["menus"]:
            for entry in menu["refs"]:
                for ref in entry.values():
                    open_pin(ref)
    return [pin(open_pin(r)) for r in (*upstream["inputs"],candidate,observer)]


def cleanup():
    outside=ROOT.resolve(strict=True)
    assert outside==ASSET.resolve(strict=True)/"experiment-logs/throughput-1.1"
    receipts=jobs()
    removed=[]
    before=tree_size()
    free_before=shutil.disk_usage(ROOT).free
    obsolete=outside/"analysis/A4.html"
    replacement=outside/"analysis/sustained.html"
    obsolete_files=[]
    if obsolete.is_file() and replacement.is_file():
        ordinary(obsolete)
        assert obsolete.resolve(strict=True)==obsolete and obsolete.is_relative_to(outside)
        obsolete_files.append(pin(obsolete))
        obsolete.unlink()
    for temp in outside.glob("*/tmp"):
        ordinary(temp)
        assert temp.resolve(strict=True)==temp and temp.is_relative_to(outside)
        children=list(temp.rglob("*"))
        for child in children:
            ordinary(child)
            assert child.resolve(strict=True)==child and child.is_relative_to(temp)
        for child in sorted([temp,*children],key=lambda p:len(p.parts),reverse=True):
            if child.is_dir() and not any(child.iterdir()):
                child.rmdir()
                removed.append(child.relative_to(outside).as_posix())
    save(ROOT/"cleanup.json",dict(time=datetime.now().astimezone().isoformat(),jobs=receipts,
        initial_free=209074970624,free_before=free_before,free_after=shutil.disk_usage(ROOT).free,
        tree_before=before,tree_after=tree_size(),empty_removed=removed,obsolete_files=obsolete_files))


def seal():
    if not (ROOT/"cleanup.json").exists():
        cleanup()
    assets=[]
    allocated=0
    evidence=0
    for source in sorted(ROOT.rglob("*")):
        ordinary(source)
        if source.is_file():
            assert not source.name.endswith(".writing"), source
            assets.append(pin(source))
            allocated+=allocated_size(source)
            evidence+=source.match("p[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9].json.gz")
    index=HERE/"external-index.json.gz"
    save(index,assets)
    receipts=jobs()
    save(HERE/"archive.json",dict(base=BASE,policy=sha(POLICY),inputs=inputs(),index_sha256=sha(index),
        files=len(assets),logical_bytes=sum(r["bytes"] for r in assets),allocated_bytes=allocated,proof_files=evidence,
        jobs=len(receipts),cpu_s=sum(r["cpu_s"] for r in receipts),
        cleanup=pin(ROOT/"cleanup.json"),panel=pin(ROOT/"freeze-v2/panel.json.gz"),analysis=pin(ROOT/"analysis/summary.json")))


def verify():
    index=HERE/"external-index.json.gz"
    manifest=read(HERE/"archive.json")
    assert sha(index)==manifest["index_sha256"] and sha(POLICY)==manifest["policy"] and inputs()==manifest["inputs"]
    assets=read(index)
    assert len(assets)==manifest["files"]
    for ref in assets:
        assert open_pin(ref).stat().st_size==ref["bytes"]
    assert len(jobs())==manifest["jobs"]
    print("verified",len(assets),"files",manifest["jobs"],"drained Jobs",manifest["logical_bytes"],"bytes",flush=True)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--verify",action="store_true")
    if not parser.parse_args().verify:
        seal()
    verify()

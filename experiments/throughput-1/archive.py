"""Release this experiment's rebuildable intermediates and verify its evidence index."""
from argparse import ArgumentParser
from datetime import datetime
import shutil

from tp1_entry import ASSET, BASE, HERE, POLICY, PREVIOUS, ROOT, open_pin, pin, read, save, sha, size


def verify_inputs():
    from audit_identity import refs
    policy = read(POLICY)
    assert (policy["id"],policy["version"],policy["player"],policy["ascension"],policy["save_load"]) == (
        "B2-NBC","0.113.0","Ironclad",10,False)
    assert policy["outside_identity"] == {"card_reward":"B-XL@32000","other":"REP-5"}
    fixed = read(PREVIOUS/"panel/panel.json")
    holdout = read(ROOT/"holdout-panel/panel.json")
    assert fixed["policy"] == holdout["policy"] == sha(POLICY)
    assert (fixed["proof"],fixed["binary"]) == (holdout["proof"],holdout["binary"])
    assert {c["menu"]["seed"] for c in fixed["cases"]}.isdisjoint(c["menu"]["seed"] for c in holdout["cases"])
    return [pin(open_pin(ref)) for ref in (fixed["proof"],fixed["binary"],*refs(policy))]


def regular(path):
    stat = path.lstat()
    assert not stat.st_file_attributes & 0x400, path
    return stat


def job_receipts(root):
    evidence = []
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        receipts = sorted((folder/"jobs").glob("*.json"))
        assert len(receipts) == 1, (folder, receipts)
        receipt, = receipts
        result = read(receipt)
        assert result["active_after"] == 0, folder
        evidence.append(dict(folder=folder.name, ref=pin(receipt), exit=result["exit"], forced=result["forced"],
                             cpu_s=result["cpu"], wall_s=result["stop"]-result["start"], peak_mb=result["peak_mb"],
                             low_free_mib=min((s["disk_mb"] for s in result["samples"]), default=None),
                             peak_tree_bytes=max((s.get("throughput_tree_bytes",0) for s in result["samples"]),default=0)))
    return evidence


def cleanup():
    root = ROOT.resolve(strict=True)
    assert root == ASSET.resolve(strict=True) / "experiment-logs/throughput-1"
    receipts = job_receipts(root)
    kept = {open_pin(read(p)["binary"]).resolve(strict=True) for p in root.glob("*/artifact.json")}
    target = (root/"verifier/target").resolve(strict=True)
    assert target == root/"verifier/target" and all(p.is_relative_to(target) for p in kept)
    peak_before, disk_before = size(), shutil.disk_usage(root).free
    paths = list(target.rglob("*"))
    for path in paths:
        regular(path)
        assert path.resolve(strict=True) == path and path.is_relative_to(target)
    removed = []
    for path in paths:
        if path.is_file() and path not in kept and path.suffix.lower() not in {".dll", ".pdb"}:
            removed.append([path.relative_to(root).as_posix(),path.stat().st_size])
            path.unlink()
    for path in sorted(paths, key=lambda p: len(p.parts), reverse=True):
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    historical = open_pin(read(PREVIOUS/"panel/panel.json")["binary"]).parents[2]/"source"
    failed = {j["folder"] for j in receipts if j["exit"] != 0}
    for name in ("o96-build", "o96-build-v2"):
        unused = root/name/"source"
        if name not in failed or not unused.is_dir() or (unused.parent/"artifact.json").is_file():
            continue
        assert unused.resolve(strict=True) == unused and unused.is_relative_to(root)
        copied = list(unused.rglob("*"))
        for path in copied:
            regular(path)
            assert path.resolve(strict=True) == path and path.is_relative_to(unused)
        for path in copied:
            original = historical/path.relative_to(unused)
            if path.is_file() and original.is_file() and sha(path) == sha(original):
                removed.append([path.relative_to(root).as_posix(),path.stat().st_size])
                path.unlink()
        for path in sorted([*copied, unused], key=lambda p: len(p.parts), reverse=True):
            if path.is_dir() and not any(path.iterdir()):
                path.rmdir()
    for path in root.glob("*/tmp"):
        regular(path)
        assert path.resolve(strict=True) == path and path.is_relative_to(root)
        if not any(path.iterdir()):
            path.rmdir()
    for artifact in root.glob("*/artifact.json"):
        open_pin(read(artifact)["binary"])
    save(root/"cleanup.json",dict(time=datetime.now().astimezone().isoformat(), jobs=receipts, removed=removed,
         before=peak_before, after=size(), removed_bytes=sum(n for _,n in removed), initial_free=209813622784,
         disk_before=disk_before, disk_after=shutil.disk_usage(root).free))


def archive():
    if not (ROOT/"cleanup.json").exists():
        cleanup()
    receipts = job_receipts(ROOT)
    refs = []
    for path in sorted(ROOT.rglob("*")):
        regular(path)
        if path.is_file():
            refs.append(pin(path))
    index = HERE/"external-index.json.gz"
    save(index, refs)
    save(HERE/"archive.json", dict(base=BASE, policy=sha(POLICY), index_sha256=sha(index),
         files=len(refs), logical_bytes=sum(x["bytes"] for x in refs), jobs=len(receipts),
         cpu_s=sum(x["cpu_s"] for x in receipts), cleanup=pin(ROOT/"cleanup.json"),
         panel=pin(ROOT/"holdout-panel/panel.json"),inputs=verify_inputs()))


def verify():
    record=read(HERE/"archive.json")
    index=HERE/"external-index.json.gz"
    assert sha(index)==record["index_sha256"] and sha(POLICY)==record["policy"]
    assert verify_inputs()==record["inputs"]
    refs=read(index)
    assert len(refs)==record["files"]
    for ref in refs:
        assert open_pin(ref).stat().st_size == ref["bytes"]
    assert len(job_receipts(ROOT)) == record["jobs"]
    print("verified",len(refs),"files",record["jobs"],"drained Jobs",record["logical_bytes"],"bytes",flush=True)


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--verify",action="store_true")
    if not cli.parse_args().verify:
        archive()
    verify()

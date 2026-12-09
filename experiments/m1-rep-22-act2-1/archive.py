"""Seal the external evidence and verify that all ACT2-1 Windows Jobs drained."""
from argparse import ArgumentParser
from hashlib import sha256
import json

from act2_adapt_job import ASSET, BASE, HERE, POLICY, REPO, ROOT, open_pin, pin, read, sha

STUDY = "m1-rep-22-act2-1"
FILE_TYPES = ("*.json", "*.json.gz", "*.log", "*.npz", "*.pt", "jobs/*.json", "worlds/*.json.gz",
              "shards/*.json.gz", "shards/*.npz", "roots/*.json.gz", "completed/*.json.gz")


def document_digest(path):
    return sha256(path.read_text("utf8").encode()).hexdigest()


def data_pins(item):
    if isinstance(item, dict):
        if set(item) == {"path", "bytes", "sha256"}:
            yield item
        else:
            for child in item.values():
                yield from data_pins(child)
    if isinstance(item, list):
        for child in item:
            yield from data_pins(child)


def write_local(file, obj):
    with file.open("x", encoding="utf8", newline="\n") as dst:
        json.dump(obj, dst, ensure_ascii=False, allow_nan=False, indent=2)
        dst.write("\n")


def seal():
    assert not (HERE/"archive.json").exists(), "The ACT2-1 archive is already sealed"
    runs, refs = {}, {}
    policy = read(POLICY)
    for ref in (policy["engine"], policy["jb"], policy["b40"], *policy["outside"].values()):
        normalized = pin(open_pin(ref))
        refs[normalized["path"]] = normalized
    for folder in sorted(p for p in ROOT.iterdir() if p.is_dir()):
        jobs = list(folder.glob("jobs/*.json"))
        assert len(jobs)==1, (folder, jobs)
        job=read(jobs[0])
        assert job["active_after"] == 0, folder
        result = [p for p in (folder/"result.json", folder/"artifact.json") if p.is_file()]
        runs[folder.name] = dict(receipt=pin(jobs[0]), log=pin(folder/job["log"]), exit=job["exit"],
                                 forced=job["forced"], live_processes=job["active_after"],
                                 wall_s=job["stop"]-job["start"], cpu_s=job["cpu"], peak_mb=job["peak_mb"],
                                 result=[pin(p) for p in result])
        for pat in FILE_TYPES:
            for path in folder.glob(pat):
                name = path.relative_to(ASSET).as_posix()
                if name not in refs:
                    refs[name]=pin(path)
        for filename in ("artifact.json", "plan.json", "plan.json.gz", "result.json"):
            path=folder/filename
            if path.is_file():
                for ref in data_pins(read(path)):
                    prior = refs.setdefault(ref["path"],ref)
                    assert prior==ref, ref["path"]
    index=[refs[k] for k in sorted(refs)]
    files = [*HERE.glob("*.py"), HERE/"README.md", REPO/"engine/BuildValue/bv_hive.py",
             REPO/"engine/BuildValue/enemy_features.py", REPO/"engine/ChanceRoute/native22.py",
             *(REPO/"docs"/f"{STUDY}-{topic}.md" for topic in ("contract","architecture","results"))]
    source = {p.relative_to(REPO).as_posix(): document_digest(p) for p in files}
    draft = HERE/"external-index.draft"
    write_local(draft,index)
    draft.replace(HERE/"external-index.json")
    contract=dict(base=BASE, policy=sha(POLICY), runs=runs, all_drained=True,
                  files=len(index), bytes=sum(k["bytes"] for k in index),
                  external_index=document_digest(HERE/"external-index.json"),
                  source=source)
    write_local(HERE/"archive.json",contract)


def verify():
    path = HERE/"external-index.json"
    manifest = read(HERE/"archive.json")
    assert manifest["base"]==BASE and manifest["policy"]==sha(POLICY)
    assert document_digest(path)==manifest["external_index"]
    for name,digest in manifest["source"].items():
        assert document_digest(REPO/name)==digest, name
    index=read(path)
    assert len(index)==manifest["files"] and sum(r["bytes"] for r in index)==manifest["bytes"]
    for ref in index:
        open_pin(ref)
    for run in manifest["runs"].values():
        assert read(open_pin(run["receipt"]))["active_after"]==0
    print(f'Verified {len(index)} assets and {len(manifest["runs"])} drained Windows Jobs')


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    if not args.verify:
        seal()
    verify()


if __name__=="__main__":
    main()

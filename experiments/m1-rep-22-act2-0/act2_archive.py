"""Seal ACT2-0 Job receipts and externally stored evidence."""
from argparse import ArgumentParser
from hashlib import sha256
import json

from act2_entry import ASSET, BASE, HERE, OUT, POLICY, ROOT, open_pin, pin, read, sha


def text_sha(path):
    return sha256(path.read_text("utf8").encode("utf8")).hexdigest()


def save_local(name, data):
    path=HERE/name
    with path.open("x",encoding="utf8",newline="\n") as stream:
        json.dump(data,stream,ensure_ascii=False,indent=2,allow_nan=False)
        stream.write("\n")
    return text_sha(path)


def selected_result(result):
    omitted={"parts","raw","phases","state_identities","shadow","act2_atlas","rows","samples"}
    output={k:v for k,v in result.items() if k not in omitted}
    if "phases" in result:
        output["phase_windows"]={key:v["wall_s"] for key,v in result["phases"].items()}
    return output


def collect():
    summary={}
    files=set()
    for folder in sorted(ROOT.iterdir()):
        if not folder.is_dir():
            continue
        receipts=list(folder.glob("jobs/*.json"))
        assert len(receipts)==1, folder
        path,=receipts
        job=read(path)
        assert job["active_after"]==0, job["pid"]
        files.update((path,folder/job["log"]))
        record=dict(job={k:v for k,v in job.items() if k!="samples"},probe_samples=len(job["samples"]))
        for name in ("plan.json","result.json","artifact.json"):
            p=folder/name
            if not p.is_file():
                continue
            files.add(p)
            item=read(p)
            if name=="artifact.json":
                for artifact in [item,*([item["act2_proof"]] if item.get("act2_proof") else [])]:
                    for ref in (artifact["binary"], *artifact["source"]):
                        files.add(open_pin(ref))
                record["artifact"]=item
            elif name=="result.json":
                record["result"]=selected_result(item)
        files.update(folder.glob("worlds/*.json.gz"))
        files.update(folder.glob("completed/*.json.gz"))
        for panel in ("run","build"):
            files.update(folder.glob(f"{panel}/*/*.json.gz"))
        files.update(folder.glob("*.json.gz"))
        summary[folder.name]=record
    upstream=read(POLICY)
    for ref in (upstream["engine"],upstream["jb"],upstream["b40"],*upstream["outside"].values(),
                *read(OUT/"source-lock.json")["models"].values(),read(OUT/"model-sealed.json")["best"]["Growth"]["file"]):
        files.add(open_pin(ref))
    return summary,[pin(p) for p in sorted(files)]


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    if args.verify:
        archive=read(HERE/"archive.json")
        assert archive["policy"]==sha(POLICY)
        for name,digest in archive["research_files"].items():
            assert text_sha(HERE/name)==digest,name
        index=read(HERE/"external-index.json")
        assert len(index)==archive["files"]
        for ref in index:
            open_pin(ref)
        print(f"Rechecked {len(index)} files, {archive['jobs']} drained Jobs")
        return
    summary,index=collect()
    files=dict((name,save_local(name,value)) for name,value in (("summary.json",summary),("external-index.json",index)))
    receipt=dict(base=BASE,policy=sha(POLICY),root=ROOT.relative_to(ASSET).as_posix(),jobs=len(summary),
        files=len(index),bytes=sum(p["bytes"] for p in index),research_files=files,
        unsuccessful_jobs={k:v["job"]["exit"] for k,v in summary.items() if v["job"]["exit"]})
    save_local("archive.json",receipt)
    print(f"Sealed {len(index)} files under {receipt['root']}")


if __name__=="__main__":
    main()

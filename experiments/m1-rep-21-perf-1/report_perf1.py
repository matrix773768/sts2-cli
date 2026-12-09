"""Aggregate PERF-1 receipts and verify the reproducible portion of the archive."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from statistics import fmean, median

from bench import ASSET, BASE, HERE, PANELS, PREVIOUS, ROOT, verify_inputs


def write(name,value):
    path=HERE/name
    with path.open("x",encoding="utf8") as stream:
        stream.write(json.dumps(value,ensure_ascii=False,indent=2)+"\n")
    return text_sha(path)


def text_sha(path):
    return sha256(path.read_text(encoding="utf8").encode("utf8")).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    digest=sha256()
    with path.open("rb") as stream:
        for block in iter(lambda:stream.read(1<<20),b""):
            digest.update(block)
    return digest.hexdigest()


def pin(path):
    return dict(path=path.relative_to(ASSET).as_posix(),sha256=sha(path),bytes=path.stat().st_size)


def system_cpu(samples):
    clocks=[s["system_cpu"] for s in samples if s.get("system_cpu")]
    if len(clocks)>1:
        first,last=clocks[0],clocks[-1]
        return 1-(last[0]-first[0])/(last[1]-first[1])
    return None


def execution(job,result):
    if "execution_epoch" not in result:
        return {}
    low,high=result["execution_epoch"]
    states=[s for s in job["samples"] if low<=s["epoch"]<=high]
    if len(states)<2:
        return {}
    wall=states[-1]["epoch"]-states[0]["epoch"]
    cpu=states[-1]["job_cpu"]-states[0]["job_cpu"]
    return dict(covered_s=wall,cpu_s=cpu,mean_logical_cpu=cpu/wall,system_cpu=system_cpu(states))


def trial(job,result):
    counts=Counter()
    physical=Counter()
    cache=Counter()
    meters=Counter()
    host=Counter()
    stages=Counter()
    rpc=[]
    proof_latencies=[]
    worker_setup=[]
    run_proof_phases=("actual_proof_s","B_proof_s","C_proof_s","outside_proof_s")
    for row in result["rows"]:
        if row["cold"]:
            worker_setup.append(row["setup_s"])
        for sample in row.get("native_proof",[]):
            cache.update(sample["cache"])
            meters.update(sample["native"])
            rpc.append(sample["rpc_s"])
        for sample in row.get("search_profile",[]):
            physical.update(sample)
        for receipt in row["receipts"]:
            counts.update(receipt["searches"])
            stages.update({k:v for k,v in receipt.items() if type(v) in (int,float) and k in
                           {"seconds","live_s","proof_s","actual_proof_s","B_proof_s","C_proof_s","outside_proof_s","steps","actions","B","C","fights"}})
            proof_latencies.append(receipt["proof_s"] if "proof_s" in receipt else
                                   sum(receipt[k] for k in run_proof_phases))
            host.update({k:v for k,v in receipt["host"].items() if type(v) in (int,float)})
    return {k:v for k,v in result.items() if k!="rows"} | dict(work=counts,search_profile=physical,proof_cache=cache,
        proof_native=meters,proof_rpc_s=sum(rpc),host=host,stages=stages,
        proof_median_s=median(proof_latencies),worker_setup_s=worker_setup,
        verified_per_s=result["verified"]/result["wall_s"],execution_sampled=execution(job,result))


def collect():
    results={}
    files=[]
    for folder in sorted(ROOT.iterdir()):
        jobfiles=list(folder.glob("jobs/*.json"))
        if not jobfiles:
            continue
        assert len(jobfiles)==1,folder
        job=read(jobfiles[0]); files.extend([jobfiles[0], folder/job["log"]])
        results[folder.name]=entry=dict(job={k:v for k,v in job.items() if k!="samples"})
        entry["job"].update(estimated_total_system_cpu=system_cpu(job["samples"]),sample_n=len(job["samples"]))
        res=folder/"result.json"
        art=folder/"artifact.json"
        if res.exists():
            files.append(res)
            data=read(res)
            entry["result"]=trial(job,data) if job["args"][0]=="trial" else data
        if art.exists():
            files.append(art)
            item=read(art)
            entry["artifact"]=item
            for ref in [item["binary"],*item["source"]]:
                target=ASSET/ref["path"]
                assert pin(target)==ref,target
                files.append(target)
        if folder.name.startswith("inventory-"):
            files.extend(folder.glob("*.npz"))
            files.extend(folder.glob("*.prediction.json"))
            files.extend(folder.glob("labels-*.json"))
            for directory in folder.iterdir():
                if directory.name not in {"jobs","tmp"} and directory.is_dir():
                    files.extend(p for p in directory.iterdir() if p.is_file())
    return results,files


def main():
    parser=ArgumentParser(description=__doc__)
    operation=parser.add_mutually_exclusive_group()
    operation.add_argument("--archive",action="store_true")
    operation.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    if args.verify:
        archive=read(HERE/"archive.json")
        manifest=verify_inputs()
        assert archive["panels"]==sha(PANELS) and archive["policy"]==manifest["policy"]
        for name,digest in archive["research_files"].items():
            assert text_sha(HERE/name)==digest,name
        index=read(HERE/"external-index.json")
        assert len(index)==archive["external_files"]
        for ref in index:
            assert pin(ASSET/ref["path"])==ref,ref["path"]
        print(f'{archive["external_files"]} external files verified')
        return
    data,paths=collect()
    for key,value in data.items():
        d=value.get("result",{})
        j=value["job"]
        print(key,f'exit={j["exit"]} active={j["active_after"]}',
              'exact='+str(d.get("exact")) if "exact" in d else '',
              f'window={d["wall_s"]:.2f}s' if "wall_s" in d else '')
    if args.archive:
        assert all(v["job"]["active_after"]==0 for v in data.values())
        assert all(log.parent.name in data for log in ROOT.glob("*/run_stage-*.log"))
        index=[pin(p) for p in sorted(set(paths))]
        input_archive=read(PREVIOUS/"archive.json")
        research_files={"summary.json":write("summary.json",data),
                        "external-index.json":write("external-index.json",index)}
        write("archive.json",dict(base=BASE,policy=input_archive["policy"],panels=input_archive["panels"],
            external_root=ROOT.relative_to(ASSET).as_posix(),jobs=len(data),external_files=len(index),
            external_bytes=sum(p["bytes"] for p in index),research_files=research_files,
            nonzero_jobs={k:v["job"]["exit"] for k,v in data.items() if v["job"]["exit"]}))
        print(len(index),sum(p["bytes"] for p in index))


if __name__=="__main__":
    main()

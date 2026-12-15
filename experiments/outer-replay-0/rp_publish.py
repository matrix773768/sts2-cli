"""Build a small local evidence index. No stock assets or private native tapes in Git."""
import csv
import io
import gzip
import json
from collections import Counter
from pathlib import Path
from rp_env import *
from rp_report import summarize,read as stdread
from rp_run import put

OUT=HERE/"results"


def write(path,value):
    target=OUT/path
    target.parent.mkdir(exist_ok=True,parents=True)
    data=(json.dumps(value,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode() if str(path).endswith(".gz")
          else (json.dumps(value,ensure_ascii=False,indent=1,sort_keys=True)+"\n").encode("utf8"))
    if str(path).endswith(".gz"):
        data=gzip.compress(data,compresslevel=6,mtime=0)
    if target.exists():
        assert data==target.read_bytes(),target
    else:
        tmp=target.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.rename(target)


def csvtable(name,rows):
    f=io.StringIO()
    writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    dst=OUT/name
    data=f.getvalue().encode("utf8")
    if dst.exists():
        assert dst.read_bytes()==data
    else:
        dst.write_bytes(data)


def package(name,tag):
    path=JOB/"audit"/(name+".json.gz")
    original=stdread(path)
    report=summarize(original)
    write(name+"/report.json",report)
    csvtable(name+"/worlds.csv",report["worlds"])
    # The readback has per-attempt summaries, not full state or hidden RNG arrays.
    write(name+"/records.json.gz",original)
    witness=JOB/"witness"/tag/"index.json.gz"
    w=stdread(witness)
    assert w["panel"]==original["manifest"]
    hits={(r["arm"],r["seed"],r["first_cpu"]) for r in report["worlds"] if r["solved"]}
    assert {(a,b) for a,b,_ in hits}=={(x["arm"],x["seed"]) for x in w["cases"]
                                            if x["status"]=="Victory" and x["inside"]}
    write(name+"/paths.json.gz",w)
    write(name+"/sources.json",dict(results=pin(path),witness=pin(witness)))
    print(name,len(original["groups"]),len(hits),report["pairs"])


def engineering():
    write("engineering/tactical.json",stdread(JOB/"diagnostic/diagnostic1/outcomes.json"))
    for path in ("start.json","partitions.json","warning.json","build1/backend.json","build3/backend.json",
                 "smoke/s01/passed.json","smoke/s03/passed.json","dose/dose1/result.json","dose/dose3/result.json",
                 "reproduction/c1/verified-rejection.json","audit/stress2.json.gz"):
        data=stdread(JOB/path)
        if path=="start.json":
            sample=data["sample"]
            data["sample"]={k:sample[k] for k in ("free_bytes","power","mem")}
        write("engineering/"+path,data)
    problems={}
    for name in ("stress1","development","development2","development3"):
        home=JOB/"panels"/name
        x=read(home/"quarantine.json")
        problems[name]=dict(seed=x["seed"],arm=x["arm"],time=x["stamp"],raw=pin(home/"quarantine.json"),
            published=len(list(home.glob("*/*/*.receipt.json"))),plan=pin(JOB/"plans"/(name+".json")))
    proof=JOB/"reproduction"
    repaired=stdread(proof/"repaired1/passed.json.gz")["profile"]["labels"]
    refusal=stdread(proof/"crystal1/refusal.json.gz")["record"]
    tech=stdread(proof/"qrepaired/passed.json.gz")["query"]
    assert refusal["verified"] and len(refusal["world"]["tape"])==410 and tech["rejected"]=="DECIMILLIPEDE_ELITE"
    write("engineering/isolation.json",dict(batches=problems,setup=[[t["enemy"],t["assigned"],t["entry"]] for t in repaired],
            crystal=dict(status=refusal["status"],real=refusal["world"]["steps"],attempted=refusal["world"]["attempted_tape"]),
            refusal=dict(enemy=tech["rejected"],attempts=len(tech["stderr"])),
            rechecks=[pin(proof/p) for p in ("repaired1/passed.json.gz","crystal1/refusal.json.gz",
            "c2/passed.json.gz","qrepaired/passed.json.gz")]))
    for group in ("development4",):
        if (JOB/"panels"/group).exists():
            records=[read(p) for p in (JOB/"panels"/group).glob("*/*/revalidated.json")]
            write("engineering/restore.json",dict(source="development3",destination=group,
                    verified=sum(v["n"] for v in records),cpu=sum(v["cpu"] for v in records),
                    readback_cpu=sum(v["readback_cpu"] for v in records)))


def training(tag):
    d=JOB/"models"/tag
    gate=JOB/"diagnostic/gate1/result.json"
    if gate.exists():
        info=stdread(gate)
        write("engineering/gate.json",dict(summary=info,settings=stdread(open_pin(info["plan"])),ref=pin(gate)))
    for name in ("evaluation.json","weights.json.gz"):
        if (d/name).exists():
            write("learning/"+name,stdread(d/name))
    side=JOB/"audit/holdout-cutoff.json"
    if side.exists():
        write("learning/technical.json",stdread(side))
    if (d/"evaluation.json").exists():
        from rp_prediction import analyze
        details=analyze(stdread(JOB/"audit/holdout.json.gz"),stdread(d/"weights.json.gz"),
                        stdread(d/"evaluation.json"))
        write("learning/diagnostics.json",details)


def late(tag):
    d=JOB/"diagnostic"/tag
    summary=stdread(d/"result.json")
    plan=stdread(open_pin(summary["plan"]))
    assert plan["roots"][:len(summary["rows"])]==[
        {k:r[k] for k in ("seed","arm","index","ref")} for r in summary["rows"]]
    write("engineering/hp-control.json",dict(summary=summary,settings=plan,ref=pin(d/"result.json")))


def resources():
    tasks=[]
    for path in sorted((JOB/"tasks").iterdir()):
        record,=(path/"jobs").glob("*.json")
        info=read(record)
        assert info["active_after"]==0 and info["stop"]<=END.timestamp()
        samples=info["samples"]
        tasks.append(dict(task=path.name,ref=pin(record),log=pin(path/info["log"]),
            code=pin(path/"code.json"),**{k:info[k] for k in ("module","args","start","stop","exit","forced",
            "active_before_drain","active_after","cpu","peak_mb","deadline_fired")},
            free=min(s["free_bytes"] for s in samples),ac=all(s["power"]["ac"]==1 for s in samples),
            load=max(s["mem"]["load"] for s in samples)))
    return tasks


def close():
    check()
    verify_backend()
    tasks=resources()
    assert tasks and all(x["active_after"]==0 for x in tasks)
    menus=JOB/"diagnostic/menus1/result.json"
    if menus.is_file():
        write("learning/menus.json",dict(data=stdread(menus),source=pin(menus)))
    # Account only this isolated batch. All historical roots remain untouched.
    bydir=Counter()
    files=Counter()
    for root,dirs,names in os.walk(JOB):
        parent=Path(root)
        parts=parent.relative_to(JOB).parts
        key=parts[0] if parts else "."
        for name in names:
            f=parent/name
            bydir[key]+=f.stat().st_size
            files[key]+=1
    summary=dict(root=JOB.relative_to(ASSET).as_posix(),start=START.isoformat(),stop=now().isoformat(),
        deadline=END.isoformat(),cpu=sum(x["cpu"] for x in tasks),active_after=sum(x["active_after"] for x in tasks),
        forced=sum(x["forced"] for x in tasks),minimum_free=min(x["free"] for x in tasks),
        final_free=shutil.disk_usage(ASSET).free,ac=all(x["ac"] for x in tasks),peak_load=max(x["load"] for x in tasks),
        peak_single_job_mb=max(x["peak_mb"] for x in tasks),assets_before_close=dict(bydir),
        counts_before_close=dict(files),jobs=tasks,backend_unchanged=True)
    write("resources.json",summary)
    manifest={p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob("*")) if p.is_file() and p.name!="manifest.json"}
    write("manifest.json",manifest)
    print(put(JOB/"closed.json",dict(manifest=sha(OUT/"manifest.json"),files=manifest,summary=summary)))


if __name__=="__main__":
    check()
    if sys.argv[1]=="engineering":
        engineering()
    elif sys.argv[1]=="training":
        training(sys.argv[2])
    elif sys.argv[1]=="late":
        late(sys.argv[2])
    elif sys.argv[1]=="package":
        package(*sys.argv[2:])
    elif sys.argv[1]=="close":
        close()
    else:
        raise ValueError(sys.argv[1])

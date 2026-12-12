"""Publish small reproducible receipts and a hash index, after the production guards drain."""
from collections import Counter,defaultdict
from datetime import datetime
from hashlib import sha256
from time import time,sleep,perf_counter
from pathlib import Path
import gzip
import os
import sys
import orjson
from rl2_env import ASSET,JOB,START,END,HERE,ONE,OLD,BASE,pin,open_pin,read,save,verify_backend,exclusive

AUD=JOB/"audit"
PROJECT=HERE.parents[1]
RECORDS=["start","witness","history","dose","seal","recovery","profile/coverage","profile/inventory","profile/inventory-detail",
         "profile/design","profile/fit","profile/metrics","profile/delta","profile/cross","profile/cross-plan",
         "long/data","long/results","deploy/train","deploy/freeze","deploy/live-result","audit/paired",
         "stage/det-results","stage/sample-results","stage/pilot-results","replication/schedule","replication/summary",
         "replication/paired","replication/focus","camp-extra/plan","camp-extra/results",
         "speed","speed-long","speed-factors","smoke-speed","speed-history"]


def publish(file,data):
    raw=orjson.dumps(data,option=orjson.OPT_SORT_KEYS)
    if file.endswith(".gz"):
        raw=gzip.compress(raw,6,mtime=0)
    else:
        raw+=b"\n"
    (HERE/file).write_bytes(raw)


def checkpoints():
    import torch
    from rl_policy import ActorCritic
    torch.set_num_threads(1)
    reports={}
    logical=transitions=0
    for arm in "ABCD":
        previous=read(JOB/f"models/{'A' if arm=='A' else 'B'}0.json")["checkpoint"]
        for g in range(1,4):
            name=arm+str(g)
            report=read(JOB/f"checkpoints/{name}.json")
            batch=read(AUD/(report["block"]+".json"))
            assert report["parent"]==previous and report["updates"]==192 and len(report["epochs"])==2
            assert report["experience"]==batch["experience"] and report["decisions"]==batch["sampled"]
            assert report["generation"]==g and report["checkpoint"]==read(JOB/f"models/{name}.json")["checkpoint"]
            plan=read(JOB/"panels"/report["block"]/"plan.json")
            assert read(open_pin(plan["spec"]["model"]))["checkpoint"]==previous
            data=torch.load(open_pin(report["checkpoint"]),weights_only=False,map_location="cpu")
            m=ActorCritic()
            m.load_state_dict(data["model"])
            optimizer=torch.optim.Adam(m.parameters())
            optimizer.load_state_dict(data["optimizer"])
            assert all(int(row["step"])==g*192 for row in optimizer.state.values())
            assert data["arm"]==arm and data["parent"]==previous and data["experience"]==report["experience"]
            assert all(torch.isfinite(t).all() for t in m.parameters())
            previous=report["checkpoint"]
            reports[name]=report
            logical+=batch["resolved"]
            transitions+=batch["sampled"]
    assert len({reports[arm+"1"]["experience"] for arm in "BCD"})==1
    assert len({item["checkpoint"]["sha256"] for item in reports.values()})==12
    publish("checkpoints.json",reports)
    return dict(logical_resolved=logical,transitions=transitions,updates=12*192)


def evidence():
    checks=checkpoints()
    for record in RECORDS:
        publish(record.replace("/","-")+".json",read(JOB/(record+".json")))
    files={p.stem:read(p) for p in AUD.glob("*.json") if p.stem!="paired"}
    publish("capability.json.gz",files)
    stats={}
    groups=defaultdict(Counter)
    all_domains={}
    problems=[]
    for folder in sorted((JOB/"panels").iterdir()):
        name=folder.name
        plan=read(folder/"plan.json")
        result=read(folder/"result.json")
        assert open_pin(result["plan"])==folder/"plan.json"
        spec=plan["spec"]
        assert spec["name"]==name
        if spec["model"]:
            open_pin(spec["model"])
        seeds=plan["seeds"]
        assert seeds==list(range(seeds[0],seeds[0]+len(seeds)))
        assert len(seeds)==result["families"]==sum(result["status"].values())
        assert result["effective"]==result["status"].get("Death",0)+result["status"].get("Boss2Clear",0)
        assert result["full"]==result["effective"]+result["status"].get("ActionLimit",0)
        if not name.startswith("perf-"):
            counts=files[name]["totals"]
            assert counts["resolved"]==result["effective"] and counts["full"]==result["full"]
            assert counts["assigned"]==result["families"]
        else:
            counts=dict(assigned=result["families"],full=result["full"],resolved=result["effective"])
        native=[n%(2**32) for n in seeds]
        assert len(native)==len(set(native))
        if name.startswith("train-"):
            domain=name[-1]
        elif name.startswith("extra-camp"):
            domain="rep"+name[-1]
        else:
            domain=name.split("-")[0]
        if domain not in ("perf","pilot"):
            assert all_domains.setdefault(domain,set(native))==set(native)
        category="extra-camp" if name.startswith("extra-camp") else name.split("-")[0]
        groups[category].update(counts)
        stats[name]=dict(spec=spec,first=seeds[0],native_first=native[0],last=seeds[-1],result=result)
        if counts["assigned"]>counts["resolved"]:
            for seed in seeds:
                item=read(folder/f"{seed}.receipt.json")
                if item["effective"]:
                    continue
                r=read(open_pin(item["file"]))["worlds"][0]
                problems.append(dict(name=name,seed=seed,status=r["status"],full=r["full"],ref=item["file"],
                    quarantine=r.get("quarantine"),end=r.get("ending")))
    history=set()
    for d in (OLD,ONE):
        for ref in read(d/"external-index.json.gz"):
            if ref["path"].endswith(".receipt.json"):
                value=Path(ref["path"]).name.split(".")[0]
                if value.isdigit():
                    history.add(int(value)%(2**32))
    for k,domain in all_domains.items():
        assert not domain&history
        history.update(domain)
    assert len(problems)==sum(c["assigned"]-c["resolved"] for c in groups.values())
    assert groups["train"]["assigned"]==7680 and groups["det"]["assigned"]==6144 and groups["sample"]["assigned"]==1536
    assert groups["rep0"]["assigned"]==groups["rep1"]["assigned"]==9216
    assert read(JOB/"models/matched-camp.json")==read(open_pin(read(ONE/"models.json")["matched-camp"]["file"]))
    publish("panels.json",stats)
    publish("exceptions.json",problems)
    return dict(groups=groups,checks=checks,unresolved=len(problems),independent_domains={k:len(v) for k,v in all_domains.items()})


def guards():
    jobs=[]
    for root in ("panels","queries"):
        for f in sorted((JOB/root).glob("*/jobs/*.json")):
            r=read(f)
            assert r["active_after"]==0 and not r["forced"],f
            jobs.append(dict(group=root,name=f.parents[1].name,
                **{k:r[k] for k in ("start","stop","pid","cpu","peak_mb","exit","forced","active_after")}))
    q={f.parent.name:read(f)["cases"] for f in (JOB/"queries").glob("*/resources.json")}
    assert sum(q.values())==18616 and q["stage-pilot"]==0 and len(q)==6
    return jobs,q


def index():
    started=perf_counter()
    files=[]
    for folder,_,names in os.walk(JOB):
        if folder==str(JOB/"locks"):
            continue
        for name in names:
            path=Path(folder)/name
            assert path.suffix not in (".tmp",".partial",".writing",".part"),path
            raw=path.read_bytes()
            files.append(dict(path=path.relative_to(ASSET).as_posix(),bytes=len(raw),sha256=sha256(raw).hexdigest()))
    files.sort(key=lambda v:v["path"])
    publish("external-index.json.gz",files)
    lookup={r["path"]:r for r in files}
    assert len(lookup)==len(files)
    seen=0
    for f in (JOB/"panels").glob("*/*.receipt.json"):
        rec=orjson.loads(f.read_bytes())
        ref=rec["file"]
        assert lookup[ref["path"]]==ref
        seen+=1
    assert seen==sum(r["result"]["families"] for r in read(HERE/"panels.json").values())
    return dict(file_count=len(files),index_s=perf_counter()-started,stable_bytes=sum(x["bytes"] for x in files),
                index_sha256=sha256((HERE/"external-index.json.gz").read_bytes()).hexdigest())


def seal():
    verify_backend()
    evidence_summary=evidence()
    jobs,queries=guards()
    (JOB/"monitor.done").touch(exist_ok=True)
    for _ in range(90):
        try:
            with exclusive("telemetry"):
                break
        except OSError:
            sleep(1)
    else:
        raise TimeoutError("monitor still holds job lock")
    host=[orjson.loads(line) for line in (JOB/"host.jsonl").read_bytes().splitlines()]
    assert all(r["power"]["ac"]==1 for r in host) and not (JOB/"halt.json").exists()
    report=index()
    peak=max(report["stable_bytes"],max(r["bytes"] for r in host))
    assert peak<10_000_000_000 and time()<END.timestamp()
    archive=dict(root=JOB.relative_to(ASSET).as_posix(),base=BASE,**report,**evidence_summary,
        jobs=jobs,queries=queries,job_cpu=sum(r["cpu"] for r in jobs),peak_mb=max(r["peak_mb"] for r in jobs),
        host_samples=len(host),min_free=min(r["free"] for r in host),peak_bytes=peak,
        cpu_mean=sum(r.get("cpu",0) for r in host)/len(host),max_memory_load=max(r["mem"]["load"] for r in host),
        start=START.isoformat(),end=datetime.now(END.tzinfo).isoformat(),elapsed=time()-START.timestamp())
    publish("archive.json",archive)
    print(len(jobs),peak,archive["elapsed"],archive["unresolved"],flush=True)


if __name__=="__main__":
    seal()

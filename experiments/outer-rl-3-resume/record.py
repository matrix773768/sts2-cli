"""Seal only durable game evidence, including failed attempts and the recovery ledger."""
from resume_job import *
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from audit3 import compare,extract
import orjson,gzip
import catalog

SKIP={"binding","runtime","locks"}


def publish(name,data):
    path=HERE/name
    raw=orjson.dumps(data,option=orjson.OPT_SORT_KEYS)
    if path.exists():
        assert orjson.loads(gzip.decompress(path.read_bytes()) if name.endswith(".gz") else path.read_bytes())==data
    else:
        with path.open("xb") as out:
            if name.endswith(".gz"):
                out.write(gzip.compress(raw,compresslevel=6,mtime=0))
            else:
                out.write(orjson.dumps(data,option=orjson.OPT_SORT_KEYS|orjson.OPT_INDENT_2)+b"\n")
    return sha256(path.read_bytes()).hexdigest()


def walk(folder):
    with os.scandir(folder) as entries:
        for item in entries:
            if folder==JOB and item.name in SKIP:
                continue
            path=Path(item.path)
            if item.is_dir():
                yield from walk(path)
            else:
                yield path,item.stat()


def manifest():
    bound={}
    for p in sorted((JOB/"binding").glob("*.json.gz")):
        b=read(p)
        assert b["plan"]==pin(JOB/f'panels/{b["name"]}/plan.json')
        for ref,modified in b["files"]:
            assert ref["path"] not in bound
            bound[ref["path"]]=(ref,modified)
    refs,extras=[],[]
    for path,st in walk(JOB):
        key=path.relative_to(ASSET).as_posix()
        if key in bound:
            ref,mtime=bound.pop(key)
            assert st.st_size==ref["bytes"] and st.st_mtime_ns==mtime
            refs.append(ref)
        else:
            extras.append(path)
    assert not bound
    with ThreadPoolExecutor(4) as pool:
        refs.extend(pool.map(pin,extras))
    refs.sort(key=lambda d:d["path"])
    return refs


def reports(folder):
    return {p.stem:read(p) for p in sorted((JOB/folder).glob("*.json"))}


def stopped_panel():
    """Audit receipts in their original positions. Never synthesize a complete result."""
    folder=JOB/"panels/repeat-road"
    plan=read(folder/"plan.json")
    scope=read(JOB/"scope-plan.json")["plan"]
    assert not (folder/"result.json").exists() and not (JOB/"analysis/repeat-road.json.gz").exists()
    assert plan["seeds"]==list(range(scope["first"],scope["first"]+scope["n"]))
    assert read(open_pin(plan["spec"]["model"]))==scope["models"]["repeat-road"]
    stop=read(folder/"stop.json")
    assert stop["power"]["ac"]==0 and read(JOB/"halt.json")["power"]["ac"]==0
    present={int(f.name.split(".")[0]) for f in folder.glob("*.receipt.json")}
    assert present=={int(f.name.split(".")[0]) for f in folder.glob("*.json.gz")}
    assert present.issubset(plan["seeds"]) and len(present)==659
    seeds=sorted(present)
    total,proof,digest=Counter(),Counter(),sha256()
    def verify(seed):
        _,r=catalog.check((folder,seed,plan["spec"]))
        key,row,counts,_,outcome,spec=extract(r["file"])
        assert key==seed and spec==plan["spec"] and r["status"]==[outcome]
        assert r["effective"]==int(row is not None)
        return r,counts
    with ThreadPoolExecutor(3) as pool:
        for r,counts in pool.map(verify,seeds):
            total.update(receipts=1,full=r["full"],effective=r["effective"])
            proof.update(counts)
            digest.update(bytes.fromhex(r["file"]["sha256"]))
    return dict(name="repeat-road",planned=len(plan["seeds"]),stop=stop,totals=dict(total),
                excluded_from_rates=True,proof=dict(proof),experience=digest.hexdigest(),
                retained=seeds,missing=[s for s in plan["seeds"] if s not in present])


def evidence():
    verify_backend()
    start=read(JOB/"start.json")
    assert start["official"]==sha256(POLICY.read_bytes()).hexdigest()
    assert start["backend"]==BACKEND and start["base"]==BASE
    restore=read(JOB/"restore.json")
    assert len(restore["retained"])==529 and restore["rerun"]==read(FIRST/"recovery.json")["partial"]["missing"]
    assert not set(restore["retained"])&set(restore["rerun"])
    panels,proof,all_status={},Counter(),Counter()
    partial=stopped_panel()
    domains={}
    for f in sorted((JOB/"panels").glob("*/plan.json")):
        name=f.parent.name
        if name==partial["name"]:
            continue
        plan=read(f)
        spec=plan["spec"]
        seeds=set(plan["seeds"])
        assert len(seeds)==len(plan["seeds"])
        if spec["model"]:
            open_pin(spec["model"])
        result=read(f.parent/"result.json")
        assert pin(f)==result["plan"] and spec["name"]==name
        arm=name.split("-")[0]
        key=arm if "-" in name else ("ppo" if name.startswith(("weak","free")) else "branch")
        if key=="matrix":
            assert seeds==set(range(3185000000,3185001024))
            key="repeat"
        domains.setdefault(key,set()).update(seeds)
        binding=read(JOB/f"binding/{name}.json.gz")
        if spec["roots"]:
            pair=read(JOB/f"pairs/{name}.meta.json")
            item=dict(pair_rows=pair["rows"],ancestors=result["families"],proof=pair["counts"])
        else:
            data=read(JOB/f"analysis/{name}.json.gz")
            assert data["plan"]==result["plan"] and data["n"]==result["effective"]
            assert data["status"]==result["status"] and [r[0] for r in data["rows"]]==plan["seeds"]
            item={k:v for k,v in data.items() if k not in ("rows","plan","name","status")}
            if name.startswith(("weak","free")):
                tag=("X" if name.startswith("free") else "W")+name[-1]
                c=read(JOB/f"checkpoints/{tag}.json")
                assert binding["experience"]==c["experience"] and c["decisions"]==sum(r["sample"] for r in data["decisions"].values())
        proof.update({k:item["proof"].get(k,0) for k in ("b","c","fights","rejected")})
        all_status.update(result["status"])
        panels[name]=dict(**item,result=result,spec=spec,first=min(seeds),last=max(seeds))
    for key,a in domains.items():
        for second,b in domains.items():
            if key!=second:
                assert not a.intersection(b),(key,second)
    assert len(panels)==31 and not (JOB/"final-plan.json").exists()
    assert not (JOB/"panels/repeat-late").exists()
    assert all(not (JOB/"panels"/name).exists() for name in ("final-winner","final-legacy","branch0"))
    assert set(partial["retained"]).issubset(domains["repeat"])
    for value in reports("comparisons").values():
        a,b=[read(JOB/f"analysis/{value[key]}.json.gz") for key in ("left","right")]
        test=compare(a,b)
        assert all(value[k]==v for k,v in test.items())
    host=[orjson.loads(line) for line in (JOB/"host.jsonl").read_bytes().splitlines()]
    timings=dict(samples=len(host),peak_bytes=max(r["bytes"] for r in host),max_mem=max(r["mem"]["load"] for r in host),
                 free_min=min(r["free"] for r in host),last=datetime.fromtimestamp(host[-1]["time"],END.tzinfo).isoformat())
    counts={k:sum(x["result"][k] for x in panels.values()) for k in ("families","full","effective","bytes")}
    assert counts["effective"]==all_status["Death"]+all_status["Boss2Clear"]
    counts["fresh_worlds"]=sum(all_status.values())-len(restore["retained"])
    counts["fresh_full"]=counts["full"]-len(restore["retained"])
    counts["fresh_effective"]=counts["effective"]-len(restore["retained"])
    return dict(base=BASE,job=JOB.relative_to(ASSET).as_posix(),start=start["begin"],deadline=start["end"],
            timings=timings,counts=counts,proof=dict(proof),status=dict(all_status),retained=len(restore["retained"]),
            unique={k:len(d) for k,d in domains.items()},panels=panels,primary=None,
            partial=partial,closure="user_ended_after_power_stop")


def seal():
    assert (JOB/"monitor.done").exists()
    assert (JOB/"halt.json").exists()
    info=evidence()
    refs=manifest()
    info["index"]=dict(files=len(refs),size=sum(r["bytes"] for r in refs),
                       sha256=publish("external-index.json.gz",refs))
    publish("results.json",info)
    publish("paired.json",reports("comparisons"))
    publish("switches.json.gz",reports("switches"))
    publish("menus.json",dict(details=reports("details"),roads=reports("roads")))
    publish("records.json", {p.stem:read(p) for p in sorted(JOB.glob("*.json"))
                              if p.stem not in ("start","restore")})
    publish("training-models.json.gz",dict(models=reports("models"),learn=reports("learn"),
          pairs={p.stem:read(p) for p in sorted((JOB/"pairs").glob("*.meta.json"))},checkpoints=reports("checkpoints")))
    print(info["counts"],info["status"],info["timings"],info["index"],flush=True)


if __name__=="__main__":
    seal()

"""Summarize immutable receipts and cost by Job, without touching historical assets."""
from os0_analysis import data,write,HERE,ROOT
from collections import Counter
import gzip
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import shutil
import orjson

REPO=HERE.parents[1]
ASSET=ROOT.parents[2]
TZ=timezone(timedelta(hours=8))


def check(ref):
    path=ASSET/ref["path"]
    assert path.stat().st_size==ref["bytes"] and sha256(path.read_bytes()).hexdigest()==ref["sha256"]
    return path


def identity(path):
    payload=path.read_bytes()
    return dict(path=path.relative_to(ASSET).as_posix(),bytes=len(payload),sha256=sha256(payload).hexdigest())


def time_of(seconds):
    return datetime.fromtimestamp(seconds,TZ).isoformat(timespec="seconds")


def review_jobs():
    logs=[]
    for file in sorted([*ROOT.glob("jobs/*/jobs/*.json"),*ROOT.glob("battles/*/jobs/*.json")]):
        x=data(file)
        assert not x["active_after"] and not x["forced"] and not x["deadline_fired"]
        samples=x["samples"]
        assert all(s["power"]["ac"]==1 and s["free_bytes"]>150_000_000_000 for s in samples)
        row=dict(name=file.parents[1].name,stage=x["module"],code=x["exit"],argv=x["args"] if x["module"]!="campaign" else [],
                 wall=x["stop"]-x["start"],cpu=x["cpu"],start=time_of(x["start"]),end=time_of(x["stop"]),
                 free_min=min(s["free_bytes"] for s in samples),samples=len(samples),peak_mb=x["peak_mb"],
                 active_after=x["active_after"],forced=x["forced"],job=identity(file))
        if x["module"]=="campaign":
            assert x["exit"]==0
            p=file.parents[1]
            result=data(p/"result.json")
            phase,=result["phases"]
            probes=[orjson.loads(line) for line in (p/"probes.jsonl").read_bytes().splitlines()]
            assert probes[0]["position"]=="before" and probes[-1]["position"]=="after"
            assert all([q["case"] for q in y["native"]]==[71,21] for y in probes)
            assert result["workers"]==len(phase["lanes"])==12
            row.update(full=result["completed"],warm=phase["wall_ns"]/1e9,warm_cpu=phase["cpu_s"],
                full_per_second=result["completed"]/row["wall"],warm_per_second=result["completed"]*1e9/phase["wall_ns"],
                probes=[dict(position=y["position"],wall=(y["end"]-y["start"])/1e9,
                    native_ms=[(q["native_ns"]+q["proof_ns"])/1e6 for q in y["native"]]) for y in probes])
        logs.append(row)
    return sorted(logs,key=lambda v:v["start"])


def rejected_samples(rows,refs):
    # An internal public mismatch is a refusal to quote. It cannot alter the move.
    out=[]
    for row in rows:
        if not row["b_rejected"]:
            continue
        ref=refs[row["fingerprint"]]
        proof=orjson.loads(gzip.decompress(check(ref).read_bytes()))["proof"]
        failures=[]
        for b in proof["conditional_B"]:
            for s in b["samples"]:
                if s["verified"]:
                    continue
                assert b["quote"] is None and not b["applied"]
                failures.append(dict(step=b["step"],status=s["status"],failure=s.get("failure"),
                    fields=s.get("rejected_public_fields"),physical=s["physical"]))
        assert len(failures)==row["b_rejected"]
        out.append(dict(file=ref,seed=row["seed"],option=row["option"],fold=row["fold"],k=row["k"],rejected=failures))
    return out


def archive():
    assert not (ROOT/"stop.json").exists()
    base=data(ROOT/"start.json")
    assert sha256((REPO/"configs/rep-battle-official.json").read_bytes()).hexdigest()==base["policy"]
    assert sha256((REPO/"docs/outer-search-0-contract.md").read_bytes()).hexdigest()==base["contract"]
    lock=data(check(data(ROOT/"frozen-time.json")["freeze"]))
    for engine in lock["engines"].values():
        check(engine)
    panels=sorted((ROOT/"plans").glob("*.json.gz"))
    assert len(panels)==10 and len(list((ROOT/"audits").glob("*.json.gz")))==len(panels)
    all_jobs=review_jobs()
    raw_costs=Counter()
    groups={}
    rejected=[]
    physical=Counter()
    seen={}
    members={}
    total=Counter()
    for path in panels:
        name=path.name.split(".")[0]
        home=ROOT/"battles"/name
        item=data(ROOT/"audits"/path.name)
        assert check(item["plan"])==path and check(item["result"])==home/"result.json"
        check(item["job"])
        assert not list(home.glob("*.writing")) and not list(home.glob("*failure.json"))
        refs={}
        for file in sorted(home.glob("lane-*.jsonl")):
            for line in file.read_bytes().splitlines():
                meta=orjson.loads(line)
                ref=meta["file"]
                assert ref["path"]==(home/f'p00-{meta["id"]:05}.json.gz').relative_to(ASSET).as_posix()
                assert (ASSET/ref["path"]).stat().st_size==ref["bytes"]
                assert ref["sha256"] not in refs
                refs[ref["sha256"]]=ref
        assert {x["fingerprint"] for x in item["rows"]}==refs.keys()
        assert len(refs)==item["costs"]["cases"]
        rejected.extend(rejected_samples(item["rows"],refs))
        role=name.rstrip("0123456789")
        members.setdefault(role,set()).update(x["seed"] for x in item["rows"])
        for x in item["rows"]:
            owner=(x["seed"],x["fold"],x["k"])
            for attr in ["actor","world"]:
                label=(attr,x[attr])
                assert seen.setdefault(label,owner)==owner
            assert x["board_hp"]==x["entry"] and x["pre_hp"]>=1
        details=dict(item["totals"],**item["costs"])
        assert details["bytes"]==sum(v["bytes"] for v in refs.values())
        details.update(initial_heals=sum(x["pre_hp"]!=x["board_hp"] for x in item["rows"]),
            missing_progress=sum(x["progress"] is None for x in item["rows"]))
        groups[name]=details
        raw_costs.update({k:v for k,v in details.items() if k not in ("peak_mb","active")})
        physical.update({role:len(refs)})
        total.update({"full_files":len(refs),"full_bytes":sum(v["bytes"] for v in refs.values())})
    assert sum(map(len,members.values()))==len(set.union(*members.values()))==210
    assert len(seen)==2*((16*4+182*64+12*16)*2)
    assert sum(j.get("full",0) for j in all_jobs)==raw_costs["cases"]
    assert physical==dict(pilot=256,dev=15104,confirm=31488,wide=9504)
    assert not list((ROOT/"battles").glob("*/stop.json"))
    files=[]
    volume=0
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        relative=path.relative_to(ROOT)
        volume+=path.stat().st_size
        if relative.parts[0]=="cargo-target" or "tmp" in relative.parts or "temp" in relative.parts:
            continue
        if relative.parts[0]=="battles" and path.name.startswith("p00-"):
            # Large proofs were rehashed at audit, indexed by immutable lane records.
            continue
        if relative.name.endswith(".lock") or relative.name=="closed.json":
            continue
        files.append(identity(path))
    index=HERE/"external-index.json.gz"
    write(index,files)
    now=datetime.now(TZ)
    final=dict(base=base["base"],policy=base["policy"],root=ROOT.relative_to(ASSET).as_posix(),
        start=base["start"],end=now.isoformat(timespec="seconds"),study_bytes=volume,
        contract=base["contract"],ac_at_start=base["sample"]["power"]["ac"],
        ac_samples=sum(j["samples"] for j in all_jobs),
        verifier_cpu=sum(j["cpu"] for j in all_jobs if j["stage"]=="os0_audit"),
        wall=(now-datetime.fromisoformat(base["start"])).total_seconds(),
        free_start=base["sample"]["free_bytes"],free_end=shutil.disk_usage(ROOT).free,
        free_min=min(j["free_min"] for j in all_jobs),warning=(ROOT/"warning.json").exists(),
        total_job_cpu=sum(j["cpu"] for j in all_jobs),job_peak_mb=max(j["peak_mb"] for j in all_jobs),
        job_count=len(all_jobs),job_failed=sum(int(j["code"]!=0) for j in all_jobs),
        jobs=all_jobs,search_totals=raw_costs,physical=physical,batches=groups,full=total,rejected=rejected,
        index=dict(count=len(files),sha256=sha256(index.read_bytes()).hexdigest()),roots={k:len(v) for k,v in members.items()})
    write(HERE/"archive.json",final)
    print(physical,raw_costs,final["total_job_cpu"],final["free_min"])


if __name__=="__main__":
    archive()

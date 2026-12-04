"""Index owned assets and independently check production receipts, labels and deployed physical tapes."""
from identity import *
from collections import Counter

def entry(path):
    return dict(path=path.relative_to(ASSET).as_posix(),size=path.stat().st_size,sha256=sha(path))

def audit_shard(gen,split,receipt):
    record=read(receipt);base=record["first"];counts=Counter();wid=[]
    assert record["policy_sha"]==sha(OUT/"policies"/(record["policy"]+".json"))
    files=[ASSET/e["path"] for e in record["files"]]
    for path,expected in zip(files,record["files"]):assert entry(path)==expected,path
    worlds,labels,menus=[read(p) for p in files]
    assert labels["continuation"]==record["policy"] and len(worlds)==len(labels["worlds"])==len(menus)
    for w,actor,log in zip(worlds,labels["worlds"],menus):
        wid.append(w["world"]);assert w["world"]==actor["world"]==log["world"]
        acts={a[0]:a[1] for f in w["settled"] for a in f["actions"]}
        assert len(acts)==sum(len(f["actions"]) for f in w["settled"])
        assert [(r[0],r[3]) for r in actor["rows"]]==sorted(acts.items())
        assert all(w["tape"][k]==v for k,v in acts.items())
        counts.update(worlds=1,decisions=len(acts),fights=len(w["settled"]),queries=len(log["menus"]),unsupported_picks=w["unsupported"])
        counts["status/"+w["status"]]+=1
        for f in w["settled"]:
            assert f["hp"]>=0 and (f["hp"]==0 or f["win"]) and "after_deck" in f and "before" in f and "after" in f
            counts.update(C=len(f["cs"]),death=not f["win"],potions=f["potions"],empty_belt=not f["before"][3],
                deck_changes=f["deck"]!=f["after_deck"],persistent_changes=f["before"]!=f["after"],loss=f["entry"]-f["hp"],
                negative_labels=sum(b["hp"]<f["hp"] for s,b in f["cs"]))
        for m in log["menus"]:
            counts.update(candidates=len(m["options"]),transitions=m["stats"]["steps"])
            if "chosen" in m:
                seq=m["options"][m["chosen"]]["actions"]
                assert w["tape"][m["step"]:m["step"]+len(seq)]==seq
                counts["chosen_tapes"]+=1
    assert wid==list(range(base,base+len(wid)))
    for k in ("worlds","decisions","fights","C","queries","candidates","transitions"):assert counts[k]==record["counts"][k],(gen,split,base,k)
    assert labels["counts"].get("decisions",0)==counts["decisions"] and labels["fights"]==counts["fights"]
    return dict(receipt=entry(receipt),files=record["files"],first=base,worlds=wid,counts=counts,seconds=record["seconds"],policy=record["policy"],label_counts=labels["counts"])

def experience(gen):
    totals={};all_ids=set();index=[]
    for split in ("dev","train","hold"):
        receipts=sorted((DATA/(gen+"-index")/split).glob("*.json"))
        if not receipts:continue
        ct=Counter();labels=Counter();secs=0.;ids=set()
        for i,p in enumerate(receipts):
            cached=LOG/"index-audit"/gen/split/p.name
            if cached.exists():
                r=read(cached);assert r["receipt"]==entry(p)
            else:
                try:r=audit_shard(gen,split,p)
                except Exception as exc:
                    write(LOG/f"witness-index-{gen}-{split}-{p.name}",dict(receipt=str(p),error=repr(exc)));raise
                write(cached,r)
            assert not ids.intersection(r["worlds"]);ids.update(r["worlds"])
            index.append(dict(split=split,**r));ct.update(r["counts"]);labels.update(r["label_counts"]);secs+=r["seconds"]
            if i%128==0:print(gen,split,i,len(receipts),flush=True)
        assert not ids.intersection(all_ids);all_ids.update(ids)
        totals[split]=dict(counts=ct,labels=labels,shards=len(receipts),first=min(ids),last=max(ids),shard_worker_seconds=secs)
    write(OUT/(gen+"-experience-index.json.gz"),index)
    write(OUT/(gen+"-experience-totals.json"),dict(splits=totals,verified=time.time(),policy=read(OUT/(gen+"-producer.json"))["config"]))

def sealed_sources():
    pins={}
    for name in ("g1-producer","g2-producer"):
        source=OUT/(name+".json")
        if source.exists():pins.update(read(source)["source_hashes"])
    runtime=OUT/"public-runtime-end-to-end.json"
    if runtime.exists():pins[(HERE/"exact_score.py").relative_to(REPO).as_posix()]=read(runtime)["source_sha"]
    paths=set(pins)
    paths.update((HERE/code).relative_to(REPO).as_posix() for code in ("cached.rs","observe.rs","visible.rs","tape_audit.rs","build_native.py"))
    rows={}
    for name in sorted(paths):
        data=(REPO/name).read_bytes();digest=hashlib.sha256(data).hexdigest()
        if name in pins:assert digest==pins[name],name
        rows[name]=dict(sha256=digest,utf8=data.decode("utf8"))
    write(OUT/"sealed-source-bytes.json.gz",rows)

def files():
    sealed_sources()
    p=read(OUT/"protocol.json")
    for row in p["frozen"].values():
        found=entry(ASSET/row["path"]);assert found["sha256"]==row["sha256"] and found["size"]==row["size"]
    weights=[entry(x) for x in sorted(MODEL.glob("*.pt"))]
    builds={e.name:entry(e/"target/release/rep12b.exe") for e in sorted((ASSET/"engine-builds").glob("rep12b-*")) if (e/"target/release/rep12b.exe").exists()}
    write(OUT/"model-index.json",dict(weights=weights,policies={x.stem:read(x) for x in sorted((OUT/"policies").glob("*.json"))},native=builds,historical=p["frozen"]))
    entries=[];cache_path=LOG/"asset-hashes-cache.json.gz"
    volatile={cache_path.name}
    if not (LOG/"host-final.json").exists():volatile.update(("resources.jsonl","quiet-sensors.json","aggregate-cpu.jsonl"))
    prev=read(cache_path) if cache_path.exists() else {};updated={}
    for parent in (LOG,DATA):
        for path in sorted(parent.rglob("*")):
            if not path.is_file() or any(part.startswith("tmp") for part in path.relative_to(parent).parts):continue
            if path.suffix in (".writing",".partial") or path.name in volatile:continue
            stat=path.stat();key=path.relative_to(ASSET).as_posix();stamp=[stat.st_size,stat.st_mtime_ns]
            rec=prev.get(key)
            if rec is None or rec[:2]!=stamp:rec=[*stamp,entry(path)["sha256"]]
            entries.append(dict(path=key,size=stat.st_size,sha256=rec[2]));updated[key]=rec
    write(OUT/"asset-index.json.gz",entries)
    write(cache_path,updated)
    print("indexed",len(entries),sum(r["size"] for r in entries),flush=True)

def compute():
    jobs=[]
    for q in ("queue","queue-quiet"):
        for p in sorted((LOG/q).glob("*.done")):jobs.append(dict(phase=q,tag=p.stem,**read(p)))
    for p in sorted((LOG/"failed-attempts").glob("*/*.json")):
        jobs.append(dict(phase="attempt",tag=p.parent.name+"/attempt-"+p.stem,**read(p)))
    for p in sorted((LOG/"controller-recovery").glob("*/*.done")):
        jobs.append(dict(phase=p.parent.name,tag=p.stem,**read(p)))
    sensors=[json.loads(l) for l in (LOG/"resources.jsonl").read_text().splitlines() if l]
    since=read(OUT/"quiet-envelope.json")["epoch"];quiet=[s["resources"] for s in sensors if s["epoch"]>=since]
    def summarize(vals):
        xs=sorted(v for v in vals if v is not None)
        return dict(n=len(xs),min=xs[0],median=xs[len(xs)//2],p95=xs[min(len(xs)-1,int(.95*len(xs)))],max=xs[-1]) if xs else None
    temp=[(r.get("gpus") or [{}])[0] for r in quiet]
    res=dict(samples=len(quiet),gpu_temp_c=summarize(r.get("temperature_c") for r in temp),gpu_power_w=summarize(r.get("power_w") for r in temp),
             gpu_util_pct=summarize(r.get("utilization_pct") for r in temp),free_ram_mb=summarize(r["ram_mb"] for r in quiet),free_disk_mb=summarize(r["disk_mb"] for r in quiet))
    outcome={q:read(LOG/f) for q,f in (("original","complete.json"),("quiet","complete-quiet.json")) if (LOG/f).exists()}
    accounting=[read(p) for p in sorted((LOG/"process-accounting").glob("*.json"))]
    cpu_path=LOG/"aggregate-cpu.jsonl"
    aggregate=[json.loads(r) for r in cpu_path.read_text().splitlines() if r] if cpu_path.exists() else []
    logical=len(read(OUT/"quiet-envelope.json")["topology"])
    res["recovered_job_cpu_pct"]=summarize(100*((b["user_s"]+b["kernel_s"])-(a["user_s"]+a["kernel_s"]))/(b["epoch"]-a["epoch"])/logical
          for a,b in zip(aggregate,aggregate[1:]) if a["controller"]==b["controller"] and b["epoch"]-a["epoch"]>10)
    res["max_sensor_gap_s"]=max((b["epoch"]-a["epoch"] for a,b in zip(sensors,sensors[1:]) if a["epoch"]>=since),default=0)
    if (LOG/"host-final.json").exists():outcome["host"]=read(LOG/"host-final.json")
    write(OUT/"compute-ledger.json.gz",dict(start=START,gate=GATE,deadline=END,archived=time.time(),jobs=jobs,sensors=sensors,shutdown=outcome,process_accounting=accounting,aggregate_job_cpu=aggregate))
    write(OUT/"compute-summary.json",dict(start=START,gate=GATE,deadline=END,epoch=time.time(),jobs=len(jobs),failures=[j["tag"] for j in jobs if j["exit"]!=0],quiet=res,shutdown=outcome,
          units="Concurrent job intervals overlap. Each is wall time including dependency waits. Shard worker seconds sum parallel work and are not elapsed experiment duration. GPU sample is device-wide; fan speed and acoustic level were not measured."))
    repairs={"freeze":"REP5 capacity binary and metadata were pinned separately; freeze-pins passed.",
             "q-v1-main/attempt-1":"Transient Windows sharing error reading a newly committed shard receipt. The same receipt later verified. Bounded retries were added and the same command, data split and policy resumed.",
             "g1-ranks":"Corrected the diagnostic BLAKE2 digest serialization; g1-ranks-r2 passed on the original development world/menu sampling contract.",
             "watchdog-kill":"Intentional timeout of a parent with a live child; watchdog-proof verified tree drainage."}
    migration={"cache-dev","cache-gate-replay","dependency-status","g1-train","hard-clock-guard","v1-aux","v1-main"}
    bad=[]
    for j in jobs:
        if j["exit"]==0:continue
        tag=j["tag"];log=LOG/(tag+".log")
        reason=repairs.get(tag)
        if tag in migration and j["phase"]=="queue":reason="Original controller drained for the user-requested quiet-mode and physical-clock revision. Committed shards retained."
        if j["phase"].startswith("quiet-controller-"):reason="Tree drained during dispatcher recovery; original logical contract and independent split retained on restart."
        if tag=="q-clock-guard" and "quiet" in outcome:reason="Independent guard terminated as part of the final entire-job-tree shutdown."
        if tag in ("q-close","q-reserve") and "quiet" in outcome and (OUT/"archive-complete.json").exists():
            reason="Final archive already complete. The close request or still-sleeping reserve monitor was drained with its owning controller."
        bad.append(dict(tag=tag,phase=j["phase"],exit=j["exit"],controller_reason=j["reason"],resolution=reason,log_tail=log.read_text(encoding="utf8",errors="replace")[-1200:] if log.exists() else ""))
    write(OUT/"failures.json",dict(jobs=bad,witnesses=[entry(p) for p in sorted(LOG.glob("witness*")) if p.is_file()],
        original_closure=outcome.get("original"),final_closure=outcome.get("quiet")))

if __name__=="__main__":
    if sys.argv[1]=="experience":experience(sys.argv[2])
    elif sys.argv[1]=="smoke":
        for split in ("dev","train"):
            for p in sorted((DATA/"g1-index"/split).glob("*.json"))[:4]:
                audit_shard("g1",split,p)
        print("eight production receipts verified",flush=True)
    elif sys.argv[1]=="files":files()
    else:compute()

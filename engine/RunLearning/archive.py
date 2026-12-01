"""Summarize committed training and the locked independent comparison."""
import argparse
import csv
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import statistics

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WORK=ROOT/"rep5-work"
OUT=HERE.parents[1]/"experiments/m1-rep-5"

def read(p):return json.loads(p.read_bytes())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf8")
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def compress(src,dest):
    with src.open("rb") as f,gzip.open(dest,"wb",compresslevel=5) as g:shutil.copyfileobj(f,g)
def tally(rows):
    return dict(n=len(rows),status=Counter(r["status"] for r in rows),steps=sum(r["steps"] for r in rows),
                mean_floor=statistics.mean(r["floor"] for r in rows) if rows else None,
                reach=[sum(r["act"]>=a for r in rows) for a in (1,2,3)],
                seen=[sum(i in r["boss"] for r in rows) for i in (1,2,3,4)],
                passed=[sum(i in r["pass"] for r in rows) for i in (1,2,3,4)])
def main(run,panel):
    OUT.mkdir(exist_ok=True)
    lock=read(panel/"lock.json")
    from torch import load
    latest=load(panel/"latest/locked.pt",weights_only=False,map_location="cpu")["state"]
    best=load(panel/"best/locked.pt",weights_only=False,map_location="cpu")["state"]
    records=[]
    coverage=[0]*11
    candidates=preview_ns=decisions=0
    strata=Counter()
    with gzip.open(OUT/"updates.jsonl.gz","wt",encoding="utf8") as f:
        for i in range(1,latest["step"]+1):
            r=read(run/f"update-{i:06}.json")
            assert r["step"]==i and r["effective"]==4096
            f.write(json.dumps(r,separators=(",",":"))+"\n")
            for e in r["episodes"]:
                for k,v in enumerate(e["coverage"]):coverage[k]+=v
                candidates+=e["candidates"]
                preview_ns+=e["preview_ns"]
                decisions+=e["steps"]
                if e["task"]=="C":strata[e["stratum"]]+=1
            records.append({k:v for k,v in r.items() if k!="episodes"})
    dev=[]
    with gzip.open(OUT/"development.jsonl.gz","wt",encoding="utf8") as f:
        for p in sorted(run.glob("dev-*.json")):
            i=int(p.stem.split("-")[1])
            if i>latest["step"]:continue
            rows=read(p)
            assert len(rows)==96
            f.write(json.dumps(dict(step=i,episodes=rows),separators=(",",":"))+"\n")
            dev.append(dict(step=i,decisions=i*4096,**tally(rows)))
    save(OUT/"curve.json",dev)
    warm=read(run/"warm.json")
    natural=[json.loads(l) for l in (run/"natural.jsonl").read_bytes().splitlines()]
    compress(run/"natural.jsonl",OUT/"natural.jsonl.gz")
    costs={}
    for folder in ("trial","accept","gate","engineering"):
        p=WORK/folder
        warmup=read(p/"warm.json")
        rows=[read(j) for j in sorted(p.glob("update-*.json"))]
        costs[folder]=dict(warm=warmup["effective"],ppo=sum(r["effective"] for r in rows),
            executed=warmup["executed"]+sum(r["executed"] for r in rows),
            prefix=warmup["prefix_steps"]+sum(r["prefix_steps"] for r in rows))
    conditions=[("cost",0),("end_turn_telegraph_after_block",1),("defend_block",2),
                ("after_defend_telegraph",3),("strike_hp_damage",4),("strike_lethal_target",5),
                ("capped_heal",6),("offered_gold",7),("reflect_amount",8),("hand_strike_subtotal",9),("after_energy",10)]
    stages={p.name:digest(p) for p in sorted(run.glob("stage-*.pt"))}
    candidates_manifest={}
    for name in (k for k in lock if k!="REP4B"):
        p=panel/name/"locked.pt"
        assert digest(p)==lock[name]["sha256"]
        compress(p,OUT/(name+".pt.gz"))
        candidates_manifest[name]=dict(sha256=digest(p),archive=digest(OUT/(name+".pt.gz")))
    for name in ("lock","results","paired","seeds"):
        shutil.copyfile(panel/(name+".json"),OUT/(name+".json"))
    panel_info={}
    with gzip.open(OUT/"independent.jsonl.gz","wt",encoding="utf8") as f:
        for k in lock:
            panel_info[k]=read(panel/k/"deployment.json")
            for mode in ("greedy","sample"):
                rows=read(panel/k/(mode+".json"))
                panel_info[k][mode]=tally(rows)
                for r in rows:f.write(json.dumps(dict(candidate=k,mode=mode,**r),separators=(",",":"))+"\n")
    audits={}
    for name,p in [("migration",WORK/"final-migration/verification.json"),("trained",WORK/"final-controls/verification.json"),
                   ("trajectories",run/"migration.json")]:audits[name]=read(p)
    audits["engineering_invocations"]=[read(p) for p in sorted((WORK/"engineering").glob("invocation*.json"))]
    audits["production_fork_restore"]=dict(parent=read(WORK/"restore-test/parent.json"),
        exit=read(next((WORK/"restore-test").glob("invocation-*.json"))),
        checkpoint_sha256=digest(WORK/"restore-test/latest.pt"))
    restored=WORK/"archive-restore"
    if (restored/"parent.json").exists():
        audits["recommended_latest_restore"]=dict(parent=read(restored/"parent.json"),
            exit=read(next(restored.glob("invocation-*.json"))),checkpoint_sha256=digest(restored/"latest.pt"))
    audits["boundaries"]=read(WORK/"boundaries.json")
    audits["exact_native_migration"]=read(WORK/"native-migration/acceptance.json")
    audits["late_boss_suffix_checks"]=read(WORK/"boss-audit/audit.json")
    audits["engineering_checkpoints"]={p.name:digest(p) for p in (WORK/"engineering").glob("*.pt")}
    save(OUT/"acceptance.json",audits)
    binary=WORK/"target/release/rep4a1.exe"
    compress(binary,OUT/"rep5-worker.exe.gz")
    save(OUT/"manifest.json",dict(archives=candidates_manifest,stages=stages,independent=panel_info,native_sha256=digest(binary),
                                  source={p.name:digest(p) for p in HERE.iterdir() if p.is_file()}))
    compress(run/"warm.json",OUT/"warm.json.gz")
    gpu=[]
    telemetry=run/"gpu.csv"
    if telemetry.exists():
        shutil.copyfile(telemetry,OUT/"gpu.csv")
        with telemetry.open() as f:gpu=list(csv.DictReader(f))
    board_wh=sum(.5*(float(a["board_watts"])+float(b["board_watts"]))*
                 (float(b["elapsed_seconds"])-float(a["elapsed_seconds"]))/3600 for a,b in zip(gpu,gpu[1:]))
    save(OUT/"cost.json",dict(history=7962624,engineering=costs,warm=warm["effective"],
        warm_executed=warm["executed"],warm_prefix=warm["prefix_steps"],updates=len(records),ppo=len(records)*4096,
        production_executed=decisions,committed_elapsed=latest["elapsed"],best_step=best["step"],
        best_rank=best["best"],elapsed_at_best=best["elapsed"],warm_rank=dev[0],
        median_update_s=statistics.median(r["update_s"] for r in records) if records else None,
        prefix=sum(r["prefix_steps"] for r in records),dev_steps=sum(d["steps"] for d in dev),
        peak_cuda_bytes=max((r["ppo"]["peak_gpu_bytes"] for r in records),default=0),
        board_samples=len(gpu),sampled_peak_board_mib=max((int(r["board_mib"]) for r in gpu),default=0),
        sampled_board_wh=board_wh,
        max_parity=max((r["ppo"]["parity"] for r in records),default=0),
        invocations=[read(p) for p in run.glob("invocation*.json")],fault=read(run/"fault.json") if (run/"fault.json").exists() else None,
        all_collected_natural=tally(natural),post_commit_natural=sum(not x["warm"] and x["step"]>=latest["step"] for x in natural),
        classification=strata,coverage={s:dict(known=coverage[k],unknown=candidates-coverage[k]) for s,k in conditions},
        preview_ns_per_candidate=preview_ns/max(candidates,1),preview_total_s=preview_ns*1e-9))
    if latest["last_first"]:
        proof=run/latest["last_first"]
        dest=OUT/"first-natural-A"
        dest.mkdir(exist_ok=True)
        for p in proof.iterdir():
            if p.is_file():compress(p,dest/(p.name+".gz"))
    for origin in (run,*(panel/k for k in lock)):
        for proof in origin.glob("evaluation-win-*"):
            dest=OUT/"evaluation-wins"/origin.name/proof.name
            dest.mkdir(exist_ok=True,parents=True)
            for p in proof.iterdir():
                if p.is_file():compress(p,dest/(p.name+".gz"))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--run",required=True,type=Path)
    p.add_argument("--panel",required=True,type=Path)
    a=p.parse_args()
    main(a.run,a.panel)

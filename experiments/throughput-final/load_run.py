"""Paired physical production probe. Keep every receipt, including startup and drain."""
import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import os
import sys
from common import Archive, EXTERNAL, HERE, TP8, check_disk, sha, write


def panel(kind):
    if kind=="natural":
        source=Archive().get(TP8/"natural-approved/panel.json.gz")
        selected=sorted(source["cases"],key=lambda r:sha(f"throughput-final/natural-v1/{r['menu']['seed']}".encode()))[:256]
        assert len({r["menu"]["seed"] for r in selected})==256
        return {k:source[k] for k in ("policy","proof","binary")} | {"cases":selected}
    source = Archive().get(TP8/"capacity-mixed/panel.json.gz")
    if kind=="menu":
        selected=[]
        for act in (1,2):
            seeds={r["menu"]["seed"] for r in source["cases"] if r["act"]==act}
            ordered=sorted(seeds,key=lambda s:sha(f"final/correction-v1/{s}".encode()))
            selected.extend(r for r in source["cases"] if r["menu"]["seed"] in ordered[:12])
        assert len(selected)==1920
        return {k:source[k] for k in ("policy","proof","binary")} | {"cases":selected}
    by_room = defaultdict(list)
    for row in source["cases"]:
        by_room[row["menu"]["seed"],row["tier"]].append(row)
    chosen = []
    for (_,tier),rows in by_room.items():
        ranked = sorted(rows, key=lambda r: sha(f"throughput-final/v1/{r['id']}".encode()))
        chosen.extend(ranked[:{"N":4,"E":4,"Boss":2}[tier]])
    assert len(chosen)==720
    return {k:source[k] for k in ("policy","proof","binary")} | {"cases":chosen}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job")
    parser.add_argument("arm", choices=("o96","actor","o8","o8-bc"))
    parser.add_argument("--panel",choices=("mixed","natural","menu"),default="mixed")
    args = parser.parse_args()
    assert __debug__ and args.job.isascii() and args.job.replace("-","").isalnum()
    available = check_disk()
    used = sum(p.stat().st_size for p in EXTERNAL.rglob("*") if p.is_file())
    # Includes initialization, 12 lanes and the uncounted part of the evidence.
    reserve = 180_000_000
    expected={"mixed":720,"natural":256,"menu":1920}[args.panel]
    assert used + reserve + expected*160_000 < 1_000_000_000
    sys.path[:0] = [str(HERE.with_name(k)) for k in ("throughput-1.2","throughput-1.1")]
    from affinity_run import Written, SystemMonitor
    from stability_entry import read, open_pin
    import guard
    folder = EXTERNAL / args.job
    (folder/"tmp").mkdir(parents=True,exist_ok=False)
    path = folder/"panel.json.gz"
    roster=panel(args.panel)
    write(path,roster)
    count=len(roster["cases"])
    parent = read(TP8.with_name("throughput-6")/"study.json")["upstream"]
    d = open_pin(parent["d"])
    collector = open_pin(parent["ek"])
    pool = TP8/"native-q8-final/artifact.json"
    open_pin(read(pool)["binary"])
    now = datetime.now(timezone(timedelta(hours=8)))
    os.environ.update(THROUGHPUT_OUTPUT=str(folder),TP_FINAL_LOAD=args.arm,TP3_PROJECTOR=str(d),
                      TP8_ARM="o96",TP8_AUDIT="1",TP71_QUEUE="1",TP6_MODE="actor",TP6_SCORE_ROWS="indexed",
                      TP2_MODE="EK",TP6_SCORE_PROFILE="",TP3_QUEUE="1",TP6_TRACE="",TP71_TRACE="",
                      TMP=str(folder/"tmp"),TEMP=str(folder/"tmp"),PYTHONDONTWRITEBYTECODE="1",
                      FAST1_DEADLINE=(now+timedelta(minutes=10)).isoformat())
    guard.OUT, guard.RAW, guard.HERE = folder,folder,HERE
    write(folder/"launch.json",dict(job=args.job,arm=args.arm,panel=args.panel,start=now.isoformat(),free=available,prior_bytes=used))
    written = Written(folder,12)
    monitor = SystemMonitor()
    write(folder/"environment.json",monitor.inventory())
    def observe(path, gpu=False):
        written.update()
        sample = monitor.sample()
        if sample["free_bytes"]<150_000_000_000 or used+reserve+written.bytes>=1_000_000_000:
            if not (folder/"stop.json").exists():
                write(folder/"stop.json",dict(bytes=written.bytes,free=sample["free_bytes"]))
        return dict(sample, published=written.cases, incremental_bytes=written.bytes)
    guard.win.resources = observe
    try:
        proof_args = ["--study-proof-artifact",str(TP8/"verifier-s8-final/artifact.json")] if args.panel=="natural" else []
        status = guard.supervise("load_probe",["study","--workers","12","--arms","S","--study-panel",str(path),*proof_args,
            "--collector-artifact",str(collector),"--host-mode","D","--pool-artifact",str(pool),
            "--pool-mode","pool","--pool-direct","--pool-blocking-reader","--pool-executors","12","--pool-slots","32"])
    finally:
        monitor.close()
    if status==0:
        written.update()
        assert written.cases==count
    return status


if __name__=="__main__":
    raise SystemExit(main())

"""Repeat the previous Legacy acquisition exactly; never use the repetitions as experience."""
from rl2_env import PREV,HERE,JOB,pin,open_pin,read,save,active
from collections import Counter
from hashlib import sha256
import gzip
import numpy as np
import orjson
import sys
import cohort


def examine(folder,seeds,baseline):
    plan=read(folder/"plan.json")
    result=read(folder/"result.json")
    assert seeds==plan["seeds"] and result["full"]==result["effective"]==len(seeds)
    jobs=[read(p) for p in (folder/"jobs").glob("*.json")]
    job,=jobs
    assert job["active_after"]==job["exit"]==0
    times=[]
    totals=Counter()
    digest=sha256()
    for seed in seeds:
        receipt=read(folder/f"{seed}.receipt.json")
        source=open_pin(receipt["file"])
        row,=orjson.loads(gzip.decompress(source.read_bytes()))["worlds"]
        assert row["resolved"] and row["full"] and seed==row["seed"]
        facts={k:row[k] for k in ["status","tape","metrics","deck","relics","choices","ordinary","ledger","decisions"]}
        verified=row["verified"]
        facts["tapes"]=verified["tapes"]
        facts["counts"]=verified["counts"]
        facts["rejections"]=[[k,t,r["key"],r["status"]] for k,t,r in verified["rejected"]]
        key=sha256(orjson.dumps(facts,option=orjson.OPT_SORT_KEYS)).digest()
        assert baseline.setdefault(seed,key)==key,seed
        digest.update(key)
        totals.update(verified["counts"])
        times.append(source.stat().st_mtime)
    t=sorted(times)
    lo,hi=len(t)//10,9*len(t)//10
    elapsed=job["stop"]-job["start"]
    return dict(seconds=elapsed,rate=len(seeds)/elapsed,central_rate=(hi-lo)/(t[hi]-t[lo]),source=pin(folder/"result.json"),
        cpu_world=job["cpu"]/len(seeds),cpu_occupancy=job["cpu"]/elapsed,peak_mb=job["peak_mb"],timing=pin(
            next((folder/"jobs").glob("*.json"))),digest=digest.hexdigest(),counts=totals)


def main():
    first=PREV/"panels/confirm-legacy"
    seeds=read(first/"plan.json")["seeds"]
    assert seeds==list(range(4201400000,4201402048))
    spec=read(first/"plan.json")["spec"]
    cohort.HERE=HERE/"timing"
    panels={"previous":first}
    for tag in ["old12","mek-old16","old-again12"]:
        active()
        if "--check" not in sys.argv:
            cohort.supervise("perf-"+tag,seeds[0],len(seeds),"legacy")
        folder=JOB/"panels"/("perf-"+tag)
        assert read(folder/"plan.json")["spec"]==dict(spec,name="perf-"+tag)
        panels[tag]=folder
    hashes={}
    report={name:examine(folder,seeds,hashes) for name,folder in panels.items()}
    save(JOB/"speed-history.json",report)
    print({k:v["rate"] for k,v in report.items()})


if __name__=="__main__":
    main()

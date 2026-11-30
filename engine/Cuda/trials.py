"""Run each configuration in its own process and keep cold and steady updates."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPO=Path(__file__).resolve().parents[2]
OUT=Path(os.environ.get("REP3E_RESULTS", REPO/"experiments/m1-rep-3e"))


def read(label):
    return json.loads((OUT/(label+".json")).read_bytes())


def run(label,mode,workers,micro,options,updates=3,extra=()):
    args=[sys.executable,"-B",Path(__file__).with_name("hybrid.py"),label,mode,
          "--workers",str(workers),"--micro",str(micro),"--updates",str(updates),*options,*extra]
    subprocess.run(args,check=True)


def rate(result):
    rows=result["rows"][1:]
    return sum(x["effective"] for x in rows)/sum(x["wall"] for x in rows)


def main(phase):
    for mode in ("B2","C+2"):
        fixed=[r for r in read(mode+"-fixed") if r["precision"]=="fp32" and r["rep"]==1]
        selected=min(fixed,key=lambda x:x["wall_s"])
        micro=selected["micro"]
        options=([] if selected["resident"] else ["--stream"])+(["--pin"] if selected["pinned"] else [])
        if phase=="workers":
            for n in (1,2,4,6,8):
                run(f"{mode}-w{n}",mode,n,micro,options)
        else:
            n=max((1,2,4,6,8),key=lambda w:rate(read(f"{mode}-w{w}")))
            if phase=="sustained":
                run(mode+"-sustained",mode,n,micro,options,updates=5,extra=["--proof"])
                run(mode+"-sustained",mode,n,micro,options,updates=10,extra=["--resume"])
            elif phase=="larger-micro":
                for count,mb in ((4096,768),(8192,1536)):
                    run(f"{mode}-n{count}-mb{mb}-full",mode,n,mb,options,updates=3,
                        extra=["--count",str(count),"--mb",str(mb)])
            elif phase=="thermal":
                run(mode+"-continuous",mode,n,micro,options,updates=48)
            elif phase=="scale":
                for count,mb in ((4096,768),(8192,1536),(8192,3072)):
                    run(f"{mode}-n{count}-mb{mb}",mode,n,384,options,updates=3,
                        extra=["--count",str(count),"--mb",str(mb)])
                run(mode+"-bf16",mode,n,micro,options,updates=3,extra=["--precision","bf16"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=["workers","sustained","scale","larger-micro","thermal","all"])
    phase=p.parse_args().phase
    for part in (("workers","sustained","scale","larger-micro","thermal") if phase=="all" else (phase,)):main(part)

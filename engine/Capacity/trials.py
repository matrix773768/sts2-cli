"""Sequential measurements with each timed process using its allocated physical cores."""
import argparse
import json
import statistics
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/"experiments/m1-rep-3d"
EXE=ROOT.parent/"rep0-probe-build/target/release/rep3d.exe"


def run(script,*args):
    subprocess.run([sys.executable,"-B",HERE/(script+".py"),*map(str,args)],check=True)


def sweep():
    for mode in ("B2","C+2"):
        for micro in (0,32,64,128,192,384):
            run("fixed",mode,micro,"--repeats",3)
        run("fixed",mode,32,"--no-packed","--repeats",3)
        run("fixed",mode,32,"--unique-bags","--repeats",3)


def live(modes=("B2","C+2")):
    for mode in modes:
        def score(path):
            rows=json.loads(path.read_bytes())
            errors=rows[0].get("after_vs_original",{})
            if errors.get("changed_greedy",1) or errors.get("policy",1)>4e-5: return float("inf")
            return statistics.median(r["wall"] for r in rows[1:])
        candidates=list(OUT.glob(f"fixed-{mode}-1-*-1*.json"))
        candidates=[p for p in candidates if "-0-1" not in p.name]
        best=min(candidates,key=score)
        assert score(best)<float("inf"),(mode,best)
        micro=int(best.name.split("-")[3])
        flags=["--unique-bags"] if best.stem.endswith("unique") else []
        run("throughput","serial-base-"+mode,mode)
        for threads,workers in [(1,1),(4,1),(4,4)]:
            label=f"live-{mode}-{threads}-{workers}"
            opts=[mode,"--threads",threads,"--workers",workers,"--micro",micro,"--exe",EXE,*flags]
            run("throughput",label,*opts)
            if threads==1 and workers==1:
                resume=label+"-resume"
                run("throughput",resume,*opts,"--updates",1)
                run("throughput",resume,*opts,"--updates",3,"--resume")
                a,b=[json.loads((OUT/(n+".json")).read_bytes()) for n in (label,resume)]
                assert [x["weights"] for x in a["updates"]]==[x["weights"] for x in b["updates"]]
                assert a["evaluation"]==b["evaluation"]

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=["sweep","live","hardware","all"])
    phase=p.parse_args().phase
    if phase in ("sweep","all"):sweep()
    if phase in ("live","all"):live()
    if phase in ("hardware","all"):
        for mode in ("B2","C+2"):
            d=json.loads((OUT/f"live-{mode}-1-1.json").read_bytes())
            flags=["--unique-bags"] if d["unique_bags"] else []
            run("throughput",f"live-{mode}-2-2",mode,"--threads",2,"--workers",2,"--micro",d["micro"],"--exe",EXE,*flags)

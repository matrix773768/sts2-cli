"""Isolate process persistence and compare four-thread frozen learner."""
from trials import run,OUT,EXE,json

for mode in ("B2","C+2"):
    a=json.loads((OUT/f"live-{mode}-1-1.json").read_bytes())
    flags=["--unique-bags"] if a["unique_bags"] else []
    run("throughput","spawn-"+mode,mode,"--micro",a["micro"],"--exe",EXE,*flags)
    run("throughput","multi-base-"+mode,mode,"--threads",4)
    run("fixed",mode,a["micro"],"--threads",4,"--repeats",3,*flags)

run("throughput","compat-A2","A2","--micro",32,"--workers",1,"--updates",1,"--exe",EXE)

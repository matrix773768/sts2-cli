"""Check the complete suffix return on replayable late-act roots, including true Victory."""
import argparse
import gzip
import json
import shutil
import subprocess
import time
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[2]
def run(out):
    out.mkdir(exist_ok=True,parents=True)
    for n in ("capacity.bin","capacity.json"):
        shutil.copyfile(root/"rep5-work/final-trained"/n,out/n)
    bank=json.loads(gzip.decompress((here.parents[1]/"experiments/m1-rep-4a1/fixed.json.gz").read_bytes()))["roots"]
    r3=next(r for r in bank if r["seed"]==94107536 and r["boss"]==3)
    r4=next(r for r in bank if r["boss"]==4)
    rows=[]
    start=time.monotonic()
    for batch in range(8):
        jobs=[dict(**r,task="B",rng=72180001+batch*16+i,sample=True,prune=True,temperature=1.5,eval=True)
              for i,r in enumerate([r3,r4]*8)]
        (out/"jobs.json").write_text(json.dumps(jobs),encoding="utf8")
        subprocess.run([root/"rep5-work/target/release/rep4a1.exe","collect",here.parents[1]/"experiments",out],check=True)
        for j,r in zip(jobs,json.loads((out/"episodes.json").read_bytes())):
            expect=.02*(r["floor"]-j["floor"])+sum({1:.5,2:.5,3:1.5,4:0}[i] for i in r["pass"])+4*(r["status"]=="Victory")
            assert abs(expect-r["reward"])<1e-5
            rows.append({**{k:r[k] for k in ("seed","rng","status","steps","boss","pass","reward","floor")},"start_floor":j["floor"],"expected":expect})
        if any(r["pass"]==[3,4] and r["status"]=="Victory" for r in rows):break
    (out/"audit.json").write_text(json.dumps(dict(rows=rows,seconds=time.monotonic()-start,
        decisions=sum(r["steps"] for r in rows),prefix_steps=sum(len(r["prefix"]) for r in [r3,r4])*(len(rows)//2))),encoding="utf8")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    run(p.parse_args().out)

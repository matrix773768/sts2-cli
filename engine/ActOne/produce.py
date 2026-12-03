"""Atomic eight-world shards, immutable split by natural ancestor, bounded admissions."""
import argparse
import concurrent.futures as futures
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from build import EXE11, REPO, assets
from night_inputs import full, OUTSIDE, read, save, zipped
DATA=assets.resolve("trajectories/rep11a-v1")
LOG=assets.resolve("experiment-logs/rep11a-v1")
MODELS=assets.resolve("checkpoints/rep11a-v1")
OUT=REPO/"experiments/m1-rep-11a"
PIN=read(REPO/"experiments/m1-rep-10a1/contract.json")["models"]["u5313"]
W=assets.verify(PIN).parent
START=4120000000
CONF=4130000000
def split(seed):
    return "confirm" if seed>=CONF else ("dev" if (seed-START)%8==7 else "train")
def produce(kind,start,n,models=None,roots=0):
    dest=DATA/kind/f"{start}.json.gz"
    if dest.exists():return
    begin=time.time()
    with tempfile.TemporaryDirectory(dir=LOG) as tmp:
        d=Path(tmp)
        for name in ("capacity.bin","capacity.json"):shutil.copyfile(W/name,d/name)
        data=[]
        for arm in (models or ["A"]):
            jobs=[]
            for world in range(start,start+n):
                j=full(world,record=kind in ("natural","pilot"))
                if kind in ("natural","pilot") and (world-START)%3==0 and world<START+roots:
                    j["root_floor"]=1+((world-START)//3*7)%13
                if kind=="screens":j["screens"]=True
                if models:j["extended"]=True
                if arm!="A":j["infer"]=True
                jobs.append(j)
            (d/"jobs.json").write_text(json.dumps(jobs))
            exe=EXE11.with_name("rep11a_live4.exe") if models else EXE11
            if kind=="screens":exe=EXE11.with_name("rep11a_screens.exe")
            p=subprocess.Popen([exe,"collect",REPO/"experiments",d],cwd=REPO,env=dict(os.environ,REP6B_OUTSIDE=str(OUTSIDE)),
                               stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                for line in p.stdout:
                    if not line.startswith("{"):continue
                    choices=json.loads(line)
                    result=models[arm](choices)
                    p.stdin.write(str(result)+"\n");p.stdin.flush()
                error=p.stderr.read()
                if p.wait():raise RuntimeError(error[-4000:])
            finally:
                if p.poll() is None:p.kill();p.wait()
            for r in read(d/"episodes.json"):
                r.update(arm=arm,split="devlive" if kind=="devlive" else split(r["world"]))
                data.append(r)
        assert len([r for r in data if r["fork"] is None])==n*len(models or ["A"])
        save(dest,dict(start=start,n=n,seconds=time.time()-begin,rows=data))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("kind",choices=["pilot","natural","screens","devlive","confirm"])
    ap.add_argument("start",type=int);ap.add_argument("n",type=int)
    ap.add_argument("--workers",type=int,default=12);ap.add_argument("--shard",type=int,default=8)
    ap.add_argument("--roots",type=int,default=7600);ap.add_argument("--until",type=float,required=True)
    args=ap.parse_args();LOG.mkdir(parents=True,exist_ok=True)
    models=None
    if args.kind in ("confirm","devlive"):
        from learning import predictor
        models={"A":None,**{arm:predictor(arm) for arm in "BC"}}
    todo=iter(range(args.start,args.start+args.n,args.shard));jobs={}
    with futures.ThreadPoolExecutor(args.workers) as pool:
        while True:
            while len(jobs)<args.workers and time.time()<args.until:
                start=next(todo,None)
                if start is None:break
                if (DATA/args.kind/f"{start}.json.gz").exists():continue
                fut=pool.submit(produce,args.kind,start,min(args.shard,args.start+args.n-start),models,args.roots)
                jobs[fut]=start
            if not jobs:break
            done,_=futures.wait(jobs,return_when=futures.FIRST_COMPLETED)
            for f in done:
                s=jobs.pop(f);f.result();print(args.kind,s,time.time(),flush=True)
if __name__=="__main__":main()

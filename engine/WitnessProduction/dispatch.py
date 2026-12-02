"""Bounded parallel production with per-shard receipts; never open an existing shard for writing."""
import argparse
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from config import *

def dispatch(kind,until,parallel):
    folder=OUT/("follow-plans" if kind=="follow" else "plans")
    plans=[p.name.removesuffix(".json.gz") for p in folder.glob("*.json.gz")]
    # A fixed pseudorandom order interleaves source, partition and expense.
    plans.sort(key=lambda n:digest([SALT,n]))
    log=OUT/"logs";log.mkdir(exist_ok=True)
    def worker(name):
        with (log/(name+".log")).open("ab") as f:
            ret=subprocess.run([sys.executable,HERE/"produce_batch.py",name],stdout=f,stderr=subprocess.STDOUT)
        return ret.returncode,name
    done=0
    pending=set()
    with ThreadPoolExecutor(parallel) as executor:
        for name in plans:
            if (OUT/"receipts"/(name+".json")).exists():continue
            if time.time()>=until:break
            pending.add(executor.submit(worker,name))
            if len(pending)>=parallel:
                finished,pending=wait(pending,return_when=FIRST_COMPLETED)
                for future in finished:
                    status,key=future.result()
                    if status:raise RuntimeError(("collection failed",key,status))
                    done+=1
                    if done%5==0:print(done,key,time.strftime("%H:%M:%S"),flush=True)
        for future in pending:
            status,key=future.result()
            if status:raise RuntimeError(("collection failed",key,status))
    print("published",done+len(pending),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("kind");p.add_argument("--until",type=float,required=True)
    p.add_argument("--parallel",type=int,default=4)
    a=p.parse_args();dispatch(a.kind,a.until,a.parallel)

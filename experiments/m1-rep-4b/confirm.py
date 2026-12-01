"""Evaluate exactly the pre-registered models with the frozen CPU collector."""
from time import perf_counter
from common import *

def main():
    path=HERE/"selection-lock.json"
    lock=read(path)
    for label in lock["models"]:
        work=SCRATCH/label
        work.mkdir(exist_ok=True)
        deploy(label,lock,work)
        workers=Workers(EXE,EXP.parent,work,4)
        try:
            workers.publish()
            for mode,(first,n) in lock["panels"].items():
                rows=[]
                start=perf_counter()
                for off in range(0,n,24):
                    jobs=[dict(seed=i,rng=i+43810,task="A",sample=mode=="sample",reward=REWARD)
                          for i in range(first+off,min(first+n,first+off+24))]
                    part,_=run_jobs(workers,jobs)
                    for row in part:
                        row.pop("acts")
                    rows.extend(part)
                assert [r["seed"] for r in rows]==list(range(first,first+n))
                archive=HERE/f"confirm-{label}-{mode}.json.gz"
                if archive.exists():
                    original=json.loads(gzip.decompress(archive.read_bytes()))
                    assert original["lock"]==sha(path) and original["episodes"]==rows
                else:
                    gz(archive,dict(lock=sha(path),label=label,mode=mode,
                                    wall=perf_counter()-start,episodes=rows))
                print(label,mode,len(rows),sum(r["status"]=="Victory" for r in rows),flush=True)
        finally:
            workers.close()
if __name__=="__main__":main()

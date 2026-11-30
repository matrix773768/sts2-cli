"""Audit every physical prefix before publishing the augmented fixed bank."""
from collections import Counter
import gzip
import json
import shutil
from time import perf_counter
from session import BANK, EXP, REPO, Workers, prior, run_jobs, save
from online_pool import EXE, FIXED, OUT, identify

def load(path):
    return json.loads(gzip.decompress(path.read_bytes()))

def main():
    work=REPO.parent/"rep4a1-build"
    old=load(BANK)
    new=load(work/"candidates.gz")
    assert new["first"]==94100000 and 0<new["worlds"]<=8192
    roots=[]
    for source in (old,new):
        assert source["donor"]==old["donor"] and source["engine"]==old["engine"]
        for r in source["roots"]:
            assert source["first"]<=r["seed"]<source["first"]+source["worlds"]
            roots.append(identify(r,source["donor"]))
    assert len({r["id"] for r in roots})==len(roots)
    out=work/"audit"
    out.mkdir(parents=True,exist_ok=True)
    for name in ("capacity.bin","capacity.json"):
        shutil.copyfile(REPO.parent/"rep4a-build/preflight"/name,out/name)
    workers=Workers(EXE,EXP.parent,out,8)
    timer=perf_counter()
    us=0
    try:
        workers.publish()
        for offset in range(0,len(roots),192):
            jobs=[dict(**r,rng=i,task="C",sample=False,audit_root=True)
                  for i,r in enumerate(roots[offset:offset+192],offset)]
            rows,_=run_jobs(workers,jobs)
            us+=sum(row["replay_us"] for row in rows)
    finally:
        workers.close()
    OUT.mkdir(exist_ok=True)
    data=gzip.compress(json.dumps(dict(roots=roots),separators=(",",":")).encode(),mtime=0)
    if FIXED.exists() and FIXED.read_bytes()!=data:
        raise FileExistsError("different fixed bank already published")
    FIXED.write_bytes(data)
    def stats(rows):
        lengths=sorted(r["prefix_len"] for r in rows)
        return dict(n=len(rows),worlds=len({r["seed"] for r in rows}),act=Counter(r["act"] for r in rows),
            encounter=Counter(r["enc"] for r in rows),boss=Counter(r["boss"] for r in rows),
            prefix=[lengths[0],lengths[len(rows)//2],lengths[-1]],prefix_steps=sum(lengths))
    save(OUT/"fixed-audit.json",dict(old_bank=prior.digest(BANK),bank=prior.digest(FIXED),native=prior.digest(EXE),
        old=stats(roots[:len(old["roots"])]),new=stats(roots[len(old["roots"]):]),combined=stats(roots),
        first=new["first"],worlds=new["worlds"],donor=new["donor"],donor_engine=new["engine"],
        replay_worker_s=us/1e6,wall_s=perf_counter()-timer))
    print(len(roots),flush=True)

if __name__=="__main__": main()

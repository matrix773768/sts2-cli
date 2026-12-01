"""Bitwise-equivalent serialized native outputs for every candidate at migration."""
import hashlib,json,gzip
from accept import fixture_jobs
from deploy import *
def check():
    baseline=None;result={}
    jobs=fixture_jobs()
    w=Workers(EXE,EXP.parent,WORK/"rep5-reference",3)
    try:
        w.publish()
        roots=[j for j in jobs if j["task"]=="C"]
        states,_=run_jobs(w,[dict(j,one_step=True,detail=True,eval=True) for j in roots])
        for j,r in zip(roots,states):j["floor"]=r["detail"][0]["floor"]
    finally:w.close()
    for arm in ("REP5","R0","R1","R2","R3"):
        if arm=="REP5":
            dest=WORK/"rep5-reference";exe=ROOT/"rep5-work/target/release/rep4a1.exe"
        else:
            dest=WORK/"accept"/f"{arm}-start";exe=EXE
        w=Workers(exe,EXP.parent,dest,3)
        try:
            w.publish();rows,_=run_jobs(w,jobs)
            data=[r["menus"] for r in rows];steps=sum(map(len,data))
            digest=hashlib.sha256(json.dumps(data,separators=(",",":")).encode()).hexdigest()
            result[arm]=dict(menus=steps,actions=sum(len(m[0]) for ep in data for m in ep),sha256=digest)
            if baseline is None:baseline=data
            else:assert data==baseline
        finally:w.close()
    save(OUT/"native-exact.json",result)
if __name__=="__main__":check()

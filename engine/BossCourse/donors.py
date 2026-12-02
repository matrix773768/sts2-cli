"""Generate fresh worlds once. Preserve the prefix and every ancestor intervention."""
import argparse
import time
from collections import Counter
from common import *

def main(limit,seconds,extra=False):
    reservation=read(WORK/("reservation-extra.json.gz" if extra else "reservation.json.gz"))
    seeds=reservation["seeds"][:limit]
    started=time.monotonic()
    folder=WORK/"donors"
    folder.mkdir(exist_ok=True)
    with pool("latest","donors") as w:
        for pos in range(0,len(seeds),32):
            if time.monotonic()-started>=seconds:break
            path=folder/f"{pos+(4096 if extra else 0):05}.json.gz"
            if path.exists():continue
            ids=seeds[pos:pos+32]
            jobs=[dict(task="A",seed=s,rng=s,sample=(s-seeds[0])//4%4==0,assist=(s-seeds[0])%4!=0,
                       local=True,prune=True,upgrade=True,temperature=1.5,record_roots=True,eval=True) for s in ids]
            tick=time.monotonic();out=[]
            for j,r in zip(jobs,run(w,jobs)):
                entries=[]
                for e in r.get("entries",[]):
                    if e["boss"]>=2:
                        end=e["pos"]
                        prefix=r["tape"][:end]
                        history=[item for item in r["interventions"] if item[0]<end-1]
                        ident=digest([j["seed"],prefix,history])
                        entries.append(dict(id=f"new/{ident}",seed=j["seed"],prefix=prefix,assist=j["assist"],
                           history=history,origin="assisted-descendant" if history else "direct",
                           ancestor=f"new/{j['seed']}",**{k:e[k] for k in ("boss","floor","act","room","enc")}))
                out.append(dict(job=j,status=r["status"],floor=r["floor"],steps=r["steps"],interventions=r["interventions"],
                                actions_hash=r["actions_hash"],entries=entries))
            write(path,dict(seconds=time.monotonic()-tick,worlds=out))
            print(pos+len(ids),dict(Counter(x["boss"] for row in out for x in row["entries"])),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--limit",type=int,default=4096);p.add_argument("--seconds",type=int,default=780)
    p.add_argument("--extra",action="store_true")
    a=p.parse_args();main(a.limit,a.seconds,a.extra)

"""Microbenchmark observed multi-route alternatives from frozen v0.1. No new trajectories."""
from collections import Counter,defaultdict
import sqlite3,time
from settings import *
from library import dominates
def main():
    old=assets.resolve("experiment-logs/rep9b-v1")
    con=sqlite3.connect(f"file:{(old/'witness-v01.sqlite').as_posix()}?mode=ro",uri=True)
    groups=defaultdict(list)
    for design in read(old/"menu-design.json.gz"):
        rows=con.execute("""select r.dp,r.hp,r.block,r.energy,-r.spent,r.damage from route r join comparison c on c.route=r.id
          where r.state=? and r.horizon='C' and c.root=? and c.h=100 order by r.id""",(design["key"],design["root"])).fetchall()
        unique=list(dict.fromkeys(rows))
        for n in (1,2,4,8,12,16,24):
            if len(unique)>=n:groups[n].append(unique[:n])
    out={}
    for n,panels in groups.items():
        calls=0;t=time.perf_counter()
        for _ in range(20):
            for panel in panels:
                for v in panel:
                    for w in panel:
                        calls+=1
                        if dominates(w,v):break
        out[n]=dict(groups=len(panels),calls_per_group=calls/(20*len(panels)),us_per_group=(time.perf_counter()-t)*1e6/(20*len(panels)))
    con.close();save("frontier",out)
if __name__=="__main__":main()

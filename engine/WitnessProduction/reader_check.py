"""Validate the bounded offline batches and the same-history C lookup on the final database."""
import sqlite3
import statistics
import time
from config import *
from dataset import Dataset

def summary(v):
    return dict(n=len(v),median_ms=1000*statistics.median(v),p95_ms=1000*sorted(v)[int(.95*(len(v)-1))])

def main():
    ds=Dataset()
    db=sqlite3.connect(f"file:{(OUT/'boundary-occurrences.sqlite').as_posix()}?mode=ro",uri=True)
    args=("learning",bytes(32))
    base="select root,h,path,within_step,episode,ordinal,next_action,win,reward from tap {} where part=? and ckey=? order by root,h,path,within_step,episode"
    sql=[base.format(hint) for hint in ("","indexed by tap_key")]
    explain=[[row[3] for row in db.execute("explain query plan "+q,args)] for q in sql]
    times=[[],[]];end_to_end=[];batches={}
    for part in ("learning","validation"):
        keys=[k for (k,) in ds.db.execute("select hex(key) from boundary where part=? limit 12",(part,))]
        for i,k in enumerate(keys):
            rows={}
            for v in ((0,1) if i%2==0 else (1,0)):
                t=time.perf_counter()
                rows[v]=db.execute(sql[v],(part,bytes.fromhex(k))).fetchall()
                times[v].append(time.perf_counter()-t)
            assert rows[0]==rows[1]
            t=time.perf_counter();cs=ds.continuations(part,k);r=ds.boundary(part,k,cs[0]["episode"],cs[0]["ordinal"])
            assert r["C"]==r["resume_job"]["restore_c"]["state"]
            end_to_end.append(time.perf_counter()-t)
        it=ds.action_batches(part,128)
        tick=time.perf_counter();count=0;unique=set()
        for _ in range(32):
            block=next(it);assert len(block)==128
            for x in block:
                assert split(x["world"])==part
                assert x["state"]["menu"][x["chosen_slot"]]==x["action"] and x["binding"][2]==x["native"]
                unique.add(x["episode"])
            count+=len(block)
        batches[part]=dict(actions=count,episodes=len(unique),seconds=time.perf_counter()-tick)
    ds.close();db.close()
    result=dict(query_plans=explain,C_sql_before_after=list(map(summary,times)),C_with_cohort=summary(end_to_end),
                offline_batches=batches)
    print(result,flush=True)
    save_json(OUT/"reader-check.json",result)

if __name__=="__main__":main()

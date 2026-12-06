"""Counterbalanced full-production timing for fixed O96 menus and common continuations."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter,time

from loop_paths import OUT,cutoff,read,save,sha
from loop_labels import collect,legacy_witness,start
from guard import cpu

ORDERS=((96,64,32),(32,64,96))


def sweep(pool,roots,budget,rep,generation=96):
    t=perf_counter()
    c=cpu()
    tasks=[pool.submit(collect,r,"cost",4,False,False,budget,rep,generation) for r in roots]
    jobs=[f.result() for f in tasks]
    elapsed=perf_counter()-t
    assert all("failure" not in r for r in jobs),[r for r in jobs if "failure" in r]
    verified=sum(r["verified"] for r in jobs)
    actual=sum(r["routes"] for r in jobs)
    planned=sum(r["planned"] for r in jobs)
    assert actual==verified and actual>0
    return dict(budget=budget,generation=generation,repeat=rep,batches=jobs,roots=len(jobs),verified=verified,planned=planned,
         terminal_saved=planned-actual,elapsed=elapsed,cpu=cpu()-c,
         labels_per_sec=actual/elapsed,roots_per_sec=len(jobs)/elapsed,
         preparation=sum(r.get("prepare_s",0.) for r in jobs),
         organization=sum(r.get("organization_s",0.) for r in jobs),
         native_proof=sum(r.get("proof_s",0.) for r in jobs),
         write=sum(r.get("write_s",0.) for r in jobs),conditional_seconds=sum(r.get("rollout_s",0.) for r in jobs),
         suffix_native_seconds=sum(r["by_budget"].get(f"{budget}/play_s",0) for r in jobs),
         snapshot_restore_seconds=sum(r["by_budget"].get(f"{budget}/restore_us",0) for r in jobs)/1e6)


def main():
    plan=read(OUT/"pilot-plan.json")
    roots=plan["roots"]
    assert len(roots)==24
    save(OUT/"cost-plan.json",dict(roots=[r["id"] for r in roots],decisions=sha(OUT/"pilot-plan.json"),
         orders=ORDERS,draws=4,candidates="O96 native anchor and one M alternative",
         d32="Two additional timings with native O32 generation and O32 continuation",workers=10))
    rows=[]
    with ProcessPoolExecutor(10,initializer=start) as pool:
        witness=list(pool.map(legacy_witness,roots[:12]))
        save(OUT/"legacy-witness.json",dict(roots=witness))
        warm=sweep(pool,roots[:10],96,-1)
        for rep,order in enumerate(ORDERS):
            for b in order:
                if time()+55>=cutoff("production"):break
                x=sweep(pool,roots,b,rep)
                rows.append(x)
                save(OUT/"cost.json",dict(orders=ORDERS,warm=warm,passes=rows))
                print("throughput",b,rep,x["verified"],round(x["elapsed"],3),round(x["labels_per_sec"],3),flush=True)
        for rep in range(2):
            if time()+55>=cutoff("production"):break
            x=sweep(pool,roots,32,rep,32)
            rows.append(x)
            save(OUT/"cost.json",dict(orders=ORDERS,warm=warm,passes=rows))
            print("throughput D32",rep,x["verified"],round(x["elapsed"],3),round(x["labels_per_sec"],3),flush=True)
    by=defaultdict(list)
    for row in rows:by[str(row["budget"]) if row["generation"]==96 else "D32"].append(row)
    summary={}
    for k,v in by.items():
        total=sum(q["elapsed"] for q in v)
        summary[k]=dict(labels_per_sec=sum(q["verified"] for q in v)/total,roots_per_sec=sum(q["roots"] for q in v)/total,
                        elapsed=total,replications=len(v),candidate_plays=[q["verified"] for q in v])
    save(OUT/"cost.json",dict(orders=ORDERS,warm=warm,passes=rows,summary=summary))


if __name__=="__main__":main()

"""Matched Latest rollouts. E is an independently scripted second pass of the D pipeline."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib,sys
from settings import *
from machine import Monitor
import produce
from replay import script
clock=time.perf_counter
STORE=OUT/"D"
common.WORK=OUT/"scratch"
produce.WORK=STORE
produce.assets_id=lambda:assets.sha(EVENT_EXE)
from functools import lru_cache
produce.assets_id=lru_cache(1)(produce.assets_id)
def seal(x):
    return hashlib.sha256(json.dumps(x,separators=(",",":")).encode()).hexdigest()
def jobs():
    panel=read(OUT/"panel.json.gz")
    return [(r,common.fight(r,0,r["seed"]+((2 if sample else 0)<<32),sample)) for r in panel for sample in (False,True)]
def reference(row):
    return [row[k] for k in ("actions_hash","status","reward","settled","steps","resources")]
def wait_one(proc):
    if proc.stdout.readline().strip()!="done":raise RuntimeError("collector shard failed")
    return clock()
def execute(mode,n,tag,exe=EVENT_EXE,keep=False,limited=False):
    plan=jobs()
    if mode=="E":refs=read(OUT/"d-refs.json.gz")
    stats=Counter();hw={};controls=[];receipts=[];timers=defaultdict(lambda:[[0]*4 for _ in range(19)])
    stage=clock();setup=common.pool("latest","profile",exe=exe,n=n)
    with setup as w,ThreadPoolExecutor(n) as threads:
        stats["publish"]=clock()-stage
        mon=Monitor(w);start=clock()
        for off in range(0,len(plan),8):
            pairs=plan[off:off+8];batch=[];ts=clock()
            for i,(root,j) in enumerate(pairs):
                j=dict(j,witness=mode!="A",effect_events=mode in ("C","E","F","local"),stop_c=mode=="local")
                if mode=="E":
                    ref=refs[off+i];ep=read(STORE/"episodes"/(ref["id"]+".json.gz"))
                    j.update(script=script(ep,len(ep["steps"])),sample=False,prune=False)
                batch.append(j)
            stats["prepare_jobs"]+=clock()-ts
            ts=clock();shards=min(n,len(batch));futures=[];sent=[]
            for i,folder in enumerate(w.dirs[:shards]):
                part=batch[len(batch)*i//shards:len(batch)*(i+1)//shards]
                (folder/"jobs.json").write_text(json.dumps(part),encoding="utf8");w.send(i,"run")
                sent.append(clock());futures.append(threads.submit(wait_one,w.processes[i]))
            send_end=clock();stats["dispatch"]+=send_end-ts
            done=[f.result() for f in futures];stats["barrier_wait"]+=clock()-send_end
            stats["worker_active_wall_sum"]+=sum(b-a for a,b in zip(sent,done))
            stats["barrier_tail_sum"]+=sum(max(done)-b for b in done)
            rows=[]
            for folder in w.dirs[:shards]:
                ts=clock();raw=(folder/"episodes.json").read_bytes();stats["read"]+=clock()-ts
                stats["raw_bytes"]+=len(raw);ts=clock();rows.extend(json.loads(raw));stats["parse"]+=clock()-ts
                if limited:
                    for i,v in enumerate(json.loads((folder/"p0-output.json").read_bytes())):
                        for k,x in enumerate(v):timers["output"][i][k]+=x
            process=clock()
            for (root,j),job,row in zip(pairs,batch,rows,strict=True):
                assert row["seed"]==root["seed"] and row["rng"]==j["rng"]
                assert row["valid"] or (mode=="local" and row["status"]=="BoundaryC")
                stats["decisions"]+=row["steps"];stats["prefix"]+=len(root["prefix"]);stats["battles"]+=row["valid"];stats["attempts"]+=1
                if limited:
                    for name,k0 in (("combat","p0"),("prefix","prefix_p0")):
                        for i,v in enumerate(row[k0]):
                            for k,x in enumerate(v):timers[name][i][k]+=x
                if not keep:continue
                ts=clock();core=reference(row)
                if mode!="A":
                    events=[s.pop("events",None) for s in row["detail"]]
                    observation=seal([[(s["key"],s["native"],s["board"],s["full_menu"]) for s in row["detail"]],row["boundaries"]])
                    exact=seal(row["detail"]);ev=seal(events)
                else:observation=exact=ev=None
                controls.append([core,observation,exact,ev])
                stats["qa_digest"]+=clock()-ts
                if mode in ("B","F") and not limited:
                    result=produce.store_episode("latest","sample" if j["sample"] else "reference",root,j,row)
                    receipts.append(result)
                    if mode=="F":
                        write(produce.WORK/"events"/(result["id"]+".json.gz"),dict(native=produce.assets_id(),episode=result["id"],steps=events))
                if mode=="E":
                    assert row["script_hits"]==row["steps"]
                    eid=refs[len(controls)-1]["id"]
                    write(STORE/"events"/(eid+".json.gz"),dict(native=produce.assets_id(),episode=eid,steps=events))
            stats["post_and_qa"]+=clock()-process
        elapsed=clock()-start;hw=mon.finish()
    if mode=="B" and keep and not limited:write(OUT/"d-refs.json.gz",receipts)
    if keep:write(OUT/(tag+"-control.json.gz"),controls)
    stats["wall"]=elapsed;stats["wall_ex_qa"]=elapsed-stats["qa_digest"];stats["roots"]=len({r["id"] for r,j in plan})
    save(tag,dict(mode=mode,workers=n,times=stats,hardware=hw,native=timers))
    print(tag,round(elapsed,2),int(stats["decisions"]),flush=True)
if __name__=="__main__":
    if sys.argv[1]=="baseline":
        for mode in ("A","B","C","E"):execute(mode,8,mode+"8",keep=True)
        for n in (1,4,8):
            for m in ("A","B","C"):execute(m,n,f"warm-{m}{n}")
    elif sys.argv[1]=="repeat":
        for n in (8,4,1):
            for mode in ("C","B","A"):execute(mode,n,"repeat-"+mode+str(n))
        execute("C",8,"horizon-full",exe=EXE,limited=True)
        execute("local",8,"horizon-C",exe=EXE,limited=True)
    elif sys.argv[1]=="direct":
        execute("B",8,"clean-B",keep=True)
        execute("E",8,"clean-E",keep=True)
        produce.WORK=OUT/"F"
        execute("F",8,"direct-F",keep=True)
    else:
        for m in ("A","B","C","local"):execute(m,8,"timed-"+m,exe=EXE,limited=True,keep=True)

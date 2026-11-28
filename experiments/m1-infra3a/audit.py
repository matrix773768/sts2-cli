"""Audit complete JSONL shards, keeping each terminal, prompt binding, and every attempted seed."""
import argparse
import collections
import gzip
import hashlib
import json
import math
import pathlib
import statistics
import time

def quantiles(values):
    values=sorted(values)
    return [values[math.ceil(q*len(values))-1] for q in (.50,.95)] if values else []

def audit(path, runs, sample, witness):
    digests={}
    hash_all=hashlib.sha256()
    counters=collections.Counter()
    terminals={}
    battle_ends={}
    phases=collections.Counter()
    for line in path.open("rb"):
        hash_all.update(line)
        row=json.loads(line)
        tag=row[0]
        seed=row[1] if isinstance(tag,str) else tag
        digests.setdefault(seed,hashlib.sha256()).update(line)
        if witness is not None and seed==sample:witness.write(line)
        if tag=="battle":
            _,_,fight,step,board,menu,features,selected=row
            key=(seed,"fight",fight)
        elif tag=="battle_C":
            counters[seed,"bc",row[2]]+=1
            continue
        elif tag=="battle_end":
            key=(seed,row[2])
            assert key not in battle_ends
            battle_ends[key]=row[3]
            continue
        elif row[1]=="terminal":
            assert seed not in terminals
            terminals[seed]=row[2:]
            continue
        elif row[2]=="pre_draw":
            assert row[3][1][0]>1
            counters[seed,"C"]+=1
            continue
        else:
            _,step,act,floor,phase,hp,gold,board,menu,features,selected=row[:11]
            key=(seed,"run")
            phases[phase]+=1
        assert step==counters[key] and len(features)==len(menu) and 0<=selected<len(menu)
        counters[key]+=1
    for seed in digests:
        r=runs[seed]
        assert terminals[seed]==[r["reason"],r["hp"],r["gold"]]
        assert r["steps"]==counters[seed,"run"] and r["boundaries"]==counters[seed,"C"]
        assert r["reason"]!="lost" or r["hp"]<=0
        for i,b in enumerate(r["battles"]):
            assert b["steps"]==counters[seed,"fight",i] and b["c"]==counters[seed,"bc",i]
            assert b["reason"]==battle_ends[seed,i]
    return {s:h.hexdigest() for s,h in digests.items()},hash_all.hexdigest(),phases

def main(folder,output):
    output.mkdir(parents=True,exist_ok=True)
    ledger=[];summaries=[]; baseline={}
    for path in sorted(folder.glob("*.json")):
        p=json.loads(path.read_bytes());rs=p["runs"]; mode=p["mode"];w=p["workers"]
        digest={};phases=collections.Counter();runs={r["seed"]:r for r in rs}
        assert len(runs)==len(rs)==p["attempts"]
        wall=time.perf_counter();cpu=time.process_time()
        for i,worker in enumerate(p["processes"]):
            assert worker["exit"]==0
            trace=folder/path.stem/f"trace{i}.jsonl"
            if (mode,w,i)==("C",1,0):
                with gzip.open(output/"late-public-trace.jsonl.gz","wb") as witness:
                    ds,h,ph=audit(trace,runs,1011,witness)
            else:ds,h,ph=audit(trace,runs,None,None)
            assert h==worker["sha256"] and not digest.keys() & ds.keys()
            digest.update(ds);phases.update(ph)
        admission=time.perf_counter()-wall
        audit_cpu=time.process_time()-cpu
        assert set(digest)==set(runs)
        if w==1:baseline[mode]=digest
        different=[s for s,h in digest.items() if baseline[mode][s]!=h]
        workers=p["processes"]
        ft=[b for r in rs for b in r["battles"]]
        valid=sum(r["reason"] in ("lost","won") for r in rs)
        count=sum(b["reason"] in ("lost","survived") for b in ft) if ft else valid
        summary=dict(mode=mode,w=w,wall=p["wall_s"],worker_s=sum(x["lifetime_s"] for x in workers),cpu_s=sum(x["cpu_s"] for x in workers),rss_max=max(x["peak_rss"] for x in workers),bytes=sum(x["trace_bytes"] for x in workers),attempts=p["attempts"],terminal_runs=valid,run_outcomes=collections.Counter(r["reason"] for r in rs),act=collections.Counter(r["act"] for r in rs),valid_units=count,admit_wall_s=admission,admit_cpu_s=audit_cpu,trajectory_mismatches=different,phases=phases,
            natural_outcomes=collections.Counter(b["reason"] for b in ft),natural_acts=collections.Counter(b["act"] for b in ft),natural_ns=sum(b["elapsed_ns"] for b in ft),natural_steps=sum(b["steps"] for b in ft),natural_C=sum(b["c"] for b in ft),natural_forwards=sum(b["forward"] for b in ft),natural_pairs=sum(b["pairs"] for b in ft),natural_p50_p95_ns=quantiles([b["elapsed_ns"] for b in ft]),run_ns_by_depth={a:quantiles([r["elapsed_ns"] for r in rs if r["act"]==a]) for a in (1,2,3)},cost_ns=[sum(r["ns"][i] for r in rs) for i in range(5)])
        summaries.append(summary);ledger.append(p)
    (output/"summary.json").write_text(json.dumps(summaries,indent=2))
    with gzip.open(output/"attempts.json.gz","wt",encoding="utf8") as f:json.dump(ledger,f,separators=(",",":"))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder",type=pathlib.Path);p.add_argument("output",type=pathlib.Path);a=p.parse_args();main(a.folder,a.output)

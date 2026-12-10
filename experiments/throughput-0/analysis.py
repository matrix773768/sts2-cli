"""Summarize full replay costs and simulate a shared J-B/B40 device queue."""
from collections import Counter, defaultdict
from hashlib import sha256
from bisect import bisect_right
from itertools import groupby
import ctypes as ct
import gzip
import io
import json
import math
import pickle
import shutil
import sys

import numpy as np

from entry import ROOT, ASSET, pin, open_pin, read, save

RUNS=("prod1","prod6","prod6b","prod12","phased6","cache-check","uncached","actor-capture","capture2",
      "focus","proof-pair","native-telemetry")

def quantiles(values):
    return [float(x) for x in np.quantile(values,[0.5,.95,.99])] if values else []

def ntfs(path):
    from ctypes import wintypes as w
    win=ct.WinDLL("kernel32",use_last_error=True)
    fn=win.CreateFileW
    fn.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
    fn.restype=w.HANDLE
    get=win.GetFileInformationByHandleEx
    get.argtypes=[w.HANDLE,ct.c_int,w.LPVOID,w.DWORD]
    get.restype=w.BOOL
    close=win.CloseHandle
    close.argtypes=[w.HANDLE]
    buf=(ct.c_int64*4)()
    h=fn("\\\\?\\"+str(path),0,7,None,3,0x00200000,None)
    if h==ct.c_void_p(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        if not get(h,1,ct.byref(buf),ct.sizeof(buf)):
            raise ct.WinError(ct.get_last_error())
        return buf[0]
    finally:
        close(h)

def stats(rows):
    timers=Counter()
    for r in rows:
        for k in ("native_s","proof_s","write_s","wall","short","searches","search_ns","b","c",
                  "native_stderr_bytes","proof_stderr_bytes"):
            if k in r:
                timers[k]+=r[k]
        for k,v in r["profile"].items():
            if isinstance(v,(int,float)):
                timers["profile_"+k]+=v
        for k,v in r["host"].items():
            if isinstance(v,(int,float)):
                timers["host_"+k]+=v
        for name,h in r["host"]["C_score"].items():
            for k,v in h.items():
                timers[name+"_"+k]+=v
        for m in r["meters"]:
            for key,value in m.items():
                if key not in ("cache","native"):
                    timers["proof_"+key]+=value
            for key, group in ((k,m.get(k,{})) for k in ("cache","native")):
                for name,value in group.items():
                    timers[f"proof_{key}_{name}"]+=value
        profile=r.get("throughput_native")
        if profile:
            for group,keys in (("actor",("calls","logits","reference_ns","fast_ns")),
                               ("board",("calls","original_ns","compact_ns","check_expand_ns"))):
                for key,value in zip(keys,profile[group],strict=True):
                    timers[f"native_probe_{group}_{key}"]+=value
            for group,stage in profile["python"].items():
                for key,value in stage.items():
                    timers[f"native_probe_{group}_{key}"]+=value
    return dict(n=len(rows),sums=dict(timers),means={k:v/len(rows) for k,v in timers.items()},
                latency={k:quantiles([r[k] for r in rows]) for k in ("native_s","proof_s","write_s","wall")})

def roots(rows,plan):
    counts=Counter()
    steps=defaultdict(int)
    for row in rows:
        case=plan[row["id"]]
        proof=read(open_pin(row["file"]))["proof"]
        prefix_len=len(case["menu"]["tape"])+1
        counts["case_prefix_steps"]+=prefix_len
        native_key=(case["menu"]["seed"],tuple(case["menu"]["tape"]))
        steps.setdefault(native_key,prefix_len-1)
        for kind in ("B","C"):
            for quote in proof["conditional_"+kind]:
                recorded=[r for r in quote["samples"] if r["verified"]]
                n=len(recorded)
                counts[kind+"_short"]+=n
                counts[kind+"_firstC"]+=sum(r["status"]=="FirstC" for r in recorded)
                counts[kind+"_repeat_condition"]+=n-len({r["key"] for r in recorded})
                counts[kind+"_physical_steps"]+=sum(r["physical"] for r in recorded)
            for quote in proof["conditional_"+kind]:
                counts["conditional_actor_calls"]+=sum(
                    r.get("native_profile",{}).get("actor_calls",0) for r in quote["samples"])
        counts["O96_transitions"]+=sum(q["stats"]["steps"] for q in proof["queries"])
        # In open_plan, each successful continued transition calls open_scores.
        # Every frontier attempt terminates once without scoring its last transition.
        assert all(q["stats"]["invalid"]==0 for q in proof["queries"])
        counts["O96_actor_calls"]+=sum(q["stats"]["steps"]-q["stats"]["attempts"] for q in proof["queries"])
    counts["unique_ancestor_prefix_steps"]=sum(steps.values())
    counts["unique_ancestor"]=len(steps)
    return counts

def historical(rows,cases):
    from act2_play import without_times
    from native22 import p
    result=Counter()
    def source(row):
        return cases[row["id"]]["original_proof"]["path"]
    for index,(_,items) in enumerate(groupby(sorted(rows,key=source),key=source),start=1):
        group=list(items)
        ref=cases[group[0]["id"]]["original_proof"]
        pack=(ASSET/ref["path"]).read_bytes()
        assert sha256(pack).hexdigest()==ref["sha256"]
        pending={r["id"]:(b'{"scenario":'+p.orjson.dumps(cases[r["id"]]["scenario"]),r) for r in group}
        for record in historical_trials(pack):
            selected=[(i,r) for i,(marker,r) in pending.items() if marker in record]
            if not selected:
                continue
            trial=p.orjson.loads(record)
            for i,r in selected:
                item=cases[i]
                scenario=item["scenario"]
                matches=[v["options"][item["option"]] for v in trial["attempts"]
                         if v["scenario"]==scenario and trial["accepted"]==scenario["key"]]
                assert len(matches)==1,(i,scenario)
                old=matches[0]
                keys=("actions","queries","conditional_B","conditional_C","fight","after","actual_proof")
                raw=p.orjson.dumps(without_times({k:old[k] for k in keys}),option=p.orjson.OPT_SORT_KEYS)
                result["hash_equal" if sha256(raw).hexdigest()==r["digest"] else "hash_different"]+=1
                del pending[i]
            if not pending:
                break
        assert not pending,(ref["path"],list(pending))
        if index%10==0:
            print("historical sources",index,dict(result),flush=True)
    return result

def historical_trials(pack):
    # The immutable Rank-1 proof format writes every top-level trial with
    # `schedule` as its first key. Keep one trial in memory at a time.
    start=b'{"schedule":['
    boundary=b','+start
    with gzip.GzipFile(fileobj=io.BytesIO(pack)) as stream:
        assert stream.read(1)==b'['
        tail=b''
        while block:=stream.read(8<<20):
            *records,tail=(tail+block).split(boundary)
            if records:
                assert records[0].startswith(start)
                yield records[0]
                for record in records[1:]:
                    yield start+record
                tail=start+tail
        assert tail.startswith(start) and tail.endswith(b']')
        yield tail[:-1]

def service_curve(curve,k):
    result=[(float(np.mean(curve[f"{k}/{w}"]["actual"])),
             curve[f"{k}/{w}"]["latency_ms"]["end_to_end"][0]/1e3)
            for w in (1,8,32,64,128,256,512)]
    return sorted(set(result))

def device_queue(events,span,curves,width,window_us):
    streams=defaultdict(list)
    for t,k in events:
        streams[k].append(t)
    head={k:0 for k in streams}
    clock=0
    busy=0
    delay=[]; widths=[]; max_queued=0
    while True:
        eligible=[]
        for k,t in streams.items():
            i=head[k]
            if i==len(t):
                continue
            limit=t[i]+window_us/1e6
            if i+width<=len(t):
                limit=min(limit,t[i+width-1])
            eligible.append((max(limit,clock),t[i],k))
        if not eligible:
            break
        ready,_,k=min(eligible)
        visible=sum(bisect_right(t,ready)-head[m] for m,t in streams.items())
        max_queued=max(visible,max_queued)
        times=streams[k]
        i=head[k]
        count=min(width,bisect_right(times,ready)-i)
        assert count
        durations=curves[k]
        dur=float(np.interp(count,[x for x,_ in durations],[y for _,y in durations]))
        busy+=dur
        clock=ready+dur
        delay.extend(clock-x for x in times[i:i+count])
        widths.append(count)
        head[k]+=count
    return dict(n=len(delay),mean_width=float(np.mean(widths)),p95_latency_s=quantiles(delay)[1],
                max_queued=max_queued,gpu_busy_s=busy,arrival_span_s=span,finish_s=clock,
                rate=len(delay)/clock,serial_load=busy/span)

def traffic():
    rows=[]
    by=defaultdict(Counter)
    hist=defaultdict(Counter)
    sizes=defaultdict(list)
    trace_start=float("inf")
    trace_stop=0
    for path in sorted((ROOT/"capture2").glob("input-*.pkl")):
        data=pickle.loads(path.read_bytes())
        s=by[f'{data["act"]}/{data["tier"]}']
        s["battles"]+=1
        for event in data["traffic"]:
            trace_start=min(trace_start,event["start_ns"])
            trace_stop=max(trace_stop,event["stop_ns"])
            for k,table,index,elapsed,stamp in event["shapes"]:
                rows.append((stamp,k))
                s[k]+=1
                s[k+"_candidates"]+=index[0]
                hist[k][index[0]]+=1
                sizes[k].append([table[0],index[1],elapsed])
    rows.sort()
    trace_span=trace_stop-trace_start
    total=sum(s["battles"] for s in by.values())
    gpu=read(ROOT/"c-gpu-clean/curves.json")["curves"]
    curves={k:service_curve(gpu,k) for k in ("JB","B40")}
    simulated={}
    for target in (30,50,100):
        scale=total/target/trace_span
        events=[((t-trace_start)*scale,k) for t,k in rows]
        for width in (1,8,32,64):
            for window in (0,100,350,1000,3000):
                simulated[f"{target}/{width}/{window}"]=device_queue(events,total/target,curves,width,window)
    return dict(per_stratum=by,batches=hist,dimensions={k:np.quantile(a,[.5,.95,1.0],axis=0).tolist() for k,a in sizes.items()},
                arrivals=len(rows),wall_s=trace_span/1e9,offline=simulated)

def main():
    file=ROOT/"panel/panel.json"
    plan=read(file)
    cases={r["id"]:r for r in plan["cases"]}
    runs={}; measured={}
    for name in RUNS:
        folder=ROOT/name
        f=folder/"result.json"
        if not f.is_file():
            continue
        d=read(f)
        if name=="phased6":
            # The original phased worker kept an alias to its reused receipt list.
            # Per-case receipts were serialized before the list was reused.
            for row in d["rows"]:
                row["meters"]=read(open_pin(row["file"]))["meters"]
        jobs=[read(x) for x in sorted((folder/"jobs").glob("*.json"))]
        assert all(j["active_after"]==0 for j in jobs)
        runs[name]=dict(mode=d["mode"],workers=d["workers"],wall=d["wall"],
                        job=[{k:v for k,v in j.items() if k!="samples"} for j in jobs],
                        io=read(folder/"job-io.json") if (folder/"job-io.json").is_file() else None,
                        stages={str(rep):stats([r for r in d["rows"] if r["rep"]==rep])
                                for rep in sorted({r["rep"] for r in d["rows"]})})
        measured[name]=d["rows"]
    base={r["id"]:r["digest"] for r in measured["prod6"] if r["rep"]==0}
    for name,rows in measured.items():
        runs[name]["digest_differences"]=[(r["rep"],r["id"]) for r in rows if r["digest"]!=base[r["id"]]]
    production=measured.get("prod6b",measured["prod6"])
    warm=[r for r in production if r["rep"]==1]
    strata={f"{a}/{b}":stats([r for r in warm if (r["act"],r["tier"])==(a,b)])
            for a in (1,2) for b in ("N","E","Boss")}
    for tag,s in strata.items():
        a,t=tag.split("/")
        subset=[c for c in cases.values() if c["act"]==int(a) and c["tier"]==t]
        decks=[len(c["source"]["deck"]) for c in subset]
        s["deck"]=[min(decks),float(np.median(decks)),max(decks)]
    storage={}
    for k in warm[0]["bytes"]:
        storage[k]={name:dict(mean=float(np.mean([r["bytes"][k][i] for r in warm])),
                               quantiles=quantiles([r["bytes"][k][i] for r in warm]))
                    for i,name in enumerate(("raw","gzip","encode_gzip_ns"))}
    archive_bytes=[r["file"]["bytes"] for r in warm]
    allocated=[ntfs(ASSET/r["file"]["path"]) for r in warm]
    physical_ns={name:dict(mean=float(np.mean(values)),quantiles=quantiles(values))
                 for name,values in (("gzip",archive_bytes),("ntfs",allocated))}
    mean=physical_ns["ntfs"]["mean"]
    storage_table={str(r):{str(h):mean*r*h*3600/1e9 for h in (1,8,24)} for r in (30,50,100)}
    unique_menus={c["original_menu"]["path"]:c["original_menu"] for c in cases.values()}
    label_files=[read(open_pin(ref)) for ref in unique_menus.values()]
    labels=sum(len(x["scenarios"])*4 for x in label_files)
    compact_reference=dict(menus=len(unique_menus),battles=labels,
                           gzip=sum(r["bytes"] for r in unique_menus.values()),
                           ntfs=sum(ntfs(ASSET/r["path"]) for r in unique_menus.values()))
    actor=[]
    actor_shapes=[]
    for path in sorted((ROOT/"actor-capture").glob("actor-*.jsonl")):
        ids=[]
        with path.open(encoding="utf8") as f:
            for line in f:
                row=json.loads(line)
                ids.append(row["id"])
                actor_shapes.append([len(row["actions"]),len(row["kind"]),len(row["cat"]),
                                     len(row["num"]),len(row["form"]),row["packed_bytes"]])
            actor.append(dict(captured=len(ids),first=ids[0],last=ids[-1],clip=len(ids)>=384))
    extra=sum(r["profile"]["actor_calls"] for r in warm)
    totals=roots(warm,cases)
    captured_lb=sum(d["last"]+1 for d in actor)
    assert captured_lb<=totals["O96_actor_calls"],(captured_lb,totals)
    summary=dict(panel=pin(file),strata=strata,runs=runs,proof_roots=dict(totals),
                 storage=storage,stored_proof=physical_ns,storage_table_gb=storage_table,
                 compact_menu=compact_reference,actor_counts=actor,other_actor_calls=extra,traffic=traffic(),
                 actor_shapes=np.quantile(actor_shapes,[.5,.95,1],axis=0).tolist(),
                 free=shutil.disk_usage(ROOT).free)
    print("summarized live replay",summary["proof_roots"],flush=True)
    target=ROOT/"analysis.json"
    if "--summary-only" in sys.argv:
        target=ROOT/"analysis-extra.json"
    else:
        previous=read(target) if target.exists() else {}
        parity=previous.get("historical_parity") if previous.get("panel")==summary["panel"] else None
        summary["historical_parity"]=parity if parity is not None else dict(historical(warm,cases))
    save(target,summary)
    print("wrote",target.name,summary.get("historical_parity"),flush=True)

if __name__=="__main__":
    main()

"""Evaluate the frozen policies on byte-bound, common entrance states."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import cache
import os
import threading
import time
from datetime import datetime
import sys

from hard_paths import FAST, FIRST, HERE, LANES, MAX_WORLDS, OUT, RAW, REPO, ROOMS, bind, clock, delta, pinned, read, save, sha

ARMS = ("A32","O64","O96","V16384","V65536","R1024","R4096","12G-B1","12G-C1","12C","12D-F","12F-B","12F-C")
HIST = REPO/"experiments/m1-rep-12h-night"


@cache
def history():
    sys.path.insert(0,str(HERE.parent/"NightValue"))
    import contract
    import hashlib
    audit=REPO/"experiments/m1-rep-12d/architecture-audit.md"
    original=contract.sha
    def historical_sha(path):
        if path==audit:
            payload=path.read_bytes().replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
            return hashlib.sha256(payload).hexdigest()
        return original(path)
    contract.sha=historical_sha
    import h_runtime as h
    h.RAW=h.p.native.LOG=h.p.wire.LOG=RAW
    return h


def definitions():
    g=REPO/"experiments/m1-rep-12g"
    f=REPO/"experiments/m1-rep-12f"
    pins=read(HIST/"protocol.json")["assets"]
    first={arm:dict(binary=info, policy="compact") for arm,info in
           read(FAST/"build-compact.json").items()}
    first["O96"]=first["O64"]
    for name in ("h1","h2"):
        first.update({k:v for k,v in read(HIST/f"battle-{name}.json")["identities"].items()
                      if k.startswith(("R","V"))})
    for k in ("B1","C1"):
        first["12G-"+k]=dict(weight=read(g/"fit-main.json")["selected"][k]["weight"],
                             native=pins["open"] if k=="B1" else read(f/"build.json")["executable"],
                             score=k[0])
    for k,w in read(f/"evaluation-seal.json")["weights"].items():
        if k in ("B","C"):
            first["12F-"+k]=dict(weight=w,native=pins["open"] if k=="B" else read(f/"build.json")["executable"],score=k)
    first["12C"]=dict(native=pins["12c"],alpha=read(REPO/"experiments/m1-rep-12c/formal-seal.json")["alpha"])
    first["12D-F"]=dict(native=pins["p10"],alpha=.1)
    return first


def compact_evaluator(arm):
    from pipeline import Lane, Native, p, digest
    p.native.LOG=p.wire.LOG=RAW
    import pipeline
    pipeline.RAW=RAW
    proof=pinned(read(HIST/"protocol.json")["assets"]["greedy"])
    pin=read(FAST/"build-compact.json")["A32" if arm=="A32" else "O64"]
    from hard_paths import ASSET
    assert sha(ASSET/pin["binary"])==pin["sha256"]
    local=threading.local()
    workers=[]
    def run(jobs):
        if not hasattr(local,"lane"):
            lane=Lane(arm,"compact")
            native=Native(lane.exe,True)
            local.lane,local.native=lane,native
            workers.append(native)
        lane,native=local.lane,local.native
        played=[]
        values=[]
        for job in jobs:
            lane.clock=Counter()
            w,menus,_=native.run(dict(job,open=True,search=True,transition_limit=int(arm[1:])),
                                 lane.score,lane.outer,lane.clock)
            played.append(w)
            values.append(dict(scores=digest([(ans, vs) for _, ans, vs in menus]), clock=dict(lane.clock)))
        return played, values
    def audit(jobs,played):
        return force_replay(p,proof,jobs,played)
    return run,audit,lambda:[w.close() for w in workers]


def historical_evaluator(arm, definition):
    h=history()
    pins=read(HIST/"protocol.json")["assets"]
    proof=pinned(pins["greedy"])
    if arm.startswith(("V","R")):
        from reveal_fit import load_predictor
        if arm.startswith("R"):
            runtime=h.Runtime(r_model=load_predictor(definition["weight"]),r_threshold=definition["threshold"])
            inner="R"
        else:
            runtime=h.Runtime(value_pin=definition["weight"])
            inner="A"
        def play(jobs):
            return runtime.run(inner,jobs), [{} for q in jobs]
    else:
        import fv_score
        scorer=fv_score.Scorer({definition["score"]:definition["weight"]} if "weight" in definition else None)
        def verified_simulate(jobs,*,score=None,outer=None,exe=None):
            assert all(FIRST <= q["seed"] < FIRST+MAX_WORLDS or FIRST+10000 <= q["seed"] < FIRST+10064 for q in jobs)
            return h.p.sim(jobs,exe,outer,score)
        fv_score.simulate=verified_simulate
        if "weight" in definition:
            def play(jobs):
                return scorer.run(definition["score"],jobs), [{} for q in jobs]
        else:
            assert definition["alpha"]==.1
            def play(jobs):
                return scorer.run("12C" if arm=="12C" else "P10",jobs), [{} for q in jobs]
    return play,lambda jobs,played:force_replay(h.p,proof,jobs,played),lambda:None


def force_replay(p, executable, jobs, played):
    forced=[]
    for q,w in zip(jobs,played,strict=True):
        fight,=w["settled"]
        forced.append(dict(q,open=True,search=False,detail=False,force=[a[1] for a in fight["actions"]]))
    return p.sim(forced,executable)


def result(entry, w, audit, extra):
    q=entry["job"]
    f,=w["settled"]
    check,=audit["settled"]
    assert f==check,(q["seed"],q["floor"],f["hp"],check["hp"])
    assert (w["world"],f["floor"],f["enc"],f["room"],f["entry"],f["before"])==(
        q["seed"],q["floor"],q["enc"],q["room"],entry["entry"],entry["before"])
    assert [w["cards"][n] for n in f["deck"]]==entry["deck"]
    actions=[a[1] for a in f["actions"]]
    reveals=[]
    total=Counter()
    for m in w["search_log"]:
        assert not m["stats"].get("invalid")
        total.update(queries=1,transitions=m["stats"]["steps"],generation_ns=m["generation_ns"])
        if "predictions" in m:
            total.update(m["predictions"]["cost"])
        if "revealed" in m:
            assert actions[m["step"]]==m["revealed"]
            reveals.append(dict(step=m["step"],**m["night_score"]["reveal_witness"]))
        if "chosen" in m:
            opt=m["options"][m["chosen"]]
            last=m["step"]+len(opt["actions"])
            assert actions[m["step"]:last]==opt["actions"]
            if opt["end"].get("terminal"):
                assert last==len(actions) and opt["end"]["hp"]==f["hp"]
            else:
                assert [last-1,opt["end"]] in f["cs"]
    return dict(seed=q["seed"],offset=len(q["prefix"]),floor=f["floor"],room=f["room"],enc=f["enc"],entry=f["entry"],
                hp=f["hp"],win=f["win"],potions=f["potions"],actions=actions,verified=True,
                reveals=reveals,steps=f["actions"],C=f["cs"],after=f["after"],cost=dict(total),**extra)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("arms",nargs="+",choices=ARMS)
    parser.add_argument("--limit-per-room",type=int)
    study=parser.add_mutually_exclusive_group()
    study.add_argument("--natural",action="store_true")
    study.add_argument("--room",choices=ROOMS)
    opt=parser.parse_args()
    panel=OUT/("natural-panel.json" if opt.natural else "panel.json")
    assert panel.is_file(),"Blind panel must be frozen before any comparison"
    ident=sha(panel)
    rows=read(panel)["panels"]
    if opt.limit_per_room:
        rows={k:v[:opt.limit_per_room] for k,v in rows.items()}
    if opt.natural:
        entries=rows["Natural"]
    elif opt.room:
        entries=rows[opt.room]
    else:
        entries=[r for pair in zip(*(rows[k] for k in ROOMS),strict=True) for r in pair]
    ledger=definitions()
    end=datetime.fromisoformat(os.environ["HARD_RESEARCH_END"]).timestamp()
    arm_list=opt.arms
    for arm in arm_list:
        if opt.room:
            stage=f"timing-{opt.room}-{len(entries)}"
        elif opt.natural:
            stage="natural"
        else:
            stage="battle" if opt.limit_per_room is None else f"pilot-{opt.limit_per_room}"
        summary=OUT/f"{stage}-{arm}.json"
        if summary.exists():
            assert read(summary)["panel"]==ident
            continue
        definition=ledger[arm]
        for k in ("weight","native"):
            if k in definition:
                pinned(definition[k])
        print("Start",arm,len(entries),flush=True)
        before=clock()
        play,proof,close=compact_evaluator(arm) if arm in ("A32","O64","O96") else historical_evaluator(arm,definition)
        groups=[entries[i:i+8] for i in range(0,len(entries),8)]
        def part(pair):
            ix,batch=pair
            path=RAW/stage/arm/f"{ix:04}.json.gz"
            if path.exists():
                saved=read(path)
                assert saved["panel"]==ident and saved["definition"]==definition
                return bind(path)
            jobs=[e["job"] for e in batch]
            t=time.perf_counter()
            played,extra=play(jobs)
            mid=time.perf_counter()
            audited=proof(jobs,played)
            stop=time.perf_counter()
            records=[result(*x) for x in zip(batch,played,audited,extra,strict=True)]
            save(path,dict(panel=ident,definition=definition,records=records,
                           play_worker_s=mid-t,audit_worker_s=stop-mid))
            return bind(path)
        shards=[]
        try:
            with ThreadPoolExecutor(LANES) as pool:
                for i in range(0,len(groups),LANES):
                    reserve=10 if opt.room else 30
                    if time.time()+reserve>=end:
                        print("Not enough time for another wave",arm,flush=True)
                        return
                    shards.extend(pool.map(part,enumerate(groups[i:i+LANES],i)))
                    print(arm,min(len(shards)*8,len(entries)),flush=True)
        finally:
            close()
        save(summary,dict(arm=arm,panel=ident,definition=definition,files=shards,rows=len(entries),
                          cost=delta(before,clock()),lanes=LANES))
        print("Complete",arm,delta(before,clock()),flush=True)

if __name__=="__main__":
    main()

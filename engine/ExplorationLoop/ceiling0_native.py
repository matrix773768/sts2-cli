"""Cold replay of original full tapes and independent focused Boss replays."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from multiprocessing.util import Finalize
import sys
from time import perf_counter

from ceiling0_paths import OUT, P5C, RAW, WORKERS, checked, digest, pin, read, save
import pipeline
from pipeline import p
from special_portfolio_data import get

LIVE=None


def live_worker_init():
    import act_portfolio_runtime as act
    global LIVE
    act.RAW=RAW/"jb-live"
    LIVE=act.Session(read(P5C/"policy-lock.json"))
    Finalize(None,LIVE.close,exitpriority=20)


def live_case(case):
    t=perf_counter()
    try:
        play=LIVE.play(case["job"],"A",diagnostic=True)
        f,=play["world"]["settled"]
        actions=[a[1] for a in f["actions"]]
        assert actions==case["actions"] and f["hp"]==case["hp"] and f["potions"]==case["potions"]
        assert f["win"]==case["win"] and f["enc"]==case["enc"] and f["entry"]==case["entry_hp"]
        return dict(case=case["id"],encounter=case["enc"],verified=True,native=play,actions=actions,
                    end_hp=f["hp"],entry_hp=f["entry"],potions=f["potions"],win=f["win"],wall=perf_counter()-t)
    except Exception as exc:
        LIVE.reset()
        return dict(case=case["id"],encounter=case["enc"],verified=False,error=repr(exc),wall=perf_counter()-t)


def live():
    t=perf_counter()
    cases=get(read(OUT/"source.json")["roster"])
    with ProcessPoolExecutor(8,initializer=live_worker_init) as pool:
        rows=list(pool.map(live_case,cases))
    file=RAW/"jb-live-pilot.json.gz"
    save(file,rows)
    save(OUT/"jb-live.json",dict(records=len(rows),identical=sum(r["verified"] for r in rows),evidence=pin(file),
         wall=perf_counter()-t,errors=[r for r in rows if not r["verified"]]))
    print("JB renewed O96 deployment",sum(r["verified"] for r in rows),"/",len(rows),flush=True)


def joined(case):
    return case["job"]["prefix"]+case["actions"]


def native_batch(cases):
    started=perf_counter()
    book=read(P5C/"policy-lock.json")
    run_auditor=checked(book["full_proof"])[0]
    combat_native=checked(book["runtime"]["physical"])[0]
    fresh=p.sim([dict(seed=r["seed"],native_tape=joined(r)) for r in cases],run_auditor)
    full_wall=perf_counter()-started
    jobs=[dict(r["job"],force=r["actions"],open=True,search=False) for r in cases]
    focused=p.sim(jobs,combat_native)
    focus_wall=perf_counter()-started-full_wall
    result=[]
    for case,a,b in zip(cases,fresh,focused,strict=True):
        hp=case["hp"]
        full=a["entries"][-1]
        root=case["job"]
        assert full==[len(root["prefix"]),root["floor"],root["enc"],"Boss",1,case["entry_hp"]]
        assert a["settlements"][-1]==[len(joined(case))-1,hp]
        assert a["status"]==("Boss1Clear" if case["win"] else "Death")
        assert [x[1] for x in a["actions"] if x[0]>=len(root["prefix"])]==case["actions"]
        fight,=b["settled"]
        assert [x[1] for x in fight["actions"]]==case["actions"]
        for key,value in (("hp",hp),("entry",case["entry_hp"]),("enc",root["enc"]),("win",case["win"]),("potions",case["potions"])):
            assert fight[key]==value,(case["seed"],key,fight[key],value)
        result.append(dict(id=case["id"],seed=case["seed"],status="verified",physical_tape=digest(joined(case)),
                           full=a,focused=dict(status=b["status"],hash=b["hash"],fight=fight)))
    return result,full_wall,focus_wall


def safe_batch(cases):
    try:
        return native_batch(cases)
    except Exception as error:
        if len(cases)==1:
            return [dict(id=cases[0]["id"],seed=cases[0]["seed"],status="replay_error",error=repr(error))],0,0
        left=safe_batch(cases[:len(cases)//2])
        right=safe_batch(cases[len(cases)//2:])
        return left[0]+right[0],left[1]+right[1],left[2]+right[2]


def verify():
    t=perf_counter()
    receipt=read(OUT/"source.json")
    hist=get(receipt["index"])
    selections={r["id"] for r in get(receipt["roster"])}
    cases=[r for r in hist if not r["win"] or r["id"] in selections]
    dest=RAW/"jb"
    dest.mkdir(exist_ok=True)
    pipeline.RAW=p.native.LOG=p.wire.LOG=dest
    summary=Counter()
    index=[]
    states=[]
    batch=8
    with ThreadPoolExecutor(WORKERS) as pool:
        for i,(proof,full,focus) in enumerate(pool.map(safe_batch,[cases[k:k+batch] for k in range(0,len(cases),batch)])):
            item=dest/f"{i:04}.json.gz"
            save(item,proof)
            index.append(pin(item))
            states.extend(row for row in proof if row["id"] in selections)
            summary.update(r["status"] for r in proof)
            summary.update(full_seconds=full,focus_seconds=focus)
    assert len(states)==24
    pilot=RAW/"jb-pilot.json.gz"
    save(pilot,states)
    save(OUT/"jb.json",dict(checked=len(cases),failures_replayed=sum(not r["win"] for r in cases),
         roster=len(selections),counts=summary,wall=perf_counter()-t,proofs=index,pilot=pin(pilot)))
    print("JB physical replay",len(cases),dict(summary),flush=True)


if __name__=="__main__":
    live() if sys.argv[1:]==["--live"] else verify()

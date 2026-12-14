"""Full natural two-act runs. All study policies are replayed by ForkLab."""
from os1_env import *
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from collections import Counter
import gzip
from traceback import format_exc


def choose(raw,policy,unused):
    from rl_policy import public_request
    from os1_policy import act
    assert unused is None
    return act(public_request(raw),policy,gate)


def initialize(plan):
    global native,roll,gate,folder,settings
    import rl2_timing
    import rl2_rollout as roll
    import continuations as native
    settings=plan
    spec=plan["spec"]
    folder=JOB/"panels"/spec["name"]
    gate=None
    assert native.JOB==roll.JOB==JOB and os.environ["TP2_MODE"]=="MEK"
    rl2_timing.initialize(spec)
    native.decide=choose


def run_one(seed):
    global gate
    spec=settings["spec"]
    out=folder/f"{seed}.json.gz"
    receipt=folder/f"{seed}.receipt.json"
    if receipt.exists():
        prior=read(receipt)
        assert prior["spec"]==spec and open_pin(prior["file"])==out
        return prior
    tick=time.perf_counter()
    gate=settings.get("gates",{}).get(str(seed))
    if spec["arm"] in ("first","later"):
        assert gate and gate["arm"]==spec["arm"]
    try:
        w,world=native.checked_play(seed)
        if world is not None:
            assert w["full"]
            if w["resolved"]:
                assert w["metrics"]["clear2"]==int(w["status"]=="Boss2Clear")
            # Match every card action to this branch's own public menu.
            decisions={r["step"]:r for r in w["decisions"]}
            for m in w["menus"]:
                if spec["mode"]!="legacy":
                    c,r=choose(m,native.POLICY,None)
                    assert r==decisions[m["step"]] and w["tape"][m["step"]]==c
            if gate is not None and w["resolved"]:
                item=next(m for m in w["menus"] if m["step"]==gate["first"])
                assert sig(item)==gate["root"] and sig(w["tape"][:gate["first"]])==gate["prefix"]
            w["menus"]=[m for m in w["menus"] if m["decision"]["kind"]=="card"]
            if not spec["name"].startswith("pilot-"):
                w.pop("reward",None)
        packet=orjson.dumps(dict(spec=spec,seed=seed,gate=gate,worlds=[w]))
        data=gzip.compress(packet,compresslevel=2,mtime=0)
        tmp=out.with_suffix(".writing")
        with tmp.open("wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(out)
        row=dict(seed=seed,spec=spec,file=pin(out),wall_s=time.perf_counter()-tick,
            full=int(w["full"]),effective=int(w["resolved"]),status=w["status"],metrics=w["metrics"],
            overrides=w.get("overrides"),proof_s=w['proof_s'],digest=w.get("verified",{}).get("digest"))
        save(receipt,row)
        with receipt.open("r+b") as f:
            os.fsync(f.fileno())
        return row
    except Exception:
        save(folder/f"{seed}-{os.getpid()}.failure.json",dict(error=format_exc(),seed=seed,spec=spec))
        raise


def pool(label):
    active()
    folder=JOB/"panels"/label
    plan=read(folder/"plan.json")
    assert plan["spec"]["name"]==label
    n=plan["workers"]
    seeds=iter(plan["seeds"])
    pending=set()
    rows=[]
    t=time.perf_counter()
    with ProcessPoolExecutor(max_workers=n,initializer=initialize,initargs=(plan,)) as workers:
        while True:
            while len(pending)<n and left()>230 and not (JOB/"stop.json").exists() and not (folder/"stop.json").exists():
                seed=next(seeds,None)
                if seed is None:
                    break
                pending.add(workers.submit(run_one,seed))
            if not pending:
                break
            done,pending=wait(pending,return_when=FIRST_COMPLETED)
            for future in done:
                rows.append(future.result())
                if len(rows)%128==0:
                    print(label,len(rows),now().isoformat(),round(len(rows)/(time.perf_counter()-t),3),flush=True)
    assert sorted(r["seed"] for r in rows)==plan["seeds"]
    result=dict(plan=pin(folder/"plan.json"),families=len(rows),status=Counter(r["status"] for r in rows),
        full=sum(r["full"] for r in rows),effective=sum(r["effective"] for r in rows),
        bytes=sum(r["file"]["bytes"] for r in rows),wall_s=time.perf_counter()-t,
        proof_s=sum(r["proof_s"] for r in rows),workers=n)
    save(folder/"result.json",result)
    print(label,result,flush=True)


if __name__=="__main__":
    pool(sys.argv[1])

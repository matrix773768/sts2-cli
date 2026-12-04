"""Native audit of every deployed battle trajectory and blind matched blocks for whole-run confirmation."""
from study import *
from collections import Counter

def smoke():
    base={(j["seed"],len(j["prefix"])):j for j,f in roots("gate",64)}
    rows=load(sorted((LOG/"gate"/"M").glob("*.gz"))[0])["rows"]
    jobs=[dict(base[r["world"],r["entry_step"]],open=True,search=False,force=[a[1] for a in r["actions"]]) for r in rows]
    for r,actual in zip(rows,simulate(jobs,TEACH)):
        f,=actual["settled"]
        assert (r["hp"],r["win"],r["potions"],r["C_steps"],r["actions"])==(f["hp"],f["win"],f["potions"],[s for s,b in f["cs"]],f["actions"])
    dump(OUT/"confirmation-replay-smoke.json",dict(world_set="gate",fights=len(rows),binary=assets.entry(TEACH)))

def pool_smoke():
    import multiprocessing
    from natural_runs import lane
    with multiprocessing.get_context("spawn").Pool(2) as pool:
        for n in (8,12):
            for key in ("A","B"):
                pool.starmap(lane,[("calibration-pool","gate",key,n,2,i,0 if n==8 else 8) for i in range(2)])
        pool.close();pool.join()
    worlds=0
    for key in ("A","B"):
        for p in sorted((DATA/"calibration-pool"/key).glob("*.gz")):
            actual=load(p);assert actual==load(DATA/"calibration-cpu"/key/p.name)
            worlds+=len(actual)
    assert worlds==24
    dump(OUT/"matched-tranche-smoke.json",dict(runs=worlds,worlds=12,arms=["A","B"],distinct_tranches=2,settlement_and_tape_parity=True))

def battles(n):
    seal=load(OUT/"final-seal.json");split=seal["battle_split"];keys=list(dict.fromkeys(seal["battle"]))
    for k in keys:assert Policy(k).conf==seal["configs"][k]
    baseline(split,n)
    panel_run("final-battle",split,n,keys)
    base={(j["seed"],len(j["prefix"])):j for j,_ in roots(split,n)}
    dest=LOG/"final-battle-actual";dest.mkdir(exist_ok=True)
    def check(path):
        saved=dest/path.name
        if saved.exists():return load(saved)
        seen={};count=Counter()
        for k in keys:
            for r in load(LOG/"final-battle"/k/path.name)["rows"]:
                seq=tuple(a[1] for a in r["actions"]);key=(r["world"],r["entry_step"],seq)
                expected=[r["hp"],r["win"],r["potions"],r["C_steps"]]
                if key in seen:assert expected==seen[key]
                seen[key]=expected;count[k]+=1
        jobs=[dict(base[w,e],open=True,search=False,force=seq) for w,e,seq in seen]
        raw=simulate(jobs,TEACH)
        for job,(key,expect),actual in zip(jobs,seen.items(),raw):
            f,=actual["settled"]
            result=[f["hp"],f["win"],f["potions"],[s for s,b in f["cs"]]]
            if tuple(a[1] for a in f["actions"])!=key[2] or result!=expect:
                dump(LOG/("witness-final-actual-"+path.name),dict(job=job,expect=expect,actual=f))
                raise ValueError(("actual confirmation mismatch",key[:2]))
        summary=dict(arms=count,unique_tapes=len(jobs),native_actions=sum(len(k[2]) for k in seen))
        dump(saved,summary);return summary
    counts=Counter();unique=actions=0
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        for block in pool.map(check,sorted((LOG/"final-battle"/keys[0]).glob("*.json.gz"))):
            counts.update(block["arms"]);unique+=block["unique_tapes"];actions+=block["native_actions"]
    assert all(counts[k]==len(base) for k in keys)
    dump(OUT/"final-battle-native.json",dict(counts=counts,unique_tapes=unique,native_actions=actions,source_worlds=n,binary=assets.entry(TEACH),config_sha=sha(OUT/"final-seal.json")))
    from metrics import analyze
    analyze("final-battle",keys)

def whole():
    from natural_runs import lane,analyze
    import multiprocessing
    seal=read(OUT/"final-seal.json");keys=seal["run"];split=seal["run_split"]
    assert len(set(keys))==3
    floors=[256,512,1024,2048,3072,4096];n=0;seconds_per_world=None
    with multiprocessing.get_context("spawn").Pool(2) as pool:
        while n<4096 and time.time()<END-900:
            next_floor=next(k for k in floors if k>n);step=min(128,next_floor-n)
            if seconds_per_world:
                affordable=int((END-900-time.time())/max(.01,1.20*seconds_per_world))//4*4
                if affordable<4:break
                step=min(step,affordable)
            target=n+step;started=time.time();deployed=0
            for key in keys:
                folder=LOG/"final-runs"/key;clock=folder/"clock.json"
                prior=load(clock) if clock.exists() else {}
                if prior.get("worlds",0)>=target:continue
                began=time.time();cpu=job_cpu()
                pool.starmap(lane,[("final-runs",split,key,target,2,i,n) for i in range(2)],chunksize=1)
                # An interrupted last tranche may have lane interleaving. Only certify its contiguous world prefix.
                first=SPLITS[split][0];committed=n
                for j in range(n,target,4):
                    if not (folder/f"{first+j}.receipt.json").exists():break
                    committed+=4
                phases=prior.get("phases",[])+[dict(start=began,end=time.time(),begin_world=n,worlds=committed,target=target,lanes=2,job_cpu_s=job_cpu()-cpu)]
                dump(clock,dict(worlds=committed,seconds=sum(p["end"]-p["start"] for p in phases),lanes=2,phases=phases))
                deployed+=target-n
                if committed<target:break
            if any(not (LOG/"final-runs"/k/"clock.json").exists() or load(LOG/"final-runs"/k/"clock.json")["worlds"]<target for k in keys):break
            if deployed==step*len(keys):seconds_per_world=(time.time()-started)/step
            n=target;print("matched tranche",n,flush=True)
            if n in floors:
                analyze("final-runs",keys,True,n)
                dump(OUT/f"final-runs-{n}.json",load(OUT/"final-runs-metrics.json"))
        pool.close();pool.join()
    if n<4096:analyze("final-runs",keys,True)
    dump(OUT/"final-window-actual.json",dict(completed=load(OUT/"final-runs-metrics.json")["arms"]["A"]["n"],max_worlds=4096,
        formal_stop=time.time(),archive_margin_seconds=900,last_complete_tranche=n,selection_inputs="wall time and completed receipts only"))

if __name__=="__main__":
    if sys.argv[1]=="battle":battles(int(sys.argv[2]))
    elif sys.argv[1]=="smoke":smoke()
    elif sys.argv[1]=="pool-smoke":pool_smoke()
    else:whole()

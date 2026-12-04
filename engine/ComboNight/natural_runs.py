"""Whole Act I under each policy, common unseen worlds, physical tape replay and settled resources."""
from study import *
from collections import Counter
_sessions={}

def ratio(numerator,denominator):
    numerator,denominator=np.broadcast_arrays(numerator,denominator)
    return np.divide(numerator,denominator,out=np.full(numerator.shape,np.nan),where=denominator>0)

def estimate(point,samples):
    valid=samples[np.isfinite(samples)]
    return dict(mean=float(point) if np.isfinite(point) else None,
                ci95=np.quantile(valid,[.025,.975]).tolist() if len(valid) else [None,None],
                valid_resamples=len(valid))
def lane(stage,split,policy,n,lanes,index,first_index=0):
    calibration=stage in ("calibration-runs","calibration-cpu","calibration-pool")
    seal=read(OUT/("calibration-seal.json" if calibration else "final-seal.json"));assert policy in seal["run"]
    session=(stage,split,policy)
    if session not in _sessions:
        pol=Policy(policy);assert pol.conf==seal["configs"][policy];outer=native.scorer();audit_exe=None
        if not calibration:
            from runtime_gate import apply
            apply(pol,seal)
            audit_exe=assets.verify(seal["run_auditor"])
        elif stage=="calibration-pool":audit_exe=assets.verify(read(OUT/"tape-audit-gate.json")["binary"])
        _sessions[session]=(pol,outer,audit_exe)
    pol,outer,audit_exe=_sessions[session]
    assert split==("gate" if calibration else seal["run_split"])
    start,count=SPLITS[split];assert n<=count
    folder=LOG/stage/policy;dest=DATA/stage/policy
    for j in range(first_index+index*4,n,lanes*4):
        if not calibration and time.time()>=END-900:break
        seed=start+j;receipt=folder/f"{seed}.receipt.json"
        if receipt.exists():continue
        js=[full(w,infer=True,extended=True) for w in range(seed,min(start+n,seed+4))];begin=time.time();cpu=job_cpu()
        raw=pol.sim(js,outer=outer);traj=[];menus=[];rows=[]
        for w in raw:
            states,ms=pack_menus(w);menus.append(dict(world=w["world"],states=states,menus=ms))
            fs=w["settled"];boss=next((f for f in fs if f["boss"]==1),None);won=w["status"]=="Boss1Clear"
            if won:assert boss and boss["win"]
            rows.append(dict(world=w["world"],status=w["status"],clear=won,reached=bool(w["reached"]),boss_hp=boss["entry"] if boss else None,boss_win=bool(boss and boss["win"]),
                fights=len(fs),elites=sum(f["room"]=="Elite" and f["win"] for f in fs),loss=sum(f["entry"]-f["hp"] for f in fs),potions=sum(f["potions"] for f in fs),
                gross_loss=sum(max(0,f["entry"]-f["hp"]) for f in fs),hp_end=fs[-1]["hp"] if fs else None,queries=len(ms),transitions=sum(m["stats"]["steps"] for m in ms),
                invalid=sum(m["stats"].get("invalid",0) for m in ms),discarded_potions=sum(a[2].startswith("DiscardPotion") for f in fs for a in f["actions"])))
            assert rows[-1]["invalid"]==0
            traj.append(native.compact(w))
        # Re-execute the entire native physical tape independently from the seed on the frozen teacher build.
        if audit_exe is None:
            check=simulate([dict(seed=w["world"],native_tape=w["tape"]) for w in traj],TEACH)
            for w,actual in zip(traj,check):
                fs=w["settled"];assert actual["settlements"]==[[f["actions"][-1][0],f["hp"]] for f in fs],w["world"]
                acts=[(a[0],a[1]) for f in fs for a in f["actions"]]
                assert [(o[0],o[3]) for o in actual["obs"][:len(acts)]]==acts
        else:
            from tape_audit import verify
            verified=verify(traj,audit_exe)
            for w,r,a in zip(traj,rows,verified):
                assert r["reached"]==(a["boss_hp"] is not None)
                r.update(boss_hp=a["boss_hp"],combat_potions=a["drinks"][0],outside_potions=a["drinks"][1],
                         potions=sum(a["drinks"]),discarded_potions=sum(a["discarded"]),outside_discards=a["discarded"][1],
                         unsupported_picks=w["unsupported"],resolved=a["status"]!="Open",audit_hash=a["hash"])
        p=dest/f"{seed}.json.gz";q=folder/f"{seed}.menus.json.gz";dump(p,traj);dump(q,menus)
        dump(receipt,dict(rows=rows,seconds=time.time()-begin,job_cpu_s=job_cpu()-cpu,lanes=lanes,policy=policy,tape_replay=True,trajectory=assets.entry(p),menus=assets.entry(q)))
        if j//(4*lanes)%16==0:print(policy,index,j,flush=True)
def run(stage,split,policy,n,lanes):
    begin=time.time();ps=[subprocess.Popen([sys.executable,"-X","utf8",__file__,"lane",stage,split,policy,str(n),str(lanes),str(i)]) for i in range(lanes)]
    try:
        while any(p.poll() is None for p in ps):
            if any(p.poll() not in (None,0) for p in ps):raise RuntimeError("run lane failed")
            time.sleep(2)
        assert all(p.returncode==0 for p in ps)
    finally:
        for p in ps:
            if p.poll() is None:p.terminate()
            p.wait()
    path=LOG/stage/policy/"clock.json"
    prior=load(path) if path.exists() else {}
    phases=prior.get("phases",[])+[dict(worlds=n,start=begin,end=time.time(),lanes=lanes)]
    dump(path,dict(worlds=n,seconds=sum(x["end"]-x["start"] for x in phases),lanes=lanes,phases=phases))
def analyze(stage,keys,common_prefix=False,max_worlds=None):
    arms={};worlds={};clock={}
    rng=np.random.default_rng(12122)
    for key in keys:
        folder=LOG/stage/key;rows=[row for p in sorted(folder.glob("*.receipt.json")) for row in load(p)["rows"]]
        rs={r["world"]:r for r in rows};assert len(rs)==len(rows);worlds[key]=rs
        clock[key]=load(folder/"clock.json") if (folder/"clock.json").exists() else dict(phases=[],worlds=0,seconds=0)
    raw_counts={key:len(r) for key,r in worlds.items()}
    if common_prefix:
        first=SPLITS[read(OUT/"final-seal.json")["run_split"]][0]
        last=first
        while (max_worlds is None or last-first<max_worlds) and all(last in worlds[k] for k in keys):last+=1
        if last==first:raise RuntimeError("no matched common world")
        worlds={k:{w:r for w,r in rows.items() if first<=w<last} for k,rows in worlds.items()}
    for key in keys:
        rows=list(worlds[key].values())
        summ=Counter(r["status"] for r in rows)
        arms[key]=dict(n=len(rows),statuses=summ,boss_entry_observed=sum(r["boss_hp"] is not None for r in rows),native_tape_replay=len(rows),
            total_potions=sum(r["potions"] for r in rows),total_elites=sum(r["elites"] for r in rows),total_transitions=sum(r["transitions"] for r in rows),clear=sum(r["clear"] for r in rows),boss_reached=sum(r["reached"] for r in rows))
    ids=sorted(worlds[keys[0]]);n=len(ids);assert all(set(ids)==set(r) for r in worlds.values())
    def terms(rows,k):
        if k=="conditional_boss":return np.array([r["boss_win"] for r in rows],float),np.array([r["reached"] for r in rows],float)
        if k=="entry_hp":return np.array([r["boss_hp"] or 0 for r in rows],float),np.array([r["boss_hp"] is not None for r in rows],float)
        return np.array([r[k] for r in rows],float),np.ones(n)
    metrics=["clear","reached","conditional_boss","entry_hp","elites","loss","gross_loss","potions","discarded_potions","fights","transitions"]
    if all("outside_potions" in r for data in worlds.values() for r in data.values()):
        metrics.extend(["combat_potions","outside_potions","outside_discards","unsupported_picks","resolved"])
    paired={};boot={}
    for k in metrics:
        arr={a:terms([worlds[a][i] for i in ids],k) for a in keys};samples={a:[] for a in keys};rng=np.random.default_rng(12122)
        for start in range(0,3000,50):
            ix=rng.integers(n,size=(50,n))
            for a,(x,d) in arr.items():samples[a].extend(ratio(x[ix].sum(1),d[ix].sum(1)))
        for j,a in enumerate(keys):
            x,d=arr[a];est=ratio(x.sum(),d.sum());boot[a]=np.asarray(samples[a]);arms[a][k+"_estimate"]=estimate(est,boot[a])
            for b in keys[:j]:
                xb,db=arr[b];paired.setdefault(a+"-"+b,{})[k]=estimate(est-ratio(xb.sum(),db.sum()),boot[a]-boot[b])
    dump(OUT/(stage+"-metrics.json"),dict(arms=arms,pairs=paired,clock=clock,raw_completed=raw_counts,contiguous_cutoff=common_prefix))
    dump(LOG/(stage+"-paired-worlds.json.gz"),[[i,{k:worlds[k][i] for k in keys}] for i in ids])
if __name__=="__main__":
    if sys.argv[1]=="lane":lane(*sys.argv[2:5],*map(int,sys.argv[5:]))
    elif sys.argv[1]=="cpu-calibration":
        for key in ("A","B","M"):lane("calibration-cpu","gate",key,16,1,0)
    elif sys.argv[1]=="common-prefix":analyze("final-runs",read(OUT/"final-seal.json")["run"],True)
    elif sys.argv[1]=="analyze":analyze(sys.argv[2],sys.argv[3].split(","))
    else:run(*sys.argv[2:5],*map(int,sys.argv[5:]))

"""Isolated world owners. One worker is responsible for an entire (world, method) pair."""
from cradle import *
from rp_run import *
from rp_marks import label
from rp_worlds import identity as seed_id,partitions
from hashlib import sha256
from collections import Counter

LIVE=None


def seeds():
    pool=[seed_id(1810000000+int.from_bytes(sha256(
        f"outer-replay-1/385ea67/v1/{i}".encode()).digest(),"big")%5000000) for i in range(12)]
    all_ids=pool+sum(partitions().values(),[])
    for key in ("seed","canon","master","low32"):
        assert len(set(t[key] for t in all_ids))==len(all_ids)
    return pool


def freeze():
    check()
    verify_backend()
    print(put(JOB/"roster.json",dict(time=now().isoformat(),backend=pin(JOB/VERSION/"backend.json"),
        family="rp1-v1",pool=seeds(),cap=840,points=[144,300,480,660,840],arms={"A":12,"C":12,"G":12,"O":4},
        policy=sha(POLICY),design="paired C and G per ancestor, O engineering subset first four. First FULL win stops.")))


def derive(r,policy,choice,archive,i,lab):
    w=r["world"]
    d=outcome(r)
    assert r["prefix"]==policy.cut
    if i:
        assert choice and identity(r["seed"],w["tape"][:policy.cut])==choice["id"]
    marks=[]
    if r["status"] in ("Death","Victory"):
        marks=label(r)
    if r["status"] in ("Death","Victory",REFUSED):
        d.update(archive.admit(i,w,policy.cut,None,choice))
        if hasattr(archive,"remember") and r["status"]=="Death":
            archive.remember(w,marks,i)
    else:
        archive.tapes.append([])
    fights=[]
    for f,meta in zip(w["settled"],w["ov_fights"]):
        if f["entry_step"]>=policy.cut:
            fights.append([f[k] for k in ("boss","floor","enc","room","entry","hp","win","potions")]+[meta["entry"]["act"]])
    if marks:
        for m in marks:
            state=next(x["entry"] for x in w["ov_fights"] if x["step"]==m["step"])
            m.update(build=group(state),pot=state["potions"])
    requests=[v for v in r["model_requests"] if v["step"]>=policy.cut]
    d.update(marks=marks,trace=sig(w["tape"]),battles=fights,profile=None,
        guidance=[[a["step"],a["reason"],a.get("masked"),a["choice"],a.get("target"),a.get("kind")]
            for a in requests if a.get("target")],
        deep=[a["deep"] for a in requests if a.get("deep")],by_kind=dict(Counter(
            x["ov"]["kind"] for x in w["rows"] if x["step"]>=policy.cut and len(x["ov"].get("candidates",[]))>1)))
    return d


def search(lab,h,cfg,seed,arm):
    h.mkdir(exist_ok=False,parents=True)
    if arm in ("A","C"):
        manager,policy_type=Archive,Rollout
    elif arm=="G":
        from rp_guide import Guided,Descendant
        manager,policy_type=Guided,Descendant
    else:
        from rp_opportunity import Foresight,Planner
        manager,policy_type=Foresight,Planner
    start=perf_counter()
    base_cpu=lab.cpu()
    archive=manager(seed,arm,VERSION,cfg["family"])
    archive.lab=lab
    spent=0
    refs=[]
    reason="budget"
    limit=cfg["cap"]
    for i in range(2000):
        check()
        if spent>=limit:
            break
        if time.time()>=cfg["until"]:
            reason="time"
            break
        choice=archive.choose() if i else None
        if i and not choice:
            reason="empty"
            break
        policy=policy_type(archive,choice,i)
        r=protected_play(lab,seed,arm,policy)
        raw=put(h/f"{i:04d}.json.gz",r)
        if r["verified"]:
            d=derive(r,policy,choice,archive,i,lab)
        else:
            assert r["status"]=="NativeCRejected"
            archive.tapes.append([])
            d=dict(status=r["status"],prefix=policy.cut)
        node=archive.nodes[choice["id"]] if choice else None
        d.update(seed=seed,arm=arm,index=i,file=raw,scale=policy.scale,
            source=choice["source"] if choice else "initial",selected=choice,
            origin=choice["origin"] if choice else None,
            back=[node.act,node.floor,node.kind] if node else None)
        spent=lab.cpu()-base_cpu
        d.update(cpu=spent,wall=perf_counter()-start,inside=spent<=limit,timestamp=now().isoformat())
        refs.append(put(h/f"{i:04d}.receipt.json",d))
        print(seed,arm,i,d["status"],d.get("floor"),[round(m["z"],4) for m in d.get("marks",[])],round(spent,2),flush=True)
        if r["status"]=="Victory":
            reason="first_win" if d["inside"] else "late_win"
            break
        if arm=="A":
            reason="reference"
            break
        if r["status"] not in ("Death",REFUSED,"NativeCRejected"):
            reason="technical"
            break
    return put(h/"result.json",dict(seed=seed,arm=arm,receipts=refs,stats=archive.stats(),
        finish=reason,wall=perf_counter()-start,cpu=lab.cpu()-base_cpu))


def finish():
    if LIVE:
        LIVE.close()


def worker(task):
    global LIVE
    tag,seed,arm=task
    h=JOB/"seek"/tag
    cfg=read(h/"plan.json")
    if LIVE is None:
        LIVE=ReplayLab(VERSION,h/"runtime"/str(os.getpid()))
        Finalize(None,finish,exitpriority=100)
    try:
        return search(LIVE,h/arm/str(seed),cfg,seed,arm)
    except Exception:
        error=traceback.format_exc()
        print(error,flush=True)
        put(h/f"{arm}-{seed}-fault.json",dict(error=error))
        finish()
        LIVE=None
        return None


def panel(tag,arms,workers,minutes):
    check()
    verify_backend()
    h=JOB/"seek"/tag
    h.mkdir(exist_ok=False,parents=True)
    roster=read(JOB/"roster.json")
    assert roster["pool"]==seeds()
    tasks=[(tag,o["seed"],a) for i,o in enumerate(roster["pool"]) for a in arms if i<roster["arms"][a]]
    files=["rp_panel.py","rp_marks.py"]
    if "G" in arms or "O" in arms:
        files.append("rp_guide.py")
    if "O" in arms:
        files.append("rp_opportunity.py")
    plan=put(h/"plan.json",dict(time=now().isoformat(),roster=pin(JOB/"roster.json"),tasks=tasks,
        family=roster["family"],cap=roster["cap"],workers=workers,
        until=min(END.timestamp()-720,time.time()+60*minutes),
        code={k:sha(HERE/k) for k in files}))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results=list(pool.map(worker,tasks))
    print(put(h/"closed.json",dict(plan=plan,results=results)),flush=True)
    assert all(results)


if __name__=="__main__":
    if sys.argv[1]=="freeze":
        freeze()
    else:
        panel(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))

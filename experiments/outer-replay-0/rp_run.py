"""Per-world archive owner, immutable receipts and bounded parallel scheduler."""
from rp_lab import *
from rp_archive import Archive, Rollout, group, identity, REFUSED
from rp_query import inspect,measure
import gzip
from concurrent.futures import ProcessPoolExecutor,as_completed
from multiprocessing.util import Finalize
from statistics import fmean
import traceback


def put(path,obj):
    check()
    assert not path.exists()
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_suffix(".stage")
    raw=orjson.dumps(obj,option=orjson.OPT_SORT_KEYS)
    with tmp.open("xb") as f:
        f.write(gzip.compress(raw,compresslevel=2,mtime=0) if path.suffix==".gz" else raw)
        f.flush()
        os.fsync(f.fileno())
    tmp.rename(path)
    return pin(path)


def feedback(lab,seed,w,row,draws,index):
    from rp_native_reject import signature
    catalog=inspect(lab,seed,w,row)
    assays=[]
    for enemy in catalog:
        for k in range(draws):
            refusals=[]
            for _ in range(2):
                try:
                    item=measure(lab,seed,w,row,enemy,k)
                except RuntimeError:
                    if lab.bridge.proc is None or lab.bridge.proc.poll() is None:
                        raise
                    message=(lab.bridge.work/"stderr").read_text(errors="replace")
                    if not signature(message):
                        raise
                    refusals.append(message)
                    lab.replace_collector()
                else:
                    assert not refusals,"nonreproducible query abort"
                    assays.append(item)
                    break
            if refusals:
                assert len(refusals)==2 and signature(refusals[0])==signature(refusals[1])
                return None,dict(rejected=enemy,step=row["step"],index=k,stderr=refusals,partial=assays)
    labels=[r["label"] for r in assays]
    score=fmean(t["exit"]/t["assigned"] for t in labels)
    state=row["ov_pre"]
    profile=dict(step=row["step"],act=state["act"],floor=state["floor"],build=group(state),
        mode="uniform" if index%4==2 else "latest",ability=score,labels=labels)
    return profile,assays


def outcome(r):
    w=r["world"]
    st=w["ov_end"]
    requests=r["model_requests"]
    observed=[a for a in requests if a.get("preview")]
    used=[a for a in observed if a["reason"]=="opportunity"]
    changes=sum(a["choice"]!=a["masked"] for a in used)
    profile=r["search"] if "search" in r else {}
    return dict(status=r["status"],stages=r["proof"]["stages"],act=st["act"],floor=st["floor"],
        first_entry=sum(f["entry_step"]>=r["prefix"] for f in w["settled"]),
        successful_recovery=bool(r["prefix"] and r["verified"]),
        hp=st["hp"],steps=w["steps"],prefix=r["prefix"],fights=len(w["settled"]),
        retrieval=sum(a.get("reason")=="retrieval" for a in requests),
        reranked=sum(a.get("reason")=="retrieval" and a["choice"]!=a["masked"] for a in requests),
        terminal=w["settled"][-1]["enc"] if w["settled"] else None,
        o96=profile.get("transitions",0),short=sum(profile.get(x+"_transitions",0) for x in ("b","c")),
        verified_short=sum(profile.get(x+"_verified",0) for x in ("b","c")),
        oracle=r["proof"]["oracle"] | dict(requests=len(observed),used=len(used),changed=changes,
            plans=sum(bool(a.get("plan")) for a in used),
            fulfilled=sum(a["reason"]=="shop plan" for a in requests)),
        cpu_run=r["cpu_run"],cpu_proof=r["cpu_proof"],run_wall=r["total_s"])


def cost(item):
    # Main cost is worker+native CPU. This is a secondary, non-overlapping online expansion count.
    labels=(item["profile"] or {}).get("labels",[])
    transitions=item["steps"]-item["prefix"]+item["o96"]+item["short"]+2*item["oracle"]["branches"]
    for label in labels:
        transitions+=label["physical"]+sum(label["search"].get(i,0) for i in ("transitions","b_transitions","c_transitions"))
    return transitions


def protected_play(lab,seed,arm,policy):
    from rp_native_reject import signature
    from copy import copy
    start=perf_counter()
    before=lab.cpu()
    failures=[]
    for _ in range(2):
        trial=copy(policy)
        trial.rng=copy(policy.rng)
        try:
            result=lab.play(seed,trial if arm!="A" else None,policy.prefix,policy.oracle)
        except RuntimeError as error:
            message=(lab.bridge.work/"stderr").read_text(errors="replace")
            code=signature(message)
            if not code or lab.bridge.proc is None or lab.bridge.proc.poll() is None:
                raise
            failures.append(dict(code=code,requests=lab.bridge.requests,stderr=message))
            lab.replace_collector()
        else:
            assert not failures,"nonreproducible collector stop"
            return result
    assert failures[0]["code"]==failures[1]["code"]
    assert failures[0]["requests"]==failures[1]["requests"]
    return dict(seed=seed,verified=False,status="NativeCRejected",refusals=failures,
                prefix=policy.prefix,cpu=lab.cpu()-before,wall=perf_counter()-start)


def search(lab,home,cfg,seed,arm):
    start=perf_counter()
    init=lab.cpu()
    archive=Archive(seed,arm,cfg["version"],cfg["stream"])
    h=home/arm/str(seed)
    h.mkdir(exist_ok=False,parents=True)
    cap=cfg["budget"][arm]
    check()
    spent=0
    cumulative=0
    details=[]
    termination="suffix_limit"
    if cfg.get("resume"):
        from rp_readback import review,decode
        original=JOB/"panels"/cfg["resume"]
        old=read(JOB/"plans"/(cfg["resume"]+".json"))
        for key in ("backend","partition","stream","seeds","arms","budget","interval","draws"):
            assert old[key]==cfg[key]
        archive,refs,spent,cumulative,wall=review(original,old,seed,arm,restore=True)
        for i,ref in enumerate(refs):
            details.append(put(h/f"{i:04d}.receipt.json",decode(ref)))
        put(h/"revalidated.json",dict(source=cfg["resume"],n=len(refs),cpu=spent,steps=cumulative,
            elapsed=perf_counter()-start,readback_cpu=lab.cpu()-init))
        start=perf_counter()-wall
        init=lab.cpu()-spent
        if archive.witness:
            termination="first_win" if decode(refs[-1])["inside"] else "late_win"
    for i in range(len(details),cap["suffixes"]):
        if archive.witness:
            break
        check()
        if (home/"quarantine.json").exists() or time.time()>=cfg["until"]:
            termination="interrupted"
            break
        if spent>=cap["cpu"] or cumulative>=cap["expansions"]:
            termination="budget"
            break
        choice=archive.choose() if i else None
        if i and not choice:
            termination="exhausted"
            break
        policy=Rollout(archive,choice,i)
        r=protected_play(lab,seed,arm,policy)
        if not r["verified"]:
            # A rejection supplies no outcome or new edge. Its two attempts still use the CPU budget.
            assert r["status"]=="NativeCRejected"
            raw=put(h/f"{i:04d}.json.gz",dict(record=r,query=[],selected=choice))
            archive.tapes.append([])
            spent=lab.cpu()-init
            d=dict(seed=seed,arm=arm,index=i,file=raw,scale=policy.scale,
                status=r["status"],origin=choice["origin"] if choice else None,profile=None,
                prefix=len(policy.prefix),cpu=spent,wall=perf_counter()-start,expansions=cumulative,
                inside=spent<=cap["cpu"] and cumulative<=cap["expansions"],timestamp=now().isoformat())
            details.append(put(h/f"{i:04d}.receipt.json",d))
            print(seed,arm,i,"reproducible C rejection",round(spent,2),flush=True)
            if not i:
                termination="technical"
                break
            continue
        w=r["world"]
        assert w["steps"]>=policy.cut
        d=outcome(r)
        if i:
            assert choice and identity(seed,w["tape"][:policy.cut])==choice["id"]
        profile=None
        assays=[]
        resolved=r["status"] in ("Death","Victory")
        if resolved and r["status"]!="Victory" and i%cfg["interval"]==0:
            row=archive.profile_row(w,policy.cut,i,lab.glory_proof is not None)
            if row:
                profile,assays=feedback(lab,seed,w,row,cfg["draws"],i)
        if resolved or r["status"]==REFUSED:
            d.update(archive.admit(i,w,policy.cut,profile,choice))
        if isinstance(assays,dict):
            d["rejected_assay"]=assays["rejected"]
            d["partial_count"]=len(assays["partial"])
            d["partial_cost"]=sum(item["label"]["physical"]+sum(
                item["label"]["search"].get(key,0) for key in ("transitions","b_transitions","c_transitions"))
                for item in assays["partial"])
        raw=put(h/f"{i:04d}.json.gz",dict(record=r,query=assays,selected=choice))
        d.update(seed=seed,arm=arm,index=i,file=raw,scale=policy.scale,
                 origin=choice["origin"] if choice else None,source=choice["source"] if choice else "initial",
                 profile=profile)
        cumulative+=cost(d)+d.get("partial_cost",0)
        spent=lab.cpu()-init
        d.update(cpu=spent,wall=perf_counter()-start,expansions=cumulative,
                 inside=spent<=cap["cpu"] and cumulative<=cap["expansions"])
        d["timestamp"]=now().isoformat()
        details.append(put(h/f"{i:04d}.receipt.json",d))
        print(seed,arm,i,d["status"],d["floor"],round(spent,2),cumulative,flush=True)
        if not resolved and r["status"]!=REFUSED:
            termination="technical"
            break
        if r["status"]=="Victory":
            termination="first_win" if d["inside"] else "late_win"
            break
    summary=dict(seed=seed,arm=arm,receipts=details,finish=termination,stats=archive.stats(),
                 wall=perf_counter()-start,cpu=lab.cpu()-init,expansions=cumulative)
    return put(h/"result.json",summary)


LIVE=None


def close():
    global LIVE
    if LIVE is not None:
        lab,LIVE=LIVE,None
        lab.close()


def unit(args):
    global LIVE
    home,cfg,seed,arm=args
    if (home/"quarantine.json").exists() or time.time()>=cfg["until"]:
        return None
    check()
    try:
        if LIVE is None:
            LIVE=ReplayLab(cfg["version"],home/"runtime"/str(os.getpid()))
            Finalize(None,close,exitpriority=100)
        return search(LIVE,home,cfg,seed,arm)
    except Exception:
        body=dict(seed=seed,arm=arm,error=traceback.format_exc(),stamp=now().isoformat())
        save(home/f"failure-{seed}-{arm}.json",body)
        if not (home/"quarantine.json").exists():
            save(home/"quarantine.json",body)
        raise


def run(name):
    path=JOB/"plans"/(name+".json")
    cfg=read(path)
    check()
    verify_backend()
    assert cfg["backend"]==pin(JOB/cfg["version"]/"backend.json")
    if "partition" in cfg:
        assert cfg["partition"]==pin(JOB/"partitions.json")
        assert cfg["seeds"]==[r["seed"] for r in read(JOB/"partitions.json")["groups"][cfg["split"]]]
    assert cfg["code"]=={p.name:sha(p) for p in HERE.glob("rp_*.py") if p.name in cfg["code"]}
    assert cfg["until"] < END.timestamp()-240
    home=JOB/"panels"/name
    home.mkdir(exist_ok=False,parents=True)
    inputs=[(home,cfg,seed,arm) for seed in cfg["seeds"] for arm in cfg["arms"]]
    outputs=[]
    with ProcessPoolExecutor(max_workers=cfg["workers"]) as pool:
        for f in as_completed([pool.submit(unit,item) for item in inputs]):
            outputs.append(f.result())
    put(home/"complete.json",dict(plan=pin(path),results=outputs))


if __name__=="__main__":
    run(sys.argv[1])

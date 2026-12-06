"""Independent 64+32 comparison of entry and C-conditioned policy choice."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter,time

import numpy as np

import night_portfolio_runtime as runtime
from night_portfolio_paths import B, BATCH_HOLD, BATCH_SELECT, JB, NAMES, OUT, WORKERS, cutoff, digest, keys, read, save
from night_portfolio_trials import collect, matrices, scores, tasks
from scale_portfolio_stats import Design

DOSES=(8,16,32,64)


def engineer(roots):
    t=perf_counter()
    runtime.start()
    rt=runtime.LIVE
    witness=[]
    try:
        for q in (roots[0],next(r for r in roots if r["room"]!=roots[0]["room"])):
            probe=keys(q["id"],"3a-public-probe",2)
            for route in q["routes"]:
                for name in ((JB,) if route["endpoint"].get("terminal") else NAMES):
                    row,check=rt.conditional(q,route,name,probe[0])
                    alt,check_alt=rt.conditional(q,route,name,probe[0],perturb=probe[1])
                    assert check is not None and check_alt is not None
                    rt.prove([row,alt],[check,check_alt])
                    assert row["verified"] and alt["verified"] and row["fight"]==alt["fight"] and row["scores"]==alt["scores"]
                    witness.append(dict(root=q["id"],route=route["id"],teacher=name,key=probe[0],perturb=probe[1],
                                       proof=row["proof"],first_c=route["endpoint"],first_c_action=len(route["path"])-1,
                                       tape=[x[2] for x in row["fight"]["actions"]]))
    finally:
        rt.close()
    save(OUT/"diagnosis-engineering.json",dict(witness=witness,elapsed=perf_counter()-t,
        mechanism="sample at independently restored decision root; validate and force D prefix through pre-draw C"))
    print("physical C/terminal and hidden-perturbation gates",len(witness),flush=True)


def prepare_plan(pool,roots,available):
    plan_file=OUT/"diagnosis-plan.json"
    if plan_file.exists():
        return read(plan_file)
    pick=[r for e in sorted({q["encounter"] for q in roots[12:24]}) for r in roots[12:24] if r["encounter"]==e]
    calibration=[]
    for r in pick:
        calibration.extend(tasks("3a-calibration",r,"pilot",keys(r["id"],"3a-calibration",8)))
    t=perf_counter()
    refs,m=collect(pool,calibration,cutoff("diagnosis"))
    elapsed=perf_counter()-t
    verified=sum(n for s,n in m["counts"].items() if not s.startswith("unverified:"))
    rate=verified/elapsed
    safe=max(0.,cutoff("diagnosis")-time()-150.)
    nominal=sum(1 for r in roots for c in r["routes"] if not c["endpoint"].get("terminal"))*5*96
    target=4 if len(roots)==48 and rate*safe*.93>=nominal else 3
    retained=[r for r in roots if r["encounter_rank"]<=target]
    selected=[]
    all_keys=set()
    for root in retained:
        a=keys(root["id"],"3a-A",BATCH_SELECT)
        b=keys(root["id"],"3a-B",BATCH_HOLD)
        assert len(set(a+b))==len(a+b) and all_keys.isdisjoint(a+b)
        all_keys.update(a+b)
        selected.append(dict(root,selection_keys=a,holdout_keys=b))
    assert Counter(r["encounter"] for r in selected)=={e:target for e in available}
    p=dict(roots=selected,target=len(selected),roster=Counter(r["encounter"] for r in selected),
           phases=Counter(r["phase"] for r in selected),source_roster=digest(read(OUT/"diagnosis-options.json")),
           calibration=dict(files=refs,verified=verified,elapsed=elapsed,rate=rate,remaining= safe,**m))
    save(plan_file,p)
    if m["fatal"]:
        raise RuntimeError(("calibration gate",m["fatal"]))
    return p


def read_cases(refs,roots):
    frames,status,failed=matrices(refs)
    arrays=[]
    used=[]
    excluded=[]
    for root in roots:
        a,b=root["selection_keys"],root["holdout_keys"]
        x=[[[scores(frames,root,c,fold,name,k) for name in NAMES] for c in root["routes"]]
           for fold,k in (("A",a),("B",b))]
        if any(label is None for fold in x for c in fold for label in c):
            excluded.append(root["id"])
            continue
        arrays.append(x)
        used.append(root)
    return used,arrays,status,failed,excluded


def estimates(roots,labels,dose):
    d=Design(roots)
    train=np.asarray([v[0] for v in labels])[:,:,:,:dose,0]
    test=np.asarray([v[1] for v in labels])
    h=test[...,0]
    pot=test[...,1]
    n=len(roots)
    a=train.mean(axis=-1)
    j=NAMES.index(JB)
    b=NAMES.index(B)
    e=np.array([NAMES.index(r["entry_teacher"]) for r in roots])
    alive=np.array([[not c["endpoint"].get("terminal") for c in r["routes"]] for r in roots])
    i=np.arange(n)
    p=a.argmax(axis=2)
    alt=a.max(axis=2).argmax(axis=1)
    offered={"original":(np.zeros(n,dtype=int),np.full(n,j)),
             "J_tactics":(a[:,:,j].argmax(axis=1),np.full(n,j)),
             "B_tactics":(a[:,:,b].argmax(axis=1),np.full(n,b)),
             "E_tactics":(a[i,:,e].argmax(axis=1),e),
             "P_anchor":(np.zeros(n,dtype=int),p[:,0]),
             "P_tactics":(alt,p[i,alt])}
    outcomes={k:h[i,c,m] for k,(c,m) in offered.items()}
    base=outcomes["original"]
    table={k:dict(gain=d.summary((v-base).mean(axis=1)),absolute_end_hp=float(d.mean(v.mean(axis=1))),
                  changed=int(offered[k][0].sum()),deaths=int((v==0).sum()),
                  rescued=int(((v>0)&(base==0)).sum()),new_deaths=int(((v==0)&(base>0)).sum()),
                  potions=float(d.mean(pot[i,offered[k][0],offered[k][1]].mean(axis=1))))
           for k,v in outcomes.items()}
    v=h[i[:,None],np.arange(2)[None,:],p].mean(axis=-1)
    refs={"J":h[:,:,j].mean(axis=-1),"B":h[:,:,b].mean(axis=-1),"E":h[i,:,e].mean(axis=-1)}
    den=d.mean(alive.mean(axis=1))
    def c_estimate(diff):
        per=(diff*alive).mean(axis=1)
        draws=d.draws(alive.mean(axis=1))
        from scale_portfolio_stats import bounds
        top=d.draws(per)
        boot=np.divide(top,draws,out=np.full_like(draws,np.nan),where=draws>0)
        return bounds(d.mean(per)/den,boot)
    certain={k:c_estimate(v-other) for k,other in refs.items()} if den>0 else {}
    components=dict(continuation=d.summary((outcomes["P_anchor"]-base).mean(axis=1)),
                    tactics=d.summary((outcomes["P_tactics"]-outcomes["P_anchor"]).mean(axis=1)),
                    total=d.summary((outcomes["P_tactics"]-base).mean(axis=1)),
                    vs_best_fixed_B=d.summary((outcomes["P_tactics"]-outcomes["B_tactics"]).mean(axis=1)),
                    vs_entry=d.summary((outcomes["P_tactics"]-outcomes["E_tactics"]).mean(axis=1)))
    assert abs(components["total"]["mean"]-components["continuation"]["mean"]-components["tactics"]["mean"])<1e-8
    difference=a[:,:,j]-h[:,:,j].mean(axis=-1)
    diag=dict(choose_bias=c_estimate(a.max(axis=2)-v),jb_repeat_rmse=float(np.sqrt(d.mean((difference**2).mean(axis=1)))))
    info=dict(dose=dose,roots=n,terminal=int((~alive).sum()),by_C=certain,battle=table,components=components,
              teacher_count=dict(Counter(NAMES[t] for t in p[alive])),diagnostic=diag)
    individual=[dict(id=r["id"],seed=r["seed"],room=r["room"],encounter=r["encounter"],band=r["phase"],
                     step=r["step"],
                     select_teacher=[NAMES[t] for t in p[k]],c_portfolio=int(alt[k]),
                     means_A=a[k].tolist(),means_B=h[k].mean(axis=-1).tolist()) for k,r in enumerate(roots)]
    return info,outcomes,individual


def decide(table,rooms,issues):
    if issues:
        return dict(path="STOP",reason="native or public contract failed",issues=issues)
    z=table["64"]
    c=z["by_C"]
    delta=z["components"]["tactics"]["mean"]
    pd=z["battle"]["P_tactics"]
    base=z["battle"]["E_tactics"]
    # A room-level point loss over 0.25, a clear tactical loss, or a noticeable
    # excess of deaths contradicts a practically useful P-path signal.
    floors={k:m["64"]["by_C"].get("E",{}).get("mean") for k,m in rooms.items()}
    guard=all(v is None or v>=-.25 for v in floors.values()) and delta>=-.10 and (
        pd["deaths"]-base["deaths"]<=max(2,int(.01*z["roots"]*BATCH_HOLD)))
    go=bool(c) and min(c["B"]["mean"],c["E"]["mean"])>=.15 and guard
    extra=z["components"]["total"]["mean"]-table["32"]["components"]["total"]["mean"]
    selected=64 if extra>.05 and pd["deaths"]-table["32"]["battle"]["P_tactics"]["deaths"]<=2 else 32
    return dict(path="P" if go else "E",selection=selected if go else 64,labels=32,
                reason="meaningful same-C advantage and safety" if go else "same-C advantage or safety below the P threshold",
                P_vs_B=c.get("B"),P_vs_E=c.get("E"),P_tactics=z["components"]["tactics"],P_room_vs_E=floors,
                death_excess_vs_entry=pd["deaths"]-base["deaths"],guard=guard,delta_64_vs_32=extra)


def run():
    t=perf_counter()
    options=read(OUT/"diagnosis-options.json")
    roots=options["roots"]
    if not (OUT/"diagnosis-engineering.json").exists():
        engineer(roots)
    with ProcessPoolExecutor(WORKERS,initializer=runtime.start) as pool:
        p=prepare_plan(pool,roots,options["roster"])
        jobs=[]
        for i in range(0,len(p["roots"]),3):
            group=p["roots"][i:i+3]
            for fold in ("terminal","A","B"):
                for root in group:
                    selected=root["holdout_keys"] if fold=="B" else root["selection_keys"]
                    jobs.extend(tasks("3a",root,fold,selected))
        written=[]
        counts=Counter()
        def advance(ref,summary):
            written.append(ref)
            counts.update(summary["counts"])
            if len(written)%32==0:
                save(OUT/"diagnosis-progress.json",dict(files=written,counts=counts,elapsed=perf_counter()-t,
                                                       target_shards=len(jobs)))
            if len(written)%128==0:
                print("3A",len(written),len(jobs),sum(counts.values()),f"{sum(counts.values())/(perf_counter()-t):.2f}/s",flush=True)
        refs,progress=collect(pool,jobs,cutoff("diagnosis")-95,advance=advance)
    save(OUT/"diagnosis-progress.json",dict(files=refs,elapsed=perf_counter()-t,**progress))
    used,labels,status,failure,excluded=read_cases(refs,p["roots"])
    issues=progress["fatal"]
    if not used or len({r["encounter"] for r in used})<12:
        issues=dict(issues,coverage="insufficient complete encounter coverage")
    table={}
    rooms={}
    detail=[]
    if used:
        table={str(d):estimates(used,labels,d)[0] for d in DOSES}
        for room in ("Elite","Boss"):
            ixs=[i for i,r in enumerate(used) if r["room"]==room]
            if ixs:
                rooms[room]={str(d):estimates([used[i] for i in ixs],[labels[i] for i in ixs],d)[0] for d in DOSES}
        detail=estimates(used,labels,64)[2]
        save(OUT/"diagnosis-predictions.json",detail)
    branch=decide(table,rooms,issues)
    outcome=dict(roots=len(used),target=p["target"],counts=Counter(r["encounter"] for r in used),
                  phases=Counter(r["phase"] for r in used),files=refs,excluded=excluded,status=status,
                  failures=failure,doses=table,rooms=rooms,elapsed=perf_counter()-t,branch=branch)
    save(OUT/"diagnosis.json",outcome)
    save(OUT/"branch.json",branch)
    print("3A completed",len(used),p["target"],branch,flush=True)


if __name__=="__main__":
    try:
        run()
    except Exception:
        if not (OUT/"branch.json").exists():
            import traceback
            save(OUT/"branch.json",dict(path="STOP",error=traceback.format_exc()))
        raise

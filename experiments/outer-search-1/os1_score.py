"""Cross-check prospective commitments against the public parent and actual tape."""
from os1_effects import *
from os1_audit import load
from os1_factor import gate_for
from os1_branch import predict,MODES
from os1_final import check,ARM_NAMES


def validate(seed,a,b,c,model,checks):
    # For each resolved continuation compare with the independent reference
    # when available. There is no conditioning on how a run ended.
    choice=c.get("chosen")
    if c['ok']:
        assert choice in (*MODES,None)
        if choice in ("00",None):
            assert c["overrides"]==0
        if choice=="10":
            assert c["overrides"]==1
        if choice=="11":
            assert c["overrides"]>=1
        for r,arm,other in ((a,"raw","00"),(b,"all","11")):
            if choice in (None,other) and r["ok"]:
                assert c['tape']==r['tape'] and c['win']==r['win']
                checks["equal_"+arm]+=1
    if not a["ok"]:
        checks["raw_unknown"]+=1
        return "?"
    w,_,_=load("end-raw",seed)
    g=gate_for(w,model["rule"])
    if not g:
        if b["ok"]:
            assert not b["overrides"] and a["tape"]==b["tape"]
        if c["ok"]:
            assert choice is None
        checks["no_fork"]+=1
        return "-"
    t=g["first"]
    m=next(m for m in w['menus'] if m["step"]==t)
    arm=predict(m,model,g["alt"])
    checks["fork"]+=1
    if b["ok"]:
        assert all(b["first"][k]==g[k] for k in ("first","alt","base","prefix","root"))
    if not c["ok"]:
        return arm
    assert arm==choice
    checks["committed"]+=1
    if arm[0]=="1":
        assert all(c["first"][k]==g[k] for k in ("first","alt","base","prefix","root"))
    else:
        assert not c["first"] or c["first"]["first"]>t
    z,_,_=load("end-select",seed)
    assert sig(z["tape"][:t])==g["prefix"]
    assert sig(next(m for m in z["menus"] if m["step"]==t))==g["root"]
    assert z["tape"][t]==g["alt" if arm[0]=="1" else "base"]
    if arm=="10" and b["ok"] and b['overrides']==1:
        assert b["tape"]==c["tape"]
        checks["equal_once"]+=1
    if arm=="01" and not c["overrides"]:
        assert a["tape"]==c["tape"]
        checks["equal_delayed"]+=1
    return arm


def score():
    cfg=check()
    start,n=cfg["seeds"]
    ids=list(range(start,start+n))
    model=read(open_pin(cfg["model"]))
    panels=[rows("end-"+arm) for arm in ARM_NAMES]
    assert all(sorted(r)==ids for r in panels)
    data={k:[r[s] for s in ids] for k,r in zip(ARM_NAMES,panels,strict=True)}
    checks=Counter()
    choices=[]
    for i,s in enumerate(ids):
        if i%128==0:
            active()
        choices.append(validate(s,*(r[s] for r in panels),model,checks))
    stats={}
    for k in [cfg['primary'],*cfg["secondary"]]:
        l,r=k.split("-")
        stats[k]=paired(data[l],data[r])
    triples=list(zip(*data.values(),strict=True))
    rows_ok=[all(r["ok"] for r in triple) for triple in triples]
    selected=[r.get("chosen") if r["ok"] else "?" for r in data["select"]]
    strata={}
    for label in (*MODES,"-","fork","joint"):
        y=[v for ok,k,v in zip(rows_ok,choices,triples,strict=True)
           if ok and (k==label or label=="joint" or label=="fork" and k in MODES)]
        if y:
            mat=np.array([[r["win"] for r in v] for v in y])
            a,b,c=mat.T
            strata[label]=dict(n=len(y),totals=mat.sum(axis=0).tolist(),
                gain=int((c>b).sum()),loss=int((c<b).sum()),
                intervals=dict(zip(("select_all","select_raw","all_raw"),bootstrap(np.column_stack((c-b,c-a,b-a))))))
    out=JOB/"comparisons"
    fixed(out/"end-pairs.json.gz",dict(labels=ARM_NAMES,seeds=ids,
        clear2=[[bit(r) if r["ok"] else -1 for r in p] for p in triples],
        reach=[[bit(r,'reach') for r in p] for p in triples],act1=[[bit(r,'act1') for r in p] for p in triples],
        choices=choices,committed=selected,overrides=[[r.get("overrides") for r in p] for p in triples]))
    fixed(out/"end.json",dict(assignment=pin(JOB/"locksheets/end.json"),labels=ARM_NAMES,checks=checks,
        counts=Counter(choices),summary={k:details(v) for k,v in data.items()},contrasts=stats,
        groups=strata,matrix=pin(out/"end-pairs.json.gz")))
    print("final comparison",stats,checks,flush=True)


if __name__=="__main__":
    score()

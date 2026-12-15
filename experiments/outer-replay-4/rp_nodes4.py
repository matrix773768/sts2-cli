"""Stratified development branches. Case 73 is never a directional training example."""
from domain4 import *
from rp_audit3 import load,put,pin
from rp_features3 import public
from rp_assess3 import spec
from collections import defaultdict


def strata(rows,j):
    reached=[d for d in rows if d.get("marks") and d["inside"] and d["status"] in ("Death","Victory")]
    if not reached:
        return None,dict(reason="no reached parent")
    group=("regress","weak","ordinary")[j%3]
    weak=lambda t:t["marks"][0]["z"]<.35 or t["public"]["hp"]<.45*t["public"]["cap"]
    pool=[t for t in reached if (t["lineage"]["regress"] if group=="regress"
           else weak(t) if group=="weak" else not weak(t) and not t["lineage"]["regress"])]
    if not pool:
        group="fallback"
        pool=reached
    by=defaultdict(list)
    for t in pool:
        by[t["mechanism"]].append(t)
    mech=min(by,key=lambda m:sig(["rp4-parent",m,j]))
    chosen=min(by[mech],key=lambda t:sig(["rp4-entry",t["entrance"],j]))
    return chosen,dict(group=group,reached=len(reached),eligible=len(pool),mechanisms=len(by),
        copies=len(by[mech]),prob=1/len(by)/len(by[mech]),regress=chosen["lineage"]["regress"],
        weak=weak(chosen),excluded="outside assigned stratum, mechanism draw, physical entry draw")


def select(t,j,info):
    w=load(t["file"])["world"]
    case=j<0
    pool=[q for q in w["rows"] if q["step"]<t["cut"] and q["ov_pre"]["act"]==3 and
          q["ov"]["kind"] in ("card","route","rest","smith","shop") and len(q["ov"]["candidates"])>1]
    kind=("shop","card","route","rest")[j%4]
    band=(31,37) if j%2==0 else (38,43)
    sub=[q for q in pool if q["ov"]["kind"]==kind]
    tier=[q for q in sub if band[0]<=q["ov_pre"]["floor"]<=band[1]]
    use=tier or sub or [q for q in pool if band[0]<=q["ov_pre"]["floor"]<=band[1]] or pool
    if case:
        use=[q for q in pool if q["step"]==370]
    q=min(use,key=lambda q:sig(["rp4-node",j,q["step"]]))
    s=q["step"]
    x=q["action"]
    others=[c["id"] for c in q["ov"]["candidates"] if c["id"]!=x]
    y=1 if case else min(others,key=lambda a:sig(["rp4-alt",j,s,a]))
    assert y in others and w["tape"][s]==x
    if case:
        assert x==6
    st=q["ov_pre"]
    return dict(parent=spec(t),case=case,selection=info,stage=[kind,band,len(pool),len(sub),len(tier)],
        p_node=1/len(use),p_alt=1 if case else 1/len(others),floor=st["floor"],step=s,kind=q["ov"]["kind"],
        state=sig([q["rp_rng"],st,q["offers"],q["menu"],q["mask"]]),prefix=w["tape"][:s],
        actions=dict(X=x,Y=y),menu=q["menu"],base=q["ov"]["base"],public=public(st,w["rows"],s),
        old_marks=t["marks"],opportunities=len(q["ov"]["candidates"]))


def freeze():
    out={}
    excluded={}
    for path in sorted((HIST/"main/owners").glob("H-*.gz")):
        check()
        owner=old("main/owners/"+path.name)
        t,info=strata(owner["rows"],len(out))
        if t:
            out[str(t["seed"])]=select(t,len(out),info)
        else:
            excluded[path.name]=info
    t=old("neighbors/owners/H-1813772708.json.gz")["rows"][73]
    out[str(t["seed"])]=select(t,-1,dict(group="targeted",prob=1,regress=True))
    assert len(out)==12
    print(put(JOB/"branches.json.gz",dict(source=sha(HERE/"rp_nodes4.py"),time=now().isoformat(),
        entries=out,excluded=excluded,rule="pre-hashed strata, then requested menu and floor band, kind, band, any")),flush=True)


if __name__=="__main__":
    check()
    freeze()

"""Separate before-action Q inputs, actual post-action P features and retrospective outcomes."""
from domain4 import *
from rp_audit3 import load,put,pin
from rp_features3 import public
from collections import Counter
import re


def cards(x):
    return Counter(v["kind"]+"+"*v["level"]+(" "+str(v["enchantments"]) if v["enchantments"] else "")
                   for v in x["deck"])


def minus(a,b,key):
    if key=="cards":
        return sorted((cards(a)-cards(b)).elements())
    def values(x):
        return Counter(z[0] if key=="relics" else str(z) for z in x[key])
    return sorted((values(a)-values(b)).elements())


def changes(x,y):
    state={k:[x[k],y[k]] for k in ("hp","max","gold") if x[k]!=y[k]}
    for k in ("cards","relics","potions"):
        removed=minus(x,y,k)
        added=minus(y,x,k)
        if removed or added:
            state[k]=dict(add=added,drop=removed)
    return state


def observe(ref,anchor,arm):
    r=load(ref)
    w=r["world"]
    s=anchor["step"]
    row=next(v for v in w["rows"] if v["step"]==s)
    t=row["ov_pre"]
    assert sig([row["rp_rng"],t,row["offers"],row["menu"],row["mask"]])==anchor["state"]
    if arm in ("X","Y"):
        assert row["action"]==anchor["actions"][arm] and w["tape"][:s]==anchor["prefix"]
    q=row["action"]
    post=public(row["ov_post"],w["rows"],s+1)
    act=row["menu"][q]
    kind=row["ov"]["kind"]
    offers=row["offers"]
    role=act.split(" ")[0]
    if kind=="rest":
        role=offers["rest"][q].split(" ")[0]
    if kind=="card" and "None" in act:
        role="skip"
    visible=dict(role=role,base=q==row["ov"]["base"],action=act)
    if kind=="card" and role!="skip":
        j=int(re.search(r"Some\((\d+)\)",act)[1])
        visible["card"]=offers["cards"][j]
    first=next((v for v in w["settled"] if v["boss"]==3),None)
    end=first["entry_step"]-1 if first else w["steps"]
    last=next((v["ov_pre"] for v in w["rows"] if v["step"]==end),w["ov_end"])
    timeline=[]
    for v in w["rows"]:
        if not s<=v["step"]<end:
            continue
        diff=changes(v["ov_pre"],v["ov_post"])
        if diff or v["ov"]["kind"] in ("shop","smith","rest","card","route"):
            timeline.append(dict(floor=v["ov_pre"]["floor"],action=v["menu"][v["action"]],
                step=v["step"],kind=v["ov"]["kind"],change=diff))
    fights=[{k:v[k] for k in ("enc","floor","room","win","entry","hp")} for v in w["settled"]
            if s<v["entry_step"]<end and v["boss"]==0]
    return dict(ref=ref,choice=visible,post=post,phase=row["ov_post"]["phase"],
        reached=bool(first),before=[t["hp"],t["max"],t["gold"]],after=[last["hp"],last["max"],last["gold"]],
        fights=fights,elites=sum(v["room"]=="Elite" for v in fights),
        ultimate=changes(t,last),timeline=timeline,status=r["status"])


def collect():
    cfg=read(JOB/"branches.json.gz")["entries"]
    roster=read(JOB/"chain/branch/refresh-plan.json")["subjects"]
    entries={}
    for owner,ids in roster.items():
        arm,seed=owner.split("-")
        factor=cfg[seed]
        if arm=="H":
            refs={"baseline":ids[0]["ref"]}
        else:
            v=read(JOB/f"audit/branch/{owner}.json.gz")
            refs={"initial":v["rows"][0]["file"]}
            if ids:
                refs["selected"]=ids[0]["ref"]
            for t in v["rows"]:
                if t["inside"] and t["status"]=="Victory":
                    refs[str(t["index"])]=t["file"]
        entries[owner]={}
        for role,ref in refs.items():
            check()
            entries[owner][role]=observe(ref,factor,arm)
        print(owner,len(refs),flush=True)
    seed="1813772708"
    v=old("neighbors/owners/H-"+seed+".json.gz")["rows"]
    for i in (88,113):
        entries["H-"+seed][str(i)]=observe(v[i]["file"],cfg[seed],"H")
    print(put(JOB/"mechanism/paths.json.gz",dict(entries=entries,source=pin(JOB/"chain/branch/refresh-plan.json"),
        code=sha(HERE/"rp_context4.py"))),flush=True)


if __name__=="__main__":
    check()
    collect()

"""Adaptive siblings of the first new witness. Change the other event choice legally."""
from rp_follow import *
from rp_probe import fixed
from rp_next import terminal
from collections import Counter

PARENT="new-H-1926197246-00404"
TAG="tinker"
ROOT=JOB/"siblings"
FORK=444


def suffix(w):
    index={}
    count=Counter()
    for r in w["rows"]:
        if r["step"]<FORK:
            continue
        loc=r["ov_pre"]["floor"],r["ov"]["kind"]
        rank=count[loc]
        count[loc]+=1
        index[loc,rank]=r["menu"][1 if r["step"]==FORK else r["action"]]
    visits=Counter()
    def replay(req):
        if req["step"]<FORK:
            return receipt(req,w["tape"][req["step"]],reason="original")
        d=req["decision"]
        loc=req["public"]["floor"],d["kind"]
        key=loc,visits[loc]
        visits[loc]+=1
        goal=index.get(key)
        actions=[x["id"] for x in d["candidates"] if x["action"]==goal]
        if len(actions)==1:
            return receipt(req,actions[0],reason="sibling",requested=goal)
        return receipt(req,d["base"],reason="fallback",requested=goal)
    return replay


def sample():
    path=JOB/"chain"/PARENT/"plan.json"
    cases=read(path)["settings"]
    lab=Lab2(ROOT/f"worlds/{time.time_ns()}",FIX)
    summary=[]
    try:
        for t in cases:
            name="violence" if t["key"]=="win" else "wisdom"
            r=old_record(t["ref"])
            w=r["world"]
            q=next(x for x in w["rows"] if x["step"]==FORK)
            assert q["offers"]["event"]=="TinkerTime" and q["action"]==0
            assert q["offers"]["options"][0][0]==name
            other=q["offers"]["options"][1][0]
            x=lab.play(t["seed"],suffix(w),w["tape"][:FORK])
            assert x["verified"] and x["world"]["tape"][FORK]==1
            marks=terminal(x)
            ref=put(ROOT/(other+".json.gz"),x)
            cold=None
            if x["status"]=="Victory":
                y=fixed(lab,t["seed"],x["world"])
                assert trace_state(y["world"])==trace_state(x["world"])
                cold=put(ROOT/(other+"-cold.json.gz"),y)
            fallback=[d for d in x["model_requests"] if d["reason"]=="fallback"]
            summary.append(dict(name=other,control=name,parent=t["key"],seed=t["seed"],original=t["ref"],
                ref=ref,cold=cold,status=x["status"],marks=marks,fallback=fallback,cost=x["cpu_run"]+x["cpu_proof"]))
            print(other,x["status"],len(fallback),[round(m["z"],3) for m in marks],flush=True)
        print(put(ROOT/"locked.json",dict(source=pin(path),time=now().isoformat(),rows=summary,
            protocol="post hoc second rider option, matching previous conditions, O96-SF8",
            n=24,code=sha(HERE/"rp_tinker.py"))),flush=True)
    finally:
        lab.close()


def setup():
    pairs=[(t["name"],t["ref"]) for t in read(ROOT/"locked.json")["rows"] if t["marks"]]
    cases=[]
    for name,ref in pairs:
        d=old_record(ref)
        q=point(d["world"])
        cases.append(dict(key=name,ref=ref,seed=d["seed"],id=FIX,cut=q["step"],state=sig(q["ov_pre"])))
    print(locked(TAG,cases,[(PARENT+"-screen",16),(PARENT+"-verify",48)]),flush=True)


def assay():
    specs=read(JOB/"chain"/TAG/"plan.json")["settings"]
    home=JOB/"credit"/TAG
    lab=FixedArm(home/f"runtime/{time.time_ns()}",chain=True,version=ISOLATED)
    lab.variant=FIX
    rp_shuffle.CACHE=lab
    links=[]
    try:
        for t in specs:
            raw=old_record(t["ref"])
            if len(label(raw))!=2:
                continue
            base=home/t["key"]
            if not (base/"control/0.json").exists():
                rp_shuffle.draw(t,raw,PARENT,0,base/"control",control=True)
            for i in range(24):
                path=base/f"{i}.json"
                if not path.exists():
                    rp_shuffle.draw(t,raw,PARENT,i,base)
                links.append(pin(path))
            print(t["key"],sum(read(base/f"{i}.json")["win"] for i in range(24)),flush=True)
        print(put(home/"complete.json",dict(rows=links,plan=pin(ROOT/"locked.json"))),flush=True)
    finally:
        lab.close()
        rp_shuffle.CACHE=None


if __name__=="__main__":
    check()
    verify_backend()
    if not (ROOT/"locked.json").exists():
        sample()
    if not (JOB/"chain"/TAG/"plan.json").exists():
        setup()
    if not (JOB/"credit"/TAG/"complete.json").exists():
        assay()
    if len(sys.argv)>1:
        run(TAG,1)

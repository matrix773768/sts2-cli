"""Fast positive and negative controls on public fixtures, with no native production."""
from resume_job import *
from variants import variants,rules,m3,register
from credit import setup,choose,native,digest
from agent3 import initialize
from copy import deepcopy
from collections import Counter
import orjson
import rl2_rollout as roll

def fixtures():
    src=JOB/"panels/check-legacy"
    out={}
    for p in sorted(src.glob("*.receipt.json"))[:80]:
        w=read(open_pin(read(p)["file"]))["worlds"][0]
        for m in w["menus"]:
            d=m["decision"]
            k=d["kind"]
            opts=d["candidates"]
            if len(opts)<2 or len(opts)!=len(m["legal"])-int(m["mask"] is not None):
                continue
            key=k
            if k=="rest" and m["public"]["hp"]==m["public"]["max"] and d["base"]==1:
                key="full"
            if k=="card" and "None" in m["legal"][d["base"]]:
                key="skip"
            out.setdefault(key,m)
        if len(out)>=6:
            break
    assert {"rest","card","route","smith","full","skip"}<=set(out)
    return out


def main():
    verify_backend()
    samples=fixtures()
    init=read(JOB/"models/raw.json")
    initialize(dict(mode="greedy",model=pin(JOB/"models/raw.json")))
    roll.current_seed=13
    reference={k:roll.decide(m,init,None)[0] for k,m in samples.items()}
    bank=variants("prior")
    bank["raw"]=rules(**{k:m3() for k in ("rest","card","route","smith")})
    checks=Counter()
    for name,policy in bank.items():
        tag=register("unit-"+name,policy)
        setup(dict(name=tag,mode="eval",model=pin(JOB/f"models/{tag}.json"),roots=[]))
        for k,m in samples.items():
            action,row=choose(m,policy,None)
            assert action==row["choice"] and action in [o["id"] for o in m["decision"]["candidates"]]
            assert row["reason"] in ("learned","fallback")
            if name=="raw":
                assert action==reference[k]
            if k=="full" and name=="tie":
                assert action==1 and reference[k]==0
            if k=="skip" and name=="reorder":
                assert action==m["decision"]["base"]
            clean=deepcopy(m)
            clean["public"].update(seed=9,endpoint=True,counters=12)
            clean.update(seed=132,terminal=1,world=91)
            assert choose(clean,policy,None)==(action,row)
            checks["public"]+=1
            bad=deepcopy(m)
            bad["legal"][action]="not legal"
            try:
                choose(bad,policy,None)
            except AssertionError:
                checks["illegal"]+=1
            else:
                raise AssertionError(k)
        if name=="horizon":
            m=samples["route"]
            a=next(o["id"] for o in m["decision"]["candidates"] if o["id"]!=m["decision"]["base"])
            f=dict(step=m["step"],root=digest(m),action=a)
            assert choose(m,policy,f)[0]==a
            try:
                choose(m,policy,dict(f,root="changed"))
            except AssertionError:
                checks["invalid_prefix"]+=1
            else:
                raise AssertionError("incorrect prefix")
    print(checks)
    fixed(JOB/"unit.json",dict(checks))

if __name__=="__main__":
    main()

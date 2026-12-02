"""Offline candidates. Only the bounded linear mapping has a new native reward version."""
import itertools
import math
import struct
from collections import Counter,defaultdict
from common import *

TARGETS={"CEREMONIAL_BEAST":["CeremonialBeast"],"VANTOM":["Vantom"],"WATERFALL_GIANT":["WaterfallGiant"],
         "LAGAVULIN_MATRIARCH":["LagavulinMatriarch"],"SOUL_FYSH":["SoulFysh"],"KNOWLEDGE_DEMON":["KnowledgeDemon"],
         "THE_INSATIABLE":["TheInsatiable"],"AEONGLASS":["Aeonglass"],"KAISER_CRAB":["Crusher","Rocket"],
         "QUEEN":["Queen","TorchHeadAmalgam"],"THE_KIN":["KinPriest"],"TEST_SUBJECT":["TestSubject"]}

def progress(enc,creatures,first):
    parts=[(hp,m) for k,hp,m in creatures if k in TARGETS[enc.removesuffix("_BOSS")]]
    if not parts:return 0.
    if enc=="TEST_SUBJECT_BOSS":
        h,m=parts[0]
        cleared={first:0,212:first,313:first+212}[m]
        return (cleared+m-min(m,max(0,h)))/(first+212+313)
    if enc=="WATERFALL_GIANT_BOSS" and parts[0][1]==999999999:return 1.
    return max(0.,min(1.,1-sum(min(m,max(0,h)) for h,m in parts)/sum(m for _,m in parts)))

def scores(r):
    if r["status"]=="BattleVictory":
        return dict(legacy=r["reward"],linear=r["reward"],sqrt=r["reward"],square=r["reward"],survival=r["reward"],p=1.,milestones=0)
    assert r["status"]=="Death"
    first=next((m for k,h,m in r["trace"][0][1] if k=="TestSubject"),0)
    p=progress(r["enc"],r["trace"][-1][1],first)
    # One payment per threshold, at terminal only. Need to reach a later player
    # round alive, then gain ten more points beyond the observed crossing.
    checkpoints=[progress(r["enc"],en,first) for t,en in r["trace"][1:-1]]
    first_crossings=[next((q for q in checkpoints if q>=thr),None) for thr in (.25,.50,.75)]
    n=sum(q is not None and p>=q+.1 for q in first_crossings)
    base=-1-r["entry_hp"]/r["resources"]["max"]
    return dict(legacy=r["reward"],linear=base+.5*p,sqrt=base+.5*math.sqrt(p),square=base+.5*p*p,
                survival=base+.5*p+.1*n/3,p=p,milestones=n)

def offline():
    rows=[]
    for source in ("natural","latest","repeats","reconstructed","direct","R3","combat"):
        for r in old(source):
            rows.append(dict(source=source,id=r["id"],stage=r["stage"],enc=r["enc"],h=r.get("pct",0),
                      rng=r["rng"],sample=r.get("sample",True),win=r["status"]=="BattleVictory",**scores(r)))
    case=old("case");root=next(r for r in old("roots") if r["id"]==case["id"])
    for label,r in case["rows"].items():
        record=dict(r,enc=root["enc"])
        rows.append(dict(source="case",arm=label,id=case["id"],stage=root["boss"],enc=root["enc"],
                         h=100,rng=r["rng"],sample=False,win=r["status"]=="BattleVictory",**scores(record)))
    write(WORK/"offline.json.gz",rows)
    return rows

def parity():
    roots={r["id"]:r for r in old("roots")}
    natural=old("natural");max_err=0.;legacy=0
    # Use each available class of victory/loss and form or giant phase as controls.
    seen=set();controls=[]
    for r in natural:
        shape=tuple((k,m) for k,h,m in r["trace"][-1][1] if k in ("TestSubject","WaterfallGiant"))
        tag=(r["enc"],r["status"],shape)
        if tag not in seen:controls.append(r);seen.add(tag)
    with pool("latest","reward-audit") as w:
        for fixed,data in [(False,controls),(True,natural)]:
            for i in range(0,len(data),64):
                batch=data[i:i+64]
                jobs=[fight(roots[r["id"]],0,r["rng"],True) for r in batch]
                if not fixed:
                    for j in jobs:j["reward_version"]="rep7b-v1"
                for r,x in zip(batch,run(w,jobs)):
                    assert r["actions_hash"]==x["actions_hash"] and r["steps"]==x["steps"] and r["status"]==x["status"]
                    if fixed:
                        err=abs(scores(r)["linear"]-x["reward"])
                        assert err<3e-6,(r["id"],err)
                        max_err=max(max_err,err)
                    else:
                        assert x["reward"]==r["reward"]
                        legacy+=1
    write(WORK/"reward-parity.json.gz",dict(native=len(natural),legacy=legacy,max_error=max_err))
    print(len(natural),legacy,max_err,flush=True)

if __name__=="__main__":offline();parity()

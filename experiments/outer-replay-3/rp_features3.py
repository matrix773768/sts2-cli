"""Pre-Move features for diversity and future learners. No identifiers or RNG."""
from hashlib import sha256
import json
from math import sqrt
from statistics import fmean

CARD=("kind","level","card_type","target","cost","base_cost","cost_modifiers","damage","block",
      "replay","tags","keywords","affliction","enchantments","variables")


def digest(d):
    return sha256(json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()


def event_option(offers,idx):
    items=offers.get("options",[])
    if offers.get("event")=="TinkerTime" and idx<len(items):
        return items[idx][0]


def public(state,rows,stop):
    cards=[{k:c.get(k) for k in CARD} for c in state["deck"]]
    # Record effect provenance separately: the rider is missing from the generic card view.
    events=[]
    for r in rows:
        if r["step"]>=stop:
            break
        name=event_option(r["offers"],r["action"])
        if name:
            events.append(name)
    rel=state["native_counters"]
    bottles=list(zip(state["potion_slots"],state["potions"],strict=True))
    return dict(cards=sorted(cards,key=lambda c:json.dumps(c,sort_keys=True)),
        tinker_history=events,relics=state["relics"],counters=rel,
        hp=state["hp"],cap=state["max"],gold=state["gold"],belt=state["belt"],potions=bottles,
        tail=any(a=="LizardTail" and b==0 and c for a,b,c in rel),
        fairy=any("Fairy" in p for p in state["potions"]))


def structure(x):
    return digest([x["cards"],x["tinker_history"],sorted(k[0] for k in x["relics"])])


def encode(w,marks):
    if marks:
        pos=marks[0]["step"]-1
        s=next(t["ov_pre"] for t in w["rows"] if t["step"]==pos)
    else:
        pos=w["steps"]
        s=w["ov_end"]
    return public(s,w["rows"],pos)


def wilson(x,n):
    if not n:
        return None
    z=1.959963984540054
    m=(x+.5*z*z)/(n+z*z)
    h=z*sqrt(x*(n-x)/n+.25*z*z)/(n+z*z)
    return [max(0.,m-h),min(1.,m+h)]


def mean(xs):
    xs=list(xs)
    return fmean(xs) if xs else None


def tail(s):
    return any(a=="LizardTail" and b==0 and c for a,b,c in s["native_counters"])


def metrics(rows):
    if not rows:
        return None
    rows=sorted(rows,key=lambda t:(t["tag"],t["index"]))
    n=len(rows)
    hits=[r["bouts"][1] for r in rows if len(r["bouts"])==2]
    first=len(hits)
    wins=sum(r["win"] for r in rows)
    assert all(len(r["bouts"])==1+int(r["bouts"][0]["mark"]["won"]) for r in rows)
    assert all(r["win"]==(len(r["bouts"])==2 and r["bouts"][-1]["mark"]["won"]) for r in rows)
    assert len({(r["key"],r["actor"]) for r in rows})==n
    assert len({r["before"] for r in rows})==1
    z=sum(b["mark"]["z"] for b in hits)
    return dict(n=n,first=first,wins=wins,p1=first/n,p12=wins/n,
        z1=mean(t["bouts"][0]["mark"]["z"] for t in rows),z12=z/n,z2=z/first if first else None,
        interval=wilson(wins,n),first_interval=wilson(first,n),
        hp_after=mean(t["bouts"][0]["after"]["hp"] for t in rows if len(t["bouts"])==2),
        hp_last=mean(b["mark"]["hp"] for b in hits),
        saved=sum(len(b["entry"]["potions"]) for b in hits),tails=sum(tail(b["entry"]) for b in hits),
        carry=sum((b["mark"]["hp"]/b["mark"]["cap"]+.12*len(b["entry"]["potions"])
                   +.25*tail(b["entry"])) for b in hits)/n)

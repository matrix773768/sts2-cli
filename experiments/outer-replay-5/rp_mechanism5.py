"""Independent audit of previous confirmation actions, including first-battle losses."""
from domain5 import *
from rp_history5 import *
from rp_pool5 import put5
import re


def queen(events,terminal):
    assert events and events[0]["enemy"]=="QUEEN_BOSS"
    def hp(e,name):
        return next(v[1] for v in e["units"] if v[0]==name)
    def ai(e):
        return next(m for k,_,m in e["ai"] if k=="Queen")
    phases=[]
    for e in events:
        if not phases or phases[-1][0]!=e["round"]:
            phases.append([e["round"],ai(e),e["hp"],hp(e,"Queen"),hp(e,"TorchHeadAmalgam"),e["draw"]])
    both=[e for e in events if hp(e,"TorchHeadAmalgam")>0 and hp(e,"Queen")>0]
    # Count explicit targets only when the roster is exactly these two enemies.
    target=Counter()
    cards=Counter()
    for e in both:
        m=re.match(r"PlayCard .*target: Some\((\d+)\)",e["action"])
        if m and [t[0] for t in e["units"]]==["TorchHeadAmalgam","Queen"]:
            target[e["units"][int(m[1])][0]]+=1
            cards[e["card"][0]]+=1
    first=next((e for e in events if hp(e,"TorchHeadAmalgam")==0),None)
    # A large draw jump plus discard depletion is evidence consistent with a shuffle.
    # Not an engine shuffle event: retained and generated cards can also alter counts.
    cycles=[e["step"] for p,e in zip(events,events[1:]) if e["draw"]-p["draw"]>=8 and p["grave"]-e["grave"]>=8]
    live={t[0]:t[1] for t in terminal or []}
    return dict(rounds=phases,head_end=live.get("TorchHeadAmalgam"),body_end=live.get("Queen"),
        phase=next((e["round"] for e in events if "OFF_WITH_YOUR_HEAD" in ai(e)),None),
        unlock=first["round"] if first else None,hp_unlock=first["hp"] if first else None,
        body_unlock=hp(first,"Queen") if first else None,draw=events[0]["draw"],low=min(e["draw"] for e in events),
        end=events[-1]["draw"],cycles=cycles,aim=target,plays=cards,decisions=len(events),played=sum(bool(e["card"]) for e in events))


def route(w,r,e,events):
    step=e["step"]
    m=next(m for m in reversed(w["search_log"]) if m["step"]<=step)
    k="chosen" if "chosen" in m else ("chance_override" if "chance_override" in m else None)
    i=m.get(k)
    base=m["baseline_binding"]["action"]
    offset=step-m["step"]
    if k:
        v=m.get("ending_recovery",{}).get("executed",i)
        assert m["options"][v]["actions"][offset]==e["id"]
    else:
        assert offset==0 and e["id"]==m["actor"],(step,m["step"],e["id"],m["actor"])
    info=dict(step=step,kind=k or "actor_or_fallback",offset=offset,baseline=base,actor=m["actor"],
              chosen=i,action=e["action"],round=e["round"],options=len(m["options"]),hand=e["belt"])
    if k=="chance_override":
        b=next(b for b in r["result"]["b_receipts"] if b["step"]==m["step"])
        assert b["applied"] and i==b["chosen"] and b["quote"]+1<m["scores"][i] and b["room"]=="Boss"
        info.update(quote=b["quote"],score=m["scores"][i])
    if offset==0:
        menu=dict(e["menu"])
        root=[a["actions"][0] for a in m["options"]]
        assert menu[m["actor"]]==base
        info.update(candidate_action=e["id"] in root,root_actions=[menu[j] for j in root],
             non_potion=sum(not a.startswith(("DrinkPotion","DiscardPotion")) for a in menu.values()),
             potion_free_start=sum(not menu[j].startswith(("DrinkPotion","DiscardPotion")) for j in root),
             changed=e["id"]!=m["actor"],levels=m.get("scores"))
    return info


def audit(v,proof):
    f,o,k,t=v
    p=OUT/"mechanisms"/k/(str(t["index"])+".json.gz")
    if p.exists():
        return pin(p)
    r=old_record(t["ref"])
    w=r["world"]
    accounted(t["profile"],r)
    d=extract(proof,r)
    e1=[e for e in d["rp5_trace"] if e["boss"]==3]
    e2=[e for e in d["rp5_trace"] if e["boss"]==4]
    assert all(dict(e["menu"])[e["id"]]==e["action"] for e in e1+e2)
    q=row(*v)
    a=t["bouts"][0]
    q.update(ref=t["ref"],board=e1[0]["belt"],resources=movements(e1,a["after"]),
        carried=a["after"]["potions"],spent=tail(a["after"]),calls=len(w["search_log"]),
        last_board=e2[0]["belt"] if e2 else None,end=d["rr_round"],binding=sig(d))
    cut=len(e1)
    events={v["step"]:v for v in e1}
    for x in q["resources"]:
        if x["action"].startswith(("DrinkPotion","DiscardPotion")):
            x["credit"]=route(w,r,events[x["step"]],events)
    if e2 and q["last"]=="QUEEN_BOSS":
        q["queen"]=queen(e2,d["rr_dead"])
    return put5(p,q)


def counts(xs):
    moves=[q["credit"] for t in xs for q in t["resources"] if "credit" in q]
    drinks=[m for m in moves if m["action"].startswith("Drink")]
    direct=[m for m in drinks if not m["offset"] and m["kind"]=="actor_or_fallback"]
    return dict(n=len(xs),drinks=len(drinks),drugs=sum(len(t["start"]) for t in xs),board=sum(len(t["board"]) for t in xs),
        directs=len(direct),base_drinks=sum(m["baseline"].startswith("Drink") for m in direct),
        no_alternative=sum(not m["non_potion"] for m in direct),
        no_root=sum(not m["candidate_action"] for m in direct),no_free=sum(not m["potion_free_start"] for m in direct),
        assessed=sum(m["levels"] is not None for m in direct),blocked=sum(m["options"]<2 for m in direct),
        others=Counter(m["kind"]+"-"+str(int(bool(m["offset"]))) for m in drinks),
        discarded=len(moves)-len(drinks),new=sum(len(t["board"])-len(t["start"]) for t in xs),
        carry=sum(len(t["carried"]) for t in xs),tail=Counter(t["initial_tail"] for t in xs))


def main():
    binary=read(JOB/"stage5b/backend.json")["proof3"]
    proof=Proof(open_pin(binary),False)
    data=[]
    try:
        for v in history():
            if v[0]!="confirm":
                continue
            if len(data)%100==0:
                gate(140000000)
                print(len(data),now(),flush=True)
            data.append(audit(v,proof))
    finally:
        proof.close()
    xs=[read(open_pin(p)) for p in data]
    hit=[t for t in xs if t["over"]]
    assert len(xs)==672 and len(hit)==218
    full=counts(xs)
    first=counts(hit)
    print(full,first,flush=True)
    print(put5(OUT/"mechanisms.json.gz",dict(rows=data,full=full,hit=first,proof=binary)))


if __name__=="__main__":
    main()

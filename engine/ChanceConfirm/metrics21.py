"""Paired summaries and inventory accounting from actual native tapes."""
from collections import Counter
from statistics import fmean

from analysis1 import clustered_hard
from chance_analyze import clustered
from chance_design import room


def mean(values):
    values=list(values)
    return fmean(values) if values else None


def inventory(fight):
    before,after=fight["before"],fight["after"]
    def potions(values):
        return Counter(str(x) for x in values if x is not None)
    stock=potions(before[3])-potions(after[3])
    active=Counter()
    for _,_,binding in fight["actions"]:
        if "DrinkPotion" in binding:
            if "Fairy" in binding:
                active["FairyInABottle"]+=1
    fairy=sum(v for k,v in stock.items() if "Fairy" in k)-active["FairyInABottle"]
    # A stock disappearance without any user-initiated potion action is identifiable.
    passive_fairy=max(fairy,0) if fight["potions"]==0 else 0
    old=dict(before[2])
    new=dict(after[2])
    tail=("LizardTail" in old and "LizardTail" in new and old["LizardTail"]!=new["LizardTail"])
    return dict(active=fight["potions"],fairy_passive=passive_fairy,lizard_tail_state_changed=int(tail),
                net_potion_stock_loss=sum(stock.values()),max_hp_delta=after[0]-before[0],
                entry_stock=before[3],final_stock=after[3],entry_relics=before[2],final_relics=after[2])


def longest(data):
    return max((r["longest"] for r in data.get("terminal",[])),default=0)


def first_divergence(base,next_):
    u,v=base.get("actions",[]), next_.get("actions",[])
    for i,(x,y) in enumerate(zip(u,v)):
        if x[1:]!=y[1:]:
            return dict(step=i,baseline=x[1:],challenger=y[1:])
    if len(u)!=len(v):
        return dict(step=min(len(u),len(v)),baseline=u[len(v):len(v)+1],challenger=v[len(u):len(u)+1])
    return None


def pair(rows,challenger,control,scope):
    if not rows:
        return dict(n=0)
    old=[r["arms"][control] for r in rows]
    new=[r["arms"][challenger] for r in rows]
    deltas=[a["hp"]-b["hp"] for a,b in zip(new,old,strict=True)]
    gain=clustered_hard(rows,deltas) if scope=="Hard" else clustered(
        [(r["entry"]["job"]["seed"],v) for r,v in zip(rows,deltas,strict=True)])
    divergent=[(r,d) for r,d,a,b in zip(rows,deltas,new,old,strict=True) if first_divergence(b,a) is not None]
    return dict(n=len(rows),gain=gain,rescues=sum(a["win"] and not b["win"] for a,b in zip(new,old,strict=True)),
        added=sum(b["win"] and not a["win"] for a,b in zip(new,old,strict=True)),
        divergent=len(divergent),divergent_gain=clustered([(r["entry"]["job"]["seed"],d) for r,d in divergent]),
        expensive_loss=sum(d<=-5 for r,d in divergent),lost_hp=sum(min(0,d) for r,d in divergent))


def arm_metrics(rows,arm):
    s=[r["arms"][arm] for r in rows]
    available=[r for r in s if r.get("verified")]
    inv=[inventory(r["fight"]) for r in available]
    sums=("queries","c_queries","c_multilegal","c_supported","c_overrides","b_roots","b_overrides",
          "deterministic_coverage","actor_fallback","search_steps","steps","b_conditional_samples","wall_s",
          "c_inline_proof_s","conditional_proof_s","proof_wall_s")
    return dict(n=len(s),verified=len(available),hp=mean(r["hp"] for r in available),
        wins=sum(r["win"] for r in available),statuses=dict(Counter(r["status"] for r in s)),
        **{k:sum(r.get(k,0) for r in available) for k in sums},
        c_samples=sum(len(q["samples"]) for r in available for q in r.get("c_receipts",[])),
        c_submitted=sum(len(r["c_receipts"]) for r in available),
        c_rejected=sum(bool(q["failure"]) for r in available for q in r.get("c_receipts",[])),
        c_physical=sum(z["physical"] for r in available for q in r.get("c_receipts",[]) for z in q["samples"]),
        b_physical=sum(z["physical"] for r in available for q in r.get("b_receipts",[]) for z in q["samples"]),
        longest=max((longest(r) for r in available),default=0),long32=sum(longest(r)>=32 for r in available),
        **{k:sum(i[k] for i in inv) for k in ("active","fairy_passive","lizard_tail_state_changed","net_potion_stock_loss")})


def panel(rows,planned,arms,pairs):
    valid=[r for r in rows if all(r["arms"].get(a,{}).get("verified") for a in arms)]
    out={}
    for group in ("all","Ordinary","Elite","Boss","Hard"):
        def filter_rows(items):
            return [r for r in items if group=="all" or group=="Hard" and room(r["entry"]["job"])!="Ordinary"
                    or room(r["entry"]["job"])==group]
        selected=filter_rows(rows)
        clean=filter_rows(valid)
        n=sum(group=="all" or group=="Hard" and room(e["job"])!="Ordinary" or room(e["job"])==group for e in planned)
        out[group]=dict(planned=n,completed=len(selected),paired=len(clean),
                        arms={a:arm_metrics(selected,a) for a in arms},
                        pairs={a+"-"+b:pair(clean,a,b,group) for a,b in pairs})
    return out

"""Paired actual effects. Preserve direct K1−K2 and the same-entrance interaction."""
from collections import Counter, defaultdict
from statistics import fmean

import numpy as np

from paths1 import OUT, ROOMS, open_pin, read, save
from chance_analyze import clustered
from chance_design import room


def load(name):
    obj=read(OUT/f"{name}.json")
    by_key={}
    for ref in obj["files"]:
        row=read(open_pin(ref))
        key=row["entry"]["key"]
        assert key not in by_key
        by_key[key]=row
    return obj,by_key


def clustered_hard(rows,values):
    # Both room means carry exactly one half of the estimand in every bootstrap draw.
    if not rows or any(not any(room(r["entry"]["job"])==g for r in rows) for g in ("Elite","Boss")):
        return dict(n=len(rows),worlds=0,mean=None,ci=[None,None])
    worlds=sorted({r["entry"]["job"]["seed"] for r in rows})
    index={s:i for i,s in enumerate(worlds)}
    totals=np.zeros((len(worlds),2))
    n=np.zeros_like(totals)
    for r,gain in zip(rows,values,strict=True):
        job=r["entry"]["job"]
        i=index[job["seed"]]
        j=("Elite","Boss").index(room(job))
        totals[i,j]+=gain
        n[i,j]+=1
    k=len(worlds)
    draws=np.random.default_rng(18022026).integers(k,size=(4000,k))
    counts=n[draws].sum(1)
    valid=(counts>0).all(1)
    resamples=(totals[draws].sum(1)[valid]/counts[valid]).mean(1)
    return dict(n=len(rows),worlds=k,mean=float((totals.sum(0)/n.sum(0)).mean()),
                ci=np.quantile(resamples,[.025,.975]).tolist())


def estimate(rows,calc,scope):
    values=[calc(r) for r in rows]
    if scope=="Hard":
        return clustered_hard(rows,values)
    return clustered([(r["entry"]["job"]["seed"],g) for r,g in zip(rows,values,strict=True)])


def paired(rows,scope,ch,base):
    stats=estimate(rows,lambda r:r["values"][ch]["hp"]-r["values"][base]["hp"],scope)
    challenger=[r["values"][ch] for r in rows]
    incumbent=[r["values"][base] for r in rows]
    people=list(zip(challenger,incumbent,strict=True))
    return dict(gain=stats,rescue=sum(x["win"] and not a["win"] for x,a in people),
                added=sum(a["win"] and not x["win"] for x,a in people),
                potion_diff=sum(x["potions"]-a["potions"] for x,a in people),
                mean_hp={key:fmean(r["values"][key]["hp"] for r in rows) if rows else None for key in (ch,base)},
                wall_s={key:sum(r["values"][key]["wall_s"] for r in rows) for key in (ch,base)},
                net_ending_deaths=sum(not x["win"] for x in challenger)-sum(not x["win"] for x in incumbent))


def valid(row,arms):
    return "error" not in row and all(row["values"].get(k,{}).get("verified") for k in arms)


def split(rows):
    return {"all":rows,"Hard":[r for r in rows if room(r["entry"]["job"])!="Ordinary"],
            **{g:[r for r in rows if room(r["entry"]["job"])==g] for g in ROOMS}}


def join(left,right):
    rows=[]
    for key,a in left.items():
        if key not in right:
            continue
        b=right[key]
        assert a["entry"]==b["entry"]
        row=dict(entry=a["entry"],values={**a["values"],**b["values"]})
        if "error" in a or "error" in b:
            row["error"]=(a.get("error"),b.get("error"))
        rows.append(row)
    return rows


def same_root(rows):
    scopes=Counter()
    mechanisms=defaultdict(Counter)
    for r in rows:
        v=r["values"]
        first={x["id"]:x for x in v["K1"]["receipts"]}
        second={x["id"]:x for x in v["K2"]["receipts"]}
        scopes["same_actual_battle"]+=v["K1"]["actions"]==v["K2"]["actions"]
        scopes["K1_gates"]+=len(first)
        scopes["K2_gates"]+=len(second)
        for root in first.keys() & second.keys():
            a,b=first[root],second[root]
            if any(a[k]!=b[k] for k in ("root_public","menu","actor")):
                continue
            case=a.get("mechanism","unrecorded")
            if a["samples"][0]["verified"] and b["samples"][0]["verified"]:
                assert a["samples"][0]["key"]==b["samples"][0]["key"]
                assert a["samples"][0]["actions"]==b["samples"][0]["actions"]
                assert abs(a["samples"][0]["quote"]-b["samples"][0]["quote"])<=1e-6
            scopes["shared_public_B"]+=1
            bucket="both_accept" if a["applied"] and b["applied"] else (
                "K1_only" if a["applied"] else ("K2_only" if b["applied"] else "neither"))
            scopes[bucket]+=1
            mechanisms[case][bucket]+=1
    return dict(total=scopes,mechanisms=mechanisms,first_divergence=first_divergences(rows))


def first_divergences(rows):
    """Describe the first common public B query behind each actual tape divergence."""
    groups=defaultdict(list)
    unresolved=[]
    for r in rows:
        x,y=(r["values"][k] for k in ("K1","K2"))
        if x["actions"]==y["actions"]:
            continue
        xa,ya=x["actions"],y["actions"]
        diff=next((i for i,(a,b) in enumerate(zip(xa,ya)) if a!=b),min(len(xa),len(ya)))
        left={q["id"]:q for q in x["receipts"] if q["step"]<=diff}
        right={q["id"]:q for q in y["receipts"] if q["step"]<=diff}
        changed=[(i,right[k]) for k,i in left.items() if k in right and
                 i["root_public"]==right[k]["root_public"] and i["menu"]==right[k]["menu"] and
                 i["applied"]!=right[k]["applied"]]
        if not changed:
            unresolved.append(dict(id=r["entry"]["key"],step=diff))
            continue
        a,b=min(changed,key=lambda item:item[0]["step"])
        key="K1_only" if a["applied"] else "K2_only"
        job=r["entry"]["job"]
        facts=dict(id=r["entry"]["key"],seed=job["seed"],encounter=job["enc"],room=room(job),
                   root=a["id"],gate_step=a["step"],action_step=diff,mechanism=a.get("mechanism","unrecorded"),
                   d=a["d_score"],F1=a["quote"],F2=b["quote"],D_actions=a["d_path"],
                   actor=a["actor"],hp=[x["hp"],y["hp"]],delta=x["hp"]-y["hp"],
                   new_death=y["win"] and not x["win"],rescue=x["win"] and not y["win"])
        groups[key].append(facts)
    return dict(groups={k:dict(n=len(rows_),delta=clustered([(r["seed"],r["delta"]) for r in rows_]),
                               deaths=sum(r["new_death"] for r in rows_),rescues=sum(r["rescue"] for r in rows_),
                               mechanisms=Counter(r["mechanism"] for r in rows_),rows=rows_)
                       for k,rows_ in groups.items()},unresolved=unresolved)



def main():
    obj,source=load("independent")
    rows=[r for r in source.values() if valid(r,("A","K1","K2"))]
    monitor={}
    for arm in ("A","K1","K2"):
        actual=[r["values"][arm] for r in rows]
        monitor[arm]=dict(wall_s=sum(x["wall_s"] for x in actual),
            with_proofs_s=sum(x["wall_s"]+x["conditional_proof_offline_s"]+x["actual_proof_s"] for x in actual),
            query_n=sum(x["queries"] for x in actual),b_roots=sum(x["b_roots"] for x in actual),
            overrides=sum(x["overrides"] for x in actual),
            proof_traces=sum(x["quotes_verified"] for x in actual),
            max_delay=max((x["longest_delay"] for x in actual),default=0),
            failed_quotes=sum(x["quotes_failed"] for x in actual))
    report=dict(paired=len(rows),target=obj["target"],attempted=obj["attempted"],
                estimands={scope:{f"{ch}-{base}":paired(items,scope,ch,base) for ch,base in
                           (("K1","A"),("K2","A"),("K1","K2"))} for scope,items in split(rows).items()},
                same_root=same_root(rows),monitor=monitor,
                coverage=dict(unpaired=obj["attempted"]-len(rows),undispatched=obj["target"]-obj["attempted"]),
                timing=obj["timing"])
    active=f'K{read(OUT/"combination-lock.json")["k"]}'
    if (OUT/"combination.json").exists():
        _,bv=load("combination")
        paired_set=[r for r in join(source,bv) if valid(r,("A",active,"B0","B1"))]
        report["combination"]={scope:dict(paired=len(items),
                B0_minus_J0=paired(items,scope,"B0","A"),
                J1_minus_J0=paired(items,scope,active,"A"),
                B1_minus_B0=paired(items,scope,"B1","B0"),
                B1_minus_J0=paired(items,scope,"B1","A"),
                interaction=estimate(items,lambda r:(r["values"]["B1"]["hp"]-r["values"]["B0"]["hp"])-
                                     (r["values"][active]["hp"]-r["values"]["A"]["hp"]),scope))
                     for scope,items in split(paired_set).items() if scope in ("Hard","Elite","Boss")}
    if (OUT/"cost.json").exists():
        _,control=load("cost")
        paired_set=[r for r in join(source,control) if valid(r,("A",active,"Cost"))]
        report["cost"]={scope:dict(paired=len(items),
                chance_minus_cost=paired(items,scope,active,"Cost"),cost_minus_A=paired(items,scope,"Cost","A"))
                       for scope,items in split(paired_set).items()}
    save(OUT/"actual-analysis.json",report)
    print("Actual",report["paired"],report["estimands"]["Hard"],flush=True)


if __name__=="__main__":
    main()

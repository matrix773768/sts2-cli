"""Run the locked PORTFOLIO-2B analyses on the certified outcome ledger."""
from collections import Counter,defaultdict
from time import perf_counter
import numpy as np

from scale_portfolio_paths import DRAWS, NAMES, OUT, RAW, digest, pin, read, save
from scale_portfolio_ledger import verified_arrays
from scale_portfolio_stats import Design, bounds, evaluate
from scale_portfolio_tactics import recommend, tactics


def conservative(h,roots,plan):
    missing=int((~np.isfinite(h)).sum())
    result=dict(missing=missing,planned=h.size)
    if not missing:
        return result
    n=len(roots)
    fixed=np.full(n,NAMES.index(plan["historical_global"]))
    mapped=np.array([NAMES.index(plan["historical_five_map"][r["encounter"]]) for r in roots])
    choices={}
    for k in (32,100):
        valid=np.isfinite(h[:,:,:,:k]).all(axis=(1,3))
        filled=np.where(np.isfinite(h),h,0.)
        pessimistic=filled[:,:,:,:k].mean(axis=-1).argmax(axis=1)
        opts={}
        for name,defender in (("J-B",np.zeros(n,dtype=int)),("history",fixed),("encounter",mapped)):
            bounds=[]
            for s in (0,1):
                choose=pessimistic[:,s]
                selected=filled[np.arange(n),choose,1-s]
                other=h[np.arange(n),defender,1-s]
                gap=np.where(choose[:,None]==defender[:,None],0.,selected-other)
                for r in np.flatnonzero(valid[:,s]):
                    bounds.append((roots[r],gap[r]))
            unresolved=sum(int((~np.isfinite(gap)).sum()) for _,gap in bounds)
            rho=dict(selection_folds=len(bounds),missing_baseline_keys=unresolved,finite_lower_bound=None)
            # Preserve equal encounter weights over roots with at least one known selection fold.
            if bounds and not unresolved:
                rows={}
                for r,g in bounds:
                    rows.setdefault(r["seed"],(r,[]))[1].append(float(g.mean()))
                design=Design([v[0] for v in rows.values()],n=256)
                rho["finite_lower_bound"]=float(design.mean(np.array([np.mean(v[1]) for v in rows.values()])))
            opts[name]=rho
        choices[str(k)]=opts
    result["heldout_zero_lower_bound"]=choices
    return result


def mechanism_profiles(h,p,roots,gate,plan):
    subs=defaultdict(list)
    pairs=h.mean(axis=-1).argmax(axis=1)
    ar=np.arange(len(roots))
    sel=np.concatenate((h[ar,pairs[:,1],0],h[ar,pairs[:,0],1]),axis=1)
    chosen_p=np.concatenate((p[ar,pairs[:,1],0],p[ar,pairs[:,0],1]),axis=1)
    jb=h[:,0].reshape(len(roots),-1)
    fixed=h[:,NAMES.index(plan["historical_global"])].reshape(len(roots),-1)
    for i,r in enumerate(roots):
        b=gate["roots"][r["id"]]["board"]
        deck=r["deck"]
        size=len(deck)
        upgrade=sum(c["level"]>0 for c in deck)/max(1,size)
        relics=len(b["relics"])
        cats={"entry":"≤35" if r["hp"]<=35 else ("36–65" if r["hp"]<=65 else "≥66"),
              "deck":"≤12" if size<=12 else ("13–18" if size<=18 else "≥19"),
              "upgrade":"<25%" if upgrade<.25 else "≥25%",
              "potions":"present" if b["potions"] else "empty",
              "relic_count":"≤2" if relics<=2 else ("3–5" if relics<=5 else "≥6")}
        recurring={c["kind"] for c in deck if c["kind"] in ("PerfectedStrike","FeelNoPain","DemonForm","Barricade")}
        for kind in recurring:
            cats["contains "+kind]="yes"
        for k,v in cats.items():
            subs[k,v].append(i)
    result=[]
    for (typ,name),ix in sorted(subs.items()):
        rr=[roots[i] for i in ix]
        design=Design(rr)
        result.append(dict(feature=typ,bin=name,roots=len(rr),encounters=len(design.groups),
                  vs_JB=design.summary((sel[ix]-jb[ix]).mean(axis=1)),
                  vs_history=design.summary((sel[ix]-fixed[ix]).mean(axis=1)),
                  potions_delta=float(design.mean(chosen_p[ix].mean(axis=1)-p[ix,0].mean(axis=(1,2))))))
    return result


def run():
    t=perf_counter()
    interim=(OUT/"interim-control.json").exists()
    if interim:
        from time import sleep
        # The production supervisors publish receipts after draining all native descendants.
        while len(list((OUT/"jobs").glob("scale_portfolio_tail-*.json")))<3:
            sleep(2)
    roster=read(OUT/"root-plan.json")
    roots=roster["roots"]
    plan=read(OUT/"policy-plan.json")
    gate=read(OUT/"public-gate.json")
    assert roster["options_sha"]==digest(read(OUT/"root-options.json"))
    assert roster["capacity_sha"]==digest(read(OUT/"capacity.json"))
    h,p,cost,tapes,cuts,ledger=verified_arrays(roots,plan,gate)
    proven=np.isfinite(h)
    complete=proven.all(axis=(1,2,3))
    encounters={r["encounter"] for r in roots}
    balanced_fallback=not interim and len(roots)==120 and not complete.all() and complete[:96].all()
    primary=np.arange(len(roots))<96 if balanced_fallback else np.full(len(roots),True)
    panels={}
    detail=[]
    if balanced_fallback:
        ix=np.flatnonzero(complete)
        value,supplement=evaluate(h[ix],p[ix],cost[ix],[roots[i] for i in ix],plan,detail=True)
        value.update(verified=int(proven.sum()),complete_encounters=Counter(roots[i]["encounter"] for i in ix))
        panels["Hard_all_complete_supplement"]=value
        save(OUT/"root-estimates-supplement.json",supplement)
    elif not complete.all():
        prefix=next((i for i,c in enumerate(complete) if not c),len(complete))
        balanced_prefix=prefix-prefix%len(encounters)
        if balanced_prefix:
            value,_=evaluate(h[:balanced_prefix],p[:balanced_prefix],cost[:balanced_prefix],
                             roots[:balanced_prefix],plan,detail=True)
            panels["Hard_balanced_prefix_sensitivity"]=value
    for group in ("Hard","Elite","Boss",*sorted(encounters)):
        mask=primary&np.array([group in ("Hard",r["room"],r["encounter"]) for r in roots])
        use=np.flatnonzero(mask&complete)
        planned=Counter(r["encounter"] for i,r in enumerate(roots) if mask[i])
        selected=[roots[i] for i in use]
        value,rows=evaluate(h[use],p[use],cost[use],selected,plan,detail=group in ("Hard","Elite","Boss"))
        value.update(planned_roots=int(mask.sum()),verified=int(proven[mask].sum()),
                     observed=int(np.isfinite(cost[mask]).sum()),planned_encounters=planned,
                     complete_encounters=Counter(r["encounter"] for r in selected),
                     sensitivity=conservative(h[mask],[r for i,r in enumerate(roots) if mask[i]],plan))
        panels[group]=value
        if group=="Hard":
            detail=rows
    result=dict(panels=panels,pair_tactical_asset=None,mechanism_subgroups=[],witness_asset=None,
                target=roster["target"],fixed_weights="equal encounter; complete common roots",
                planned_roots=len(roots),complete_roots=int(complete.sum()),total_verified=ledger["revalidated"],
                stage="64-root interim diagnostic" if interim else "formal",
                balanced_fallback=bool(balanced_fallback),primary_planned_roots=int(primary.sum()),
                selection_samples=DRAWS,verified_rows=int(proven.sum()))
    if all(any(row["room"]==room for row in detail) for room in ("Elite","Boss")):
        arm={}
        for i,room in enumerate(("Elite","Boss")):
            rr=[row for row in detail if row["room"]==room]
            des=Design(rr,seed=15210+i)
            d=np.array([row["gains"]["100"]-row["gains"]["32"] for row in rr])
            arm[room]=(des.mean(d),des.draws(d))
        a,b=arm["Elite"],arm["Boss"]
        result["elite_minus_boss_K100_vs_K32"]=bounds(a[0]-b[0],a[1]-b[1])
    save(OUT/"root-estimates.json",detail)
    save(OUT/"analysis.json",result)
    use=np.flatnonzero(complete&primary)
    rr=[roots[i] for i in use]
    if len(rr) and not interim:
        field=RAW/"paired-tactics.json.gz"
        save(field,tactics(h[use],p[use],tapes[use],cuts[use],rr))
        result["pair_tactical_asset"]=pin(field)
        result["mechanism_subgroups"]=mechanism_profiles(h[use],p[use],rr,gate,plan)
        field=RAW/"recommended-public-c.json.gz"
        witnesses=recommend(h[use],tapes[use],cuts[use],rr,ledger["files"])
        save(field,witnesses)
        result["witness_asset"]=pin(field)
        result["witness_index"]=[{k:v for k,v in item.items() if k!="arms"} for item in witnesses]
    if interim:
        result["omitted"]=["full action-tape and public C witness review","optional mechanism subgroups"]
    result["elapsed"]=perf_counter()-t
    save(OUT/"analysis.json",result)
    print("analyzed",len(rr),"complete roots",ledger["revalidated"],"reverified routes",flush=True)


if __name__=="__main__":
    run()

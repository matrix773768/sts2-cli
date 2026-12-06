"""Out-of-sample value of a policy that chooses only on primary matched samples."""
from collections import Counter, defaultdict
from itertools import combinations
from statistics import fmean

import numpy as np

from search_study import OUT, RAW, open_pin, pin, read

BASE = ("BASE",)
D96 = BASE + ("D96",)
D256 = D96 + ("D256",)
D512 = D256 + ("D512",)
R = D512 + ("R",)
DR = R + ("DR",)
ALL = DR + ("EndTurn",)
COMP = {
    "A_rank96": (BASE,D96,"deployable"),
    "B_expand256": (D96,D256,"all"),
    "B_more512": (D256,D512,"all"),
    "B_expand": (D96,D512,"all"),
    "C_R": (D512,R,"all"),
    "C_DR_after_R": (R,DR,"all"),
    "C_active": (D512,DR,"all"),
    "C_EndTurn": (DR,ALL,"all"),
    "D_reference_only": (BASE,D96,"reference_gate"),
    "B_at_gate": (D96,D512,"reference_gate"),
    "B_empty_expansion": (BASE,D512,"empty_no_reference"),
    "C_empty_random": (D512,DR,"empty_no_reference"),
    "D_closed": (BASE,D512,"no_reference"),
    "D_all": (BASE,ALL,"no_reference"),
}


def valid_labels(data):
    result = {}
    used_keys=set()
    for split, rs in data["results"].items():
        by_id = defaultdict(dict)
        per_index=defaultdict(set)
        for r in rs:
            assert r["i"] not in by_id[r["candidate"]]
            by_id[r["candidate"]][r["i"]] = r
            if "sample" in r: per_index[r["i"]].add(r["sample"])
        result[split] = {k: [steps[i] for i in range(8)] for k,steps in by_id.items()
                         if set(steps) == set(range(8)) and all(x["verified"] for x in steps.values())}
        if per_index:
            assert set(per_index)==set(range(8)) and all(len(v)==1 for v in per_index.values())
            keys={x for v in per_index.values() for x in v}
            assert len(keys)==8 and used_keys.isdisjoint(keys)
            used_keys.update(keys)
        for group in by_id.values():
            assert len(group) == 8
    return result


def sequence(chosen, items, field):
    if field == "death":
        return np.array([not z["fight"]["win"] for z in items[chosen]], dtype=int)
    return np.array([z["fight"][field] for z in items[chosen]], dtype=float)


def estimate(data, retained, *, with_noise=True):
    valid = valid_labels(data)
    out = []
    for name, (smaller, larger, eligibility) in COMP.items():
        if eligibility == "deployable" and data["baseline_fallback"]:
            continue
        if eligibility == "reference_gate" and (data["has_reference"] or data["counts"]["D96"]["raw"] == 0):
            continue
        if eligibility == "empty_no_reference" and (data["has_reference"] or data["counts"]["D96"]["raw"] != 0):
            continue
        if eligibility == "no_reference" and data["has_reference"]:
            continue
        primary, independent = valid["select"], valid["holdout"]
        def candidates(families):
            return [r["id"] for r in retained if r["family"] in families]
        before, after = candidates(smaller), candidates(larger)
        domain = {c for c in after if c in primary and c in independent}
        bases = dict(comp=name, available=len(after)>len(before), before_size=len(before), after_size=len(after))
        if domain != set(after):
            out.append(dict(bases, missing=sorted(set(after)-domain)))
            continue
        score = {k: sequence(k, primary, "hp").mean() for k in after}
        reference = max(before,key=score.__getitem__)
        # On exact ties, use the already-chosen incumbent instead of adding an intervention.
        alternative = max([reference]+after,key=score.__getitem__)
        delta_a = sequence(alternative, primary, "hp") - sequence(reference, primary, "hp")
        delta_b = sequence(alternative, independent, "hp") - sequence(reference, independent, "hp")
        r_death = sequence(reference,independent,"death")
        a_death = sequence(alternative,independent,"death")
        entry=sequence(reference,independent,"entry")
        mean = float(delta_b.mean())
        v = float(delta_b.var(ddof=1))
        lower = mean - 1.894578605 * (v / len(delta_b))**.5
        out.append(dict(bases, reference=reference, alternative=alternative, available=True if len(after)>len(before) else False,
                        discovery=float(delta_a.mean()), gain=mean, variance=v, discovery_variance=float(delta_a.var(ddof=1)),
                        independent=delta_b.tolist(), primary=delta_a.tolist(), hp=float(sequence(alternative,independent,"hp").mean()),
                        old_hp=float(sequence(reference,independent,"hp").mean()), op=(mean>=1 and lower>0),
                        base_loss=float((entry-sequence(reference,independent,"hp")).mean()),
                        new_loss=float((entry-sequence(alternative,independent,"hp")).mean()),
                        rescue=int(((r_death-a_death)>0).sum()), added=int(((a_death-r_death)>0).sum()),
                        new_win=int((a_death==0).sum()), old_win=int((r_death==0).sum()),
                        potion=float((sequence(alternative,independent,"potions")-sequence(reference,independent,"potions")).mean())))
    noisy_parts = defaultdict(list)
    if not with_noise: return out, noisy_parts
    both = sorted(set(valid["select"]) & set(valid["holdout"]))
    for a,b in combinations(both,2):
        p = sequence(a,valid["select"],"hp")-sequence(b,valid["select"],"hp")
        q = sequence(a,valid["holdout"],"hp")-sequence(b,valid["holdout"],"hp")
        pair_var=q.var(ddof=1)
        independent_var=(sequence(a,valid["holdout"],"hp").var(ddof=1) +
                         sequence(b,valid["holdout"],"hp").var(ddof=1))
        family={c["id"]:c for c in retained}
        x,y=family[a],family[b]
        families={x["family"],y["family"]}
        if not families <= set(D512):
            tag="random"
        elif "BASE" in families and data["baseline_fallback"]:
            tag="actor-F"
        else:
            tag="deterministic"
        noise=dict(pair_var=float(pair_var), control_var=float(independent_var), rmse_sq=float((p.mean()-q.mean())**2),
                   sign=bool(np.sign(p.mean())==np.sign(q.mean())) if p.mean() and q.mean() else None)
        noisy_parts[tag].append(noise)
    return out, noisy_parts


def cluster_interval(rows, reps=3000):
    """Resample source worlds with their associated roots; fix Elite/Boss weights."""
    universe, ix = np.unique([z["seed"] for z in rows],return_inverse=True)
    split_room = all(r["room"] in ("Elite","Boss") for r in rows) and len({r["room"] for r in rows})==2
    values=np.zeros((len(universe),2 if split_room else 1))
    totals=np.zeros_like(values)
    for i,r in zip(ix,rows,strict=True):
        j=int(split_room and r["room"]=="Boss")
        values[i,j]+=r["gain"]
        totals[i,j]+=1
    mean=float(np.mean(values.sum(0)/totals.sum(0)))
    if len(universe)<2:
        return mean,None
    rng=np.random.default_rng(13032)
    picks=rng.integers(0,len(universe),size=(reps,len(universe)))
    n=totals[picks].sum(axis=1)
    g=values[picks].sum(axis=1)
    ok=np.all(n>0,axis=1)
    ci=np.quantile((g[ok]/n[ok]).mean(1),[.025,.975]).tolist()
    return mean,ci


def summarize(rows):
    complete=[z for z in rows if "gain" in z]
    if not complete:
        return dict(n=0, eligible=len(rows))
    avg, ci=cluster_interval(complete)
    get = lambda field: fmean(z[field] for z in complete)
    metric_groups=[[z for z in complete if z["room"]==r] for r in ("Elite","Boss")]
    if sum(map(len,metric_groups))!=len(complete): metric_groups=[complete]
    matched_mean=lambda field: fmean(fmean(z[field] for z in a) for a in metric_groups if a)
    ap = [z for z in complete if z["available"]]
    conditional = cluster_interval(ap) if ap else (None,None)
    return dict(n=len(complete), eligible=len(rows), available=len(ap), expanded_mean=conditional[0],
                expanded_ci=conditional[1], worlds=len({r["seed"] for r in complete}),
                changed=sum(z["reference"] != z["alternative"] for z in complete),
                gain=avg, ci=ci, positive=sum(z["op"] for z in complete),
                observed_positive=sum(z["gain"]>0 for z in complete), observed_negative=sum(z["gain"]<0 for z in complete),
                rescue=sum(z["rescue"] for z in complete), added=sum(z["added"] for z in complete),
                baseline_win=matched_mean("old_win")/8, revised_win=matched_mean("new_win")/8, potion=matched_mean("potion"),
                base_loss=matched_mean("base_loss"), new_loss=matched_mean("new_loss"),
                paired_sd=get("variance")**.5, discovery=get("discovery"),
                selection_gap=(fmean((z["discovery"]-z["gain"])**2 for z in complete))**.5)


def select_inputs():
    roots=read(OUT/"reference-design.json")
    contract=OUT/"parallel-allocation.json"
    if not contract.exists(): contract=OUT/"formal-contract.json"
    stages={"pilot":roots["pilot"],"formal": []}
    if contract.exists():
        scope=set(read(contract)["ids"])
        stages["formal"]=[r for r in roots["remainder"]+roots["reference_remainder"] if r["id"] in scope]
    result={}
    for stage, items in stages.items():
        ledger=OUT/f"{stage}.json"
        refs = read(ledger)["files"] if ledger.exists() else []
        proof={read(open_pin(p))["id"]:p for p in refs}
        for item in items:
            rid=item["id"]
            if rid in proof: continue
            disk=RAW/"estimates"/stage/(rid.replace(":","-")+".json.gz")
            if disk.exists(): proof[rid]=pin(disk)
        assert set(proof)<=set(z["id"] for z in items)
        result[stage]=[(r,proof.get(r["id"])) for r in items]
    return result


def summarize_all():
    pieces, rows, noise = {}, defaultdict(list), defaultdict(list)
    candidate={p:defaultdict(Counter) for p in ("representative","targeted","reference")}
    budget_ms={p:defaultdict(list) for p in candidate}
    budget_native={p:defaultdict(Counter) for p in candidate}
    phase_cost=defaultdict(Counter)
    type_stats={p:defaultdict(Counter) for p in candidate}
    failures=Counter()
    attempted=Counter()
    perf=defaultdict(list)
    indices, cases, partial = [], {}, []
    eligibility=Counter()
    isolate_comparisons=defaultdict(list)
    for phase, entries in select_inputs().items():
        pieces[phase]=dict(allocated=len(entries), returned=0, valid_roots=0)
        for r, ref in entries:
            panel=r["panel"]
            attempted[panel]+=1
            if not ref:
                stem=r["id"].replace(":","-")
                folder=RAW/"estimates"/phase
                pins={part:pin(folder/f"{stem}.{part}.json.gz")
                      for part in ("candidates","select","holdout") if (folder/f"{stem}.{part}.json.gz").is_file()}
                if pins:
                    partial.append(dict(id=r["id"],panel=panel,assets=pins,paired_complete=False))
                continue
            pieces[phase]["returned"]+=1
            raw=read(open_pin(ref))
            if "failure" in raw:
                failures["root: "+raw["failure"].rstrip().splitlines()[-1]]+=1
                indices.append(dict(id=r["id"],panel=panel,result=ref,root_failure=True))
                continue
            tags=raw["metadata"]
            pieces[phase]["valid_roots"]+=1
            c=read(open_pin(raw["assets"]["candidates"]))
            s, ns=estimate(raw,c["candidates"])
            phase_cost[phase].update(roots=1,generation_s=raw["generation_s"],proof_s=sum(raw["verify_s"].values()),whole_s=raw["wall_s"])
            eligibility[panel]+=1
            comparable={z["comp"]:z for z in s if "gain" in z}
            if {"D_reference_only","B_at_gate"}<=comparable.keys():
                gate=comparable["D_reference_only"]["gain"]
                expand=comparable["B_at_gate"]["gain"]
                joint=dict(seed=raw["seed"],room=raw["room"],gain=gate-expand,gate=gate,expand=expand)
                for name in (panel,panel+"/"+raw["room"]):
                    isolate_comparisons[name].append(joint)
            for m in s:
                rec=dict(m,seed=raw["seed"],room=raw["room"],enc=raw["enc"],turn=raw["turn"],id=r["id"])
                labels=[panel,panel+"/"+raw["room"],panel+"/enc/"+raw["enc"],panel+"/turn/"+str(raw["turn"]),
                        panel+"/stratum/"+tags["stratum"],
                        panel+"/reference_stop/"+raw["census"]["stats"]["reference_stop"]]
                barrier=raw["census"]["reference_barrier"]
                if barrier:
                    scope="later" if barrier["prefix"] else "immediate"
                    labels.append("/".join([panel,"reference_barrier",barrier["event"],barrier["binding"]["kind"],scope]))
                for label in labels:
                    rows[(label,m["comp"])].append(rec)
            for group,l in ns.items():
                noise[(panel,group)].extend(l)
                noise[(panel+"/"+raw["room"],group)].extend(l)
            if not raw["has_reference"] and c["counts"]["D96"]["raw"]>0:
                assert sum(c["counts"]["D96"][k] for k in ("kept","aliased")) == c["counts"]["D96"]["raw"]
            for kind,counts in c["counts"].items():
                candidate[panel][kind].update(counts)
                candidate[panel][kind]["roots_nonempty"]+=bool(counts["raw"])
            for d,m in zip((96,256,512),c["menus"],strict=True):
                native=m["stats"]
                budget_native[panel][str(d)].update(roots=1,transition_count=native["steps"],
                    at_limit=native["steps"]==d, completed=m["count"], native_duplicates=native["duplicates"],
                    native_rng=native["chance"], budget_frontier=native["budget_frontiers"],
                    reference=m["has_reference"])
            for d,m in c["timing"].items():
                if "native_ns" in m:
                    budget_ms[panel][d].append(m["native_ns"]/1e6)
            cat={k["id"]:k for k in c["candidates"]}
            for group in raw["results"].values():
                for x in group:
                    clue=cat[x["candidate"]]
                    label=clue["family"]
                    verified=bool(x["verified"])
                    if not verified: failures[label+": "+x["failure"]]+=1
                    timing=x["timing"]
                    type_stats[panel][label].update(attempts=1,verified=verified,
                        seconds=timing["play_s"], c_forward_ns=timing.get("c_forward_ns",0),
                        restore_us=x["restore_us"],alive=verified and x["fight"]["win"])
                    perf[label].append(timing["play_s"])
            if raw["fairness"] and cat[raw["fairness"]["route"]]["family"] in ("R","DR","EndTurn"):
                clue=cat[raw["fairness"]["route"]]
                kind=clue["family"]+"/"+clue["event"]
                before=raw["fairness"]["witness"].get("observe",[])
                if kind not in cases and before:
                    cases[kind]=dict(id=r["id"],room=raw["room"],enc=raw["enc"],candidate=clue,
                                    turn=raw["turn"],search_depths=c["counts"],results=ref,
                                    first_research_step=raw["fairness"]["witness"]["first_research_step"],
                                    observation=[dict(action=z.get("action"),native=z.get("native"),
                                                      hp=z["board"]["hp"], hand=[card["kind"] for card in z["board"]["hand"]])
                                                 for z in before])
            indices.append(dict(id=r["id"],panel=panel,result=ref,candidates=raw["assets"]["candidates"],
                                comparisons=s, fairness=bool(raw["fairness"])))
    avg_noise = {}
    for (panel,group), values in noise.items():
        if values:
            av=lambda k: fmean(x[k] for x in values)
            yes=[x["sign"] for x in values if x["sign"] is not None]
            avg_noise[panel+"/"+group]=dict(pairs=len(values),paired_var=av("pair_var"),independent_var=av("control_var"),
                                          sample_gap_rmse=av("rmse_sq")**.5, sign=fmean(yes) if yes else None)
    full=read_full_d96()
    q=lambda x,p: float(np.quantile(x,p))
    matched_comparison={}
    for label, group in isolate_comparisons.items():
        delta, interval=cluster_interval(group)
        gate, gate_ci=cluster_interval([dict(x,gain=x["gate"]) for x in group])
        expand, expand_ci=cluster_interval([dict(x,gain=x["expand"]) for x in group])
        matched_comparison[label]=dict(n=len(group), gate=gate, gate_ci=gate_ci,
                                       expand=expand, expand_ci=expand_ci, delta=delta, delta_ci=interval)
    return dict(stages=pieces, planned=attempted, eligible=eligibility, failures=failures, cases=cases,
                gate_vs_expand=matched_comparison, comparisons={panel+"/"+k:summarize(v) for (panel,k),v in rows.items()},
                noise=avg_noise, candidate=candidate, route_cost=type_stats,
                full_d96=full, latency={k:dict(p50=q(v,.5),p95=q(v,.95)) for k,v in perf.items()},
                budget_ms={p:{d:dict(p50=q(v,.5),p95=q(v,.95),n=len(v)) for d,v in ds.items()}
                           for p,ds in budget_ms.items()},budget_native=budget_native,phase_cost=phase_cost,indices=indices,partial=partial)


def read_full_d96():
    identity=OUT/"full-d96-contract.json"
    if not identity.exists(): return {}
    plan=read(identity)
    root_summary=defaultdict(Counter)
    series=defaultdict(list)
    refs, failures, partial=[],Counter(),[]
    folder=RAW/"estimates/full_d96"
    for r in plan["roots"]:
        panel=r["panel"]
        root_summary[panel]["planned"]+=1
        path=folder/(r["id"].replace(":","-")+".json.gz")
        if not path.exists():
            stem=path.name.removesuffix(".json.gz")
            shard={part:pin(folder/f"{stem}.{part}.json.gz")
                   for part in ("select","holdout") if (folder/f"{stem}.{part}.json.gz").is_file()}
            if shard: partial.append(dict(id=r["id"],assets=shard))
            continue
        info=read(path)
        if "failure" in info:
            failures[info["failure"].rstrip().splitlines()[-1]]+=1
            refs.append(dict(id=r["id"],asset=pin(path),failure=True))
            continue
        orig=read(open_pin(info["source"]))
        c=read(open_pin(info["candidate_source"]))
        assert orig["id"] == info["id"] == r["id"]
        assert info["budget"] == c["counts"]["D96"]["raw"]
        augmented=dict(orig,results={k:v+info["results"][k] for k,v in orig["results"].items()})
        count=root_summary[panel]
        count.update(roots=1, paths=len(info["additional"]),
                     routes=sum(len(t) for t in info["results"].values()),
                     verified=sum(z["verified"] for t in info["results"].values() for z in t))
        complete,_=estimate(augmented,c["candidates"]+info["additional"],with_noise=False)
        base,_=estimate(orig,c["candidates"],with_noise=False)
        comparisons={z["comp"]:z for z in complete}
        capped={z["comp"]:z for z in base}
        tags=dict(seed=r["job"]["seed"], room=r["job"]["room"])
        for label in (panel,panel+"/"+tags["room"]):
            for name in ("A_rank96","B_expand","C_active","C_EndTurn"):
                z=dict(comparisons[name],**tags)
                series[(label,name)].append(z)
            pa,pb=comparisons["A_rank96"],capped["A_rank96"]
            if "gain" in pa and "gain" in pb:
                series[(label,"A_capped_same")].append(dict(pb,**tags))
        refs.append(dict(id=r["id"],asset=pin(path), budget=info["budget"],paths=len(info["additional"]),
                         paired=complete, previous=capped["A_rank96"]))
    return dict(counts=root_summary, metrics={k+"/"+z:summarize(v) for (k,z),v in series.items()},
                failures=failures, refs=refs, partial=partial)

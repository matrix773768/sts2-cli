"""All-assigned paired Act-I metrics and descriptive physical run diagnostics."""
from collections import Counter,defaultdict
from itertools import zip_longest
from statistics import fmean

import numpy as np

from act_portfolio_paths import ARMS, ASSET, MINIMUM, ORDINARY_ROOMS, OUT, RAW, digest, pin, read, save
from special_portfolio_data import get


def bootstrap(a,b,seed=155310):
    delta=np.asarray(b,dtype=np.int8)-np.asarray(a,dtype=np.int8)
    n=len(delta)
    if not n:
        return {}
    rescued=int((delta==1).sum())
    added=int((delta==-1).sum())
    counts=[added,n-rescued-added,rescued]
    draws=np.random.default_rng(seed).multinomial(n,np.array(counts)/n,size=32768)
    return dict(n=n,mean=(rescued-added)/n,ci95=np.quantile((draws[:,2]-draws[:,0])/n,[.025,.975]).tolist(),
                gained=rescued,lost=added,tied=counts[1])


def array_stats(values):
    if not values:
        return {}
    return dict(n=len(values),mean=fmean(values),p50=float(np.median(values)),p95=float(np.quantile(values,.95)),
                low=min(values),high=max(values))


def summary(raw,p):
    if raw is None:
        return dict(status="Unfinished",clear=False,reached=False,boss_win=False,verified=False)
    if "world" not in raw:
        return dict(status=raw["status"],clear=False,reached=False,boss_win=False,verified=False,error=raw.get("error"))
    w=raw["world"]
    status=raw["status"]
    verified=p is not None and "error" not in p
    if not verified and status in ("Boss1Clear","Death"):
        status="ReplayFailure" if p is not None else "ReplayPending"
    clear=verified and status=="Boss1Clear"
    reached=verified and bool(p["boss_hp"] is not None)
    fights=w["settled"]
    boss=next((f for f in fights if f["boss"]==1),None)
    boss_win=bool(boss and boss["win"]) and verified
    end=w["end"]
    inv=w["terminal_inventory"]
    assert isinstance(inv,dict)
    resources=dict(deck=len(inv["deck"]),upgraded=sum(level>0 for _,level in inv["deck"]),relics=len(inv["relics"]),
                   gold=end["gold"],potions=len([s for s in inv["potions"] if s is not None]),max_hp=end["max"],hp=end["hp"])
    start=raw["native"]
    rooms={}
    for f in fights:
        room="Ordinary" if f["room"] in ORDINARY_ROOMS else f["room"]
        q=rooms.setdefault(room,dict(battles=0,loss=0,gross_loss=0,potions=0,wins=0))
        loss=f["entry"]-f["hp"]
        q["battles"]+=1
        q["loss"]+=loss
        q["gross_loss"]+=max(0,loss)
        q["potions"]+=f["potions"]
        q["wins"]+=f["win"]
    loss=p["loss"] if verified else None
    if verified:
        assert p["hash"]==w["hash"]
        assert loss==sum(x["loss"] for x in rooms.values())
        assert p["drinks"][0]>=sum(x["potions"] for x in rooms.values())
    death_encounter=fights[-1]["enc"] if fights and not fights[-1]["win"] else "OutsideCombat"
    return dict(status=status,native_status=w["status"],clear=clear,reached=reached,boss_win=boss_win,verified=verified,
                boss_entry_hp=p["boss_hp"] if reached else None,boss_hp=resources["hp"] if clear else None,
                floor=end["floor"],boss=w["boss"],death_encounter=death_encounter if status=="Death" else None,
                resources=resources,reward_fallbacks=w["unsupported"],reward_choices=len(w["all_card_picks"]),
                fights=rooms,path=[(f["floor"],f["enc"],f["room"]) for f in w["act1_rooms"]],
                policy_count=Counter(r["teacher"] for r in raw["dispatch"]),
                score_calls=sum(r["calls"] for r in raw["dispatch"]),
                pending_open=sum(r["pending_choice"] and r["hand"]==0 for r in raw["dispatch"]),
                unknown_rooms=Counter(r["room"] for r in raw["dispatch"] if r["unknown"]),
                loss=loss,gross_loss=p["gross_loss"] if verified else None,potions=sum(p["drinks"]) if verified else None,
                combat_potions=p["drinks"][0] if verified else None,outside_potions=p["drinks"][1] if verified else None,
                steps=w["steps"],hash=w["hash"],tape_sha=digest(w["tape"]),native=start,clock=raw["clock"],wall=raw["wall"],
                proof_error=None if verified else (p or {}).get("error"))


def batches(ledger):
    pairs=[]
    external=[]
    chunk=read(OUT/"world-plan.json")["chunk"]
    for w in ledger["waves"]:
        outcomes={}
        proofs={}
        for arm in ARMS:
            raw=w["execution"].get(arm,{})
            evidence=w["proof"].get(arm,{})
            r={}
            v={}
            covered={ref["path"]:ref for ref in raw.get("files",[])}
            covered_proofs={ref["path"]:ref for ref in evidence.get("files",[])}
            for start in range(0,len(w["seeds"]),chunk):
                seeds=w["seeds"][start:start+chunk]
                seed=seeds[0]
                path=RAW/"runs"/f"{w['number']:02}"/arm/f"{seed}.json.gz"
                ref=covered.get(path.relative_to(ASSET).as_posix())
                if ref is None and path.is_file():
                    ref=pin(path)
                    external.append(ref)
                if ref is None:
                    continue
                raw_rows=get(ref)["rows"]
                assert [z["seed"] for z in raw_rows]==seeds and all(z["arm"]==arm for z in raw_rows)
                r.update((z["seed"],z) for z in raw_rows)
                proof_path=path.with_name(path.name.replace(".json.gz","-proof.json.gz"))
                proof=covered_proofs.get(proof_path.relative_to(ASSET).as_posix())
                if proof is None and proof_path.is_file():
                    proof=pin(proof_path)
                    external.append(proof)
                if proof is not None:
                    p=get(proof)
                    assert p["source"]==ref and {int(s) for s in p["rows"]}<={z["seed"] for z in raw_rows}
                    v.update((int(k),z) for k,z in p["rows"].items())
            outcomes[arm]=r
            proofs[arm]=v
        for seed in w["seeds"]:
            pair={k:summary(outcomes[k].get(seed),proofs[k].get(seed)) for k in ARMS}
            pairs.append(dict(seed=seed,arms=pair,wave=w["number"]))
    assert len(pairs)==len({r["seed"] for r in pairs})
    return pairs,external


def by_arm(rows,name):
    worlds=[r["arms"][name] for r in rows]
    accepted=[r for r in worlds if r["verified"]]
    passed=[r for r in accepted if r["clear"]]
    deaths=[r for r in accepted if r["status"]=="Death"]
    rooms=defaultdict(Counter)
    for r in accepted:
        for k,v in r["fights"].items():
            rooms[k].update(v)
    term=Counter()
    timing=Counter()
    calls=Counter()
    unknown=Counter()
    skill=defaultdict(Counter)
    for r in accepted:
        x=r["native"]
        term.update(opportunities=x["opportunities"],delays=len(x["deferrals"]),delayed_worlds=bool(x["deferrals"]),
                    reward_projection_fallbacks=r["reward_fallbacks"],pending_open=r["pending_open"],
                    invalid_searches=x["invalid"],queries=x["queries"],deployed=x["deployed"],transitions=x["transitions"],
                    score_calls=r["score_calls"])
        for key in ("max_consecutive","longest_fight","longest_delayed_fight"):
            term[key]=max(term[key],x[key])
        timing.update(r["clock"])
        unknown.update(r["unknown_rooms"])
        calls.update(r["policy_count"])
        boss=skill[r["boss"]]
        boss.update(attempts=1,reached=r["reached"],clears=r["clear"])
    n=len(worlds)
    reached=sum(r["reached"] for r in accepted)
    return dict(assigned=n,verified=len(accepted),proof_errors=sum(bool(r.get("proof_error")) for r in worlds),
                status=Counter(r["status"] for r in worlds),pass_count=len(passed),
                pass_rate=len(passed)/n, reached=reached,reached_rate=reached/n,
                boss_win=sum(r["boss_win"] for r in accepted),boss_conditional=sum(r["boss_win"] for r in accepted)/max(1,reached),
                boss_groups=dict(skill),loss=array_stats([r["loss"] for r in accepted]),
                gross_loss=array_stats([r["gross_loss"] for r in accepted]),
                potions=array_stats([r["potions"] for r in accepted]),combat_potions=array_stats([r["combat_potions"] for r in accepted]),
                outside_potions=array_stats([r["outside_potions"] for r in accepted]),
                boss_entry_hp=array_stats([r["boss_entry_hp"] for r in accepted if r["reached"]]),
                death_floor=array_stats([r["floor"] for r in deaths]),death_floors=Counter(r["floor"] for r in deaths),
                death_encounters=Counter(r["death_encounter"] for r in deaths),rooms=rooms,termination=term,worker_timing=timing,
                unknown_rooms=unknown,teacher_fights=calls,
                clear_resources={k:array_stats([r["resources"][k] for r in passed]) for k in ("hp","max_hp","deck","upgraded","relics","gold","potions")},
                elapsed=array_stats([r["wall"] for r in accepted]))


def paired_route(rows):
    cases=Counter()
    first=Counter()
    rescue=Counter()
    added=Counter()
    resources=defaultdict(list)
    boss_changes=Counter()
    for row in rows:
        a,b=(row["arms"][t] for t in ARMS)
        if not (a["verified"] and b["verified"]):
            continue
        path_a,path_b=a["path"],b["path"]
        first_idx=next((i for i,(x,y) in enumerate(zip_longest(path_a,path_b)) if x!=y),None)
        cases["same_encounter_sequence" if first_idx is None else "divergent_encounter_sequence"]+=1
        if a["tape_sha"]==b["tape_sha"]:
            cases["same_complete_native_tape"]+=1
        if first_idx is not None:
            first[first_idx+1]+=1
            only_one_path_ended=first_idx==min(len(path_a),len(path_b))
            cases["one_path_ended" if only_one_path_ended else "different_while_both_continued"]+=1
        if not a["clear"] and b["clear"]:
            rescue[a["death_encounter"] or a["status"]]+=1
        if a["clear"] and not b["clear"]:
            added[b["death_encounter"] or b["status"]]+=1
        if a["clear"] and b["clear"]:
            for k,v in a["resources"].items():
                resources[k].append(b["resources"][k]-v)
        for stage in ("reached","boss_win"):
            boss_changes[f"{stage}_A{int(a[stage])}_B{int(b[stage])}"]+=1
    return dict(path_coverage=cases,first_different_encounter_index=first,rescued_from=rescue,lost_at=added,
                boss_changes=boss_changes,
                common_clear_delta={k:array_stats(v) for k,v in resources.items()})


def costs(ledger):
    groups=[]
    for w in ledger["waves"]:
        ex=w["execution"]
        if w.get("complete") and all(a in ex and not ex[a]["recovered"] and ex[a]["count"]==w["count"] for a in ARMS):
            groups.append(w)
    n=sum(r["count"] for r in groups)
    if not n:
        return {}
    by={a:sum(r["execution"][a]["wall"] for r in groups) for a in ARMS}
    proof={a:sum(r["proof"][a]["wall"] for r in groups) for a in ARMS}
    return dict(complete_waves=len(groups),matched_seeds=n,each_arm={k:dict(wall_s=by[k],s_per_run=by[k]/n,
                runs_per_s=n/by[k],proof_s=proof[k]) for k in ARMS},slowdown=by["B-Hard"]/by["A"]-1,
                paired_wave_ratio=array_stats([r["execution"]["B-Hard"]["wall"]/r["execution"]["A"]["wall"] for r in groups]),
                total_wall_s=sum(r["wall"] for r in groups))


def analyze():
    ledger=read(OUT/"production.json")
    rows,extra=batches(ledger)
    assert rows, "No formal launch was durably assigned"
    arms={a:by_arm(rows,a) for a in ARMS}
    aa,bb=([r["arms"][a] for r in rows] for a in ARMS)
    pairing={k:bootstrap([r[k] for r in aa],[r[k] for r in bb]) for k in ("clear","reached","boss_win")}
    both=[(a,b) for a,b in zip(aa,bb,strict=True) if a["reached"] and b["reached"]]
    pairing["both_reached_kill"]=bootstrap([a["boss_win"] for a,b in both],[b["boss_win"] for a,b in both])
    w=costs(ledger)
    n=len(rows)
    verified_pairs=sum(a["verified"] and b["verified"] for a,b in zip(aa,bb,strict=True))
    terminal=("Boss1Clear","Death")
    settled_pairs=sum(a["status"] in terminal and b["status"] in terminal for a,b in zip(aa,bb,strict=True))
    anomalies=[dict(seed=row["seed"],wave=row["wave"],arms={
        k:{field:m.get(field) for field in ("status","verified","floor","steps","path","tape_sha","native","error","proof_error")}
        for k,m in row["arms"].items()}) for row in rows if any(a["status"] not in terminal for a in row["arms"].values())]
    a,b=(arms[k] for k in ARMS)
    systemic=sum(b["status"].get(k,0)-a["status"].get(k,0) for k in ("Truncated","PolicyNavigationLoop"))>=2
    systemic|=b["termination"].get("max_consecutive",0)>=32 and a["termination"].get("max_consecutive",0)<32
    checks=dict(positive_pass_ci=pairing["clear"]["ci95"][0]>0,legal_and_replayed=verified_pairs==n and all(
                    not a["status"].get("SearchContractFailure") for a in arms.values()),
                no_new_systemic=not systemic,cost=bool(w and w["slowdown"]<=.10),coverage=verified_pairs>=MINIMUM)
    checks["recommend_upgrade"]=all(checks.values())
    where=RAW/"paired-runs.json.gz"
    save(where,rows)
    report=dict(planned=ledger["planned"],assigned=n,verified_pairs=verified_pairs,settled_pairs=settled_pairs,
         completed_common_wave_starts=ledger["completed_pairs"],arms=arms,paired=pairing,diagnostic=paired_route(rows),
         anomalies=anomalies,cost=w,checks=checks,pairs=pin(where),recovered_unindexed=extra)
    save(OUT/"analysis.json",report)
    return report


if __name__=="__main__":
    q=analyze()
    print(q["assigned"],q["verified_pairs"],q["checks"],flush=True)

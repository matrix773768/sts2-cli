"""Read FULL receipts into seed-level ability, encounter and outside-decision summaries."""
from collections import Counter, defaultdict
from hashlib import sha256
from math import comb
import gzip
import orjson
import numpy as np

from rl_backend import JOB, read, open_pin


def policy_totals(record):
    native={r["step"]:r for r in record["world"]["rows"]}
    distribution=defaultdict(Counter)
    for r in record["model_requests"]:
        if r["reason"] not in ("sample","greedy"):
            continue
        ids=[o["id"] for o in native[r["step"]]["ov"]["candidates"]]
        probs=np.asarray(r["probs"])
        dst=distribution[f'act{r["act"]}/{r["kind"]}']
        dst.update(n=1,official_mass=float(probs[ids.index(r["base"])]),
                   entropy=float(-(probs*np.log(probs)).sum()),
                   argmax_differs=float(ids[probs.argmax()]!=r["base"]),actual_differs=float(r["choice"]!=r["base"]))
    return dict(distribution)


def compact(seed,record):
    w=record["world"]
    resolved=record["status"] in ("Death","Boss2Clear")
    e=w["ov_end"]
    build=sorted((c["kind"],c["level"]) for c in e["deck"])
    metrics=Counter()
    events=[]
    choices=[]
    exposures=Counter()
    picks=Counter()
    flags=Counter()
    for row in w["rows"]:
        a=row["action"]
        action=row["menu"][a]
        pre=row["ov_pre"]
        act=pre["act"]
        if action.startswith("Move {"):
            post=row["ov_post"]
            pos=post["pos"]
            if post["phase"]=="RestSite":
                metrics[f"a{act}_camp"]+=1
            if post["phase"]=="Event":
                metrics[f"a{act}_event"]+=1
        if action.startswith("RestOption {"):
            idx=int(action.split(": ")[-1].split()[0])
            rest=row["offers"]["rest"][idx]
            if rest=="Rest":
                metrics["rest"]+=1
                flags["rest_low_hp"]+=pre["hp"]/pre["max"]<.35
            if rest.startswith("Smith"):
                metrics["smith"]+=1
                flags["smith_low_hp"]+=pre["hp"]/pre["max"]<.35
        if action.startswith("PickCardReward"):
            metrics["card_menus"]+=1
            metrics["card_skip"]+="None" in action
            opts=(row.get("ov") or {}).get("candidates",[])
            old=len(pre["deck"])
            faces={o["projection"]["deck"][-1]["kind"] for o in opts if o.get("projection") and
                   len(o["projection"]["deck"])==old+1}
            exposures.update(faces)
            after=row["ov_post"]["deck"]
            if faces:
                metrics["projectable_card_menus"]+=1
                if len(after)==old+1:
                    picks[after[-1]["kind"]]+=1
        decision=row["ov"]
        if decision["kind"]!="fixed":
            choices.append([row["step"],act,pre["floor"],decision["kind"],decision["base"],a,pre["hp"],
                            row["menu"][decision["base"]],action])
    entries={v["step"]:v["entry"] for v in w["ov_fights"]}
    for f in w["settled"]:
        state=entries[f["entry_step"]]
        act=state["act"]
        tag="ordinary" if f["room"] in ("Normal","Weak","Ordinary") else f["room"].lower()
        metrics[f"a{act}_{tag}"]+=1
        metrics["potions"]+=f["potions"]
        loss=max(0,f["entry"]-(f["hp"] if f["win"] else 0))
        if tag=="ordinary":
            d=loss/f["before"][0]
            events.append([act,f["enc"],d,loss,int(not f["win"]),f["entry"]/f["before"][0],f["floor"]])
        if f["boss"]:
            metrics[f"reach{act}"]=1
    ms=w["act2_milestones"]
    metrics.update(dict(clear1=int(ms["boss1"] is not None),clear2=int(ms["boss2"] is not None),relics=len(e["relics"]),
        upgrades=sum(c["level"]>0 for c in e["deck"]),deck=len(build),gold=e["gold"],terminal_hp=e["hp"],
        max_hp=e["max"],potions_left=len(e["potions"])))
    return dict(seed=seed,status=record["status"],resolved=resolved,metrics=dict(metrics),flags=dict(flags),
        deck=build,relics=[r[0] for r in e["relics"]],deck_id=sha256(orjson.dumps(build)).hexdigest(),ordinary=events,
        exposure=dict(exposures),picks=dict(picks),choices=choices,distribution=policy_totals(record),
        death=[e["act"],e["floor"],w["settled"][-1]["enc"] if w["settled"] and not w["settled"][-1]["win"] else "outside"]
            if record["status"]=="Death" else None,
        ledger={k:v for k,v in record.get("reward",{}).items() if k in ("F","B","D","U","N","R","first_cap")},
        sampled=sum(r["reason"]=="sample" for r in record["model_requests"]),
        overrides=sum(r["choice"]!=r["base"] for r in record["model_requests"]))


def panel(name):
    folder=JOB/"panels"/name
    plan=read(folder/"plan.json")
    assert read(folder/"result.json")["full"]==len(plan["seeds"])
    items=[]
    for seed in plan["seeds"]:
        r=read(folder/f"{seed}.receipt.json")
        assert r["seed"]==seed and r["spec"]==plan["spec"] and r["full"]
        record=orjson.loads(gzip.decompress(open_pin(r["file"]).read_bytes()))
        assert record["verified"] and record["spec"]==plan["spec"]
        items.append(compact(seed,record))
    return items


def summarize(items):
    complete=[r for r in items if r["resolved"]]
    n=len(complete)
    metrics=sorted({k for r in complete for k in r["metrics"]}|{"clear1","clear2","reach1","reach2"})
    cols={k:np.asarray([r["metrics"].get(k,0) for r in complete]) for k in metrics}
    events=[e for r in complete for e in r["ordinary"]]
    def fights(group):
        if not group:
            return None
        return dict(n=len(group),loss_hp=np.mean([v[3] for v in group]),loss_fraction=np.mean([v[2] for v in group]),
                    high=np.mean([v[2]>.15 for v in group]),death=np.mean([v[4] for v in group]))
    damage={}
    for v in events:
        damage.setdefault(f"{v[0]}/{v[1]}",[])
    for v in events:
        damage[f"{v[0]}/{v[1]}"].append(v)
    exposure,picks,deaths,floors=Counter(),Counter(),Counter(),Counter()
    for r in complete:
        exposure.update(r["exposure"])
        picks.update(r["picks"])
        if r["death"]:
            act,fl,enc=r["death"]
            deaths[f"{act}/{enc}"]+=1
            floors[str(fl)]+=1
    capped={}
    distribution=defaultdict(Counter)
    for r in complete:
        for k,v in r.get("distribution",{}).items():
            distribution[k].update(v)
    for k,limit in (("U",5),("N",6),("D",1.5)):
        hit=[r["ledger"]["first_cap"][k]["floor"] for r in complete if r["ledger"]["first_cap"][k] is not None]
        capped[k]=dict(ever=len(hit)/n,terminal=np.mean([r["ledger"][k]>=limit for r in complete]),
                       clipped=np.mean([r["ledger"][k]>limit for r in complete]),
                       first_floor_median=float(np.median(hit)) if hit else None)
    wins=int(cols["clear2"].sum())
    rate=wins/n
    z=1.95996398454
    half=z*np.sqrt(rate*(1-rate)/n+z*z/(4*n*n))
    wilson=[(rate+z*z/(2*n)+s*half)/(1+z*z/n) for s in (-1,1)]
    return dict(assigned=len(items),resolved=n,status=dict(Counter(r["status"] for r in items)),wins=wins,wilson95=wilson,
        means={k:v.mean() for k,v in cols.items()},quartiles={k:np.percentile(cols[k],[25,50,75]).tolist()
            for k in ("upgrades","relics","deck","gold","terminal_hp","max_hp","potions_left")},
        conversion={str(a):float(cols[f"clear{a}"].sum()/cols[f"reach{a}"].sum()) if cols[f"reach{a}"].sum() else None for a in (1,2)},
        high_loss_threshold=.15,ordinary=fights(events),encounters={k:fights(v) for k,v in damage.items()},
        death_encounters=deaths,death_floors=floors,card_exposures=exposure,card_picks=picks,
        exposure_rates={k:v/max(1,cols.get("projectable_card_menus",np.array([0])).sum()) for k,v in exposure.items()},
        pick_given_exposure={k:picks[k]/v for k,v in exposure.items()},skip_rate=cols["card_skip"].sum()/max(1,cols["card_menus"].sum()),
        unique_decks=len({r["deck_id"] for r in complete}),cap=capped,
        reward_means={k:np.mean([r["ledger"][k] for r in complete]) for k in ("F","B","U","N","D")},
        low_hp_choices=dict(sum((Counter(r["flags"]) for r in complete),Counter())),
        sampled=sum(r["sampled"] for r in complete),overrides=sum(r["overrides"] for r in complete),
        policy_by_act_menu={k:{"n":v["n"]}|{q:v[q]/v["n"] for q in ("official_mass","entropy","argmax_differs","actual_differs")}
                            for k,v in distribution.items()})


def paired(a,b):
    assert [r["seed"] for r in a]==[r["seed"] for r in b]
    usable=[(x,y) for x,y in zip(a,b) if x["resolved"] and y["resolved"]]
    n=len(usable)
    rng=np.random.default_rng(418642)
    draws=rng.integers(n,size=(5000,n))
    out={}
    for k in ("clear2","clear1","reach1","reach2","upgrades","relics","deck","a1_ordinary","a2_ordinary",
              "a1_elite","a2_elite","rest","smith"):
        v=np.asarray([y["metrics"].get(k,0)-x["metrics"].get(k,0) for x,y in usable])
        out[k]=dict(diff=v.mean(),ci=np.percentile(v[draws].mean(1),[2.5,97.5]).tolist())
    def ratio_values(rows, key):
        if key.startswith("boss"):
            a=key[-1]
            return np.array([[r["metrics"].get("clear"+a,0),r["metrics"].get("reach"+a,0)] for r in rows])
        col={"ordinary_hp":3,"ordinary_fraction":2,"ordinary_death":4,"ordinary_high":2}[key]
        return np.array([[sum(v[col]>.15 if key=="ordinary_high" else v[col] for v in r["ordinary"]),
                          len(r["ordinary"])] for r in rows])
    for key in ("boss1","boss2","ordinary_hp","ordinary_fraction","ordinary_high","ordinary_death"):
        estimates=[]
        samples=[]
        for side in zip(*usable):
            data=ratio_values(side,key)
            num,den=data.sum(axis=0)
            bn=data[:,0][draws].sum(axis=1)
            bd=data[:,1][draws].sum(axis=1)
            estimates.append(num/den if den else np.nan)
            samples.append(np.divide(bn,bd,out=np.full(bn.shape,np.nan),where=bd>0))
        out[key]=dict(diff=estimates[1]-estimates[0],ci=np.nanpercentile(samples[1]-samples[0],[2.5,97.5]).tolist())
    lo=hi=0
    for x,y in zip(a,b):
        left=x["metrics"]["clear2"]
        right=y["metrics"]["clear2"]
        lo+=(right if y["resolved"] else 0)-(left if x["resolved"] else 1)
        hi+=(right if y["resolved"] else 1)-(left if x["resolved"] else 0)
    discord=Counter()
    witnesses=[]
    action_pairs=Counter()
    for x,y in usable:
        discord[f'{x["metrics"]["clear2"]}{y["metrics"]["clear2"]}']+=1
        if x["choices"]==y["choices"]:
            action_pairs["identical"]+=1
            continue
        category="unmatched_first_decision"
        for old,new in zip(x["choices"],y["choices"]):
            if old==new:
                continue
            if old[:5]==new[:5] and old[5]!=new[5]:
                category="different_action"
                if len(witnesses)<4:
                    witnesses.append(dict(seed=x["seed"],old=old,new=new,outcomes=[x["status"],y["status"]],
                        decks=[x["deck"],y["deck"]],relics=[x["relics"],y["relics"]]))
            break
        action_pairs[category]+=1
    def grouped(worlds):
        entries=defaultdict(list)
        for r in worlds:
            for act,enc,d,_,_,hp,_ in r["ordinary"]:
                entries[act,enc,min(3,int(hp*4))].append(d)
        return entries
    left,right=(grouped(rows) for rows in zip(*usable))
    shared=left.keys() & right.keys()
    nleft=sum(map(len,left.values()))
    nright=sum(map(len,right.values()))
    weight=sum(len(left[k]) for k in shared)
    standardized=sum(len(left[k])*(np.mean(right[k])-np.mean(left[k])) for k in shared)/weight if weight else None
    discordant=discord["01"]+discord["10"]
    smaller=min(discord["01"],discord["10"])
    exact_p=min(1.,2*sum(comb(discordant,i) for i in range(smaller+1))/(2**discordant))
    return dict(pairs=n,differences=out,worst_case_primary=[lo/len(a),hi/len(a)],discord=discord,outside_action_pairs=action_pairs,
                ordinary_reweighted=dict(diff=standardized,strata="act x encounter x entry HP fraction quartile",
                    left_coverage=weight/max(1,nleft),right_coverage=sum(len(right[k]) for k in shared)/max(1,nright)),
                exact_mcnemar_two_sided=exact_p,
                zero_discordance_upper95=1-.05**(1/n) if not discordant else None,
                first_divergences=witnesses)

"""Paired capability, build snapshots, natural C and cross-act load."""
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from functools import lru_cache
import gzip
from hashlib import sha256
from math import isfinite
from statistics import fmean
from time import perf_counter

import numpy as np
import orjson

from act2_entry import POLICY, named_run, open_pin, pin, read, save


EXHAUST_SOURCES={"BurningPact","TrueGrit","SecondWind","Severance"}
STRENGTH={"Inflame","SpotWeakness","DemonForm","LimitBreak","Flex","Breakthrough"}
MULTI_HIT={"SwordBoomerang","TwinStrike","Pummel","Whirlwind","Cascade"}


@lru_cache(maxsize=4096)
def mechanism_tags(name):
    from semantics import make_records
    return {word for rule in make_records(0,name,{})[0] for word in rule if isinstance(word,str)}


def rank(*parts):
    return sha256("/".join(map(str,("rep22-act2-0-natural-c-v1",*parts))).encode()).hexdigest()


def paired(x,y):
    assert x.keys()==y.keys() and x
    diff=np.asarray([int(x[k])-int(y[k]) for k in sorted(x)],dtype=np.float64)
    rng=np.random.default_rng(20261209)
    effects=np.concatenate([diff[rng.integers(0,len(diff),size=(128,len(diff)))].mean(axis=1) for _ in range(64)])
    return dict(n=len(diff),effect=float(diff.mean()),ci=np.quantile(effects,[.025,.975]).tolist(),
                only_candidate=int((diff==1).sum()),only_reference=int((diff==-1).sum()))


def stats(values):
    if not values:
        return {}
    numeric=np.asarray(values,dtype=np.float64)
    return dict(n=len(values),mean=float(numeric.mean()),median=float(np.median(numeric)),
                p95=float(np.quantile(numeric,.95)))


def resources(state):
    from semantics import ALIASES

    deck=state["deck"]
    cards={c["kind"] for c in deck}
    relics={r[0] for r in state["relics"]}
    canonical_relics={ALIASES.get(r,r) for r in relics}
    tags=set().union(*(mechanism_tags(c) for c in cards))
    return dict(hp=state["hp"],max_hp=state["max"],gold=state["gold"],deck=len(deck),
        upgrades=sum(c["level"]>0 for c in deck),
        enchanted=sum(bool(c.get("enchantments")) for c in deck),
        potions=len(state["potions"]),relics=len(relics),
        fairy=sum(x=="FairyInABottle" for x in state["potions"]), lizard="LizardTail" in relics,
        self_damage_combo={"unblocked_hp_loss_own_turn","lose_hp"}<=tags,
        exhaust_combo=bool(("card_exhausted" in tags or "CharonsAshes" in canonical_relics) and (
            tags & {"exhaust_self","exhaust_other"} or cards & EXHAUST_SOURCES)),
        strength_multi=bool(cards&STRENGTH and cards&MULTI_HIT))


def actor_profile(world, data):
    starts=[r["step"] for r in world["ov_fights"]]
    starts_to_act={r["step"]:r["entry"]["act"] for r in world["ov_fights"]}
    result=defaultdict(Counter)
    def fight(step):
        return starts[bisect_right(starts,step)-1]
    for q in world["search_log"]:
        act=starts_to_act[fight(q["step"])]
        search=q["stats"]
        result[act].update(roots=1,transitions=search["steps"],o96_at_least_96=int(search["steps"]>=96),
            candidates=q["count"],generation_ns=q.get("generation_ns",0),plan_ns=q.get("plan_ns",0),
            dedup=search.get("duplicates",0),invalid=search.get("invalid",0))
        result[act]["stop/"+str(search.get("reference_stop","missing"))]+=1
    for k in ("b","c"):
        for q in data[k+"_receipts"]:
            act=starts_to_act[q["entry"]]
            result[act].update({k+"_quotes":1,k+"_admissions":int(q["applied"]),k+"_samples":len(q["samples"]),
                                k+"_online_rejections":sum(bool(s.get("failure")) for s in q["samples"])})
    for f in world["settled"]:
        result[starts_to_act[f["entry_step"]]].update(fights=1,combat_actions=len(f["actions"]),
            potions=f["potions"],net_damage=f["entry"]-f["hp"],gross_damage=max(0,f["entry"]-f["hp"]))
    for f in data["terminal"]:
        result[starts_to_act[f["entry"]]].update(win_rejections=f["delays"],long_refusals=int(f["longest"]>=8))
    return result


def diagnostic_candidate(seed, entry, fight, cards):
    options=[(step,board) for step,board in fight["cs"] if board["hp"]>0 and board.get("terminal") is None]
    if not options:
        return None
    step,board=min(options,key=lambda x:rank(seed,entry["step"],x[0]))
    room=entry["room"]
    return dict(seed=seed,act=entry["entry"]["act"],enc=entry["enc"],room=room,step=step,
        entry_step=entry["step"],floor=entry["floor"],board=board,
        deck=[cards[index] for index in fight["deck"]], entry_hp=fight["entry"],end_hp=fight["hp"],
        died=not fight["win"],potions=fight["potions"],resources_changed=fight["before"]!=fight["after"])


def score_c(buckets,output):
    from native22 import Lane, p

    policy=read(POLICY)
    p.torch.set_num_threads(1)
    lanes={"JB":Lane("O96","compact"),"B40":Lane("O96","compact")}
    jb=p.torch.load(open_pin(policy["jb"]),map_location="cpu",weights_only=False)
    hard=p.torch.load(open_pin(policy["b40"]),map_location="cpu",weights_only=True)
    lanes["JB"].sc.model.load_state_dict(jb["model"],strict=True)
    lanes["B40"].sc.model.load_state_dict(hard["weights"],strict=True)
    for lane in lanes.values():
        lane.clock=Counter()
    result={}
    rows=[]
    for (act,tier),candidates in sorted(buckets.items()):
        ranked=sorted(candidates.values(),key=lambda r:rank(r["seed"],act,tier))[:128]
        evidence=[]
        for row in ranked:
            label="B40" if tier in ("Elite","Boss") else "JB"
            try:
                _,(estimate,)=lanes[label].score(dict(c_menu=[{"end":row["board"]}],deck=row["deck"]))
                assert isfinite(estimate)
                evidence.append(row | {"value_model":label,"prediction":estimate,"error":estimate-row["end_hp"]})
            except (ValueError,AssertionError,KeyError) as err:
                evidence.append(row|{"unsupported":str(err)})
        errors=[r["error"] for r in evidence if "error" in r]
        outcomes={}
        for kind,choose in (("death",lambda r:r["died"]),("survival",lambda r:not r["died"]),
                            ("entry_hp_at_most_20",lambda r:r["entry_hp"]<=20)):
            group=[r["error"] for r in evidence if "error" in r and choose(r)]
            outcomes[kind]=dict(n=len(group),mae=fmean(map(abs,group)) if group else None,
                                bias=fmean(group) if group else None)
        result[f"{act}/{tier}"]=dict(sources=len(candidates),sample=len(evidence),n=len(errors),
            mae=fmean(map(abs,errors)) if errors else None,bias=fmean(errors) if errors else None,
            absolute=stats(list(map(abs,errors))),outcomes=outcomes)
        rows.extend(evidence)
    path=output/"natural-c.json.gz"
    save(path,rows)
    return dict(groups=result,raw=pin(path))


def compact_part(part):
    """Read and authenticate one shard, then drop fields outside the report inputs."""
    rows=orjson.loads(gzip.decompress(open_pin(part["raw"]).read_bytes()))
    for row in rows:
        for arm,packet in row["arms"].items():
            if not packet["verified"]:
                row["arms"][arm]={k:packet[k] for k in ("verified","status")}
                continue
            world=packet["world"]
            entry_steps={r["step"]-1 for r in world["ov_fights"]}
            compact_rows=[]
            for raw in world["rows"]:
                before=raw["ov_pre"]
                if raw["step"] not in entry_steps:
                    before={k:before[k] for k in ("act","phase","hp")}
                compact_rows.append(dict(step=raw["step"],ov_pre=before,ov_post={"hp":raw["ov_post"]["hp"]},
                    ov={"kind":raw["ov"]["kind"]},menu=raw["menu"],action=raw["action"]))
            compact_search=[{k:q[k] for k in ("step","stats","count","generation_ns","plan_ns") if k in q} for q in world["search_log"]]
            packet["world"]={k:world[k] for k in ("ov_fights","act2_milestones","cards","tape","settled","status","ov_end")}
            packet["world"].update(rows=compact_rows,search_log=compact_search,act2_fallbacks=world.get("act2_fallbacks",[]))
            result=packet["result"]
            packet["result"]={k:result[k] for k in ("wall_s","terminal")}
            for field in ("b_receipts","c_receipts"):
                packet["result"][field]=[dict(entry=q["entry"],applied=q["applied"],
                    samples=[dict(failure=True) if s.get("failure") else {} for s in q["samples"]]) for q in result[field]]
            packet["proof"]={k:packet["proof"][k] for k in ("actual_s","outside_s","b_proof_s","c_proof_s")}
            packet["model_requests"]=[{k:r[k] for k in ("kind","reason")} for r in packet["model_requests"]]
    return rows


def read_parts(parts,workers):
    with (ProcessPoolExecutor(max_workers=workers) if workers>1 else nullcontext()) as pool:
        for start in range(0,len(parts),max(1,workers*2)):
            wave=parts[start:start+max(1,workers*2)]
            reader=pool.map(compact_part,wave) if pool is not None else map(compact_part,wave)
            yield from zip(wave,reader,strict=True)


def analyze(output,source,workers="1"):
    start=perf_counter()
    folder=named_run(source)
    index=read(folder/"result.json")
    plan=read(folder/"plan.json")
    base={arm:Counter() for arm in plan["arms"]}
    timings=defaultdict(lambda:defaultdict(list))
    milestones=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    identities=defaultdict(Counter)
    loads=defaultdict(lambda:defaultdict(Counter))
    menus=defaultdict(Counter)
    outcomes=defaultdict(dict)
    act1_outcomes=defaultdict(dict)
    entries2=defaultdict(dict)
    paired_resources=defaultdict(dict)
    natural_c=defaultdict(dict)
    witnessed=defaultdict(Counter)
    atlas={}
    for number,(part,shard) in enumerate(read_parts(index["parts"],int(workers)),1):
        for row in shard:
            seed=row["seed"]
            for arm,x in row["arms"].items():
                counters=base[arm]
                counters[x["status"]]+=1
                if not x["verified"]:
                    outcomes[arm][seed]=False
                    act1_outcomes[arm][seed]=False
                    entries2[arm][seed]=False
                    continue
                counters["full_audited"]+=1
                counters["act1_parity"]+=int(x.get("act1_parity",False))
                w,d,proof=x["world"],x["result"],x["proof"]
                timings[arm]["full_service_s"].append(x["service_s"])
                timings[arm]["live_s"].append(d["wall_s"])
                for value in ("actual_s","outside_s","b_proof_s","c_proof_s"):
                    timings[arm][value].append(proof[value])
                marks=w["act2_milestones"]
                outcomes[arm][seed]=marks["boss2"] is not None
                act1_outcomes[arm][seed]=marks["boss1"] is not None
                entries2[arm][seed]=marks["act2_ready"] is not None
                for where,mark in marks.items():
                    if mark is not None:
                        counters[where]+=1
                        if where in ("boss1","act2_ready","boss2"):
                            inventory=resources(mark["state"])
                            if where=="act2_ready":
                                paired_resources[arm][seed]=inventory
                            for key,value in inventory.items():
                                milestones[arm][where][key].append(value)
                            identities[arm].update(f"{where}/card/"+c["kind"] for c in mark["state"]["deck"])
                            identities[arm].update(f"{where}/relic/"+r[0] for r in mark["state"]["relics"])
                entries={e["step"]:e for e in w["ov_fights"]}
                outside_steps={r["step"]:r for r in w["rows"]}
                mid=False
                for e in entries.values():
                    act=e["entry"]["act"]
                    witnessed[arm][f'{act}/{e["room"]}/{e["enc"]}']+=1
                    if e["room"]=="Boss":
                        stage=f"boss{act}_entry"
                    elif act==2 and not mid and (e["entry"].get("pos") or [0,-1])[1]>=7:
                        stage="act2_mid"
                        mid=True
                    else:
                        continue
                    for key,value in resources(e["entry"]).items():
                        milestones[arm][stage][key].append(value)
                    counters[stage]+=1
                for r in w["rows"]:
                    stage=r["ov_pre"]["act"]
                    action=r["menu"][r["action"]]
                    menus[arm][f'{stage}/{r["ov_pre"]["phase"]}/{action.split(" {",1)[0]}']+=1
                    if r["ov"]["kind"]=="rest":
                        before,after=r["ov_pre"],r["ov_post"]
                        menus[arm][f"{stage}/camp/rest_with_heal"]+=int(after["hp"]>before["hp"])
                        menus[arm][f"{stage}/camp/rest_menu_selection"]+=1
                    if action.startswith(("ShopRemoveCard", "RemoveDeckCard", "SacrificeCardReward")):
                        menus[arm][f"{stage}/cards/removal_actions"]+=1
                    if r["ov"]["kind"]=="card":
                        menus[arm][f'{stage}/cards/offers']+=1
                        menus[arm][f'{stage}/cards/picked']+=int("Some" in action)
                for fallback in w.get("act2_fallbacks",()):
                    menus[arm]["2/fallback/"+fallback["mode"]]+=1
                for request in x["model_requests"]:
                    menus[arm]["1/model/"+request["kind"]+"/"+request["reason"]]+=1
                for f in w["settled"]:
                    e=entries[f["entry_step"]]
                    if not f["win"]:
                        counters[f'death/{e["entry"]["act"]}/{e["room"]}/{e["enc"]}']+=1
                    if arm=="Legacy-A2" and e["room"] in {"Weak","Normal","Elite","Boss"}:
                        tier="Ordinary" if e["room"] in ("Weak","Normal") else e["room"]
                        candidate=diagnostic_candidate(seed,e,f,w["cards"])
                        bucket=natural_c[e["entry"]["act"],tier]
                        if candidate and (seed not in bucket or rank(seed,e["step"])<rank(seed,bucket[seed]["entry_step"])):
                            bucket[seed]=candidate
                    if e["entry"]["act"]==2 and e["room"] in {"Weak","Normal","Elite","Boss"}:
                        key=f'{e["room"]}/{e["enc"]}'
                        if key not in atlas and e["step"]-1 in outside_steps:
                            before=outside_steps[e["step"]-1]
                            atlas[key]=dict(seed=seed,arm=arm,entry=e,fight=f,prefix=w["tape"][:e["step"]],
                                outside_entry=before["ov_pre"],native_entry_action=before["menu"][before["action"]],source=part["raw"])
                if w["status"]=="Death" and all(f["win"] for f in w["settled"]):
                    counters[f'death/{w["ov_end"]["act"]}/Outside']+=1
                for act,profile in actor_profile(w,d).items():
                    loads[arm][act].update(profile)
        if number % 32==0:
            print("analyzed shards",number,"/",len(index["parts"]),flush=True)
    def comparisons(outcome):
        return {f"{a}-{b}":paired(outcome[a],outcome[b]) for a,b in (
            ("OV1-A2","Legacy-A2"),("Growth-A2","Legacy-A2"),("Growth-A2","OV1-A2"))
            if a in outcome and b in outcome and outcome[a].keys()==outcome[b].keys()}

    shared=paired_resources["OV1-A2"].keys() & paired_resources["Growth-A2"].keys()
    resource_deltas={}
    for name in ("hp","max_hp","gold","deck","upgrades","enchanted","relics","potions"):
        deltas=[paired_resources["Growth-A2"][seed][name]-paired_resources["OV1-A2"][seed][name] for seed in sorted(shared)]
        resource_deltas[name]=stats(deltas)
    save(output/"act2-natural-atlas.json.gz",atlas)
    c=score_c(natural_c,output) if natural_c else None
    save(output/"result.json",dict(input=pin(folder/"result.json"),n=index["completed"],assigned=index["assigned"],
        counts=base,comparisons=comparisons(outcomes),auxiliary=dict(boss1=comparisons(act1_outcomes),
        act2_ready=comparisons(entries2),paired_act2_entry_Growth_minus_OV1=resource_deltas),
        load={a:{str(k):v for k,v in by.items()} for a,by in loads.items()},rooms=witnessed,menus=menus,
        timings={a:{k:stats(v) for k,v in ts.items()} for a,ts in timings.items()},
        resources={a:{s:{k:stats(v) for k,v in by.items()} for s,by in ss.items()} for a,ss in milestones.items()},
        state_identities=identities,act2_atlas=pin(output/"act2-natural-atlas.json.gz"),c_value_diagnostic=c,
        wall_s=perf_counter()-start))

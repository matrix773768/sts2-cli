"""World-paired policy evidence, frozen selection rules, and historical diagnostics."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from gzip import decompress
from itertools import combinations
from math import sqrt
from statistics import fmean, stdev
from time import perf_counter,time

import numpy as np
import orjson

from op_paths import OUT, RAW, deadline, open_pin, pin, play_plan, read, save, sha

TERMINAL={"Boss1Clear","Death"}
MATCHED=("clear","reach","end_floor","net_combat_loss","ordinary","elite","camps","shops","events","rests","upgrades",
         "card_take","card_skip","relics","potion_used","end_hp","boss_hp","boss_max_hp","boss_gold","boss_potions","play_s")


def parts(role):
    manifest=read(OUT/f"play-{role}.json")
    assert sha(play_plan(role))==manifest["plan"]
    for part in manifest["parts"]:
        yield from load_part(part)


def load_part(part):
    rows=orjson.loads(decompress(open_pin(part["raw"]).read_bytes()))
    assert len(rows)==part["rows"] and [r["seed"] for r in rows]==part["seeds"][:len(rows)]
    return rows


def compact(data):
    from bs_reuse import fingerprint
    from semantics import ALIASES
    if not data["verified"]:
        return dict(status="engine_error",error=data["error"])
    w,r=data["world"],data["result"]
    end=w["ov_end"]
    moves=Counter()
    menu=Counter()
    events=set()
    shops=set()
    requests={x["step"]:x for x in data["model_requests"]}
    for row in w["rows"]:
        choice=row["menu"][row["action"]]
        decision=row["ov"]
        requested=requests.get(row["step"])
        if requested:
            group=requested["kind"]
            menu[group+"/offers"]+=1
            menu[group+"/candidates"]+=requested["options"]
            menu[group+"/scorer_seconds"]+=requested["seconds"]
            menu[group+"/"+requested["reason"].split(":")[0]]+=1
            menu[group+"/changed"]+=requested["choice"]!=requested["base"]
            for key,seconds in requested.get("timing",{}).items():
                menu[group+"/"+key]+=seconds
            if group=="route" and requested["choice"]!=requested["base"]:
                nodes=w["maps"][row["pre"]["map"]]
                by_id={a["id"]:nodes[a["node"]][1] for a in decision["candidates"]}
                menu[f'route_change/{by_id[requested["base"]]} to {by_id[requested["choice"]]}']+=1
        elif decision["kind"]=="fixed":
            menu["fixed/"+decision["reason"]]+=1
        if choice.startswith("Move {"):
            pos=row["ov_post"]["pos"]
            for node,room,_ in w["maps"][row["pre"]["map"]]:
                if node==pos:
                    moves[room]+=1
                    if room=="Shop":
                        shops.add(pos[1])
                    break
        elif choice.startswith("RestOption {"):
            rest=row["offers"].get("rest") or []
            try:
                idx=int(choice.split("idx: ")[1].split(" ")[0])
                moves["rest_actual"]+=rest[idx]=="Rest"
            except (IndexError,TypeError,ValueError):
                moves["rest_actual"]+=row["ov_post"]["hp"]>row["ov_pre"]["hp"]
        elif choice.startswith("SmithCard {"):
            moves["upgrade_actual"]+=1
        if row["ov_pre"]["phase"]=="Event" and row["ov_pre"]["floor"]>0:
            events.add(row["ov_pre"]["floor"])
        if row["ov_pre"]["phase"]=="Shop":
            shops.add(row["ov_pre"]["floor"])
    fights=w["ov_fights"]
    by_room=Counter(x["room"] for x in fights)
    boss=next((x for x in fights if x["room"]=="Boss"),None)
    b=boss["entry"] if boss else {}
    cards={ALIASES.get(c["kind"],c["kind"]) for c in end["deck"]}
    exhaust=bool(cards&{"FeelNoPain","DarkEmbraceCard","CorruptionCard"}) and bool(cards&{"BurningPact","TrueGrit","SecondWind","Severance"})
    self_damage="Rupture" in cards and bool(cards&{"Hemokinesis","Bloodletting","Offering"})
    return dict(status=w["status"],clear=int(w["status"]=="Boss1Clear"),reach=int(w["reached"]),
         end_floor=end["floor"],net_combat_loss=sum(e["entry"]-e["hp"] for e in w["settled"]),
         ordinary=sum(by_room[k] for k in ("Weak","Normal","Ordinary")),elite=by_room["Elite"],camps=moves["RestSite"]+moves["Rest"],
         shops=len(shops),events=len(events),unknown_visits=moves["Unknown"],rests=moves["rest_actual"],upgrades=moves["upgrade_actual"],
         card_take=sum(not p[3] for p in w["all_card_picks"]),card_skip=sum(p[3] for p in w["all_card_picks"]),
         relics=len(end["relics"]),potion_used=sum(e["potions"] for e in w["settled"]),end_hp=end["hp"],end_gold=end["gold"],
         end_potions=len(end["potions"]),end_deck=len(end["deck"]),boss_hp=b.get("hp"),boss_max_hp=b.get("max"),
         boss_gold=b.get("gold"),boss_potions=len(b["potions"]) if b else None,boss_public=b if b else None,
         exhaust=exhaust,self_damage=self_damage,fingerprint=fingerprint(end),play_s=r["wall_s"],
         proof_s=r["act_proof_s"]+r["conditional_proof_s"]+data["outside_proof_s"],
         b_short=r["b_label_verified"],c_short=r["c_label_verified"],menus=menu,map_visits=moves)


def binary(a,b):
    table=Counter(zip(a,b,strict=True))
    n=len(a)
    if not n:
        return dict(n=0)
    counts=np.array([table[0,1],table[0,0]+table[1,1],table[1,0]])
    sim=np.random.default_rng(20412).multinomial(n,counts/n,size=10000)
    delta=(counts[2]-counts[0])/n
    ci=np.quantile((sim[:,2]-sim[:,0])/n,[.025,.975]).tolist()
    return dict(n=n,delta=float(delta),ci=ci,both=int(table[1,1]),a_only=int(table[1,0]),b_only=int(table[0,1]),neither=int(table[0,0]))


def paired(arms,a,b):
    pairs=[(r[a],r[b]) for r in arms if a in r and b in r and r[a]["status"] in TERMINAL and r[b]["status"] in TERMINAL]
    summary={}
    for k in MATCHED:
        clean=[(x[k],y[k]) for x,y in pairs if x[k] is not None and y[k] is not None]
        if not clean:
            continue
        if k in ("clear","reach"):
            summary[k]=binary([x for x,y in clean],[y for x,y in clean])
        else:
            differences=[x-y for x,y in clean]
            mu=fmean(differences)
            err=1.95996*stdev(differences)/sqrt(len(differences)) if len(differences)>1 else None
            summary[k]=dict(n=len(differences),delta=mu,ci=[mu-err,mu+err] if err is not None else None)
    return summary


def absolute(rows):
    rows=list(rows)
    physical=[x for x in rows if x["status"]!="engine_error"]
    samples=[x for x in rows if x["status"] in TERMINAL]
    counts=Counter(x["status"] for x in rows)
    menu=Counter()
    for x in physical:
        menu.update(x["menus"])
    means={}
    for k in MATCHED+("end_gold","end_potions","end_deck","proof_s","b_short","c_short"):
        values=[x[k] for x in samples if x[k] is not None]
        if values:
            means[k]=fmean(values)
    death=Counter(x["end_floor"] for x in samples if x["status"]=="Death")
    reached=sum(x["reach"] for x in samples)
    total_picks=sum(x["card_take"]+x["card_skip"] for x in samples)
    return dict(status=counts,n_resolved=len(samples),n_any=len(rows),means=means,death_floor=death,menu=menu,
                clear=sum(x["clear"] for x in samples),reached=reached,
                conditional_clear=sum(x["clear"] for x in samples)/reached if reached else None,
                take_rate=sum(x["card_take"] for x in samples)/total_picks if total_picks else None,
                unique_builds=len({x["fingerprint"] for x in samples}),exhaust=sum(x["exhaust"] for x in samples),
                self_damage=sum(x["self_damage"] for x in samples))


def find_case(seed, arms, first, second):
    a,b=arms[first],arms[second]
    if not a["verified"] or not b["verified"]:
        return None
    wa,wb=a["world"],b["world"]
    if wa["status"] not in TERMINAL or wb["status"] not in TERMINAL or wa["status"]==wb["status"]:
        return None
    index=next((j for j,(left,right) in enumerate(zip(wa["tape"],wb["tape"])) if left!=right),None)
    if index is None:
        return None
    found=[]
    for raw,w in ((a,wa),(b,wb)):
        row=next((r for r in w["rows"] if r["step"]==index),None)
        if row is None:
            return None
        found.append(dict(state=row["ov_pre"],menu=row["ov"],choice=row["action"],label=row["menu"][row["action"]],
                          price=next((v for v in raw["model_requests"] if v["step"]==index),None),
                          terminal=w["status"],end=w["end"],boss=w["boss"],reached=w["reached"]))
    assert found[0]["state"]==found[1]["state"]
    return dict(seed=seed,step=index,kind=found[0]["menu"]["kind"],arms=dict(zip((first,second),found,strict=True)))


def analyze_part(part,names):
    cases={}
    frames=[]
    for row in load_part(part):
        arms=row["arms"]
        data={a:compact(v) for a,v in arms.items()}
        frames.append(dict(seed=row["seed"],arms=data))
        for name in names[1:]:
            case=find_case(row["seed"],arms,name,"Official")
            if case:
                status=case["arms"][name]["terminal"]
                ident=(name,status,case["kind"])
                if ident not in cases:
                    cases[ident]=case
    return frames,cases


def play_analysis(role):
    started=perf_counter()
    plan_path=play_plan(role)
    plan=read(plan_path)
    manifest=read(OUT/f"play-{role}.json")
    assert manifest["plan"]==sha(plan_path)
    names=[v[0] for v in plan["variants"]]
    frames=[]
    cases={}
    counts=Counter()

    def merge(results):
        for i,(batch,examples) in enumerate(results,1):
            frames.extend(batch)
            for ident,case in examples.items():
                if ident not in cases and counts[ident[0]]<8:
                    cases[ident]=case
                    counts[ident[0]]+=1
            if role=="confirm" and i%40==0:
                print("confirm evidence shards processed",i,len(manifest["parts"]),round(perf_counter()-started,1),flush=True)

    if role=="confirm":
        from itertools import repeat
        with ProcessPoolExecutor(max_workers=5) as pool:
            merge(pool.map(analyze_part,manifest["parts"],repeat(names),chunksize=1))
    else:
        merge(analyze_part(part,names) for part in manifest["parts"])
    assert len(frames)==len({r["seed"] for r in frames})
    assert set(r["seed"] for r in frames)<=set(plan["seeds"])
    arms=[r["arms"] for r in frames]
    singles={a:absolute(row[a] for row in arms if a in row) for a in names}
    sides={f"{a}−{b}":paired(arms,a,b) for a,b in combinations(names[::-1],2)}
    raw=RAW/"analysis"/f"{role}-worlds.json.gz"
    save(raw,frames)
    witness=RAW/"analysis"/f"{role}-cases.json.gz"
    save(witness,list(cases.values()))
    original_s=0.
    if role=="confirm" and (OUT/"confirm-amendment.json").exists():
        change=read(OUT/"confirm-amendment.json")
        earlier=OUT/"jobs"/change["original_dispatcher"]
        assert sha(earlier)==change["original_drain"]
        stopped=read(earlier)
        original_s=stopped["stop"]-stopped["start"]
    result=dict(assigned=manifest["assigned"],processed=len(frames),variants=plan["variants"],single=singles,
        paired=sides,worlds=pin(raw),cases=pin(witness),plan=manifest["plan"],play_s=manifest["wall_s"]+original_s,
        original_dispatcher_s=original_s,resumed_dispatcher_s=manifest["wall_s"],wall_s=perf_counter()-started)
    save(OUT/f"analysis-{role}.json",result)
    print(role,{a:(data["clear"],data["n_resolved"]) for a,data in singles.items()},result["wall_s"],flush=True)
    return result


def lock_scope():
    data=read(OUT/"analysis-pilot.json")
    assert data["processed"]==data["assigned"]==512
    comparisons=[data["paired"][f"OV1-All−{name}"]["clear"] for name in ("Official","OV1-Route")]
    menu=data["single"]["OV1-All"]["menu"]
    offers=sum(v for k,v in menu.items() if k.endswith("/offers"))
    scored=sum(v for k,v in menu.items() if k.endswith("/scored"))
    ratio=(offers-scored)/offers
    weak=any(x["delta"]<=-.025 and x["ci"][1]<-.01 for x in comparisons)
    scope="route" if weak or ratio>.01 else "all"
    save(OUT/"scope-lock.json",dict(scope=scope,comparison=comparisons,eligible_fallback=ratio,
         rules=sha(OUT/"selection-rules.json"),pilot=sha(OUT/"analysis-pilot.json")))
    screen=[["Official","off","W"],["OV1",scope,"W"]]+[[f"{a}-{q}",scope,q] for a in ("Direct","Growth") for q in ("W","M")]
    save(OUT/"screen-lock.json",dict(variants=screen,scope=sha(OUT/"scope-lock.json"),rule=sha(OUT/"selection-rules.json")))
    print("screen scope",scope,"outside fallback",ratio,flush=True)


def card_diagnostic():
    pilot=read(OUT/"analysis-pilot.json")
    card={row["seed"]:compact(row["arms"]["OV1-Card"]) for row in parts("pilot-card")}
    frames=read(open_pin(pilot["worlds"]))
    assert set(card)=={row["seed"] for row in frames}
    mixed=[row["arms"]|{"OV1-Card":card[row["seed"]]} for row in frames]
    save(OUT/"analysis-pilot-card.json",dict(grade="same pilot development worlds",pilot=sha(OUT/"analysis-pilot.json"),
         native=sha(OUT/"play-pilot-card.json"),single=absolute(card.values()),
         paired={name:paired(mixed,"OV1-Card",name) for name in ("Official","OV1-Route","OV1-All")}))


def lock_confirm():
    data=read(OUT/"analysis-screen.json")
    scope=read(OUT/"scope-lock.json")["scope"]
    assert data["assigned"]==data["processed"]==512
    pair=[data["paired"][f"{a}-M−{a}-W"]["clear"] for a in ("Direct","Growth")]
    mixed=fmean(x["delta"] for x in pair)>=.005 and min(x["delta"] for x in pair)>=-.025
    q="M" if mixed else "W"
    variants=[["Official","off","W"],["OV1",scope,q],["Direct",scope,q],["Growth",scope,q]]
    times={key:sum(data["single"][a]["means"][key] for a,_,_ in data["variants"]) for key in ("play_s","proof_s")}
    target_cost=sum(data["single"][a if a in ("Official","OV1") else a+"-"+q]["means"][key]
                    for a,_,_ in variants for key in times)
    efficiency=target_cost/max(1e-6,sum(times.values()))
    projected=data["play_s"]/data["processed"]*efficiency*1.25
    left=deadline("confirm_latest")-time()
    size=next((n for n in (4096,2048,1024) if n*projected+240<=left),0)
    if not size:
        variants.remove(["OV1",scope,q])
        size=1024 if 1024*projected*.76+240<=left else 0
    assert size,"The time budget cannot support a complete new 1024-world minimum"
    save(OUT/"screen-selection.json",dict(variants=variants,readout=q,scope=scope,screen=sha(OUT/"analysis-screen.json"),
         confirmation_count=size,seconds_per_common_world_reserved=projected,left_s=left,paired_readout=pair,
         official_and_matched_arms=True,rule=sha(OUT/"selection-rules.json")))
    print("confirmed readout and sample",q,size,projected,flush=True)


if __name__=="__main__":
    cli=ArgumentParser(); cli.add_argument("mode",choices=("pilot","screen","confirm","pilot-card","lock-screen","lock-confirm","historical","boss"))
    arg=cli.parse_args().mode
    if arg in ("pilot","screen","confirm"):
        play_analysis(arg)
    elif arg=="lock-screen":
        lock_scope()
    elif arg=="lock-confirm":
        lock_confirm()
    elif arg=="pilot-card":
        card_diagnostic()
    else:
        from op_diagnostics import historical,boss
        {"historical":historical,"boss":boss}[arg]()

"""Check whether delayed terminal choices earned observable resources."""
from collections import Counter
import re
import sys

from review_paths import EXT,LOOP,OUT,RAW,read,receipt,save,seal,verify_asset
from classic import configure
from e_route import Adapter,routing
from native_eval import frozen_assets
from conditional import OldCRuntimes
from pipeline import Native,p
import pipeline


def stats(f):
    return dict(hp=f["hp"],potions=f["potions"],after=f["after"],
                win=f["win"],actions=f["actions"])


def before(win_trace,decision):
    return [z[1] for z in win_trace["actions"][:decision]]


def force_victory(runtime,job,prefix,tape):
    req=dict(job,prefix=job["prefix"]+prefix,open=True,search=False,force=tape,
             witness=True,detail=False)
    evidence=runtime.verify_original(req)
    battle,=evidence["settled"]
    assert len(battle["actions"])==len(tape) and [a[1] for a in battle["actions"]]==tape and battle["win"]
    return evidence,battle


def loop_terminal():
    original=read(verify_asset(read(LOOP/"failure-witness.json")["cases"][0]["record"]))
    info=read(OUT/"loop-witness.json")["runs"]
    proof={}
    runtime=OldCRuntimes(frozen_assets())
    try:
        for key,meta in info.items():
            start=read(verify_asset(meta["raw"]))
            if not start["diagnostic"]["declines"]:
                continue
            actual,=start["run"]["settled"]
            m=start["diagnostic"]["declines"][0]
            prefix=before(actual,m["step"])
            exact,f=force_victory(runtime,original["entry"]["job"],prefix,m["win_path"])
            result=dict(first=m,terminal_now=stats(f),actual=stats(actual),raw_hash=exact["hash"],
                        forced_verified=True,same_postfight_resource=(actual["hp"],actual["after"])==(f["hp"],f["after"]),
                        additional_actions=len(actual["actions"])-len(prefix)-len(f["actions"]))
            assert f["hp"]==m["win_hp"]
            dest=RAW/"closing"/f"forced-{key}.json.gz"
            save(dest,dict(result=result,proof=exact))
            proof[key]=dict(result,raw=receipt(dest))
    finally:
        runtime.close()
    return proof


def positive_examples(route,exclude_revive=False,exclude_inventory_change=False,visible_heal=False):
    census=Counter()
    best={}
    for pin in route["files"]:
        payload=read(verify_asset(pin))
        for s in payload["seeds"]:
            for arm,record in payload["worlds"][str(s)].items():
                w=record["world"]
                declines=record["native"]["deferrals"]
                fought=[f for f in w["settled"] if f["win"]]
                cursor=0
                for d in declines:
                    while cursor<len(fought) and (fought[cursor]["entry_step"]+
                                                   len(fought[cursor]["actions"]))<=d["step"]:
                        cursor+=1
                    if cursor==len(fought):
                        break
                    f=fought[cursor]
                    if f["entry_step"]>d["step"]:
                        continue
                    if exclude_revive and (f["potions"] or any(k=="LizardTail" for k,_ in f["after"][2])):
                        continue
                    if exclude_inventory_change and f["before"][3]!=f["after"][3]:
                        continue
                    if visible_heal:
                        points=f["cs"]
                        if not any(j>=d["step"] and after["hp"]>before["hp"]
                                   for (_,before),(j,after) in zip(points,points[1:])):
                            continue
                    gain=f["hp"]-d["terminal_hp"]
                    census[arm,"compared"]+=1
                    census[arm,"positive"]+=gain>0
                    census[arm,"equal"]+=gain==0
                    census[arm,"negative"]+=gain<0
                    if gain>0 and (arm not in best or gain>best[arm]["gain"]):
                        best[arm]=dict(seed=s,arm=arm,gain=gain,decline=d,room=f["room"],enc=f["enc"])
    return {f"{a}/{k}":v for (a,k),v in census.items()},best


def exact_route_gain(route,exclude_revive=False,exclude_inventory_change=False,visible_heal=False):
    census,selected=positive_examples(route,exclude_revive,exclude_inventory_change,visible_heal)
    policy=read(EXT/"act1-route-policy.json")
    policy={**policy,"challenger":"B40"}
    routing.RAW=RAW/"closing"/"gain"
    routing.RAW.mkdir(parents=True,exist_ok=True)
    pipeline.RAW=p.native.LOG=p.wire.LOG=routing.RAW
    routing.TEACHER_B="B40"
    captured={}
    class Observer(Native):
        def run(self,*args,**kwargs):
            data=super().run(*args,**kwargs)
            captured["data"]=data
            return data
    routing.Native=Observer
    session=Adapter(policy)
    runtime=OldCRuntimes(frozen_assets())
    evidence={}
    try:
        for arm,x in selected.items():
            published=session.play(x["seed"],arm)
            w,_,_=captured["data"]
            proof,=p.tape_audit.verify([published["world"]],verify_asset(policy["full_proof"]))
            query=next(m for m in w["search_log"] if m["step"]==x["decline"]["step"])
            won=max((o for o in query["options"] if o["end"].get("terminal") and o["end"]["hp"]>0),
                    key=lambda o:o["end"]["hp"])
            entry=query["act1_entry"]
            f=next(f for f in w["settled"] if f["entry_step"]==entry)
            assert f["enc"]==x["enc"]
            # Original game indices, including pre-fight navigation, bind the same root.
            job=p.full(x["seed"],task="C",prefix=w["tape"][:entry],floor=f["floor"],act=1,
                       enc=f["enc"],room=f["room"],boss=f["boss"],pct=0,measure_prefix=True)
            offset=query["step"]-entry
            actual_prefix=before(f,offset)
            native,early=force_victory(runtime,job,actual_prefix,won["actions"])
            assert early["hp"]==won["end"]["hp"] and f["hp"]-early["hp"]==x["gain"]
            actual_actions=[a[1] for a in f["actions"][offset:]]
            delayed,late=force_victory(runtime,job,actual_prefix,actual_actions)
            assert late["hp"]==f["hp"] and late["after"]==f["after"]
            cards=[]
            for i,row in enumerate(delayed["rows"]):
                state=row["board"]
                action=row["action"]
                m=re.match(r"PlayCard \{ hand_idx: (\d+),",action)
                tag=state["hand"][int(m[1])]["kind"] if m else action
                after_hp=delayed["rows"][i+1]["board"]["hp"] if i+1<len(delayed["rows"]) else late["hp"]
                cards.append(dict(card=tag,action=action,hp_before=state["hp"],hp_after=after_hp))
            label=("heal" if visible_heal else "same-potions" if exclude_inventory_change
                   else "without-revive" if exclude_revive else "raw")
            file=RAW/"closing"/f"resource-gain-{label}-{arm}.json.gz"
            save(file,dict(selected=x,proof=proof,terminal_proof=native,delayed_proof=delayed,actual_fight=f,cards=cards))
            evidence[arm]=dict(x,terminal_now=stats(early),actual=stats(late),cards=cards,raw=receipt(file))
    finally:
        session.close()
        runtime.close()
    return dict(census=census,selection=selected,evidence=evidence,
                exclude_fights_with_revive_relic_or_used_potions=exclude_revive,
                exclude_inventory_change=exclude_inventory_change,requires_hp_increase_between_public_C=visible_heal)


if __name__=="__main__":
    configure()
    if not (OUT/"terminal-resource-loop.json").exists():
        save(OUT/"terminal-resource-loop.json",loop_terminal())
    route=read(EXT/"act1-route-results.json")
    if "--heal" in sys.argv:
        save(OUT/"terminal-resource-route-heal.json",exact_route_gain(route,True,True,True))
    elif "--same-potions" in sys.argv:
        save(OUT/"terminal-resource-route-same-potions.json",exact_route_gain(route,True,True))
    elif "--refine" in sys.argv:
        save(OUT/"terminal-resource-route-refined.json",exact_route_gain(route,True))
    else:
        save(OUT/"terminal-resource-route.json",exact_route_gain(route))

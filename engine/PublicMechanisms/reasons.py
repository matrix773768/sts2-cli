"""Account for every old D1 rejection, including simultaneous reasons."""
from collections import Counter, defaultdict
import json
import re
import subprocess
from probe_build import OUT,REPO,assets

def survey():
    frozen=subprocess.check_output(["git","-C",REPO,"show","39baaa8:engine/TacticalLabels/search.rs"]).decode()
    guard=frozen.split("fn guard(")[1].split("fn apply(")[0]
    def strings(start,end):
        return set(re.findall(r'"([A-Za-z0-9]+)"',guard.split(start,1)[1].split(end,1)[0]))
    relic=strings("if !b.relics","if b.enemies")
    enemy=strings("if b.enemies","if !b.powers")
    player=strings("if !b.powers","match m")
    cards=strings("c.kind.as_str()", "Move::Core(Action::EndTurn)")
    end_enemy=strings("Move::Core(Action::EndTurn)", "Move::Core(Action::ResolveChoice")
    panel=json.loads((REPO/"experiments/m1-rep-7a/manifest.json").read_bytes())
    groups=defaultdict(Counter); examples=defaultdict(Counter)
    for r in assets.rows(panel):
        b=r["board"];budget=r["labels"]["128"]
        zero=sum(x["cost"] for x in budget)==0
        context=set()
        for key,items,valid in [
            ("relic",[x for x,_ in b["relics"]],relic),("player_power",[x for x,_ in b["powers"]],player),
            ("enemy_power",[x for e in b["enemies"] if e["hp"]>0 for x,_ in e["powers"]],enemy)]:
            missing=set(items)-valid
            if missing:context.add(key)
            if zero:examples[key].update(missing)
        root_reasons=set()
        for i,(a,v) in enumerate(zip(r["menu"],budget)):
            why=context.copy()
            if m:=re.fullmatch(r"PlayCard \{ hand_idx: (\d+),.*",a):
                c=b["hand"][int(m[1])]
                if c["kind"] not in cards:why.add("card")
                if c["enchantments"]:why.add("enchantment")
                if c["affliction"]!="None":why.add("affliction")
            elif a=="EndTurn":
                if any(e["kind"].split('"')[1] not in end_enemy for e in b["enemies"] if e["hp"]>0):why.add("end_turn")
            elif a.startswith("DrinkPotion"):why.add("potion")
            elif a.startswith("CombatResolveChoice"):
                if not b["choice"] or any(o[3]=="Draw" for o in b["choice"]["options"]):why.add("choice")
            else:assert a.startswith("DiscardPotion"),a
            step=next(e for e in r["edges"] if e[0]==[i])
            if step[1]=="chance":why.add("chance")
            if step[1]=="open" and not why:why.add("native_open")
            assert bool(why)==v["unresolved_first"],(why,step,a)
            if v["unresolved_first"] and step[6]:
                groups["unknown_active_intersections"]["+".join(sorted(why))]+=1
                groups["unknown_active_marginals"].update(why)
            root_reasons.update(why)
        if zero:
            groups["zero_root_intersections"]["+".join(sorted(root_reasons))]+=1
            groups["zero_root_marginals"].update(root_reasons)
            groups["zero_root_common_context"]["+".join(sorted(context)) or "action_only"]+=1
    assert sum(groups["zero_root_intersections"].values())==356
    assert sum(groups["unknown_active_intersections"].values())==1641
    result=dict(counts=groups,names_on_zero_roots=examples)
    (OUT/"guard-reasons.json").write_text(json.dumps(result,indent=2))
    return result
if __name__=="__main__":print(survey()["counts"])

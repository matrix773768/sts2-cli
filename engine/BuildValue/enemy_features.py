"""Public query representation from the independent native A10 spawn population."""
from collections import defaultdict, Counter
from functools import lru_cache
import re

import numpy as np

from bv_paths import OUT, open_pin, read
from semantics import token

STEP_FIELDS=("attack","hits","block","heal","strength","growth","weaken","vulnerable",
             "status","summon","unknown_payload","known")
BOUND=4
MOVE_NUM=len(STEP_FIELDS)
FOCUS={
    "TerrorEel":("hp_at_most_half_stun",(0,1,1,0,0),.50),
    "WaterfallGiant":("steam_accumulation_and_phase_change",(1,1,0,1,1),None),
}
STAT_NUM=20
ENEMY_NUM=STAT_NUM+BOUND*MOVE_NUM
ENEMY_TOK=3


@lru_cache(maxsize=1)
def registry():
    path=open_pin(read(OUT/"enemy-native.json")["catalogue"])
    data=read(path)
    assert data["version"]=="0.113.0" and data["ascension"]==10 and data["act"]==1
    return data["entries"]


def action(node):
    values=Counter()
    for intent in node["intents"]:
        kind=intent.split(" ",1)[0]
        nums={k:int(v) for k,v in re.findall(r"(damage|hits|block|amount): (-?\d+)",intent)}
        if kind in ("Attack","MultiAttack","DeathBlow"):
            values["attack"]+=nums.get("damage",0)/20
            values["hits"]+=nums.get("hits",1)/4
        elif kind in ("Defend","Heal"):
            effect="block" if kind=="Defend" else "heal"
            values[effect]+=nums.get("block",nums.get("amount",0))/20
            values["unknown_payload"]+=float(not nums)
        elif kind in ("Buff","Debuff","DebuffStrong"):
            effects={"Strength":"strength","Ritual":"growth","Weak":"weaken","Vulnerable":"vulnerable"}
            effect=next((v for k,v in effects.items() if f"kind: {k}," in intent),None)
            if effect:
                values[effect]+=nums.get("amount",0)/8
            else:
                values["unknown_payload"]+=1
        elif kind in ("StatusCard","Summon"):
            values["status" if kind=="StatusCard" else "summon"]+=1
            values["unknown_payload"]+=float(not nums)
    values["known"]=1
    return [values[f] for f in STEP_FIELDS]


def sequence(graph,opening):
    path=[]
    node=opening
    for _ in range(BOUND):
        q=graph.get(node)
        if q is None or q["type"]!="move":
            break
        path.append(action(q))
        node=q["next"]
    return np.asarray(path+[[0]*MOVE_NUM]*(BOUND-len(path)),np.float32).ravel()


def graph_stats(graph):
    weights=[]
    counts=Counter()
    for node in graph.values():
        kind=node["type"]
        counts[kind]+=1
        if kind=="random":
            for branch in node["branches"]:
                weights.append(branch["weight"])
                counts["limited"]+=float(branch["repeat"]!="CanRepeatForever" or branch["cooldown"]>0 or branch["max"]>0)
    return [counts["move"]/12,counts["random"]/4,counts["condition"]/4,counts["limited"]/10,
            min(weights,default=0),max(weights,default=0)]


@lru_cache(maxsize=64)
def query(enc):
    return encode_entry(registry()[enc])


def encode_entry(entry, focus=FOCUS):
    """Encode a spawn-only population with explicit native graph and mechanism identities."""
    population=entry["worlds"]
    variants=defaultdict(list)
    graphs=entry["graphs"]
    past={}
    for lineup in population:
        for slot,e in enumerate(lineup):
            source=e["graph"],e["opening"]
            if source not in past:
                graph=graphs[e["graph"]]
                past[source]=(sequence(graph,e["opening"]),graph_stats(graph))
            moves,topology=past[source]
            variants[(slot,e["species"])].append((e,moves,topology))
    tags=[]
    nums=[]
    for (slot,species),rows in sorted(variants.items()):
        enemy=[x[0] for x in rows]
        moves=np.mean([x[1] for x in rows],0)
        top=np.mean([x[2] for x in rows],0)
        hp=[e["max_hp"] for e in enemy]
        first=[e["block"] for e in enemy]
        label,types,threshold=focus.get(species,("registry_only",(0,0,0,0,0),None))
        opening_str=np.mean([dict(e["powers"]).get("Strength",0) for e in enemy])/10
        passive_count=np.mean([len(e["powers"]) for e in enemy])/5
        tags.append([token("enemy/"+species),token(f"slot/{slot}"),token("condition/"+label)])
        summary=[np.mean(hp)/100,min(hp)/100,max(hp)/100,np.mean(first)/15,len(rows)/len(population),
                 slot/5,opening_str,passive_count,*top,*types,
                 0 if threshold is None else threshold]
        assert len(summary)==STAT_NUM
        nums.append(np.r_[summary,moves])
    counts=np.asarray([len(lineup) for lineup in population])
    aggregate=[counts.mean()/4,counts.min()/4,counts.max()/4,np.std(counts)/4]
    return np.asarray(tags,np.int32),np.asarray(nums,np.float32),np.asarray(aggregate,np.float32)

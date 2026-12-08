"""Versioned public effects. Amount state is independent of numerical value."""
from collections import Counter
from functools import lru_cache
import gzip
import json
import re
import zlib

from bv_paths import REPO

VERSION="0.113.0"
RECORD_LIMIT=10
AMOUNT_TYPES=("unknown","exact","conditional","per_unit","fraction")
RESOURCE=("damage","hits","block","heal","draw","energy","cost","strength","dexterity",
          "vulnerable","weak","lose_hp","exhaust_other","generate","copy","discard","top",
          "retain","auto_play","free_play","revive")


def R(trigger,condition,obj,effect,amount=None,timing="on_resolution",mode=None):
    return (trigger,condition,obj,effect,amount,timing,mode or ("exact" if amount is not None else "unknown"))


def cast(effect,amount=None,obj="player",timing="on_resolution",condition="any",mode=None):
    return R("card_play",condition,obj,effect,amount,timing,mode)


def upgrade(base,up):
    return (base,up)


CARD_RULES={
    "DarkEmbraceCard":(R("card_exhausted","owner_card","player","draw",1,"after_exhaust"),),
    "FeelNoPain":(R("card_exhausted","owner_card","player","block",upgrade(3,4),"after_exhaust"),),
    "BurningPact":(cast("exhaust_other",1,"chosen_hand_card","before_draw","hand_nonempty","conditional"),
                   cast("draw",upgrade(2,3),timing="after_choice_or_empty_hand")),
    "CorruptionCard":(R("cost_query","is_skill","skill_card","set_cost",0,"before_play"),
                      R("card_play","is_skill","played_skill","exhaust_self",1,"on_resolution")),
    "Rupture":(R("receive_damage","unblocked_hp_loss_own_turn","player","strength",upgrade(1,2),
                 "after_hp_loss_or_resolving_card"),),
    "Hemokinesis":(cast("lose_hp",2,timing="before_attack"),cast("damage","damage","enemy","after_hp_loss")),
    "Bloodletting":(cast("lose_hp",3,timing="before_energy"),cast("energy",upgrade(2,3),timing="after_hp_loss")),
    "Offering":(cast("lose_hp",6,timing="before_energy"),cast("energy",2,timing="before_draw"),
                cast("draw",upgrade(3,5),timing="after_energy")),
    "PerfectedStrike":(cast("damage","damage","enemy","before_scale"),
                       cast("damage",upgrade(2,3),"enemy","on_attack","per_strike_tagged_live_pile_card","per_unit")),
    "PommelStrike":(cast("damage","damage","enemy","before_draw"),cast("draw",upgrade(1,2),timing="after_attack")),
    "Whirlwind":(cast("damage","damage","all_enemies","per_hit"),
                 cast("hits",1,"all_enemies","on_attack","per_energy_spent","per_unit")),
    "StrikeIronclad":(cast("damage","damage","enemy"),),
    "DefendIronclad":(cast("block","block"),),
}
RELIC_RULES={
    "RedSkull":(R("combat_start_hp_change","hp_at_or_below_half","player","strength",3,"while_active","conditional"),
                R("combat_start_hp_change","cross_above_half","player","revoke_strength",3,"after_hp_change","conditional")),
    "Shuriken":(R("attack_card_play","every_third_in_turn","player","strength",1,"after_card_play","conditional"),),
    "CharonsAshes":(R("card_exhausted","owner_card","all_enemies","damage",3,"after_exhaust"),),
    "BoomingConch":(R("opening_draw","elite_room","player","draw",2,"opening_draw","conditional"),),
}
POTION_RULES={
    "SwiftPotion":(R("potion_use","any","player","draw",3),),
    "EnergyPotion":(R("potion_use","any","player","energy",2),),
    "BlockPotion":(R("potion_use","any","player","block",12),),
    "FairyInABottle":(R("potion_use","any","player","heal",.30,"on_use","fraction"),
                      R("lethal_damage","potion_available","player","revive",.30,"before_death","fraction")),
    "StrengthPotion":(R("potion_use","any","player","strength",2),),
    "DexterityPotion":(R("potion_use","any","player","dexterity",2),),
    "FirePotion":(R("potion_use","any","enemy","damage",20),),
    "ExplosiveAmpoule":(R("potion_use","any","all_enemies","damage"),),
    "WeakPotion":(R("potion_use","any","enemy","weak",3),),
    "VulnerablePotion":(R("potion_use","any","enemy","vulnerable",3),),
}
AUDITED=(CARD_RULES,RELIC_RULES,POTION_RULES)
ALIASES={"DarkEmbrace":"DarkEmbraceCard","Corruption":"CorruptionCard","FeelNoPainCard":"FeelNoPain",
         "RuptureCard":"Rupture","CharonAshes":"CharonsAshes"}

OP={"Damage":"damage","GainBlock":"block","Block":"block","Heal":"heal","Draw":"draw","DrawCards":"draw",
    "GainEnergy":"energy","LoseHp":"lose_hp","Exhaust":"exhaust_other","AddCard":"generate","CreateCard":"generate",
    "Discard":"discard","DiscardCard":"discard","CopyCard":"copy","ModifyCost":"cost","AutoPlay":"auto_play",
    "ApplyPower":"apply_power","RemovePower":"remove_power","MoveCard":"relocate"}
KNOWN_VALUE={"damage","block","cost","base_cost"}


@lru_cache(maxsize=1)
def ir():
    path=REPO/"experiments/m1-rep-0/mechanisms.json.gz"
    with gzip.open(path,"rt",encoding="utf8") as f:
        obj=json.load(f)
    assert obj["version"]==VERSION,obj["version"]
    return obj["entities"]


@lru_cache(maxsize=1)
def localization():
    return [json.loads((REPO/"localization_eng"/f"{k}.json").read_bytes()) for k in ("cards","relics","potions")]


def token(v,capacity=4095):
    return 1+zlib.crc32(v.encode("utf8"))%capacity


def words(kind,name):
    name=re.sub(r"(?<=[a-z0-9])(?=[A-Z])","_",name).upper()
    table=localization()[kind]
    text=table.get(name+".description",table.get(name.removesuffix("_CARD")+".description",""))
    if not text and kind==0:
        text=table.get(name+"_CARD.description","")
    counts=Counter()
    for word in re.findall(r"[a-zA-Z_]+",text.lower()):
        h=zlib.crc32(word.encode())
        counts[h%16]+=1 if h&16 else -1
    l2=max(1,sum(x*x for x in counts.values())**.5)
    return [counts[i]/l2 for i in range(16)],bool(text)


@lru_cache(maxsize=4096)
def imperfect(kind,name):
    key=f'{("Card","Relic","Potion")[kind]}/{name}'
    known=ir().get(key,ir().get(key+"Card",{}))
    rows=[]
    for rule in known.get("rules",[]):
        effects=rule.get("effects",[])
        for e in effects:
            op=OP.get(e["op"])
            if not op:
                continue
            operand=e.get("target") or {}
            target=operand.get("text") or "unknown_object"
            # The IR represents an identified operator, with opaque argument and guard semantics.
            cond="has_unresolved_guard" if e.get("guards") else "arguments_unresolved"
            rows.append(R(rule["event"]["kind"],cond,f"IR/{target}",op,
                          timing=f'{rule["phase"]}/{e.get("order",0)}'))
    return tuple(dict.fromkeys(rows)),len(rows)


def make_records(kind,name,fields):
    normalized=ALIASES.get(name,name)
    table=AUDITED[kind]
    if normalized in table:
        rules=table[normalized]
        status="audited_component"
    else:
        rules,_=imperfect(kind,name)
        status="partial_native_ir" if rules else "identity_only"
    out=[]
    for trigger,condition,obj,effect,amount,timing,mode in rules:
        if isinstance(amount,tuple):
            amount=amount[min(int(fields.get("level",0)>0),1)]
        elif isinstance(amount,str) and amount in KNOWN_VALUE:
            amount=fields.get(amount)
        out.append((trigger,condition,obj,effect,amount,timing,mode if amount is not None else "unknown"))
    # An intrinsic keyword is not a trigger or a producer.
    if kind==0 and "exhaust" in fields.get("keywords","").lower():
        out.append(R("intrinsic_keyword","when_played","this_card","exhaust_self",1,"on_resolution"))
        if status=="identity_only":
            status="keyword_only"
    if kind==0 and "ethereal" in fields.get("keywords","").lower():
        out.append(R("intrinsic_keyword","remaining_in_hand","this_card","exhaust_self",1,"turn_end"))
        if status=="identity_only":
            status="keyword_only"
    return out[:RECORD_LIMIT],status,len(out)>RECORD_LIMIT


def resolve_record(rec):
    trigger,cond,obj,effect,amount,timing,mode=rec
    tags=[token(f"{role}/{value}",1023) for role,value in zip(
        ("trigger","condition","object","effect","timing"),(trigger,cond,obj,effect,timing),strict=True)]
    normalized=0. if amount is None else amount/(10 if mode!="fraction" else 1)
    nums=[normalized,float(amount is not None),float(mode=="conditional"),float(mode=="per_unit"),
          float(mode=="fraction")]
    return tags,nums


def strengths(records):
    result=Counter()
    for _,_,_,effect,amount,_,mode in records:
        if amount is not None and mode=="exact":
            result[effect]+=amount
    return result

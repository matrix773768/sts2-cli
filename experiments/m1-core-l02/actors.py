"""Migration inputs are derived exclusively from the current public frame."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

import numpy as np
HERE=Path(__file__).resolve().parent
CORE=HERE.parents[1]
E=HERE/"evidence"
W=CORE/"logs/core-l02"
SIX=HERE.parent/"m1-core6a"
sys.path.insert(0,str(SIX))
from common6 import torch,variant,read,sha
from models import Models,public_b,choice_b,cohort
from policy6 import Guide

PINS=dict(g2="1077c191586885c49173afe5801849b3ea6a4535425731e27226fe1978abf084",v2="d439444a1a9ca9bc8864988e488f720f71b379844b30ddb112bdd8f0ddcfcbbb",l0="9bc8526b94763fcbedbcddc8d3b94ab5748a1935572404d9762cc00c1ff9eea0")
L0=HERE.parent/"m1-core-l0/w18.f32"
POWER={k:k.upper()+"_POWER" for k in ("Strength","Dexterity","Weak","Vulnerable","Frail")}
INTENT={"Attack":"Attack","MultiAttack":"Attack","DebuffStrong":"Debuff","StatusCard":"Status",**{s:s for s in ("Buff","Debuff","Defend","Heal","Summon","Stun","DeathBlow")}}

def upper(s):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])","_",s).upper()

def historical_card(c,ids):
    out=dict(id=ids[c["kind"]],upgrade=c["level"],cost=c.get("cost"))
    if c.get("enchantments"):
        k,n=c["enchantments"][0]
        out.update(enchantment=upper(k),enchantment_amount=n)
    if c.get("affliction","None")!="None":
        match=re.search(r"kind: (\w+), stacks: (-?\d+)",c["affliction"])
        if not match:raise ValueError("unknown public affliction")
        out.update(affliction=upper(match[1]),affliction_amount=int(match[2]))
    return out

def project(frame,ids,counts):
    b=frame["board"];s=frame["state"];actors=frame["bindings"];choice=b["choice"]
    powers=lambda pairs:[dict(id=POWER[k],amount=n) for k,n in pairs if k in POWER]
    active={};enemies=[]
    for slot,e in enumerate(b["enemies"]):
        if e["hp"]<=0:continue
        active[slot]=len(enemies)
        hits=e["attack"];ints=e["visible_intents"] or ([e["intent"]] if e["intent"] else [])
        enemies.append(dict(hp=e["hp"],block=e["block"],powers=powers(e["powers"]),
            attack_hits=[] if hits is None else [hits[0]]*hits[1],intents=[INTENT.get(i,"Unknown") for i in ints]))
    f={k:b[k] for k in ("hp","max_hp","block","energy","stars","turn")}
    f.update(draw_count=len(b["top"])+len(b["bottom"])+sum(n for _,n in b["bag"]),enemies=enemies,powers=powers(b["powers"]),potion_slots=len(b["potions"]),actions=[])
    for zone in ("hand","discard","exhaust"):
        f[zone]=[historical_card(c,ids) for c in b[zone]]
    f["deck"]=[historical_card(dict(kind=k,level=u,enchantments=ench,affliction=aff),ids) for k,u,ench,aff in s["deck"]]
    keys=[];prompt=None
    if choice:
        piles={o[3] for o in choice["options"]}
        pile=({"PutBack":"DiscardPile","UpgradeInHand":"HandCard"}.get(choice["kind"])
            or ("GeneratedCard" if choice["kind"].startswith("AddGenerated") else None)
            or ({"Hand":"HandCard","Discard":"DiscardPile","Draw":"DrawPile","Exhaust":"ExhaustPile"}.get(next(iter(piles))) if len(piles)==1 else None))
        if not pile or choice["max"]!=1 or choice["picked"]:
            return None,[],f"choice/{choice['kind']}"
        opts=[]
        for i,a in enumerate(actors):
            if a[0]!="choice":continue
            if a[1] is None:opts.append("skip")
            else:
                k,up,_,_=choice["options"][a[1]];opts.append(f"{ids[k]}#{int(up)}")
            keys.append(i)
        prompt=dict(kind=pile,options=opts)
    else:
        pp=dict(b["powers"])
        for i,a in enumerate(actors):
            if a[0]=="end":
                f["actions"].append(dict(kind="EndTurn",index=len(keys),card=0,target=None,target_side=None));keys.append(i)
            elif a[0]=="play":
                counts["play_rows"]+=1
                _,slot,target=a;c=b["hand"][slot];hc=f["hand"][slot];cid=hc["id"]
                if target is not None and target not in active:return None,[],"target/not_living"
                rule=variant(cid,c["level"])[1];eff=rule.get("effects",[])
                if not rule:counts["unknown_catalog_card_actions"]+=1
                hc.update(damage=c["damage"],block=c["block"],hits=1,vars={},energy_x=c["base_cost"]==-1 and c["card_type"] not in ("Curse","Status"))
                for x in eff:
                    if x.get("kind")=="Damage":hc["hits"]=x.get("hits") or 1
                    if x.get("kind")=="Draw" and isinstance(x.get("count"),int):hc["vars"]["Cards"]=x["count"]
                damage=c["damage"];block=c["block"]
                if damage>0 and target is not None:
                    ep=dict(b["enemies"][target]["powers"])
                    damage=int(max(0,damage+pp.get("Strength",0))*(.75 if pp.get("Weak",0)>0 else 1)*(1.5 if ep.get("Vulnerable",0)>0 else 1))
                    counts["common_damage_preview_actions"]+=1
                if block>0:
                    block=int(max(0,block+pp.get("Dexterity",0))*(.75 if pp.get("Frail",0)>0 else 1))
                f["actions"].append(dict(index=len(keys),kind="PlayCard",card=slot,target=0 if c["target"]=="AnyPlayer" else active.get(target),target_side="ally" if c["target"]=="AnyPlayer" else "enemy" if target is not None else None,damage=damage,block=block))
                keys.append(i)
    h=choice_b(f,prompt) if prompt else public_b(f)
    h["potions"]=list(b["potions"]);h["relics"]=list(b["relics"])
    return h,keys,None

class Actors:
    def __init__(self,ids):
        self.ids=ids;self.old=Models()
        assert sha(cohort.PARENT)==PINS["g2"] and sha(L0)==PINS["l0"]
        assert sha(CORE.parent/"sts2-infra/experiments/m1-core5a/evidence/v2.pt")==PINS["v2"]
        meta=read(SIX/"evidence/portable.json");z=SIX/"evidence/public-guide.zip"
        assert sha(z)==meta["sha256"] and meta["weight"]==read(SIX/"evidence/picked.json")["weight"]
        folder=W/"portable";folder.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(z) as archive:archive.extractall(folder)
        assert sha(folder/"guide.pt")==meta["weight"]
        sys.path.insert(0,str(folder))
        from core6a import PublicGuide
        self.guide=PublicGuide(folder/"guide.pt")
        self.counts=Counter()

    def choose(self,arm,p):
        if p["opening"]:
            self.mem=self.old.g2.encoder.initial_history()
            self.opening={k:p["board"][k] for k in ("hp","max_hp")}
        h,keys,reason=project(p,self.ids,self.counts)
        light=p["suggested"]
        if reason or not keys:
            return light,"fallback/"+str(reason or "empty_supported"),None
        if p["bindings"][light][0]=="drink":
            action=dict(kind="use_potion",cost=None,card=None,target=p["bindings"][light][2],choice=None)
            self.mem=self.old.g2.encoder.update(self.mem,h,action)
            return light,"potion",None
        if arm=="g2":
            g=self.old.g2
            row=g.encoder.encode(h,self.mem)|dict(policy=g.slot,dc_hp=(self.opening["hp"],h["hp"],self.opening["max_hp"]))
            scores=next(g.forward([([row],)]))[0][0]
        else:scores=self.guide.scores(h,self.mem,self.opening)
        assert np.isfinite(scores).all() and len(scores)==len(keys)
        i=int(np.argmax(scores));self.mem=self.old.advance(self.mem,h,h["actions"][i])
        return keys[i],"model" if len(keys)==len(p["bindings"]) else "model_subset",scores.tolist()


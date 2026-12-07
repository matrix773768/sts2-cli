"""Deterministic whitelist of features available at the revealed native opening."""
from hashlib import blake2b
import numpy as np

WIDTH=256
STATS=("hp","max_hp","block","energy","max_energy","gold","stars","round","turn")
ZONES=("deck","hand","bag","top","bottom","discard","exhaust","play")
ENEMY_FIELDS=("hp","max_hp","block","consecutive")


def hash_feature(name):
    bits=int.from_bytes(blake2b(name.encode(),digest_size=8,person=b"rep15-5a").digest(),"little")
    return bits%WIDTH, 1 if (bits>>63) else -1


def vector(public,encounter,catalog,full):
    """Do not accept a world identifier, condition key, rollout or outcome."""
    hot=np.zeros(len(catalog),np.float32)
    if encounter in catalog:
        hot[catalog.index(encounter)]=1
    if not full:
        return hot
    b=public["board"]
    hashed=np.zeros(WIDTH,np.float32)
    dense=[float(b[key]) for key in STATS]
    dense.append(b["hp"]/max(1,b["max_hp"]))
    def add(feature,value=1.):
        i,sign=hash_feature(feature)
        hashed[i]+=sign*float(value)
    def cards(zone,items):
        count=up=cost=damage=block=0
        for i,(c,n) in enumerate(items):
            name=c["kind"]
            add(f"{zone}:{name}",n)
            add(f"{zone}:type:{c['card_type']}",n)
            if c["level"]:
                add(f"{zone}:upgrade:{name}",n*c["level"])
            if zone in ("top","bottom"):
                add(f"{zone}:{i}:{name}",n)
            count+=n
            up+=c["level"]*n
            cost+=c["cost"]*n
            damage+=c["damage"]*n
            block+=c["block"]*n
        dense.extend((count,up,cost,damage,block))
    for zone in ZONES:
        if zone=="bag":
            items=b[zone]
        else:
            items=[(c,1) for c in (public["deck"] if zone=="deck" else b[zone])]
        cards(zone,items)
    dense.extend((len(b["enemies"]),len(b["relics"]),len(b["potions"]),len(b["powers"]),len(public["menu"])))
    dense.extend(sum(e.get(key,0) or 0 for e in b["enemies"]) for key in ENEMY_FIELDS)
    dense.extend(sum((e.get("attack") or [0,0])[i] for e in b["enemies"]) for i in (0,1))
    dense.append(sum(e.get("attack") is not None for e in b["enemies"]))
    for enemy in b["enemies"]:
        name=enemy["kind"]
        add("enemy:"+name)
        add(f"enemy:{name}:intent:{enemy['intent']}")
        for power,amount in enemy["powers"]:
            add(f"epower:{power}",amount)
    for family in ("relics","potions","powers"):
        for obj in b[family]:
            name=obj[0] if isinstance(obj,list) else obj["kind"] if isinstance(obj,dict) else obj
            assert isinstance(name,str)
            add(f"{family}:{name}")
            if isinstance(obj,list) and len(obj)>1 and isinstance(obj[1],(int,float)):
                add(f"{family}:{name}:counter",obj[1])
    add("phase:"+b["phase"])
    if b["choice"]:
        add("choice:"+b["choice"]["kind"])
    return np.concatenate((hot,np.asarray(dense,dtype=np.float32),hashed))

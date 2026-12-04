"""Public card, power, enemy and resource entities. Instance labels only exist in extraction."""
from functools import lru_cache
from math import comb
import hashlib
import numpy as np

IDS=4096
WIDTH=16
NUM=8
ZONES=("hand","discard","exhaust","play","top","bottom","bag","deck")
@lru_cache(maxsize=32768)
def ident(token):
    return 1+int.from_bytes(hashlib.blake2s(token.encode(),digest_size=4).digest(),"little")%(IDS-1)

def entity(kind,identity,owner,extra=(),numbers=()):
    ids=[ident(kind),ident(kind+"/"+str(identity)),ident("owner/"+str(owner)),*(ident(str(x)) for x in extra)]
    return [*ids[:NUM],*([0]*max(0,NUM-len(ids))),*numbers[:NUM],*([0]*max(0,NUM-len(numbers)))]

def absence(n,k,take):
    return comb(n-k,take)/comb(n,take) if n-k>=take else 0.

def encode(obs):
    board=obs["board"];hand=board["hand"];enemies=board["enemies"]
    rows=[];owners=[];hand_index=[];enemy_index=[]
    def add(row,group=0):
        rows.append(row);owners.append(group)
        return len(rows)-1
    draw=sum(n for _,n in board["bag"]);known=len(board["top"])
    # Five draws with current public pile only. Unknown powers, draw modifiers,
    # pins beyond the sampled window and shuffle all receive a separate missing flag.
    simple=board["choice"] is None and not board["bottom"] and not board["powers"] and len(board["relics"])<=1 and known+draw>=5
    for zone in ZONES:
        cards=obs["deck"] if zone=="deck" else board[zone]
        for i,item in enumerate(cards):
            c,n=item if zone=="bag" else (item,1)
            prob=(-1 if not simple else (1 if zone=="top" and i<5 else 1-absence(draw,n,min(draw,max(0,5-known))) if zone=="bag" else -1))
            keys=[c["card_type"],c["target"],c["affliction"],c["keywords"],c["tags"]]
            row=add(entity("card",c["kind"],zone,keys,(c["cost"]/4,c["base_cost"]/4,c["damage"]/20,c["block"]/20,c["level"]/3,c["replay"]/3,n/6,prob)))
            if zone=="hand":hand_index.append(row)
            for attr in ("enchantments","variables","cost_modifiers"):
                for name,value in c[attr]:
                    # Link modifier to its public card entity and slot. No internal IDs.
                    add(entity(attr,name,zone,(c["kind"],), (value/16, (i+1)/16,(row+1)/64)))
    for kind,values in (("power",board["powers"]),("relic",board["relics"]),("potion",[(p,s) for p,s in zip(board["potions"],board["potion_slots"])])):
        for tag,val in values:
            add(entity(kind,tag,"player",numbers=((val if val is not None else 0)/20,float(val is None))))
    for i,e in enumerate(enemies):
        attack=e["attack"] or (0,0)
        enemy_index.append(add(entity("enemy",e["kind"],"enemy",(e["intent"],e["previous_intent"]),
                                      (e["hp"]/70,e["max_hp"]/70,e["block"]/20,attack[0]/20,attack[1]/4,e["consecutive"]/4,float(e["hp"]>0),1)),i+1))
        for j,kind in enumerate(e["visible_intents"]):
            add(entity("intent",kind,"enemy",numbers=((j+1)/4,1)),i+1)
        forecast=obs.get("forecast",[None]*len(enemies))[i]
        if forecast is None:
            add(entity("next_intent","missing","enemy"),i+1)
        else:
            for j,kind in enumerate(forecast or ["none"]):
                add(entity("next_intent",kind,"enemy",numbers=((j+1)/4,1)),i+1)
        for kind,amount in e["powers"]:
            add(entity("power",kind,"enemy",numbers=(amount/20,)),i+1)
    choice=board["choice"]
    add(entity("global",board["phase"],"player",numbers=(
        board["hp"]/80,board["max_hp"]/80,board["energy"]/5,board["max_energy"]/5,board["block"]/30,
        board["round"]/14,float(simple),float(choice is not None))))
    add(entity("belief","simple_draw" if simple else "future_missing","player",numbers=(draw/20,known/12,len(board["bottom"])/12,len(board["discard"])/20,board["stars"]/5)))
    if choice:
        add(entity("choice",choice["kind"],"player",numbers=(choice["min"],choice["max"],float(choice["skip"]),len(choice["picked"]))))
        for kind,enabled,card,target in choice["options"]:
            add(entity("choice_option",kind,"player",(None if card is None else card["kind"],target),(float(enabled),)))
    return (rows,owners,hand_index,enemy_index)

def pack(examples):
    r=max(len(e[0]) for e in examples);h=max(1,max(len(e[2]) for e in examples));k=max(1,max(len(e[3]) for e in examples))
    n=len(examples);rows=np.zeros((n,r,WIDTH),np.float32);owner=np.zeros((n,r),np.int16)
    hand=np.full((n,h),-1,np.int16);enemy=np.full((n,k),-1,np.int16)
    for i,(xs,groups,hs,es) in enumerate(examples):
        rows[i,:len(xs)]=xs;owner[i,:len(xs)]=groups;hand[i,:len(hs)]=hs;enemy[i,:len(es)]=es
    return rows,owner,hand,enemy

"""R reads frozen CombatValue entities and explicit public action facts."""
from collections import Counter
from time import perf_counter_ns

from functools import lru_cache
import re
from zlib import crc32
import torch
from torch import nn

from shared_paths import FORMAT
from pipeline import MenuRows, p

@lru_cache(maxsize=8192)
def token(name):
    return 1+crc32(name.encode())%8191
ZONES=("hand","bag","top","bottom","discard")
PREVIEWS=11
DEFAULT_DRAW={"ShrugItOff":(1,1),"Skim":(3,4),"BattleTrance":(3,4),
              "PommelStrike":(1,2),"Offering":(3,5),"FlashOfSteel":(1,1),"Finesse":(1,1)}
SCALING=(4,20,20,20,20,1,20,50,10,30,5)
# Public card draw requests describe a card's draw instruction. Extra draws, overrides
# and interrupted callbacks are represented by observed powers and validity bits.
KNOWN_NO_DRAW={"StrikeIronclad","DefendIronclad","Bash","Anger","Inflame"}
PLAIN_POWERS={"Strength","Dexterity","Weak","Frail","Vulnerable","NoDraw"}
PLAIN_RELICS={"BurningBlood","LeadPaperweight","LostCoffer","ScrollBoxes","FishingRod",
              "PhialHolster","Anchor","Vajra","OddlySmoothStone"}
ACTION_NUM=2*PREVIEWS+2*5+20
FEATURE_DIM=40*(4+len(ZONES))+16*4+ACTION_NUM


def pair(xx, scale):
    return (0.,0.) if xx is None else (float(xx)/scale,1.)


def choice_cards(board,a):
    choice=board["choice"]
    if choice is None: return []
    action=a["binding"]["action"]
    if m:=re.fullmatch(r"CombatResolveChoice \{ option: Some\((\d+)\) \}",action):
        i=int(m[1])
        assert i<len(choice["options"])
        opts=choice["options"][i:i+1]
    elif m:=re.fullmatch(r"CombatResolveChoiceTakeFirst \{ count: (\d+) \}",action):
        n=int(m[1])
        assert n<=len(choice["options"])
        opts=choice["options"][:n]
    else:
        opts=[]
    return [row[2] for row in opts if row[2] is not None]


def facts(board, a):
    hand,potion,target=a["hand_slot"],a["potion_slot"],a["target"]
    card=board["hand"][hand] if hand is not None else None
    if card is not None: assert card["kind"]==a["binding"]["card"]
    if target is not None: assert 0<=target<len(board["enemies"])
    mechanism=a["event"]
    kind=a["binding"]["kind"]
    if potion is not None: assert 0<=potion<len(board["potions"])
    potion_type=board["potions"][potion] if potion is not None else ""
    pv=a["preview"]
    assert len(pv)==PREVIEWS
    fixed=card is not None and card["replay"]==0 and not card["enchantments"] and card["affliction"]=="None"
    name=card["kind"] if card is not None else potion_type or kind
    request=None
    if fixed and name in DEFAULT_DRAW:
        request=DEFAULT_DRAW[name][int(card["level"]>0)]
    elif fixed and name in KNOWN_NO_DRAW:
        request=0
    powers=dict(board["powers"])
    paid=(None if card is None or card["cost"]<0 else card["cost"])
    if pv[0] is not None: assert paid==pv[0]
    if potion is not None: paid=0
    payment_energy=None if paid is None else max(0,board["energy"]-paid)
    block=pv[2]
    if (block is None and fixed and name=="ShrugItOff" and set(powers)<=PLAIN_POWERS
            and {k for k,_ in board["relics"]}<=PLAIN_RELICS):
        block=max(0,card["block"]+powers.get("Dexterity",0))
        if powers.get("Frail",0)>0: block=block*3//4
    counts={k:len(board[k]) for k in ("hand","discard","top","bottom")}
    counts["bag"]=sum(n for _,n in board["bag"])
    nums=[z for v,s in zip(pv,SCALING,strict=True) for z in pair(v,s)]
    for v,s in ((paid,5),(payment_energy,5),(request,6),(block,24),
                (0 if request is not None and powers.get("NoDraw",0)>0 else None,6)):
        nums.extend(pair(v,s))
    nums.extend([board["hp"]/80, board["max_hp"]/100, board["energy"]/6, board["block"]/30,
                 board["round"]/12,board["turn"]/20,board["stars"]/5, float(board["choice"] is not None),
                 float(hand is not None),float(potion is not None),float(target is not None),
                 float(mechanism is not None),float(powers.get("NoDraw",0)>0),
                 (card["damage"] if card else 0)/25,(card["block"] if card else 0)/25,
                 *(counts[z]/18 for z in ZONES)])
    assert len(nums)==ACTION_NUM
    action=a["binding"]["action"]
    choice=board["choice"]
    if choice is not None and action.startswith("CombatResolveChoice"):
        picked="|".join(c["kind"] for c in choice_cards(board,a))
        name=choice["kind"]+"|"+action+"|"+picked
    ids=[token("action:"+action.split(" {")[0]), token(name),
         token("barrier:"+str(mechanism)), token("R-phase:"+board["phase"])]
    return ids,nums,dict(name=name,paid=paid,payment_energy=payment_energy,draw_request=request,
                         known_block=block,mechanism=mechanism,target=target)


def frozen(backbone):
    backbone.eval()
    for param in backbone.parameters(): param.requires_grad_(False)
    return backbone


def architecture():
    head=nn.Sequential(nn.Linear(FEATURE_DIM,48),nn.LayerNorm(48),nn.SiLU(),nn.Linear(48,1))
    nn.init.zeros_(head[-1].weight)
    nn.init.zeros_(head[-1].bias)
    return head


class Encoder:
    """An entire legal menu reads one frozen public encoding."""
    def __init__(self, backbone):
        self.shared=frozen(backbone)
        self.rows=MenuRows()
        self.clock=Counter()

    @torch.no_grad()
    def features(self, context, deck, indices):
        start=perf_counter_ns()
        board=context["board"]
        by={a["native"]:a for a in context["actions"]}
        actions=[by[i] for i in indices]
        if len(self.rows.table)>50000: self.rows=MenuRows()
        rows=self.rows
        deck_key=p.orjson.dumps(deck)
        try:
            deck_ids=[rows.card(c) for c in deck]
            flat=rows.encode(board,deck_ids,deck_key)
        finally:
            rows.menu_ids.clear()
        table=rows.materialize()
        r=table[torch.as_tensor(flat,dtype=torch.long)]
        self.clock["public_encode_ns"]+=perf_counter_ns()-start
        start=perf_counter_ns()
        g=r[:,0].long()
        shared=self.shared
        x=shared.encode(torch.cat((shared.ids(r[:,1:4].long()).flatten(-2),r[:,4:]),-1))
        groups=len(board["enemies"])+1
        def sum_rows(z):
            return z.new_zeros((groups,z.shape[-1])).index_add_(0,g,z)
        m=sum_rows(x)/5
        local=torch.cat((x,m[g]),-1)
        p_local=shared.player(local)
        e_local=shared.enemy(local)
        pctx=sum_rows(p_local)[0]/5
        ectx=sum_rows(e_local)[1:]/2
        # Enemy slots only count when represented by their real public row.
        eall=shared.read(torch.cat((ectx,ectx.sum(0).expand_as(ectx)/3,pctx.expand_as(ectx)),-1))
        battlefield=eall.sum(0)
        means=[]
        for zone in ZONES:
            mask=(g==0)&(r[:,1].long()==token(zone))
            means.append(p_local[mask].sum(0)/mask.sum().clamp_min(1))
        heads=[]
        for a in actions:
            ids,nums,_=facts(board,a)
            if a["hand_slot"] is not None:
                action_row=p_local[1+len(deck)+a["hand_slot"]]
            elif a["potion_slot"] is not None:
                i=a["potion_slot"]
                mask=(g==0)&(r[:,1].long()==token("potion"))
                action_row=p_local[mask][i]
            else:
                choice=choice_cards(board,a)
                action_row=torch.zeros_like(pctx)
                if choice:
                    io=[]
                    try:
                        for card in choice:
                            kind,description,mechanics=rows.cards[rows.card(card)]
                            io.append(rows.entity(0,"hand",kind,description,(*mechanics,-1.,0.)))
                    finally:
                        rows.menu_ids.clear()
                    q=rows.materialize()[torch.tensor(io)]
                    raw=shared.encode(torch.cat((shared.ids(q[:,1:4].long()).flatten(-2),q[:,4:]),-1))
                    action_row=shared.player(torch.cat((raw,m[0].expand_as(raw)),-1)).mean(0)
            target=a["target"]
            target_row=eall[target] if target is not None else torch.zeros_like(pctx)
            names=shared.ids(torch.tensor(ids,dtype=torch.long)).flatten()
            heads.append(torch.cat((pctx,battlefield,target_row,action_row,*means,names,torch.tensor(nums,dtype=torch.float32))))
        features=torch.stack(heads)
        assert features.shape==(len(actions),FEATURE_DIM)
        self.clock["shared_and_action_ns"]+=perf_counter_ns()-start
        self.clock["states"]+=1
        self.clock["candidates"]+=len(actions)
        return features


class Judge:
    def __init__(self,head,threshold,*,admit=True):
        self.head=head.eval()
        self.threshold=threshold
        self.admit=admit
        self.encoder=None

    @torch.inference_mode()
    def __call__(self,context,deck,index,values,backbone):
        if self.encoder is None: self.encoder=Encoder(backbone)
        start=perf_counter_ns()
        feature=self.encoder.features(context,deck,[context["actor"]])
        before=perf_counter_ns()
        r=float(context["board"]["hp"]-self.head(feature)[0,0]*8)
        end=perf_counter_ns()
        gap=values[index]-r
        accept=self.admit and gap>self.threshold
        return index+(len(values) if accept else 0),dict(f=r,d=values[index],gap=gap,released=accept,
                    options=len(values),cost_ns=end-start,head_ns=end-before,native=context["actor"])

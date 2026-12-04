"""Capacity-matched residuals and one shared encoder for training and serving."""

from collections import Counter
from dataclasses import dataclass
from math import copysign, log1p

import numpy as np
import torch
from torch import nn

from fv_runtime import p

Inventory=p.wire.panel.Inventory
card_table=p.wire.panel.card_table
token=p.wire.panel.value.token

CARDS=4
ACTIONS=8
CARD_WIDTH=25
ACTION_WIDTH=27
ENEMY_WIDTH=24
CONTEXT_WIDTH=22


def scale(value,by):
    value=float(value)/by
    return value if abs(value)<=4 else copysign(4+log1p(abs(value)-4),value)


def signature(value):
    return token(repr(value)) if value else 0


def details(card):
    return (card['card_type'],card['target'],card['tags'],card['affliction'],card['keywords'],
            tuple(map(tuple,card['enchantments'])),tuple(map(tuple,card['variables'])),tuple(map(tuple,card['cost_modifiers'])))


def card_row(group):
    card=group['card']
    cost=group.get('cost')
    legal=group.get('legal')
    prob=group.get('prob')
    return [token(card['kind']),signature((card['card_type'],card['target'])),signature(details(card)),
            scale(card['level'],2),scale(card['cost'],4),scale(card['base_cost'],4),scale(card['damage'],20),
            scale(card['block'],20),scale(card['replay'],4),scale(len(card['cost_modifiers']),4),
            scale(len(card['variables']),4),scale(len(card['enchantments']),4),scale(group.get('retained',0),6),
            scale(group.get('top',0),5),scale(group.get('bottom',0),5),scale(group.get('middle',0),8),
            scale(group.get('discard',0),8),scale(group.get('exhaust',0),5),prob if prob is not None else 0,
            float(prob is not None),scale(cost or 0,4),float(cost is not None),scale(legal or 0,4),
            float(legal is not None),scale(len(group['actions']),4)]


def raw_groups(board):
    groups={}
    for zone,source in [('top','top'),('hand','retained'),('bag','middle'),('bottom','bottom'),
                        ('discard','discard'),('exhaust','exhaust')]:
        pairs=board[zone] if zone=='bag' else [(c,1) for c in board[zone]]
        for c,n in pairs:
            key=(c['kind'],c['level'],c['cost'],details(c),c['damage'],c['block'])
            g=groups.setdefault(key,dict(card=c,slot=len(groups),status='raw',cost=c['cost'],actions=[]))
            g[source]=g.get(source,0)+n
    rank=lambda g: (-(g.get('top',0)+g.get('retained',0)),
        -max(g['card']['damage'],g['card']['block']),-sum(g.get(k,0) for k in ('middle','discard','bottom')),
        g['card']['kind'],g['slot'])
    selected=sorted(groups.values(),key=rank)[:CARDS]
    live=[i for i,e in enumerate(board['enemies']) if e['hp']>0]
    for g in selected:
        targeted=g['card']['target'] in ('Enemy','AnyEnemy')
        g['actions']=[dict(target=i,raw=True) for i in live] if targeted else [dict(target=None,raw=True)]
    return selected


def context_row(board,packet):
    starting=packet.get('setup') if packet else None
    hp,block,energy,stars,max_hp=starting['player'] if starting else [board[k] for k in ('hp','block','energy','stars','max_hp')]
    preparation=[hp-board['hp'],block-board['block'],energy-board['energy']] if starting else [board['hp'],board['block'],board['energy']]
    group_count=packet.get('available_types',0) if packet else 0
    hand=starting['hand'] if starting else len(board['hand'])
    return [float(packet is not None),float(starting is not None),float(packet is not None and 'draw' in packet),
            scale(hp,80),scale(block,24),scale(energy,4),scale(stars,4),scale(max_hp,80),
            scale(preparation[0],24),scale(preparation[1],24),scale(preparation[2],4),scale(hand,8),
            scale(len(board['enemies']),5),scale(group_count,20),scale(len(board['relics']),10),
            scale(sum(n for _,n in board['bag']),20),scale(len(board['discard']),20),scale(len(board['exhaust']),20),
            scale(len(board['top']),5),scale(len(board['bottom']),5),scale(len(board['powers']),8),scale(board['round'],8)]


def branch_row(board,group,action):
    raw=action.get('raw',False)
    effect=action.get('effect')
    if raw:
        p=[board[k] for k in ('hp','block','energy','stars','max_hp')]
        powers=board['powers'];zones=();orders=();spawned=()
        movement=Counter({z:len(board[z]) for z in ('hand','play','discard','exhaust','top','bottom')})
        movement['bag']=sum(n for _,n in board['bag'])
        tag='raw_relation'
    elif effect:
        p=effect['player'];powers=effect['power'];zones=effect['zones'];orders=effect['order'];spawned=effect['spawned']
        movement=Counter()
        for z,_,delta in zones:movement[z]+=delta
        tag=effect['ended'] or 'mechanism'
    else:
        p=[0]*5;powers=();zones=();orders=();spawned=();movement=Counter()
        tag=action.get('missing') or 'unresolved'
    zone_signature=[(z,c['kind'],c['level'],n) for z,c,n in zones]
    ordering=[(z,[(c['kind'],c['level']) for c in cards]) for z,cards in orders]
    return [token(tag),signature(tuple(sorted(map(tuple,powers)))),signature((zone_signature,ordering)) if zones or orders else 0,
            float(raw),float(effect is not None),float(action.get('target') is not None),float(group['legal'] is not None) if 'legal' in group else 0,
            scale(group.get('cost') or 0,4),scale(p[0],20),scale(p[1],20),scale(p[2],4),scale(p[3],4),scale(p[4],20),
            scale(len(powers),4),scale(sum(n for _,n in powers),8),scale(len(zones),8),scale(len(orders),2),
            scale(len(spawned),3),scale(sum(e['hp'] for e in spawned),40),
            *[scale(movement[z],8) for z in ('hand','play','discard','exhaust','top','bottom','bag')],
            scale(sum(abs(n) for _,_,n in zones),8)]


def opponent_row(enemy,original,effect,chosen):
    hp,block=enemy['hp'],enemy['block']
    amount,hits=enemy['attack'] or (0,0)
    previous=original or enemy
    d=effect or {}
    powers=d.get('powers',[])
    return [token(enemy['kind']),signature(tuple(sorted(map(tuple,powers if effect else enemy['powers'])))),
            signature((enemy['intent'],enemy['visible_intents'],enemy['previous_intent'])),
            scale(hp,40),scale(block,20),scale(enemy['max_hp'],40),scale(amount,20),scale(hits,4),
            scale(previous['hp'],40),scale(previous['block'],20),float(hp>0),float(chosen),float(original is not None),
            float(effect is not None),scale(d.get('hp',0),20),scale(d.get('block',0),20),scale(d.get('remaining_hp',0),40),
            float(d.get('alive',False)),float(d.get('alive_change',0)),float(d.get('removed',False)),
            scale(len(powers),4),scale(sum(n for _,n in powers),8),scale(len(enemy['powers']),8),
            scale(sum(v for _,v in enemy['powers']),16)]


@dataclass
class Context:
    cards: np.ndarray
    actions: np.ndarray
    enemy: np.ndarray
    groups: np.ndarray
    origins: np.ndarray
    globals: np.ndarray


def encode_context(board,packet=None):
    original=board['enemies']
    prepared=packet.get('setup') if packet else None
    groups=packet['groups'] if packet and packet['groups'] else raw_groups(board)
    if prepared is not None:
        enemies=prepared['enemies'];ids=prepared['enemy_origins']
        assert len(ids)==len(enemies) and all(o is None or 0<=o<len(original) for o in ids)
    else:
        enemies=original;ids=list(range(len(original)))
    cards=np.zeros((CARDS,CARD_WIDTH),np.float32)
    actions=np.zeros((ACTIONS,ACTION_WIDTH),np.float32)
    links=np.zeros(ACTIONS,np.int64)
    relations=np.zeros((ACTIONS,max(1,len(enemies)),ENEMY_WIDTH),np.float32)
    origins=np.asarray([0 if idx is None else idx+1 for idx in ids] or [0],np.int64)
    events=[]
    for i,g in enumerate(groups):
        cards[i]=card_row(g)
    for target_rank in range(ACTIONS):
        for i,g in enumerate(groups):
            if len(g['actions'])>target_rank:
                events.append((i,g['actions'][target_rank]))
    for k,(i,act) in enumerate(events[:ACTIONS]):
        g=groups[i]
        links[k]=i
        actions[k]=branch_row(board,g,act)
        effect=act.get('effect')
        changes={r['slot']:r for r in effect['enemies']} if effect else {}
        for slot,enemy in enumerate(enemies):
            orig=original[ids[slot]] if ids[slot] is not None else None
            relations[k,slot]=opponent_row(enemy,orig,changes.get(slot),act['target']==slot)
    return Context(cards,actions,relations,links,origins,np.asarray(context_row(board,packet),np.float32))


def collate_context(rows):
    max_foes=max(r.enemy.shape[1] for r in rows)
    enemy=np.zeros((len(rows),ACTIONS,max_foes,ENEMY_WIDTH),np.float32)
    origins=np.zeros((len(rows),max_foes),np.int64)
    for i,r in enumerate(rows):
        enemy[i,:,:r.enemy.shape[1]]=r.enemy
        origins[i,:len(r.origins)]=r.origins
    return (np.stack([r.cards for r in rows]),np.stack([r.actions for r in rows]),enemy,
            np.stack([r.groups for r in rows]),origins,np.stack([r.globals for r in rows]))


def residual_state_rows(board,deck,inventory):
    cards=list(deck);size=len(deck)
    packed=dict(board)
    for zone in ('hand','play','discard','exhaust','top','bottom'):
        packed[zone]=list(range(len(cards),len(cards)+len(board[zone])))
        cards.extend(board[zone])
    packed['bag']=[]
    for card,n in board['bag']:
        packed['bag'].append((len(cards),n));cards.append(card)
    return inventory.board(packed,list(range(size)),card_table(cards))


def mlp(n,out=32):
    return nn.Sequential(nn.Linear(n,out),nn.SiLU(),nn.Linear(out,out),nn.SiLU())


def merge(z,mask,dim):
    weight=mask.unsqueeze(-1)
    mean=(z*weight).sum(dim)/weight.sum(dim).clamp_min(1)
    peak=z.masked_fill(~weight,-1e4).amax(dim)
    peak=torch.where(mask.any(dim).unsqueeze(-1),peak,torch.zeros_like(peak))
    return torch.cat((mean,peak),dim=-1)


class Residual(nn.Module):
    """Pool visible entities. Let each action read all its linked enemy effects as one event."""

    def __init__(self,width=32):
        super().__init__()
        self.width=width
        self.ids=nn.Embedding(8192,8,padding_idx=0)
        self.entities=mlp(24+12,width)
        self.base=mlp(2*width,width)
        self.card=mlp(24+CARD_WIDTH-3,width)
        self.action=mlp(24+ACTION_WIDTH-3+2*width,width)
        self.enemy=mlp(24+ENEMY_WIDTH-3+2*width,width)
        self.joint=mlp(4*width,width)
        self.read=mlp(3*width,width)
        self.head=nn.Sequential(nn.Linear(6*width+CONTEXT_WIDTH,48),nn.LayerNorm(48),nn.SiLU(),nn.Linear(48,1))
        nn.init.zeros_(self.head[-1].weight)
        nn.init.zeros_(self.head[-1].bias)

    def embed(self, rows):
        return torch.cat((self.ids(rows[...,:3].long()).flatten(-2),rows[...,3:]),dim=-1)

    def forward(self,table,indices,group_count,cards,actions,relations,links,origins,context):
        width=self.width
        rows=table[indices.long()]
        entities=self.entities(self.embed(rows[...,1:]))
        mask=indices!=0
        ix=rows[...,0].long()
        size=(len(rows),group_count,width)
        pidx=ix.unsqueeze(-1).expand_as(entities)
        total=entities.new_zeros(size).scatter_add_(1,pidx,entities*mask.unsqueeze(-1))
        count=entities.new_zeros((len(rows),group_count)).scatter_add_(1,ix,mask.to(entities.dtype))
        mean=total/count.clamp_min(1).unsqueeze(-1)
        base=self.base(torch.cat((mean,total/8),dim=-1))
        player=base[:,0]
        foes=merge(base[:,1:],count[:,1:]>0,1)

        encoded_cards=self.card(self.embed(cards))
        linked=encoded_cards.gather(1,links.unsqueeze(-1).expand(-1,-1,width))
        action=self.action(torch.cat((self.embed(actions),linked,player[:,None,:].expand_as(linked)),-1))
        match=base.gather(1,origins.unsqueeze(-1).expand(-1,-1,width))
        match=match*(origins>0).unsqueeze(-1)
        effect=self.enemy(torch.cat((self.embed(relations),match[:,None,:,:].expand(-1,ACTIONS,-1,-1),
                                     action[:,:,None,:].expand(-1,-1,relations.size(2),-1)),-1))
        reading=merge(effect,relations[...,0]!=0,2)
        event=self.joint(torch.cat((action,linked,reading),-1))
        action_mask=actions[...,0]!=0
        # Pair each target effect with its card. AOE rows pool all affected opponents before this point.
        pooled=[]
        for card_index in range(CARDS):
            events=merge(event,action_mask & (links==card_index),1)
            pooled.append(self.read(torch.cat((encoded_cards[:,card_index],events),-1)))
        opportunities=merge(torch.stack(pooled,1),cards[...,0]!=0,1)
        global_actions=(event*action_mask.unsqueeze(-1)).sum(1)/action_mask.sum(1).clamp_min(1).unsqueeze(-1)
        return self.head(torch.cat((player,foes,opportunities,global_actions,context),-1)).squeeze(-1)*8

"""Pack original public entity rows, per-action bindings and static probability inputs."""
from collections import defaultdict

import torch

from draw_model import ProbabilityEncoder
from general_model import ALL_ZONES, DRAW_ZONES, bucket_size
from pipeline import MenuRows,digest,p
from shared_model import choice_cards,facts,token


def padded(items,dtype=torch.int32,fill=0):
    width=max(1,max(map(len,items),default=0))
    result=torch.full((len(items),width),fill,dtype=dtype)
    for i,x in enumerate(items):
        if len(x):result[i,:len(x)]=torch.as_tensor(x,dtype=dtype)
    return result


class PublicRows:
    def __init__(self):
        self.rows=MenuRows()
        self.ci=[]
        self.ri=[]
        self.c_keys={}
        self.r_keys={}
        self.enemies=[]
        self.resources=[]
        self.actions=[]
        self.groups=2

    def encode(self,board,deck):
        deck_key=p.orjson.dumps(deck)
        rows=self.rows
        try:
            deck_ids=[rows.card(c) for c in deck]
            return rows.encode(board,deck_ids,deck_key)
        finally:rows.menu_ids.clear()

    def add_c(self,board,deck):
        if board.get("terminal"):
            return -1
        key=digest((board,deck))
        if key not in self.c_keys:
            self.c_keys[key]=len(self.ci)
            self.ci.append(self.encode(board,deck))
            self.groups=max(self.groups,len(board["enemies"])+1)
        return self.c_keys[key]

    def add_r(self,context,deck,native):
        board=context["board"]
        key=digest((board,deck))
        if key not in self.r_keys:
            ordinary=self.encode(board,deck)
            self.r_keys[key]=len(self.ri)
            self.ri.append(ordinary)
            self.enemies.append(len(board["enemies"]))
            self.groups=max(self.groups,len(board["enemies"])+1)
            offset=1+len(deck)
            zones={}
            for zone in ALL_ZONES:
                num=bucket_size(board,zone)
                zones[zone]=list(range(offset,offset+num))
                offset+=num
            resource=zones["hand"]+[i for z in DRAW_ZONES for i in zones[z]]
            self.resources.append(resource)
        state=self.r_keys[key]
        candidates={a["native"]:a for a in context["actions"]}
        a=candidates[native]
        slots=self.ri[state]
        place=-1
        choice=[]
        if a["hand_slot"] is not None:
            place=1+len(deck)+a["hand_slot"]
        elif a["potion_slot"] is not None:
            options=[i for i,j in enumerate(slots) if self.rows.table[j][0]==0 and self.rows.table[j][1]==token("potion")]
            place=options[a["potion_slot"]]
        elif (opts:=choice_cards(board,a)):
            rows=self.rows
            try:
                for card in opts:
                    token_id=rows.card(card)
                    kind,description,mechanics=rows.cards[token_id]
                    choice.append(rows.entity(0,"hand",kind,description,(*mechanics,-1.,0.)))
            finally:rows.menu_ids.clear()
        ids,numbers,_=facts(board,a)
        item=(state,place,a["target"] if a["target"] is not None else -1,choice,ids,numbers)
        self.actions.append(item)
        return len(self.actions)-1

    def pack(self,weights,meta):
        mapstate,place,target,choice,ids,nums=zip(*self.actions,strict=True)
        return dict(table=torch.tensor(self.rows.table,dtype=torch.float32),ci=padded(self.ci),ri=padded(self.ri),
                    enemies=torch.tensor(self.enemies),resources=padded(self.resources,dtype=torch.long),
                    groups=self.groups,mapstate=torch.tensor(mapstate),place=torch.tensor(place),target=torch.tensor(target),
                    choice=padded(choice), action_ids=torch.tensor(ids),numbers=torch.tensor(nums,dtype=torch.float32),
                    weights=weights,meta=meta)

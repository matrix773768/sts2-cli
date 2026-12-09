"""Shared training/deployment tensor codec. Evidence never enters this module."""
from collections import Counter
from functools import lru_cache
from json import dumps
import math

import numpy as np
import torch

from semantics import RECORD_LIMIT, RESOURCE, make_records, resolve_record, strengths, token, words
from enemy_features import ENEMY_NUM, ENEMY_TOK, query

ENTITY_TOK=10
ENTITY_NUM=6+3+5+16
QUERY_CTX=7
RES_NUM=len(RESOURCE)
CATS=3
PUBLIC_FEATURES=("deck","relics","potions","potion_slots","max","gold","belt","region","act","ascension")


def slug(value):
    return dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"))


def payload(source):
    return {k:source[k] for k in PUBLIC_FEATURES}


def fingerprint(source):
    from hashlib import sha256
    return sha256(slug(dict(deck=sorted(slug(x) for x in source["deck"]),
         relics=sorted(map(tuple,source["relics"])),potions=sorted(zip(source["potion_slots"],source["potions"])),
         max_hp=source["max"],belt=source["belt"])).encode()).hexdigest()


@lru_cache(maxsize=16000)
def entity(group,name,serial,counter,slot):
    import json
    basic=json.loads(serial)
    tags=[token(f"entity/{group}/{name}")]
    for field in ("card_type","target","cost_modifiers","enchantments","variables","affliction","keywords","tags"):
        if field in basic:
            tags.append(token(f"{field}/{slug(basic[field])}"))
    nums=[basic.get(k,0)/d for k,d in zip(("level","cost","base_cost","damage","block","replay"),
                                         (2,3,3,12,12,2))]
    nums.extend([counter is not None,(counter or 0)/10,(slot or 0)/4])
    variables=[float(v) for k,v in basic.get("variables",[]) if isinstance(v,(int,float)) and math.isfinite(v)]
    nums.extend([len(variables)/4,sum(variables)/40,min(variables,default=0)/20,max(variables,default=0)/20,
                  len(basic.get("enchantments",[]))/3])
    bag,described=words(group,name)
    nums.extend(bag)
    mechanism,status,truncated=make_records(group,name,basic)
    records=[resolve_record(r) for r in mechanism]
    rec_t=np.zeros((RECORD_LIMIT,5),np.int32)
    rec_n=np.zeros((RECORD_LIMIT,5),np.float32)
    for i,(t,n) in enumerate(records):
        rec_t[i]=t
        rec_n[i]=n
    total=strengths(mechanism)
    # Native attack/block fields carry the measured base template.
    total["damage"]=max(total["damage"],basic.get("damage",0))
    total["block"]=max(total["block"],basic.get("block",0))
    res=np.array([total[k]/(10 if k in ("damage","block","heal") else 2) for k in RESOURCE],np.float32)
    count=dict(status=status,description=described,truncated=truncated,records=len(records))
    return np.asarray(tags+[0]*(ENTITY_TOK-len(tags)),np.int32),np.asarray(nums,np.float32),rec_t,rec_n,res,count


class Codec:
    def __init__(self):
        self.lookup={}
        self.entities=[]
        self.builds=[]
        self.contexts=[]
        self.queries=[]
        self.coverage=Counter()
        self.add_entity(0,"!padding","{}",None,None)

    def add_entity(self,group,name,serial,counter,slot):
        key=group,name,serial,counter,slot
        if key not in self.lookup:
            value=entity(*key)
            self.lookup[key]=len(self.entities)
            self.entities.append((group,*value[:-1]))
        return self.lookup[key]

    def add_build(self,source):
        s=payload(source)
        entries=[(0,c["kind"],slug(c),None,None) for c in s["deck"]]
        entries.extend((1,k,"{}",v,None) for k,v in s["relics"])
        entries.extend((2,k,"{}",None,i) for k,i in zip(s["potions"],s["potion_slots"],strict=True))
        idx=len(self.builds)
        self.builds.append([self.add_entity(*entry) for entry in entries])
        for a in entries:
            detail=entity(*a)[-1]
            self.coverage[(a[0],a[1],detail["status"],detail["description"],detail["truncated"])]+=1
        return idx

    def add_query(self,source,enc,mode,h,room,prior=None):
        s=payload(source)
        e_t,e_n,roster=prior or query(enc)
        context=[h/100,s["max"]/100,h/max(1,s["max"]),s["gold"]/250,s["belt"]/4,s["ascension"]/10,
                 float(s["region"]=="Underdocks")]
        tag=token(f"encounter/{enc}")
        self.queries.append((tag,e_t,e_n,roster,np.asarray(context,np.float32)))
        return len(self.queries)-1

    def build_arrays(self):
        group,tags,nums,rt,rn,res=zip(*self.entities,strict=True)
        widths=max(map(len,self.builds))
        ids=np.zeros((len(self.builds),widths),np.int32)
        for i,es in enumerate(self.builds):
            ids[i,:len(es)]=es
        return ids,np.asarray(group,np.int64),np.stack(tags),np.stack(nums),np.stack(rt),np.stack(rn),np.stack(res)

    def arrays(self,device="cpu"):
        enemies=max(len(q[1]) for q in self.queries)
        et=np.zeros((len(self.queries),enemies,ENEMY_TOK),np.int32)
        en=np.zeros((len(self.queries),enemies,ENEMY_NUM),np.float32)
        for i,(_,t,n,_,_) in enumerate(self.queries):
            et[i,:len(t)]=t
            en[i,:len(n)]=n
        qt,_,_,roster,ctx=zip(*self.queries,strict=True)
        data=[*self.build_arrays(),
              np.asarray(qt,np.int32),et,en,np.stack(roster),np.stack(ctx)]
        return Batch(tuple(torch.from_numpy(x).to(device) for x in data))


class BuildBatch:
    def __init__(self,arrays):
        self.ids,self.group,self.tags,self.nums,self.rt,self.rn,self.res=arrays

    def builds(self,ids):
        e=self.ids[ids].long()
        return (self.group[e],self.tags[e],self.nums[e],self.rt[e],self.rn[e],self.res[e],e!=0)


class Batch(BuildBatch):
    def __init__(self,arrays):
        super().__init__(arrays[:7])
        self.qt,self.et,self.en,self.roster,self.ctx=arrays[7:]

    def queries(self,ids):
        return self.qt[ids],self.et[ids],self.en[ids],self.roster[ids],self.ctx[ids]

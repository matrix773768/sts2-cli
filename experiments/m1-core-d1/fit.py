"""Mechanistic deck multiset encoder. No realized board or identifiers from a rollout."""
import math
import sys
import time
from collections import Counter
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from data import E, ENCS, RULES, read, save, gzip, json

torch.set_num_threads(1)
SUPPORT=np.arange(-96,96)
TOKENS=sorted((key,u) for key in RULES for u in (0,1))
TOKEN_INDEX={token:i for i,token in enumerate(TOKENS)}
OPS=sorted({o["Op"] for r in RULES.values() for o in r["operations"]})
VARS=sorted({v for r in RULES.values() for v in r["OrderedVarNames"]})
ENCOUNTERS=[e for _,es in ENCS for e in es]

def card_features(key,u):
    rule=RULES[key];p="Upgraded" if u else "Base"
    scalar=[rule.get(p+k,0) or 0 for k in ("Cost","Damage","Block","Hits","Magic")]
    variables=dict(zip(rule["OrderedVarNames"],rule[p+"VarValues"]))
    values=np.array(scalar+[variables.get(v,0) for v in VARS])
    ops=Counter(o["Op"] for o in rule["operations"])
    return [u]+list(np.sign(values)*np.log1p(abs(values)))+[ops[k] for k in OPS]+[
        rule["Type"]==k for k in ("Attack","Skill","Power")]+[rule["Target"]=="Self"]
FEATURES=torch.tensor(np.array([card_features(*t) for t in TOKENS]),dtype=torch.float32)

def encode(roots):
    deck=np.zeros((len(roots),len(TOKENS)),np.float32);context=[]
    for i,r in enumerate(roots):
        s=r["spec"];e=s["encounter"];cards=s["deck"]
        for c in cards:deck[i,TOKEN_INDEX[c["id"],c["upgrade"]]]+=1/len(cards)
        context.append([s["hp"]/80,s["max_hp"]/80,s["hp"]/s["max_hp"],len(cards)/20,s["act"]/3,
                        e.endswith("ELITE"),e.endswith("BOSS")]+[e==k for k in ENCOUNTERS])
    return torch.from_numpy(deck),torch.tensor(context,dtype=torch.float32)

def labels(tag):
    ix=[]; y=[]; cost=[]
    with gzip.open(E/(tag+".jsonl.gz"),"rt") as f:
        for line in f:
            r=json.loads(line)
            if r["status"] not in ("Victory","Defeat"):continue
            loss=r["opening"]-r["end"]
            ix.append(r["root"]);cost.append(r["seconds"])
            y.append(0 if r["status"]=="Defeat" else int(np.clip(loss,-96,95))+97)
    return torch.tensor(ix),torch.tensor(y),np.array(cost)

class Distribution(nn.Module):
    def __init__(self):
        super().__init__()
        self.card=nn.Sequential(nn.Linear(FEATURES.shape[1],48),nn.ReLU(),nn.Linear(48,48),nn.ReLU())
        self.body=nn.Sequential(nn.Linear(48+7+len(ENCOUNTERS),96),nn.ReLU(),nn.Linear(96,64),nn.ReLU())
        self.out=nn.Linear(64,2+len(SUPPORT)-1)
    def forward(self,deck,context):
        z=self.out(self.body(torch.cat((deck@self.card(FEATURES),context),1)))
        survival=z[:,1:].masked_fill(torch.arange(-96,96)>=torch.round(context[:,:1]*80),-1e5)
        return torch.cat((F.logsigmoid(z[:,:1]),F.logsigmoid(-z[:,:1])+F.log_softmax(survival,1)),1)

class Point(nn.Module):
    def __init__(self):
        super().__init__()
        self.linear=nn.Linear(FEATURES.shape[1]+7+len(ENCOUNTERS),2)
    def forward(self,deck,context):
        return self.linear(torch.cat((deck@FEATURES,context),1))

def fit(tag,seed,roots,dev,epochs,point=False,limit=None,budget=None):
    start=time.perf_counter();torch.manual_seed(seed)
    model=Point() if point else Distribution()
    opt=torch.optim.Adam(model.parameters(),lr=.002)
    d,c=encode(roots);ix,y,cost=labels(tag)
    if limit is not None:
        end=np.searchsorted(np.cumsum(cost),limit)
        ix,y=ix[:end],y[:end]
    validation=encode(dev)
    vi,vy,_=labels("dev" if tag!="pilot" else "pilot")
    curve=[]
    for ep in range(epochs):
        ids=torch.randperm(len(y))
        if budget and budget>len(ids):
            ids=ids.repeat(math.ceil(budget/len(ids)))[:budget]
        for j in ids.split(256):
            z=model(d[ix[j]],c[ix[j]])
            if point:
                alive=y[j]>0
                loss=F.binary_cross_entropy_with_logits(z[:,0],(~alive).float())+(((z[:,1]-(y[j]-97)/40)**2)*alive).mean()
            else:loss=F.nll_loss(z,y[j])
            opt.zero_grad();loss.backward();opt.step()
        with torch.no_grad():
            z=model(*validation)[vi]
            score=F.binary_cross_entropy_with_logits(z[:,0],(vy==0).float()) if point else F.nll_loss(z,vy)
        curve.append(float(score))
    key=f"{tag}-{seed}"+("-point" if point else "")+("-cost" if limit is not None else "")
    torch.save(model.state_dict(),E/(key+".pt"))
    save(key+"-fit.json",dict(seconds=time.perf_counter()-start,dev=curve,used=len(y),epochs=epochs))
    return model

def main(mode):
    if mode=="pilot":
        roots=read(E/"pilot-roots.gz");fit("pilot",11,roots,roots,2);return
    p=read(E/"freeze.json");dev=read(E/"dev-roots.gz");roots=read(E/"train-roots.gz")
    tags=["broad","mixed","repeated"]
    costs={t:labels(t)[2].sum() for t in tags}
    for t in tags:
        for seed in p["fit_seeds"]:fit(t,seed,roots,dev,p["epochs"])
        fit(t,11,roots,dev,p["epochs"],point=True)
        fit(t,11,roots,dev,p["epochs"],limit=min(costs.values()),budget=p["n"])
if __name__=="__main__":main(sys.argv[1])

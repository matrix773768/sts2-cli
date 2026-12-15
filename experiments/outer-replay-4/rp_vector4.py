"""Frozen public-facing current-strength estimators. No search or trajectory metadata."""
from hashlib import sha256
from collections import Counter
from math import sqrt
import json
import numpy as np
from rp_features3 import digest

ENEMIES=("AEONGLASS_BOSS","TEST_SUBJECT_BOSS","QUEEN_BOSS")
DIM=640
NAMES=("mean","resources","ridge","combined_ridge","small","full")


def encode(x,enemy):
    assert enemy in ENEMIES
    tail=float(x["tail"])
    r=[x["hp"]/100,x["cap"]/100,x["hp"]/x["cap"],len(x["potions"])/2,tail,float(x["fairy"])]
    boss=[float(enemy==k) for k in ENEMIES]
    rv=r+boss+[q*a for q in boss for a in r]
    bag=np.zeros(DIM)
    def feature(key,amount):
        raw=sha256(json.dumps(key,sort_keys=True,separators=(",",":")).encode()).digest()
        bag[int.from_bytes(raw[:4],"little")%DIM]+=amount*(1 if raw[4]%2 else -1)
    for c in x["cards"]:
        feature(("card",c["kind"]),.6)
        feature(("typed",c["kind"],c["level"],c["cost"],c["enchantments"]),.4)
        feature(("actual",c),.25)
        feature(("role",c["card_type"],c["cost"],c["level"]),.16)
        for effect in c["enchantments"]:
            feature(("enchant",effect),.6)
    for name,n,active in x["counters"]:
        feature(("relic",name),.7)
        feature(("counter",name,n,active),.3)
    for item in x["potions"]:
        feature(("slot",item),.65)
    for e in x["tinker_history"]:
        feature(("event",e),.75)
    bag[-1]+=len(x["cards"])/25
    return np.asarray(rv),bag


def vector(t):
    return encode(t["public"],t["marks"][0]["enemy"])


def neural(net,r,bag):
    x=np.tanh(r@net[0]+net[1])
    if len(net)==8:
        token=np.tanh(bag@net[6]+net[7])
        x=np.concatenate((x,token,x*token),axis=-1)
    x=np.tanh(x@net[2]+net[3])
    return 1/(1+np.exp(-np.clip(x@net[4]+net[5],-40.,40.)))


class Estimator:
    def __init__(self,model):
        self.ridge=[np.asarray(v) for v in model["ridge"]]
        self.nets={k:[[np.asarray(item) for item in m] for m in group] for k,group in model["nets"].items()}

    def forward(self,r,bag,method="full"):
        mu,scale,intercept,beta=self.ridge
        ridge=np.clip((r-mu)/scale@beta+intercept,0.,1.)
        pred=np.stack([neural(net,r,bag) for net in self.nets[method]])
        y=pred.mean(axis=0)
        # Same shrinkage to the resource baseline in both neural variants.
        central=.60*ridge+.40*y[...,0]
        return central,pred[...,0].std(axis=0),y

    def score(self,t):
        r,b=vector(t)
        score,sd,aux=self.forward(r,b)
        return dict(z1=float(score),sd=float(sd),aux=aux.tolist())

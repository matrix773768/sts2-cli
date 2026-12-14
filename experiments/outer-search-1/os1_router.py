"""Choose only among continuations that still share the observed policy prefix."""
from os1_policy import act,cards,prefer,fingerprint
from collections import Counter


def proposals(req,library,live):
    if req["decision"]["kind"]!="card" or not live:
        return []
    cs=cards(req)
    if cs is None:
        return []
    base=req["decision"]["base"]
    batch=[]
    for key in sorted(live):
        action=prefer(req,library[key],cs)
        if action!=base:
            batch.append((key,action))
    return batch


def features(req,key,alt,values):
    ids,options=cards(req)
    s=req["public"]
    d=req["decision"]
    j=ids.index(d["base"])
    i=ids.index(alt)
    stage="early" if s["floor"]<8 else ("middle" if s["act"]==1 else "late")
    hp=s["hp"]/s["max"]
    deck=s["deck"]
    count=Counter(c["kind"] for c in deck)
    kinds=Counter(c["card_type"] for c in deck)
    ctx={"hp":(hp-.6)*2,"size":(len(deck)-20)/10,"attacks":(kinds["Attack"]/len(deck)-.55)*3,
         "powers":min(1.,kinds["Power"]/2),"gold":s["gold"]/230,"relics":len(s["relics"])/8}
    how="skip" if options[i][0]=="-" else "add" if options[j][0]=="-" else "swap"
    label="rule/"+key
    x={"one":1.,label:1.,stage:1.,how:1.,stage+"/"+how:1.,label+"/"+stage:.8,label+"/"+how:.6}
    for col,v in ctx.items():
        x[col]=v
        x[col+"/"+how]=v*.65
        x[label+"/"+col]=v*.45
    for z,sign in [(j,-1),(i,1)]:
        card,lv=options[z]
        kind="skip" if card=="-" else d["candidates"][z]["projection"]["deck"][-1]["card_type"]
        q=values.get(card,[0.,0.])[s["act"]-1]*40
        for k,v in (("card/"+card,1.4),("type/"+kind,1.),("upgrade",lv),
                    ("duplicate",min(2,count[card])),("score",max(-2,min(q,2)))):
            x[k]=x.get(k,0.)+sign*v
            x[stage+"/"+k]=x.get(stage+"/"+k,0.)+.7*sign*v
    return x


def evaluate(weights,x):
    return sum(weights.get(k,0.)*v for k,v in x.items())


class Router:
    def __init__(self,policy,gate=None):
        self.policy=policy
        self.gate=gate
        self.reset()

    def reset(self):
        self.live=set(self.policy["library"])
        self.committed=None
        self.at=None
        self.last=-1

    def decide(self,req):
        p=self.policy
        d=req["decision"]
        t=req["step"]
        if t<=self.last:
            self.reset()  # the independent transcript checker starts at the first step
        self.last=t
        base=d["base"]
        answer=base
        if self.committed is None:
            batch=proposals(req,p["library"],self.live)
            best=p["threshold"]
            for key,alt in batch:
                self.live.remove(key)
                val=evaluate(p["weights"],features(req,key,alt,p["values"]))
                if val>best:
                    best=val
                    self.committed=key
                    self.at=t
                    answer=alt
        else:
            answer=act(req,p["library"][self.committed])[0]
        if self.gate:
            g=self.gate
            if t<g["first"]:
                assert self.committed is None
            if t==g["first"]:
                assert self.at==t and answer==g["alt"] and fingerprint(req)==g["root"]
            if (t==g["first"])!=(g["arm"]=="first"):
                answer=base
        record=dict(step=t,kind=d["kind"],base=base,choice=answer,reason="router",
            act=req["public"]["act"],seconds=0.,continuation=self.committed,commit_step=self.at)
        if answer!=base:
            record["root"]=fingerprint(req)
        return answer,record

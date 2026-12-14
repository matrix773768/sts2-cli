"""Prospective choice among four behavior rules at the first public disagreement."""
from os1_policy import act,cards

MODES=("00","10","01","11")


def features(req,alternative,level):
    s=req['public']
    ids,options=cards(req)
    b=ids.index(req['decision']['base'])
    j=ids.index(alternative)
    before,after=options[b],options[j]
    f=s['floor']
    stage='early' if f<=7 else 'mid' if f<=15 else 'late'
    move="skip" if after[0]=="-" else "add" if before[0]=="-" else "swap"
    x={'intercept':4.,stage:1.,move:1.,stage+"/"+move:1.}
    if level>=1:
        for key,k in (("base",b),("alt",j)):
            name,lv=options[k]
            kind="skip" if name=="-" else req['decision']['candidates'][k]["projection"]["deck"][-1]["card_type"]
            x[key+"/"+name]=1.
            x[key+"/"+stage+"/"+name]=.6
            x[key+"/type/"+kind]=.75
            x[key+"/lv"]=float(lv)
    if level>=2:
        deck=s['deck']
        for c in deck:
            label="deck/"+c["kind"]
            x[label]=x.get(label,0.)+.25
            family="support/"+after[0]+"/"+c["kind"]
            x[family]=x.get(family,0.)+.18
        for name,_ in s["relics"]:
            x["relic/"+name]=.3
        for potion in s["potions"]:
            x["potion/"+str(potion)]=.3
        for k,v in dict(hp=s["hp"]/s["max"]-.65,cap=(s["max"]-80)/20,gold=s["gold"]/200,
            size=(len(deck)-20)/10,attacks=(sum(c["card_type"]=="Attack" for c in deck)-10)/5,
            duplicate=sum(c["kind"]==after[0] for c in deck),remaining=(30-f)/15,
            upgraded=sum(c["level"]>0 for c in deck)/5).items():
            x[k]=v
            x[k+"/"+move]=v*.6
    return x


def arm(scores,variant,threshold):
    scores=list(scores)
    if variant=="additive":
        diff=(scores[0]-scores[1]-scores[2]+scores[3])/4
        scores=[v-diff*k for v,k in zip(scores,[1,-1,-1,1])]
    scores[0]+=threshold
    choices=(0,3) if variant=="binary" else range(4)
    return max(choices,key=lambda i:scores[i])


def predict(m,p,alt):
    w=p["weights"]
    x=features(m,alt,p["level"])
    z=[sum(v*w[k][i] for k,v in x.items() if k in w) for i in range(4)]
    return MODES[arm(z,p["variant"],p["threshold"])]


class Branch:
    def __init__(self,p,gate=None):
        assert gate is None and p["method"]=="branch"
        self.policy=p
        self.reset()

    def reset(self):
        self.committed=None
        self.at=None
        self.last=-1

    def decide(self,req):
        d=req["decision"]
        t=req["step"]
        if t<=self.last:
            self.reset()
        self.last=t
        base=d["base"]
        if self.committed is not None and self.committed[1]=="0":
            choice=base
        else:
            choice=act(req,self.policy["rule"])[0]
        if self.committed is None and choice!=base:
            self.committed=predict(req,self.policy,choice)
            self.at=t
            if self.committed[0]=="0":
                choice=base
        item=dict(step=t,kind=d["kind"],base=base,choice=choice,reason="branch",act=req["public"]["act"],
            seconds=0.,continuation=self.committed,commit_step=self.at)
        if choice!=base:
            from os1_policy import fingerprint
            item["root"]=fingerprint(req)
        return choice,item

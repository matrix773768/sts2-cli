"""Features shared by the randomized-menu regressions and the native policy."""
from collections import Counter

KINDS=("card","route","rest","smith")

def nuisance(ctx,items,kind):
    a,f,l,h,m,g,p,r,deck,n,e=ctx
    x={"const":1.,"later":float(a==2),"level":l/10,"hp":h,"hp2":h*h,
       "gold":min(3,g/150),"max":(m-80)/10,"potion":p,"relic":r*.25,
       "cards":len(deck)/20,"up":sum(c[1] for c in deck)/4,"visits":n/6,"elite":e/2,
       "n":len(items)/4,"early":float(l<5),"danger":max(0.,.5-h)}
    for k,v in list(x.items()):
        x["2"+k]=(a-1)*v
        x["late/"+k]=v*(l-8)/8
    for k,v in Counter(t[0] for t in deck).items():
        x["owns/"+k]=v
    if kind=="card":
        for t in items:
            if t:
                x["offers/"+t[0]]=.5
    return x

def candidates(ctx,items,kind):
    a,f,l,h,m,g,p,r,deck,n,e=ctx
    owned=Counter(c[0] for c in deck)
    stage=1. if a==2 else -1.
    late=(l-8)/8
    tight=(h-.7)*2
    size=(len(deck)-12-f*.46)/6
    for item in items:
        if kind=="route":
            now,summary=item
            base={"now/"+now:1.}
            for k,v in summary.items():
                base["path/"+k]=.8*v
            x=dict(base)
            for key,v in base.items():
                x["act/"+key]=stage*v*.6
                x["hp/"+key]=tight*v*.8
                x["late/"+key]=late*v*.6
                if key.endswith("/Shop"):
                    x["cash/"+key]=min(1.5,g/200)*v
                if key.endswith("/Elite"):
                    x["potion/"+key]=p*v*.35
                    x["previous/"+key]=e*v*.35
            yield x
            continue
        if kind=="rest":
            if item<=0:
                yield {}
            else:
                yield {"rest":1.,"hp":tight*2,"act":stage*.6,"late":late,
                       "waste":max(0.,.28-item)*5,"critical":max(0.,.45-h)*4,
                       "boss":float(l>=13),"stock":p*.3,"up":sum(c[1] for c in deck)/5}
            continue
        if item is None:
            yield {}
            continue
        card=item if kind=="card" else item[0]
        name,up,typ,cost,attack,block=card
        x={"id/"+name:1.,"stage/"+name:.34*stage}
        base={"choose":1.,"type/"+typ:.65,"cost"+str(min(cost,3)):.45,
              "damage":max(0,attack)/16,"block":max(0,block)/12,
              "duplicate":.45*min(2,owned[name]),"upgraded":.55*min(up,1)}
        if kind=="smith":
            _,_,_,new_cost,atk,deff=item[1]
            base.update(energy=.85*(cost-new_cost),attackGain=(atk-attack)/6,
                        blockGain=(deff-block)/5,basic=float(name in ("StrikeIronclad","DefendIronclad")))
        for k,v in base.items():
            x[k]=v
            x["act/"+k]=v*stage*.52
            x["late/"+k]=v*late*.4
            x["hp/"+k]=v*tight*.35
            x["deck/"+k]=v*size*.45
        yield x

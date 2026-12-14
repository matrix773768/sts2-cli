"""Portable policy scored from the current public menu only."""


def vector(floor,act,name,level,source,duplicates,lives,kind):
    stage=("a" if floor<=7 else "b") if act==1 else "c"
    x={"id/"+name:1.,stage+"/"+name:.65,"type/"+kind:.65,"lv":.5*level,
       stage+"/type/"+kind:.5,"duplicate":.4*min(2,duplicates),"low/"+kind:.3*float(lives<.5)}
    if source:
        x["hold"]=1.
        x["hold/"+stage]=.5
        x["hold/"+kind]=.45
    return x


def vectors(m,choices):
    ids,opts=choices
    base=m["decision"]["base"]
    s=m["public"]
    deck=[c["kind"] for c in s["deck"]]
    r=[]
    for o,(k,lv) in zip(m['decision']['candidates'],opts,strict=True):
        kind='skip' if k=='-' else o['projection']['deck'][-1]['card_type']
        r.append(vector(s['floor'],s['act'],k,lv,o["id"]==base,deck.count(k),s["hp"]/s["max"],kind))
    return r


def decide(m,p,choices):
    ids,opts=choices
    b=ids.index(m["decision"]["base"])
    x=vectors(m,choices)
    w=p["coef"]
    pred=[sum(w.get(k,0.)*v for k,v in item.items()) for item in x]
    a=m["public"]["act"]-1
    scores=[]
    for j,(name,level) in enumerate(opts):
        q=p["values"].get(name,[0.,0.])[a]+level*.004
        scores.append(pred[j]+q*p["mix"]+(p["cost"] if j==b else 0.))
    if p.get("recommended_only"):
        candidates=[b]
        from os1_policy import prefer
        for branch in p["recommended_only"].values():
            candidates.append(ids.index(prefer(m,branch,choices)))
    else:
        candidates=range(len(opts))
    j=max(candidates,key=lambda i:(scores[i],i==b))
    return ids[j]

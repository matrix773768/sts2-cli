"""Compact public choices. No base action, option index, trajectory outcome or RNG in features."""
from collections import Counter
from functools import lru_cache

def face(c):
    return (c["kind"],c["level"],c["card_type"],c["cost"],c["damage"],c["block"])

def encode(m):
    s=m["public"]
    deck=s["deck"]
    k=m["decision"]["kind"]
    a=s["act"]
    h=s["hp"]/s["max"]
    p=s["pos"] or [0,0]
    ctx=[a,s["floor"],p[1],h,s["max"],s["gold"],len(s["potions"]),len(s["relics"]),
        [(c["kind"],int(c["level"]>0)) for c in deck],s["monster_visits"],s["elite_visits"]]
    opts=m["decision"]["candidates"]
    if k=="card":
        items=[]
        for o in opts:
            q=o["projection"]
            if not q:
                return
            if q["deck"]==deck and "None" in o["action"]:
                items.append(None)
            elif q["deck"][:-1]==deck and len(q["deck"])==len(deck)+1:
                items.append(face(q["deck"][-1]))
            else:
                return
        if len(items)<2 or items.count(None)!=1:
            return
    elif k=="smith":
        items=[]
        for o in opts:
            q=o["projection"]
            if o["action"]=="ConfirmDeckSelection":
                items.append(None)
            elif q and len(q["deck"])==len(deck):
                changes=[(c,d) for c,d in zip(deck,q["deck"]) if c!=d]
                if len(changes)!=1:
                    return
                c,d=changes[0]
                if d["level"]<=c["level"]:
                    return
                items.append([face(c),face(d)])
            else:
                return
    elif k=="rest":
        if s["hp"]==s["max"] or len(opts)!=2 or not all(o["projection"] for o in opts):
            return
        items=[(o["projection"]["hp"]-s["hp"])/s["max"] for o in opts]
        if sum(int(v>0) for v in items)!=1:
            return
    elif k=="route":
        nodes=m["nodes"]
        @lru_cache(None)
        def visit(node):
            _,room,links=nodes[node]
            counts=Counter({room:1.})
            if links:
                counts["fork"]=min(2,len(links)-1)*.5
                for child in links:
                    for key,v in visit(child).items():
                        counts[key]+=.81*v/len(links)
            return counts
        items=[[nodes[o["node"]][1],dict(visit(o["node"]))] for o in opts]
    else:
        return
    return ctx,items

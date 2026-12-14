"""Marginal contribution of learned pairs, and public policy selection."""
def choose_adapter(req,p,choices):
    if p["adapter"]!="quadratic":
        from os1_feedback import decide
        return decide(req,p,choices)
    s=req['public']
    ids,cards=choices
    b=req['decision']['base']
    a=s["act"]-1
    stage=2 if a==1 else int(s['floor']>=p["mid"])
    cfg=p["stages"][stage]
    deck=[x["kind"] for x in s["deck"]]
    def score(card,level):
        if card=="-":
            return cfg['skip']
        v=p["table"].get(card,[0.,0.])[a]+p["up"]*level
        v+=cfg["survival"]*p["survival"].get(card,0.)
        # Each pair indicator is binary, including the indicator for two copies.
        n=deck.count(card)
        delta=0.
        pairs=p["pair"].get(card,{})
        if n==0:
            delta=sum(pairs.get(k,0.) for k in sorted(set(deck)))
        elif n==1:
            delta=pairs.get(card,0.)
        return v+max(-.022,min(.022,p["scale"]*delta))
    scores=[score(*item) for item in cards]
    i=max(range(len(ids)),key=lambda j:(scores[j],ids[j]==b))
    j=ids.index(b)
    if scores[i]<cfg["min_score"] or scores[i]<=scores[j]+cfg["margin"]:
        return b
    return ids[i]

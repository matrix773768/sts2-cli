"""Public stage and composition dependent continuation rules."""
def choose(req,p,choices):
    s=req["public"]
    f=s["floor"]
    ids,cards=choices
    b=req["decision"]["base"]
    if f<p["start"] or f>p.get("end",100):
        return b
    if p['method']=="adapter":
        from os1_adapter import choose_adapter
        return choose_adapter(req,p,choices)
    assert p["method"]=="stage"
    a=s["act"]-1
    stage=2 if a==1 else int(f>=p["mid"])
    cfg=p["stages"][stage]
    deck=[x['kind'] for x in s["deck"]]
    def score(card,level):
        if card=="-":
            return cfg["skip"]
        v=p["table"].get(card,[0.,0.])[a]+p["up"]*level
        v+=cfg["survival"]*p["survival"].get(card,0.)
        if "pair" in p:
            interactions=p["pair"].get(card,{})
            v+=p["scale"]*sum(interactions.get(d,0.) for d in deck)
        return v
    scores=[score(*item) for item in cards]
    i=max(range(len(ids)),key=lambda j:(scores[j],ids[j]==b))
    j=ids.index(b)
    if scores[i]<cfg["min_score"] or scores[i]<=scores[j]+cfg["margin"]:
        return b
    return ids[i]

"""L03.3: score complete public policies, then execute the winning continuation."""
import hashlib
import json
import random
from collections import Counter
from time import perf_counter
import numpy as np
from turn_policy import Planner
from value_rust import HERE, semantic, move, project_c, torch, payoff
from actors import project

class Deployment(Planner):
    def __init__(self,ids,k=8):
        super().__init__(ids,k)
        extra=json.loads((HERE/"evidence/cards-rust.json").read_bytes())
        semantic.CARDS=semantic.CARDS|extra

    @staticmethod
    def biased(h,rank,style):
        if style=="g2" or h["decision"]["phase"]!="combat":return rank[0]
        if style=="end":return next((j for j in rank if h["actions"][j]["kind"]=="end_turn"),rank[0])
        for j in rank:
            a=h["actions"][j]
            if a["kind"]!="play_card":continue
            card=h["hand"][a["card"]];rule=semantic.CARDS.get(card["id"],{})
            if (style=="attack" and rule.get("Type")=="Attack" or
                style=="block" and a.get("preview",{}).get("block",0)>0 or
                style=="growth" and rule.get("Type")=="Power"):
                return j
        return rank[0]

    def choose_search(self,p,rpc):
        b=p["board"]
        if p["opening"]:
            self.mem=self.old.g2.encoder.initial_history()
            self.hist=[[] for _ in b["enemies"]]
            self.turn=0;self.used=False;self.style="g2"
        before=self.mem.copy()
        ref,cat,scores=self.choose("g2",p)
        note=dict(ref=ref,category=cat)
        if "Err" in p["support"]:
            self.style="g2"
            return ref,note|dict(reason="belief/"+p["support"]["Err"])
        if b["round"]!=self.turn:
            self.turn=b["round"];self.used=False;self.style="g2"
            for i,e in enumerate(b["enemies"]):
                if e["hp"]>0:self.hist[i].append(move(e,i,len(b["enemies"]),self.turn))
        if scores is None:return ref,note|dict(reason="continuation/"+cat)
        h,keys,_=project(p,self.ids,Counter())
        ranking=sorted(range(len(keys)),key=lambda j:-scores[j])
        def commit(i):
            self.mem=self.old.advance(before,h,h["actions"][keys.index(i)])
            return i
        if self.used:
            i=keys[self.biased(h,ranking,self.style)]
            return commit(i),note|dict(reason="continuation/"+self.style)
        if len(keys)<2:return ref,note|dict(reason="single")
        self.used=True;start=perf_counter()
        # Each plan owns a first binding and a policy for the remainder of the turn.
        plans=[(ref,"g2")]
        def signature(i):
            a=p["bindings"][i]
            return [a[0],b["hand"][a[1]],a[2]] if a[0]=="play" else a
        for i in keys:
            if not any(signature(j)==signature(i) for j,_ in plans):plans.append((i,"g2"))
        for style in ("attack","block","growth"):
            j=self.biased(h,ranking,style)
            if style!="growth" or any(semantic.CARDS.get(c["id"],{}).get("Type")=="Power" for c in h["hand"]):
                plans.append((keys[j],style))
        if p["bindings"][ref][0]=="play":plans.append((ref,"end"))
        exact=p["support"]["Ok"]
        rng=random.Random(hashlib.sha256(json.dumps(b,sort_keys=True).encode()).digest())
        note.update(mode="exact" if exact else "mc",options=plans)
        # Subplans sharing public history reuse step packets inside the same world.
        # The key contains the full binding prefix, never an observed leaf value.
        def estimate(indices,k):
            vals={j:[] for j in indices};states=[];slots=[]
            for _ in range(k):
                root=rpc(dict(seed=rng.getrandbits(63)));cache={}
                if root["board"]!=b or root["bindings"]!=[a for a in p["bindings"] if a[0]!="other"]:
                    raise ValueError("root menu")
                for j in indices:
                    first,style=plans[j]
                    mem=self.old.advance(before,h,h["actions"][keys.index(first)])
                    action=p["bindings"][first];n=root;val=None
                    for depth in range(16):
                        key=(n["node"],tuple(action))
                        if key not in cache:cache[key]=rpc(dict(parent=n["node"],action=action))
                        n=cache[key];bb=n["board"]
                        if bb["terminal"] is not None:
                            val=float(payoff(torch.tensor(self.opening["hp"]-bb["hp"]),torch.tensor(self.opening["max_hp"]))) if bb["terminal"] else -50.
                            break
                        if n["boundary"] is not None:
                            states.append(project_c(bb,n["boundary"],p["state"],self.ids,self.hist))
                            slots.append((j,len(vals[j])));break
                        hh,kk,why=project(n|dict(state=p["state"]),self.ids,Counter())
                        if why or not kk or n["bindings"][n["suggested"]][0]=="drink":break
                        rank=self.old.rank(hh,mem,self.opening)
                        ix=self.biased(hh,rank,style);mem=self.old.advance(mem,hh,hh["actions"][ix])
                        action=n["bindings"][kk[ix]]
                    vals[j].append(val)
            if states:
                values=self.value.forward(states,self.opening)[-1].tolist()
                for (j,t),v in zip(slots,values):vals[j][t]=v
            return vals
        winner=0
        try:
            vals=estimate(range(len(plans)),1 if exact else self.k)
            note["samples"]=vals
            closed={j:np.mean(v) for j,v in vals.items() if None not in v and np.isfinite(v).all()}
            if 0 not in closed:note["reason"]="incomplete reference"
            else:
                candidate=max(closed,key=closed.get)
                if closed[candidate]>closed[0]+1e-5:
                    if exact:winner=candidate
                    else:
                        review=estimate([0,candidate],self.k);note["reevaluation"]=review
                        if all(None not in v for v in review.values()):
                            delta=np.subtract(review[candidate],review[0])
                            se=float(delta.std(ddof=1)/np.sqrt(len(delta)));note["paired_se"]=se
                            if delta.mean()>max(1e-5,se):winner=candidate
                        if winner==0:note["reason"]="uncertain reevaluation"
                note.setdefault("reason","evaluated")
        except ValueError as exc:note["reason"]="rejected/"+str(exc)
        chosen,self.style=plans[winner]
        return commit(chosen),note|dict(winner=winner,wall=perf_counter()-start)


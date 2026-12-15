"""Feedback changes the next legitimate branch, never the native game state."""
from domain3 import *
from rp_evolve import Population, Variation
from rp_features3 import encode, structure, metrics, event_option, digest
from math import sqrt
from random import Random
from collections import Counter,defaultdict
import rp_evolve

legacy_phenotype=rp_evolve.phenotype
legacy_allele=rp_evolve.allele


def phenotype(world,marks):
    data=legacy_phenotype(world,marks)
    if marks or data["floor"]>=11:
        data["build"]=structure(encode(world,marks))
    return data


def allele(kind,item,state,offers):
    if kind=="event" and offers.get("event")=="TinkerTime":
        option=event_option(offers,item["id"])
        if option:
            return kind,"TinkerTime",option
    return legacy_allele(kind,item,state,offers)


# Shared in H/R for the breeding archive only. C rollout and exact nodes are unchanged.
rp_evolve.phenotype=phenotype
rp_evolve.allele=allele


def merit(m,channel):
    n=m["n"]
    # Soft shrinkage for a low dose and a separate uncertainty channel.
    scale=n/(n+2)
    partial=.25*m["p1"]+.25*m["z1"]+.34*m["z12"]+.16*m["carry"]
    if channel=="joint":
        return 2.4*m["wins"]/(n+2)+partial*(.72+.28*scale)
    if channel=="first":
        return (.58*m["p1"]+.42*m["z1"])*(.70+.30*scale)
    if channel=="carry":
        return (.42*m["carry"]+.38*m["z12"]+.20*m["z1"])*(.70+.30*scale)
    if channel=="uncertain":
        return .2*partial+.40/sqrt(n)
    raise ValueError(channel)


class Robust(Population):
    def __init__(self,*args):
        super().__init__(*args)
        self.draw3=Random(int(sig(["rp3-choices",self.seed]),16))
        self.book={}
        self.queue={}
        self.profiles=defaultdict(list)
        self.scored={}
        self.spare={}
        self.studies=0
        self.exam_cpu=0.
        self.novel=Counter()
        self.audit=None
        self.tapped=Counter()

    def offer(self,i,d):
        if not d.get("marks"):
            return
        gene=d["lineage"]
        first=d["marks"][0]
        kinds=[]
        if len(d["marks"])==2:
            kinds.append("last")
        if not first["won"] and first["z"]>=.70:
            kinds.append("advanced")
        if gene["regress"] or gene["past_dip"]:
            kinds.append("dip")
        if not self.novel[gene["build"]]:
            kinds.append("different")
        if first["z"]<.50:
            kinds.append("low")
        if len(self.book)%5==0:
            kinds.append("ordinary")
        self.novel[gene["build"]]+=1
        self.queue[i]=self.book[i]=dict(kinds=kinds,first=first["z"],file=d["file"],
             state=d["state"],family=gene["build"],old=d["status"])
        d["kinds"]=kinds
        if i in self.parents:
            self.spare[i]=self.parents[i]

    def pending(self):
        # Four new arrivals share paired keys, the fifth batch refreshes a prior parent.
        phase=self.studies%5
        epoch=self.studies//5
        if phase==4:
            eligible=[k for k,m in self.scored.items() if m["n"]<10 and k in self.spare]
            if eligible:
                if epoch%4==3:
                    j=self.draw3.choice(sorted(eligible))
                    reason="refresh-random"
                else:
                    mode=["joint","carry","first"][epoch%3]
                    j=max(eligible,key=lambda k:merit(self.scored[k],mode)+self.draw3.random()*.025)
                    reason="refresh-"+mode
                return j,reason,[4*epoch+2,4*epoch+3]
        if not self.queue:
            return None
        # Prioritize last-boss arrivals. Rotate the remaining queue through ordinary and low states.
        slots=["advanced","different","dip","ordinary","low"]
        preferred=slots[self.studies%len(slots)] if phase!=4 else "low"
        if phase!=4:
            preferred=slots[(4*epoch+phase)%len(slots)]
        order=["last",preferred,"advanced","dip","different","ordinary","low"]
        if phase==3 and epoch%2==1:
            order[0],order[1]=order[1],order[0]
        for channel in order+["any"]:
            pending=[i for i,t in self.queue.items() if channel=="any" or channel in t["kinds"]]
            if pending:
                if channel=="advanced":
                    j=max(pending,key=lambda k:self.queue[k]["first"])
                else:
                    j=self.draw3.choice(pending) if channel in ("low","ordinary") else pending[0]
                return j,channel,[4*epoch,4*epoch+1]
        raise AssertionError()

    def observe(self,idx,batch,cost):
        rows=self.profiles[idx]
        assert not ({t["index"] for t in batch}&{t["index"] for t in rows})
        rows.extend(batch)
        self.scored[idx]=metrics(rows)
        self.studies+=1
        self.exam_cpu+=cost
        self.queue.pop(idx,None)

    def choose(self):
        # Compute the exact H proposal on this realized archive with feedback hidden.
        original=self.select()
        self.selected=original
        self.audit=dict(masked=original,reason="shared",changed=False,changed_parent=False,
                        known=len(self.scored),batches=self.studies)
        if not original or original["source"]!="evolve" or not self.scored:
            return original
        rng=self.draw3
        forced=original["origin"]
        weak=(forced in self.scored and self.refs[forced]["terminal"]==2
              and self.scored[forced]["p1"]==0 and self.scored[forced]["z1"]<.56)
        chance=.78 if weak else .55
        if rng.random()>=chance:
            self.audit.update(reason="protected-H",prob=chance)
            return original
        channel=rng.choices(["joint","first","carry","uncertain"],[39,29,19,13])[0]
        scores={}
        for k,m in self.scored.items():
            if k not in self.spare:
                continue
            fam=self.book[k]["family"]
            base=merit(m,channel)
            penalty=.066*sqrt(self.draws[k])+.031*sqrt(self.tapped[fam])
            scores[k]=[base,penalty,base-penalty+rng.gauss(0,.10)]
        for k in sorted(scores,key=lambda j:scores[j][2],reverse=True):
            p=self.spare[k]
            available=[self.nodes[n] for n in p["nodes"] if self.nodes[n].free()]
            if not available:
                continue
            m=self.scored[k]
            self.audit.update(prob=chance,reason=channel,owner=k,feedback=m,score=scores[k],
                conditional_keys=[t["index"] for t in self.profiles[k]],ranked=len(scores),
                weak_original=weak,masked_feedback=self.scored.get(forced))
            self.tapped[self.book[k]["family"]]+=1
            if k==forced and not weak:
                return original
            earlier=m["p1"]==0 and m["z1"]<.56
            prior=(.21,.42,.37) if earlier else ((.09,.17,.74) if p["terminal"]==2 else (.17,.28,.55))
            acts=sorted({n.act for n in available})
            act=rng.choices(acts,[prior[i-1] for i in acts])[0]
            nodes=[n for n in available if n.act==act]
            weights=[(2 if n.kind in ("card","shop","smith") else 1)/(1+n.attempts)**.6 for n in nodes]
            node=rng.choices(nodes,weights)[0]
            alt=dict(original,id=node.path,origin=k,step=node.step,remaining=node.free(),
                channel="measured-"+channel,attempts=node.attempts,eligible=len(nodes),
                conditional_weight=weights[nodes.index(node)]/sum(weights))
            if alt["donor"]==k:
                alt["donor"]=None
            if node.path==original["id"] and k==forced:
                return original
            self.draws[forced]-=1
            self.draws[k]+=1
            self.audit.update(changed=True,changed_parent=k!=forced,earlier=earlier)
            self.selected=alt
            return alt
        self.audit["reason"]="no-free-measured-edge"
        return original

    def policy(self,selected,i):
        # The full evidence archive outlives the active H population.
        k=selected["origin"] if selected else None
        borrowed=bool(selected and selected["source"]=="evolve" and k not in self.parents)
        if borrowed:
            self.parents[k]=self.spare[k]
        try:
            return Variation(self,selected,i)
        finally:
            if borrowed:
                self.parents.pop(k)

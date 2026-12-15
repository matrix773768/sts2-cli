"""C's exact state archive plus budgeted multi-parent variation. No cross-owner access."""
from rp_archive import Archive, Rollout, identity, group, candidates
from rp_guide import semantic
from rp_lab import receipt
from rp_env import sig
from collections import Counter,defaultdict
from math import sqrt

GROWTH=("card","shop","smith","rest","event","boss_relic","route")


def allele(k,c,state,offers):
    action=c["action"]
    if k=="event":
        return (k,offers.get("event"),action)
    if k in ("card","smith","shop","rest","route"):
        tag=semantic(k,c,state,offers)
        if tag is not None:
            return (k,tag)
        if k=="shop" and action.startswith("ShopBuy"):
            return None
        if k in ("card","smith") and action!="ConfirmDeckSelection":
            return None
    if k=="boss_relic":
        return None
    return (k,action)


def token_key(t,k,index):
    return t["act"],t["floor"],k,index


def phenotype(w,marks):
    rank=sum(f["win"] and f["boss"]!=0 for f in w["settled"])
    z=0.
    if marks:
        m=marks[-1]
        z=m["z"]
        start=next(t["entry"] for t in w["ov_fights"] if t["step"]==m["step"])
        enemy=m["enemy"]
    else:
        start=w["ov_fights"][-1]["entry"] if w["ov_fights"] else w["ov_end"]
        enemy=w["settled"][-1]["enc"] if w["settled"] else "event"
    reserve=any(c[0]=="LizardTail" and c[1]==0 for c in start["native_counters"])
    hp=start["hp"]/start["max"]
    return dict(stage=rank,terminal=len(marks),z=z,hp=hp,resource=hp+.11*len(start["potions"])+.28*reserve,
        enemy=enemy,build=group(start),floor=w["ov_end"]["floor"],
        quality=rank+(.11+.86*z if marks else .08*min(1,w["ov_end"]["floor"]/45)))


class Population(Archive):
    def __init__(self,*args):
        super().__init__(*args)
        self.parents={}
        self.groups=Counter()
        self.draws=Counter()
        self.time=Counter()
        self.selected=None
        self.refs={}
        self.retained=0
        self.top=0

    def remember(self,w,marks,i):
        selected=self.selected
        parent=selected["origin"] if selected else None
        p=phenotype(w,marks)
        old=self.refs.get(parent)
        genetic=bool(selected and selected["source"]=="evolve")
        depth=old["depth"]+1 if genetic and old else 0
        dip=bool(genetic and old and p["quality"]<old["quality"]-.005)
        self.refs[i]=dict(**p,depth=depth,regress=dip,parent=parent,
                          past_dip=bool(genetic and old and (old["regress"] or old["past_dip"])))
        if p["floor"]<11:
            return
        nodes=[]
        counts=Counter()
        gene={}
        for t in w["rows"]:
            k=t["ov"]["kind"]
            if k not in GROWTH:
                continue
            s=t["ov_pre"]
            ix=s["act"],s["floor"],k
            key=token_key(s,k,counts[ix])
            counts[ix]+=1
            c=next(x for x in t["ov"]["candidates"] if x["id"]==t["action"])
            gene[key]=allele(k,c,s,t["offers"])
            path=identity(self.seed,w["tape"][:t["step"]])
            n=self.nodes[path]
            if n.free() and (s["act"]>=2 or s["floor"]>=7):
                nodes.append(path)
        if not nodes:
            return
        self.top=max(self.top,len(marks))
        self.parents[i]=dict(**self.refs[i],gene=gene,nodes=nodes)
        self.retained+=1
        self.groups[p["build"]]+=1
        if len(self.parents)>144:
            # Retain members for reward, health, coverage and recency. Never merge physical states.
            keys=list(self.parents)
            keep=set(keys[-24:])
            for sortkey in (lambda q:q["quality"],lambda q:q["stage"]+q["resource"],
                            lambda q:q["terminal"]+.6/self.groups[q["build"]]):
                keep.update(sorted(keys,key=lambda j:sortkey(self.parents[j]),reverse=True)[:22])
            pool=[j for j in keys if j not in keep]
            remove=min(pool,key=lambda j:(1+self.parents[j]["terminal"])/sqrt(
                self.groups[self.parents[j]["build"]]*(1+self.draws[j]))+self.rng.random()*.45)
            self.groups[self.parents.pop(remove)["build"]]-=1

    def choose(self):
        self.selected=self.select()
        return self.selected

    def select(self):
        rng=self.rng
        total=sum(self.time.values())
        share=(.30,.53,.68)[self.top]
        # No catch-up burst when a new stage is found. Broad rollout remains active.
        evolve=self.parents and total>=45 and rng.random()<max(.12,min(.82,
               share+.8*(share-self.time["evolve"]/max(1,total))))
        if not evolve:
            return super().choose()
        channel=rng.choices(["progress","resources","distinct","recent","recover"],
                            [35,22,19,14,10])[0]
        keys=list(self.parents)
        recent=keys[-28:]
        def utility(i):
            p=self.parents[i]
            if channel=="distinct":
                val=.27*p["terminal"]+.85/sqrt(self.groups[p["build"]])
            elif channel=="resources":
                val=p["stage"]+.37*p["terminal"]+.74*p["resource"]+.22*p["z"]
            elif channel=="recover":
                val=.30*p["terminal"]+.66*p["regress"]+.36*p["resource"]
            elif channel=="recent":
                val=.46*p["terminal"]+.74*(i in recent)+.28*p["z"]
            else:
                val=p["quality"]+.14*p["resource"]
            return val-.12*sqrt(self.draws[i])+rng.gauss(0,.24)
        best=sorted(keys,key=utility,reverse=True)
        for i in best:
            p=self.parents[i]
            nodes=[self.nodes[k] for k in p["nodes"] if self.nodes[k].free()]
            if not nodes:
                continue
            acts=sorted({n.act for n in nodes})
            prior=[(.32,.47,.21),(.17,.28,.55),(.09,.17,.74)][p["terminal"]]
            act=rng.choices(acts,[prior[k-1] for k in acts])[0]
            live=[n for n in nodes if n.act==act]
            weights=[(2.0 if n.kind in ("card","shop","smith") else 1.)/(1+n.attempts)**.6 for n in live]
            n=rng.choices(live,weights)[0]
            donor=None
            if rng.random()<.24:
                pool=[j for j in best[:18] if self.parents[j]["build"]!=p["build"]]
                if pool:
                    donor=rng.choice(pool)
            self.draws[i]+=1
            return dict(id=n.path,origin=i,step=n.step,remaining=n.free(),source="evolve",
                channel=channel,donor=donor,mutation=rng.choice([0.,.07,.17,.34]),
                attempts=n.attempts,share=share,eligible=len(live),conditional_weight=weights[live.index(n)]/sum(weights))
        return super().choose()


class Variation(Rollout):
    def __init__(self,*args):
        super().__init__(*args)
        self.genetic=bool(self.selected and self.selected["source"]=="evolve")
        self.counts=()
        if self.genetic:
            p=self.archive.parents
            self.plan=p[self.selected["origin"]]["gene"]
            mate=self.selected["donor"]
            self.other=p[mate]["gene"] if mate is not None else {}

    def __call__(self,req):
        if not self.genetic:
            return super().__call__(req)
        step=req["step"]
        state=req["public"]
        menu=req["decision"]
        k=menu["kind"]
        ix=(state["act"],state["floor"],k)
        key=token_key(state,k,self.counts.count(ix))
        self.counts+=ix,
        if step<self.cut:
            return receipt(req,self.prefix[step],reason="prefix")
        if step==self.cut:
            return receipt(req,self.rng.choice(self.selected["remaining"]),reason="unused")
        base=menu["base"]
        if k not in GROWTH or len(menu["candidates"])<2:
            return receipt(req,base,reason="reference")
        use_mate=self.other.get(key) and self.rng.random()<.45
        wanted=(self.other if use_mate else self.plan).get(key)
        chosen=base
        reason="unmatched"
        if wanted:
            matches=[x["id"] for x in menu["candidates"] if allele(k,x,state,req["offers"])==wanted]
            if len(matches)==1:
                chosen=matches[0]
                reason="cross" if use_mate else "inherit"
        if self.rng.random()<self.selected["mutation"]:
            chosen=self.rng.choice([j for j in candidates(menu) if j!=chosen])
            reason="mutate"
        return receipt(req,chosen,reason=reason,reference=base,gene=key,want=wanted)

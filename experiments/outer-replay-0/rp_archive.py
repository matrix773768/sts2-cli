"""Branch once per unused physical child. Draw states globally, then propose a whole continuation."""
from collections import Counter
from dataclasses import dataclass,field
from hashlib import sha256
from math import exp,log1p
from random import Random
from rp_env import sig

REFUSED='Unresolved("CrystalSphereDigMenu")'


def identity(seed,tape):
    # A path address, deliberately more conservative than a state transposition.
    return sig(["rp0-native-v1",seed,tape])


def group(state):
    return sig([sorted([c["kind"],c["level"]] for c in state["deck"]),
                sorted(x[0] for x in state["relics"])])


def candidates(decision):
    return [a["id"] for a in decision["candidates"]]


def tokens(projection):
    return Counter((c["kind"],c["level"]) for c in projection["deck"])


@dataclass
class Node:
    path:str
    origin:int
    position:int
    step:int
    kind:str
    act:int
    floor:int
    health:float
    build:str
    menu:list
    seen:set=field(default_factory=set)
    refused:set=field(default_factory=set)
    attempts:int=0
    frontier:int=0
    profiles:list=field(default_factory=list)
    solves:int=0

    def free(self):
        return [a for a in self.menu if a not in self.seen and a not in self.refused]

    def value(self):
        # Only guide scheduling. Actual reach and the latest observed downstream profile
        # have different meanings and both are kept. Missing measurement is neutral.
        ability=max((x["ability"] for x in self.profiles),default=0.5)
        return (self.floor*0.145 + self.health*1.3 + ability*3.5 + self.frontier*.035
              - log1p(self.attempts)*.33 + (.32 if self.kind in ("route","rest","card") else 0))


class Archive:
    def __init__(self,seed,arm,version,stream):
        self.seed=seed
        self.arm=arm
        self.version=version
        self.rng=Random(int(sig(["rp0-search",stream,seed]),16))
        self.nodes={}
        self.visits=Counter()
        self.stage=Counter()
        self.measured=set()
        self.tapes=[]
        self.facts={}
        self.witness=[]
        self.expanded=set()
        self.library=[]

    def choose(self):
        available=[n for n in self.nodes.values() if n.free()]
        if not available:
            return None
        draw=self.rng.random()
        guided=self.arm in ("D","E")
        source="ability" if guided and draw<.50 else "coverage" if draw<(.80 if guided else .60) else "diversity"
        if source=="ability":
            measured=[n for n in available if n.profiles]
            if not measured:
                source="coverage-fallback"
            else:
                # Include nearby unmeasured actions, not just sampled winners.
                weights=[exp(n.value()) for n in available]
        if source.startswith("coverage"):
            weights=[(1+log1p(len(n.free())))/(1+n.attempts)**1.1 for n in available]
        if source=="diversity":
            weights=[1/((1+self.visits[n.build])*(1+self.stage[n.act])**.5) for n in available]
        node=self.rng.choices(available,weights)[0]
        return dict(source=source,draw=draw,id=node.path,origin=node.origin,step=node.step,
                    remaining=node.free(),eligible=len(available),weight=weights[available.index(node)]/sum(weights),
                    profiles=node.profiles[-4:],value=node.value() if guided else None,attempts=node.attempts)

    def admit(self,index,w,cut,profile,selected):
        tape=w["tape"]
        assert index==len(self.tapes)
        self.tapes.append(tape)
        changed=[]
        growth=0
        streak=max_streak=0
        branches=[]
        solved=w["status"]=="Victory"
        if solved:
            self.witness.append(index)
        for pos,r in enumerate(w["rows"]):
            t=r["step"]
            state=r["ov_pre"]
            path=identity(self.seed,tape[:t])
            fact=sig([r["rp_rng"],state,r["offers"],r["menu"],r["mask"]])
            assert self.facts.setdefault(path,fact)==fact
            if r["ov"]["kind"]=="fixed":
                continue
            kind=r["ov"]["kind"]
            ids=candidates(r["ov"])
            if path not in self.nodes:
                assert t>=cut
                node=self.nodes[path]=Node(path,index,pos,t,kind,state["act"],state["floor"],
                    state["hp"]/state["max"],group(state),ids)
                self.visits[node.build]+=1
                self.stage[node.act]+=1
            n=self.nodes[path]
            assert n.menu==ids and n.kind==kind and r["action"] in ids
            if t>=cut:
                assert (path,r["action"]) not in self.expanded, ("duplicate child",index,t)
                self.expanded.add((path,r["action"]))
            else:
                assert r["action"] in n.seen
            n.seen.add(r["action"])
            n.frontier=max(n.frontier,w["ov_end"]["floor"])
            n.solves+=int(solved)
            if len(ids)>1:
                branches.append(n)
                if r["action"]!=r["ov"]["base"]:
                    changed.append([t,kind,r["ov"]["base"],r["action"]])
                    streak+=1
                    growth+=int(kind!="route")
                    max_streak=max(streak,max_streak)
                else:
                    streak=0
            if selected and t==cut:
                assert path==selected["id"] and r["action"] in selected["remaining"]
                n.attempts+=1
        if w["status"]==REFUSED:
            assert not solved and not profile
            src=self.nodes.get(identity(self.seed,tape))
            if src:
                src.refused.add(w["attempted_tape"][0])
        if profile:
            self.measured.add(profile["build"])
            row=next(r for r in w["rows"] if r["step"]==profile["step"])
            self.library.append((index,profile["act"],tokens(row["ov_pre"]),profile["ability"]))
            before=[n for n in branches if n.step<=profile["step"] and n.act==profile["act"]]
            for n in before[-5:]:
                n.profiles.append(dict(origin=index,step=profile["step"],ability=profile["ability"],
                                       via=tape[n.step],kind="observed continuation"))
        return dict(changes=changed,max_consecutive=max_streak,growth=growth,
                    new_changes=sum(t>=cut for t,*_ in changed),states=len(self.facts),
                    menus=len(self.nodes),builds=len(self.visits),edges=len(self.expanded))

    def profile_row(self,w,cut,index,glory):
        if self.arm not in ("D","E"):
            return None
        end=min((f["entry_step"] for f in w["settled"] if f["boss"]==3),default=w["steps"])
        rows=[r for r in w["rows"] if cut<=r["step"]<end and r["ov"]["kind"]=="route"
            and r["ov_pre"]["phase"]=="MapChoice" and r["ov_pre"]["act"]<=(3 if glory else 2)
            and group(r["ov_pre"]) not in self.measured]
        if not rows:
            return None
        # Preassigned one-in-four uniform samples include early, weak and unfamiliar decks.
        if index%4==2:
            return self.rng.choice(rows)
        return rows[-1]

    def rank(self,menu,act,ids):
        """A within-world retrieval heuristic. No labels are shared across arms or worlds."""
        support=[x for x in self.library if x[1]==act]
        if len(support)<2 or menu["kind"] not in ("card","smith"):
            return []
        ranking=[]
        for c in menu["candidates"]:
            if c["id"] not in ids or not c["projection"]:
                continue
            query=tokens(c["projection"])
            matches=[]
            for idx,_,other,score in support:
                distance=sum((query-other).values())+sum((other-query).values())
                matches.append((distance,idx,score))
            nearest=sorted(matches)[:6]
            weights=[exp(-.48*d) for d,_,_ in nearest]
            estimate=sum(w*v for w,(_,_,v) in zip(weights,nearest))/sum(weights)
            ranking.append([c["id"],estimate,[idx for _,idx,_ in nearest]])
        return ranking

    def stats(self):
        return dict(live=sum(bool(n.free()) for n in self.nodes.values()),
                    unexpanded=sum(len(n.free()) for n in self.nodes.values()),
                    reached=dict((str(k),v) for k,v in self.stage.items()),
                    profile_groups=len(self.measured),witness=self.witness)


def opportunity(view,health):
    if view["shop"]:
        s=view["shop"]
        money=view["gold"]
        affordable=[(i,item) for i,item in enumerate(s["relics"]) if item[0] and 0<item[1]<=money]
        if affordable:
            return 4.0, "ShopBuyRelic { idx: %d }"%affordable[0][0]
        cards=[(i,c) for i,(c,price,_) in enumerate(s["cards"])
               if c and 0<price<=money and c["card_type"]=="Power"]
        if cards:
            return 2.4, "ShopBuyCard { idx: %d }"%cards[0][0]
        return (.8 if money>=75 else -.7), None
    if view["phase"] in ("RestSite","Rest"):
        return (5 if health<.58 else 2.3),None
    if view["chest"] or view["relic"] or view["phase"]=="Treasure":
        return 3.5,None
    if view["enc"]:
        if view["enc"][1]=="Elite":
            return (1.1 if health>.82 else -2.3),None
        return (.55 if health>.60 else -1),None
    if view["event"]:
        return 1.25,None
    return 0.,None


class Rollout:
    def __init__(self,archive,selected,index):
        self.archive=archive
        self.selected=selected
        self.index=index
        self.cut=selected["step"] if selected else 0
        self.prefix=archive.tapes[selected["origin"]][:self.cut] if selected else []
        self.rng=Random(archive.rng.getrandbits(128))
        self.commit=None
        self.oracle=archive.arm=="E" and index>0
        # All scales have a chance to change consecutive actions. No rollout is
        # cut short because a measured build temporarily weakened.
        self.scale=self.rng.choice(["one","segment","segment","end"]) if index else "seed"
        self.left={"one":0,"segment":self.rng.randint(3,7),"end":999,"seed":0}[self.scale]

    def __call__(self,req):
        from rp_lab import receipt
        menu=req["decision"]
        t=req["step"]
        base=menu["base"]
        kind=menu["kind"]
        ids=candidates(menu)
        if t<self.cut:
            assert req["preview"] is None
            return receipt(req,self.prefix[t],reason="prefix")
        root=self.selected is not None and t==self.cut
        if root:
            ids=self.selected["remaining"]
        proposed=base if base in ids else self.rng.choice(ids)
        reason="reference"
        committed=self.commit
        self.commit=None
        if root:
            proposed=self.rng.choice(ids)
            reason="unexpanded"
        elif committed and any(c["action"]==committed for c in menu["candidates"]):
            proposed=next(c["id"] for c in menu["candidates"] if c["action"]==committed)
            reason="shop plan"
        elif self.left and len(ids)>1:
            self.left-=1
            # Sparse long deviations, denser short segments.
            if self.rng.random()<(.30 if self.scale=="end" else .64):
                proposed=self.rng.choice([i for i in ids if i!=base])
                reason="explore"
        choice=proposed
        ranking=[]
        if len(ids)>1 and (root or reason=="explore"):
            ranking=self.archive.rank(menu,req["public"]["act"],ids)
            if (len(ranking)==len(ids) and max(a[1] for a in ranking)-min(a[1] for a in ranking)>.035
                    and self.rng.random()<.65):
                choice=max(ranking,key=lambda a:(a[1],a[0]==proposed))[0]
                reason="retrieval"
        scores=[]
        preview=req["preview"]
        if preview:
            assert self.oracle and kind=="route"
            health=req["public"]["hp"]/req["public"]["max"]
            scores=[[i,*opportunity(v,health)] for i,v in preview if i in ids]
            if len(scores)>1 and self.rng.random()<.83:
                choice,_,self.commit=max(scores,key=lambda row:(row[1],row[0]==proposed))
                reason="opportunity"
        return receipt(req,choice,reason=reason,masked=proposed,preview=preview,
                       scores=scores,plan=self.commit,prior_plan=committed,ranking=ranking)

"""A within-world population of failed but promising continuations. No shared training data."""
from cradle import *
from rp_archive import Archive,Rollout,identity,candidates,tokens
from rp_lab import receipt
from math import exp,log1p
from collections import defaultdict,Counter


def semantic(kind,c,state,offers):
    a=c["action"]
    project=c.get("projection")
    if kind in ("card","smith") and project:
        added=tokens(project)-tokens(state)
        if len(added)==1:
            (name,level),=added
            return f"{kind}/{name}/{level}"
        if not added and kind=="card" and "None" in a:
            return "skip"
    if kind=="rest" and a.startswith("RestOption"):
        return "rest/"+offers["rest"][int(a.split("idx: ")[1].split()[0])].split(" ")[0]
    if kind=="shop":
        shop=offers["shop"]
        if shop and a.startswith("ShopBuy"):
            idx=int(a.split("idx: ")[1].split()[0])
            for item in ("Potion","Relic","Card"):
                if a.startswith("ShopBuy"+item+" "):
                    v=shop[item.lower()+"s"][idx][0]
                    if v:
                        return "shop/"+item+"/"+(v["kind"] if item=="Card" else v)
        if a=="LeaveShop":
            return "leave"
    if kind=="route":
        return a
    return None


class Guided(Archive):
    def __init__(self,*args):
        super().__init__(*args)
        self.pool=[]
        self.memory={}
        self.credit=defaultdict(lambda:defaultdict(list))

    def remember(self,w,marks,i):
        if not marks:
            return
        m=marks[-1]
        # Order actual wins before all failures. Never borrow HP from another battle.
        score=m["z"]+.07*(m["hp"]/m["cap"])
        goal=str(m["boss"])+"/"+m["enemy"]
        nodes=[]
        history={}
        for row in w["rows"]:
            menu=row["ov"]
            k=menu["kind"]
            if k=="fixed":
                continue
            step=row["step"]
            state=row["ov_pre"]
            path=identity(self.seed,w["tape"][:step])
            node=self.nodes[path]
            if len(node.menu)<2:
                continue
            nodes.append(path)
            c=next(x for x in menu["candidates"] if x["id"]==row["action"])
            action=semantic(k,c,state,row["offers"])
            if action:
                history[(node.act,node.floor,k)]=action
                if k!="route":
                    self.credit[goal][action].append(score)
        self.memory[i]=history
        self.pool.append((i,m["boss"],score,goal,nodes))

    def choose(self):
        if not self.pool or self.rng.random()<.18:
            return super().choose()
        top=max(p[1] for p in self.pool)
        group=[p for p in self.pool if p[1]==top] if self.rng.random()<.81 else self.pool
        # Rank by terminal signal and select a viable parent. Sample act independently
        # of how many times an act has been visited.
        act=self.rng.choices([1,2,3],[.14,.24,.62] if top==4 else [.21,.32,.47])[0]
        for i,stage,z,goal,nodes in sorted(group,key=lambda p:p[2]+self.rng.gauss(0,.105),reverse=True):
            live=[self.nodes[x] for x in nodes if self.nodes[x].act==act and self.nodes[x].free()]
            if not live:
                continue
            weights=[(1.65 if n.kind in ("card","shop","rest","smith") else 1.)/
                (1+n.attempts)**.72 for n in live]
            n=self.rng.choices(live,weights)[0]
            return dict(source="terminal",id=n.path,step=n.step,origin=i,target=goal,score=z,
                remaining=n.free(),eligible=len(live),weight=weights[live.index(n)]/sum(weights),attempts=n.attempts)
        return super().choose()


class Descendant(Rollout):
    def __init__(self,archive,selected,index):
        super().__init__(archive,selected,index)
        self.target=selected and selected.get("target")
        self.memory=archive.memory[selected["origin"]] if self.target else {}
        self.aliases=archive.credit[self.target] if self.target else {}
        self.focus=self.rng.choice([.42,.78,.9]) if self.target else 0

    def __call__(self,req):
        proposal,record=super().__call__(req)
        if not self.target or req["step"]<self.cut or record.get("reason") in ("opportunity","shop plan"):
            return proposal,record
        state=req["public"]
        menu=req["decision"]
        kind=menu["kind"]
        ids=self.selected["remaining"] if req["step"]==self.cut else candidates(menu)
        if len(ids)<2 or kind not in ("card","rest","shop","smith","route"):
            return proposal,record
        old=self.memory.get((state["act"],state["floor"],kind))
        rank=[]
        for c in menu["candidates"]:
            if c["id"] not in ids:
                continue
            name=semantic(kind,c,state,req["offers"])
            values=self.aliases.get(name,[])
            # Shrink unobserved actions to neutral. Preserve a strong parent except
            # for explicit mutations. A repeated menu is rebound by contents.
            prior=(sum(values)+1)/(len(values)+2)
            weight=exp(4*(prior-.5)+2.2*int(bool(old and old==name)))
            rank.append([c["id"],name,prior,len(values),weight])
        assert {r[0] for r in rank}==set(ids)
        if not any(t[3] or (old and t[1]==old) for t in rank):
            return proposal,record
        if self.rng.random()<self.focus:
            choice=self.rng.choices(rank,weights=[t[4] for t in rank])[0][0]
            reason="lineage"
        else:
            choice,reason=proposal,"mutation"
        return receipt(req,choice,reason=reason,kind=kind,masked=proposal,preview=req["preview"],
                       ranking=rank,ancestor=old,target=self.target)

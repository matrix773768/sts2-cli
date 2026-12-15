"""Privileged, prefix-bound, depth-limited growth queries, never exposed to combat."""
from cradle import *
from rp_guide import Descendant,Guided,receipt
from collections import Counter


class Foresight(Guided):
    pass


def utility(root,x):
    def value(s):
        names=Counter(c["kind"] for c in s["deck"])
        relics={v[0] for v in s["relics"]}
        strength=names["Inflame"]+names["DemonFormCard"]+("RedSkull" in relics)
        hits=sum(names[k] for k in ("SwordBoomerang","TwinStrike","Whirlwind","Pummel"))
        exhaust=sum(names[k] for k in ("SecondWind","TrueGrit","BurningPact","Corruption","FiendFire"))
        interact=.32*min(hits,4)*min(2,strength)+.45*min(exhaust,4)*min(2,names["FeelNoPainCard"]+names["DarkEmbrace"])
        defense=sum(names[k] for k in ("Impervious","FlameBarrier","ShrugItOff","SecondWind","Disarm"))
        special=sum(k in relics for k in ("Orrery","TungstenRod","RedSkull","Torii","Kunai","Shuriken"))
        return (.042*s["hp"]+.03*s["max"]+.003*s["gold"]+
            1.3*len(relics)+special+.53*strength+.5*defense+interact+
            (.88 if s["act"]==3 else .37)*len(s["potions"])+
            .38*sum(c["level"] for c in s["deck"])-.06*len(s["deck"]))
    return value(x)-value(root)


NEXT=("RestOption","SmithCard","ShopBuy","PickCardReward","TakeReward","PickBossRelic")


class Planner(Descendant):
    def __init__(self,*args):
        super().__init__(*args)
        self.oracle=self.index>0
        self.queue=[]

    def explore(self,req,proposal,record):
        lab=self.archive.lab
        seed=self.archive.seed
        state=req["public"]
        raw=self.prefix
        ids=self.selected["remaining"]
        start=lab.cpu()
        def query(paths):
            data=lab.audit_extra.check([dict(seed=seed,act2_replay=raw+list(p)) for p in paths])
            assert len(data)==len(paths)
            for p,q in zip(paths,data):
                assert "failure" not in q and len(raw)+len(p)==q["steps"]
            return data
        parent,=query([()])
        assert parent["end"]==state
        legal=dict(parent["rr_legal"])
        assert all(legal[i]==req["legal"][i] for i in ids)
        layer=[(i,) for i in ids]
        table={}
        all_paths=[]
        for depth in range(1,4):
            if not layer:
                break
            info=query(layer)
            future=[]
            for p,v in zip(layer,info):
                if depth==1 and req["preview"]:
                    assert v["rp_end"]==dict(req["preview"])[p[0]]
                table[p]=v
                all_paths.append(dict(path=p,after=sig(v["end"]),value=utility(state,v["end"])))
                if depth<3 and not v["rp_end"]["enc"]:
                    for idx,name in v["rr_legal"]:
                        if name.startswith(NEXT):
                            future.append(p+(idx,))
            self.rng.shuffle(future)
            layer=future[:8]
        assert all_paths
        selected=max(all_paths,key=lambda a:a["value"]+self.rng.gauss(0,.21))
        path=selected["path"]
        # Reconstruct the whole selected path again from cold, including its
        # intermediate legal menus. The live exchange receives only committed IDs.
        steps=[path[:i+1] for i in range(len(path))]
        again=query(steps)
        assert all(table[p]==q for p,q in zip(steps,again))
        use=self.rng.random()<.81
        action=path[0] if use else proposal
        plan=[]
        if use:
            for k in range(1,len(path)):
                q=table[path[:k]]
                plan.append([self.cut+k,sig(q["end"]),path[k],dict(q["rr_legal"])[path[k]]])
            self.queue=plan.copy()
            self.commit=None
        data=dict(source=self.selected["id"],mode="root",kind=req["decision"]["kind"],
                  count=len(table)+len(steps)+1,cpu=lab.cpu()-start,
                  physical=sum(len(raw)+len(p) for p in [(),*table,*steps]),
                  depth=len(path),active=use,choices=all_paths,path=path,plan=plan,changed=action!=proposal)
        return receipt(req,action,reason="deep" if use else "retain",preview=req["preview"],
                       masked=proposal,deep=data,prior=record)

    def __call__(self,req):
        proposal,record=super().__call__(req)
        if not self.oracle or req["step"]<self.cut:
            return proposal,record
        if req["step"]==self.cut and req["decision"]["kind"] in ("route","rest","shop","card","smith"):
            return self.explore(req,proposal,record)
        if self.queue:
            t,state,action,name=self.queue.pop(0)
            use=bool(req["step"]==t and sig(req["public"])==state and
                any(c["id"]==action and c["action"]==name for c in req["decision"]["candidates"]))
            if not use:
                self.queue=[]
            else:
                self.commit=None
            return receipt(req,action if use else proposal,reason="follow" if use else "expire",
                       preview=req["preview"],masked=proposal,
                       deep=dict(mode="commit",use=use,changed=use and proposal!=action,expected=t))
        return proposal,record

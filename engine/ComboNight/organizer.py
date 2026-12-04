"""Pre-search organization of unordered sets, target assignments and approximate precedence."""
from actor_net import *
from itertools import combinations
class Organizer:
    def __init__(self,path,level="medium",exploration=False):
        self.scorer=ActorScore(path);self.level=level;self.exploration=exploration
    def __call__(self,b,request):
        assert "uids" not in b and "enemy_ids" not in b
        u,t,p=self.scorer.predict(b);hand=[i for i,c in enumerate(b["c"]) if c[3]==0]
        legal={};aux=[]
        for native,s,tar in b["legal"]:
            if s>=0:legal.setdefault(s,[]).append(tar)
            elif s==-2:aux.append(native)
        levels={"low":(8,20),"medium":(16,44),"high":(32,88)}
        lo,hi=levels[self.level];energy=b["g"][2]
        targets={}
        for i in hand:
            opts=legal.get(i,[])
            if not opts:opts=[j for j,e in enumerate(b["e"]) if e[2]>0]
            targets[i]=sorted(set(opts),key=lambda j:-float(t[i,j]) if j>=0 else 0)
        uncertainty=sum(abs(float(u[i]))<1.25 for i in hand)
        uncertainty+=sum(len(a)>=2 and a[0]>=0 and a[1]>=0 and float(t[i,a[0]]-t[i,a[1]])<.85 for i,a in targets.items())
        uncertainty+=sum(abs(float(p[i,j]))<.85 for i,j in combinations(hand,2))/max(1,len(hand))
        limit=min(hi,lo+round((hi-lo)*min(1,uncertainty/5)))
        # Beam states are unordered subsets of original public slots. Soft energy cost permits generators.
        beam=[((),0.,0)]
        for i in hand:
            price=max(0,b["c"][i][4]);new=[(s+(i,),w+float(u[i]),cost+price) for s,w,cost in beam]
            beam=sorted(beam+new,key=lambda z:-(z[1]-2.5*max(0,z[2]-energy)))[:20]
        base=beam[0][0];sets=[x[0] for x in beam]
        plans=[];seen=set()
        def add(sub,tag,change=None,reverse=None,auxiliary=-1,priority_flip=False,roll=False):
            sub=tuple(sorted(sub));ts={i:list(targets[i]) for i in sub}
            if change:
                i,j=change;ts[i]=[j]+[v for v in ts[i] if v!=j]
            edges=[];pri=sorted(sub,key=lambda i:(-sum(float(p[i,j]) for j in sub),i),reverse=priority_flip)
            for i,j in combinations(sub,2):
                margin=float(p[i,j]);a,z=(i,j) if margin>0 else (j,i)
                if reverse in ((i,j),(j,i)):a,z=z,a
                if abs(margin)>=.85 or reverse in ((i,j),(j,i)):edges.append([a,z,round(abs(margin),4)])
            signature=(sub,tuple((i,tuple(ts[i])) for i in sub),tuple(map(tuple,edges)),tuple(pri),auxiliary,roll)
            if signature in seen:return
            seen.add(signature);plans.append(dict(sub=sub,targets=[ts[i] for i in sub],edges=edges,priority=pri,aux=auxiliary,tag=tag,roll=roll))
        add(base,"actor_set",roll=True)
        # Even the lowest scoring card can enter an unlocked proposal. The salt is public and fixed.
        salt=int(request.get("explore_key",0));weak=sorted(hand,key=lambda i:float(u[i]))
        if weak:
            k=weak[salt%len(weak)] if self.exploration else weak[0]
            add(set(base)^{k},"unlock_use",roll=True)
        if len(sets)>1:add(sets[1],"next_set")
        target_alts=sorted(((float(t[i,a[0]]-t[i,j]),i,j) for i,a in targets.items() if i in base and a and a[0]>=0 for j in a[1:] if j>=0))
        if target_alts:
            _,i,j=target_alts[0];add(base,"unlock_target",(i,j))
        pairs=sorted(combinations(base,2),key=lambda q:abs(float(p[q])))
        if pairs:add(base,"unlock_order",reverse=pairs[salt%len(pairs)] if self.exploration else pairs[0])
        for a in aux:add(base,"native_aux",auxiliary=a,roll=True)
        add((),"end")
        for sub in sets[2:]:add(sub,"set_margin",roll=True)
        for _,i,j in target_alts[1:]:add(base,"target_margin",(i,j))
        for i,j in pairs[1:]:add(base,"order_margin",reverse=(i,j))
        for i in hand:add([i],"singleton_release",roll=True)
        for i,options in legal.items():
            for target in options:add([i],"native_card_target",(i,target),roll=True)
        add(base,"free_order",priority_flip=True)
        return dict(limit=limit,plans=plans,uncertain=uncertainty,confident=[i for i in hand if u[i]>2.20],use=[round(float(u[i]),3) for i in hand],
                    target_locks=int(sum(bool(len(v)>1 and v[0]>=0 and v[1]>=0 and t[i,v[0]]-t[i,v[1]]>.85) for i,v in targets.items())))


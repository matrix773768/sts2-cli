"""Analytic marginals over the public draw bag. No PRNG calls or seed fields."""
from collections import defaultdict,Counter
from functools import lru_cache
from itertools import groupby
class Pools:
    def __init__(self,table,tags):
        self.tags={e:frozenset(x) for e,x in tags.items()}
        self.names={g[:-1]:{k:tuple(sorted(v)) for k,v in t['laws'].items()} for g,t in table.items() if g.endswith('1')}
    @lru_cache(maxsize=1024)
    def sequence(self,g,kind,past,nextweak=0):
        # Once the bag is empty, only the last name can constrain its refill.
        allnames=self.names[g][kind]
        prior=tuple(x for x in past if x in allnames)
        n=len(prior)%len(allnames)
        used=set(prior[-n:]) if n else set()
        prev=past[-1] if past else ''
        if len(used)!=n:raise ValueError((kind,past))
        # Treat anonymous enemies with identical tags as exchangeable within
        # the observed and unobserved subgroups separately.
        def key(e):return tuple(sorted(self.tags[e])),e in used,e==prev
        cl=[tuple(v) for k,v in groupby(sorted(allnames,key=key),key=key)]
        full=tuple(map(len,cl))
        begin=tuple(0 if x[0] in used else len(x) for x in cl)
        init={prev:1.}
        if nextweak:init=dict(self.sequence(g,'Weak',past)[nextweak-1])
        state={(begin,e):p for e,p in init.items()}
        out=[]
        for _ in range(16 if kind!='Weak' else 3):
            totals=Counter()
            nxt=defaultdict(float)
            for (bag,last),w in state.items():
                refill=not any(bag)
                if refill:bag=full
                tags=self.tags.get(last,())
                avail=[0 if self.tags[c[0]].intersection(tags) else m-int(last in c and m==len(c)) for c,m in zip(cl,bag)]
                if not sum(avail):avail=list(bag)
                unit=w/sum(avail)
                for i,v in enumerate(avail):
                    if v:
                        name=cl[i][0]
                        nxt[bag[:i]+(bag[i]-1,)+bag[i+1:],name]+=v*unit
                        totals[i]+=v*unit
            dist=tuple(sorted((e,w/len(cl[i])) for i,w in totals.items() for e in cl[i]))
            assert abs(sum(x for _,x in dist)-1.)<1e-10
            out.append(dist)
            state=nxt
        return out
    def mixture(self,p,seen):
        g='Hive' if p['act']==2 else p['region']
        seen=[(r,e) for fl,r,e in seen if (fl>16)==(p['act']==2)]
        wk=tuple(e for k,e in seen if k=='Weak')
        normal=tuple(e for k,e in seen if k in ('Weak','Normal'))
        elite=tuple(e for k,e in seen if k=='Elite')
        rem=max(0,(2 if p['act']==2 else 3)-p['monster_visits'])
        assert len(normal)==p['monster_visits'] and len(elite)==p['elite_visits'],(seen,p['monster_visits'],p['elite_visits'])
        return dict(Weak=self.sequence(g,'Weak',wk)[:rem] if rem else [],
                    Normal=self.sequence(g,'Normal',normal,rem),Elite=self.sequence(g,'Elite',elite))

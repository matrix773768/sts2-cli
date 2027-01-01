"""Selective independent confirmation on the same public offers.
Resource scores are allocation features. Only native outcomes and supported C prices enter HP."""
from tactical7 import Reuse
from horizon7 import plus
from adaptive7 import rank
import supply7 as supply
from statistics import fmean
import math

def params(name):
    if name.startswith('V_'):
        _,profile,boost,focus,follow,depth,units,blend=name.split('_')
        return dict(design='second',restore=2,order='cash',policy=int(profile),boost=int(boost),
            focus=focus,follow=int(follow),depth=int(depth),units=int(units),blend=blend,roll=6,weight=.6)
    from venture7 import params
    return params(name)
def dispatch(q,cfg,plan,lane):
    if cfg['design']=='second':return Watch(q,cfg,plan,lane)
    from venture7 import dispatch
    return dispatch(q,cfg,plan,lane)

def near(x):return round(x,5)
def choose(v,margin):
    if v[0]is None:return 0
    best=max((i for i,y in enumerate(v)if y is not None),key=lambda i:near(v[i]))
    return best if near(v[best]-v[0])>margin else 0
def baseprice(cash,est,fraction=.6):
    return [None if a is None or b is None else a*(1-fraction)+fraction*b for a,b in zip(cash,est)]
def gaps(records,index,other):
    return [a['score']-b['score']for a,b in zip(records[index],records[other],strict=True)]
def error(pair):
    if len(pair)<2:return 0.
    m=fmean(pair)
    return math.sqrt(sum((x-m)**2 for x in pair)/(len(pair)*(len(pair)-1)))
def rates(v,net,records,preferred,margin):
    reference=v[preferred]
    pts={}
    for i,t in enumerate(v):
        if t is None or i==preferred:continue
        # How close is the candidate to changing the decision? How often do
        # neural, paired terminal evidence and the two sides of the draw disagree?
        pair=gaps(records,i,preferred)
        d=net[i]-net[preferred]
        m=fmean(pair)
        sd=error(pair)
        threshold=margin*(int(preferred==0)-int(i==0))
        gap=t-reference-threshold
        regret=max(0.,-gap)
        shift=min(abs(d-m),20)
        priority=(1.+sd+.22*shift)/(1.+regret)
        pts[i]=[gap,d,m,sd,priority]
    return pts
def hint(snapshot,kind,samples=2,key=976413):
    z,u,demands=snapshot
    if kind=='loose':z=z.loose()
    if kind=='fade':u=u._replace(exposed=0,strength=0)
    if kind=='flat':
        level=sum(t.incoming for t in demands)/2
        demands=tuple(t._replace(incoming=level)for t in demands)
    if kind=='mixed':
        z=z.forget(z.top+z.mix+z.bottom+z.discard)
    return supply.schedule(z,u,demands,samples,.13,key)
def profile(s):
    z,u,demands=s
    return [len(z.top),len(z.mix),len(z.discard),u.hp,u.exposed,u.strength,u.clock,demands[0].incoming,demands[0].energy]
def pressure(s):
    return any([s[0].top,s[1].exposed,s[1].strength,s[1].clock,len(s[0].mix)<10,s[1].hp<90])

def agenda(q):
    return [i for i,r in enumerate(q)if r is not None]

class Watch(Reuse):
    def candidates(self):
        return plus(self.q,super().candidates(),self.cfg['boost'])
    def update(self,msg):
        if not self.steps:
            self.first=msg['columns'][0]  # one common target for the priority heuristic
        return super().update(msg)
    def select(self,v,records):
        cfg=self.cfg
        self.hints={};chosen=self.provisional;mode=cfg['focus']
        priorities=self.rates=rates(v,self.net,records,chosen,cfg['margin'])
        available=agenda(v)
        if mode=='uniform':return available
        if mode=='blind':
            # Only menu position and step, without neural prices or rollout observations.
            rest=available[1:];j=(self.q['step']+len(rest)//2)%len(rest)
            return [0]+(rest[j:]+rest[:j])[:2]
        if mode=='weak':
            s=sorted(available,key=lambda i:-self.rollout[i])
            return list(dict.fromkeys([0]+s))[:3]
        assert mode in ('gap','near','full','loose','fade','flat','mixed','none','confirm')
        if mode not in ('near','gap','none','confirm'):
            # Coarse forecast for the same candidate-specific boundaries;
            # drive the next query, never substitute for a terminal.
            previews={i:supply.native(self.first[i]['bound'])for i in available if self.first[i]['hp']is None}
            previews={i:z for i,z in previews.items()if z is not None}
            if chosen in previews and len(previews)>1 and any(map(pressure,previews.values())):
                solved={}
                for i,s in previews.items():
                    if s not in solved:solved[s]=hint(s,mode)
                    self.hints[i]=[profile(s),solved[s]]
                for i,x in priorities.items():
                    if i in previews:
                        a,b=previews[i],previews[chosen]
                        h,g=solved[a],solved[b]
                        uplift=self.first[i]['c_hp']-self.first[chosen]['c_hp']+g['loss']-h['loss']
                        shock=2*abs(h['avoid']-g['avoid'])+abs(h['extend']-g['extend'])
                        x[4]+=(.38*min(12,max(0,uplift))+.15*min(8,abs(x[1]-uplift))+shock)/(1+abs(x[0])*.45)
                        x.append(uplift)
        def score(i):
            a=priorities[i]
            return -abs(a[0])if mode=='near'else a[4]
        ranked=sorted(priorities,key=score,reverse=True)
        return list(dict.fromkeys([chosen,0]+ranked))[:3]
    def proceed(self,x):
        cfg=self.cfg;roundnum=len(self.steps)
        if roundnum==1:
            self.net=x['values']
            self.firstpick=rank(self.net,cfg['margin'])[1]
            if self.net[0]is None:return self.end(0,values=self.net,reason='incomplete')
            if any(all(r.get('hp')and r['hp']>0 for r in col)for col in x['evidence']):
                return self.end(self.firstpick,values=self.net,reason='win')
            valid=agenda(self.net)
            if len(valid)<2:return self.end(0,values=self.net,reason='none')
            return self.more(valid,cfg['roll'],0,1,cfg['policy'],224,1)
        if roundnum==2:
            self.rollout=[None]*len(self.words);records=[None]*len(self.words)
            for i,v,col in zip(x['job']['indices'],x['values'],x['evidence'],strict=True):
                self.rollout[i]=v;records[i]=col
            self.pooled=baseprice(self.net,self.rollout)
            if self.pooled[0]is None or len(agenda(self.pooled))<2:
                return self.end(self.firstpick,values=self.net,reason='limit')
            self.provisional=choose(self.pooled,cfg['margin'])
            focus=self.select(self.pooled,records)
            n0=len(agenda(self.pooled))
            self.focus=focus
            if not cfg['units']:return self.finish(self.pooled)
            # Equal total sample target per eligible offer, including on holds.
            reps=max(1,round(cfg['units']*n0/len(focus)))
            return self.more(focus,reps,cfg['depth'],2,cfg['follow'],224,1)
        assert roundnum==3
        return self.revise(x)
    def revise(self,x):
        cfg=self.cfg
        result=list(self.pooled)
        for i,v in zip(x['job']['indices'],x['values'],strict=True):
            if v is None:continue
            k=len(x['job']['keys'])
            if cfg['blend']=='pool':
                m=(self.rollout[i]*cfg['roll']+k*v)/(cfg['roll']+k)
                result[i]=.4*self.net[i]+.6*m
            elif cfg['blend']=='half':
                result[i]=.4*self.net[i]+.3*(self.rollout[i]+v)
            elif cfg['blend']=='triple':
                result[i]=.20*self.net[i]+.4*self.rollout[i]+.4*v
            elif cfg['blend']=='late':
                result[i]=.2*self.net[i]+.8*v
            else:
                assert cfg['blend']=='raw'
                result[i]=v
        return self.finish(result)
    def finish(self,result):
        return self.end(choose(result,self.cfg['margin']),values=result,initial=self.firstpick,
            base=self.provisional,prior=self.pooled,priority={str(i):v for i,v in self.rates.items()},
            windows={str(i):v for i,v in self.hints.items()},focus=self.focus)

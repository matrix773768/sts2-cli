"""Small, replayable laboratory requests. The lower and upper readers never call the candidate generator."""
from site7 import *
from functools import lru_cache
@contextmanager
def serve(tag):
    d=OUT/'build'/tag;f=d/'serve.exe'
    assert get(d/'meta.json')['sha']==digest(f)
    with subprocess.Popen([f,G1],stdin=-1,stdout=-1,env=dict(os.environ,MODELS_N5=old.weights(MODELS),RUST_MIN_STACK='16777216'))as p:
        try:yield p
        finally:
            if p.poll()is None:p.stdin.close()
            if p.wait():print('server exit',p.returncode)
def ask(p,r,cmd,argv):
    t=cpu(p);v=old.ask(p,r,cmd,argv);v['cpu']=cpu(p)-t
    return v
def band(p,r,s,cap=8000,law=760,style=0,b=14,t=1,goal=INF,log=0):
    z=ask(p,r,'band7',[*s,cap,law,style,b,t,goal,log])
    assert z['O7'][0][0]<=z['O7'][0][1]and z['M7'][0][2]<=cap
    return z
def ratio(x):return str(F(x,Q))if x!=INF else ''
def diag():
    for pos in (53,126,313,478,72,392,231):
        r,s,y=pilot.diagnostic(pos)
        yield str(pos),r,s,58,get(R6/f'bench/b/{pos}.gz')['full']['O'][0][1:3]
    r,_,_=pilot.diagnostic(392)
    for u in past('controls/missed.gz'):yield '392-'+str(u['k']),r,u['s'],58,[0,0]
    for j,t in enumerate(past('checks/deep.gz')[-1]['path'][1:],1):yield f'392-1520+{j}',r,t['s'],58,[0,0]
    for row in tab('DEVROOM.csv'):
        if not row['gap']:continue
        i,k,b,j=(int(row[x])for x in ('i','k','b','step'))
        r=group('pilot')[i]
        v=get(f'scan/{i}-{k}.gz')['games'][str(b)]
        s=old.roots(v)[j]['s']
        u=next(x for x in get(f'reference/{i}-{k}.gz')['items']if x['label']==str(b)and x['step']==j)
        yield f'dev{i}-{k}-{b}-{j}',r,s,b,u['b']['O'][0][1:3]
DRINK={82,84,85,86,87,92,94,95,96,97,118,119}
DROP={83,91}
class Read:
    def __init__(self,rd,v,allrows=False,legacy=False):
        self.items=DRINK-{118,119} if legacy else DRINK|DROP
        self.rd=rd;self.count=Counter();self.graph={};self.d={}
        for b,t,a,l,h,w,pots,*s in v.get('V',[]):
            assert len(s)==387 and 0<=l<=h<=INF and (h==INF or a<=255)
            key=(b,t,tuple(s));value=(a,l,h,w,pots)
            assert self.d.setdefault(key,value)==value
        self.lower=lru_cache(None)(self.l)
        self.upper=lru_cache(None)(self.u)
        if allrows:assert len(self.d)==v['M7'][-1][2]
    def l(self,k):
        b,t,s=k
        if won(s)or k not in self.d:return 0
        l=self.d[k][1];self.count['state_l']+=1
        if not l:return 0
        menu=self.rd.menu(s);assert menu
        for a in menu:
            c,z=words(self.rd.p,self.rd.r,s,'charge',a)
            self.count['legal']+=1
            if c*Q>=l:continue
            fee,dr,turn,d,law=self.rd.step(s,a)
            assert fee==c and turn==z and d==sum(law.values())
            assert d*l<=d*c*Q+sum(w*self.lower((b-1,t-turn,y))for y,w in law.items())
            self.count['rows_l']+=len(law)
        return l
    def u(self,k):
        b,t,s=k
        if won(s):return F(),0,0
        assert b>=1 and t>=0 and k in self.d
        a,l,h,w,pots=self.d[k];assert a in self.rd.menu(s)and h<INF
        c,dr,turn,d,law=self.rd.step(s,a)
        cost=F(c);maxc=0;maxp=0
        for y,n in law.items():
            v,top,p=self.upper((b-1,t-turn,y))
            cost+=F(n,d)*v;maxc=max(maxc,top);maxp=max(maxp,p)
        assert w==c+maxc and l<=cost*Q<=h and pots==maxp+int(a in self.items)
        self.graph[k]=[a,c,turn,d,law];self.count['state_u']+=1;self.count['rows_u']+=len(law)
        self.count['forks']+=len(law)>1
        return cost,w,pots
    def finish(self):
        self.lower.cache_clear();self.upper.cache_clear()
def checkband(rd,s,b,t,v):
    a=Read(rd,v,True);k=(b,t,tuple(s));l,h,act,top,pots=v['O7'][0]
    assert a.lower(k)==l
    if h<INF:
        cost,worst,p=a.upper(k);assert wmatch(a.d[k],v['O7'][0]) and worst==top and pots==p
        a.count['cert']+=1
    a.finish();return a.count
def wmatch(row,z):
    a,l,h,w,m=row
    return list(z)==[l,h,a,w,m]

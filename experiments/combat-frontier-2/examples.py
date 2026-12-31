"""Independently solve conditional subgames over primitive OP rules.
Only condition on the first revealed hand in common. Later adaptive policies
may change the draw law. Never assume identical paths or identical continuations.
"""
from review_t import *
from contextlib import closing
from functools import lru_cache
cases={
    'cal':None,
    'save':('U21',1,18,'1','true'),
    'buy':('U21',3,18,'2','true'),
    'spend':('U21',2,15,'2','true'),
    'risk':('U21',2,18,'1','true'),
    'miss':('plan0',2,22,'2','false'),
    'draw':('F20',5,18,'1','true'),
    'guard':('U21',5,22,'1','true')}
def getrow(name):
    if name=='cal':
        return dict(i=0,a=28,start=58,hp=28,phase=2,force=7,weak=0,shield=0,vuln=0,special=0,hand='SSSDD',bag='SSDD',energy=3,block=0,x='ssde',y='sdde',t=3,reach=None)
    spec=cases[name]
    [r]=[r for r in rows(D/'EXAMPLES.csv') if (r['src'],int(r['i']),int(r['a']),r['cat'],r['good'])==spec]
    return r
def solve(name):
    ready()
    r=getrow(name)
    i,a=int(r['i']),int(r['a'])
    op=engine(i)
    def hand(key):return tuple(r[key].count(k)for k in op.LET)
    j=i if i<5 else (0,4)[i-5]
    hp,m,s,w,b,v,f,e,d=[int(r[k])for k in ('hp','phase','force','weak','shield','vuln','special','energy','block')]
    root=((j,hp,0,v,0,m,s,w,b,0,f),hand('hand'),hand('bag'),e,d)
    def word(seq):return op.word(int(''.join('%x'%'_s_b_deh_i_p_rfV'.index(k) for k in seq),16))
    t=18 if name=='miss' else 12 if a in (18,19,22)else 14
    label='k'+str(op.width(a,t))
    first=1
    with closing(op.DP(label))as q:
        def ask(key,depth,full=False):
            nonlocal first
            g,h,bag,en,block=key
            l,u,z,path,c,st,menu,_=q.call(first,a,depth,g,bag,h,en,block,full)
            first=0
            assert l==u,(l,u,key,depth)
            return F(l),path,c,menu
        @lru_cache(None)
        def play(key,depth):
            assert depth
            val,path,c,_=ask(key,depth)
            fee,branches,den=step(op,a,key,path)
            assert fee==c
            dist=Counter()
            advance=int(path[-1]=='E')
            for n,y in branches:
                if y is None:dist[1,c]+=F(n,den)
                else:
                    for (turns,pay),p in play(y,depth-advance)[1].items():dist[advance+turns,pay+c]+=F(n,den)*p
            assert sum(dist.values())==1 and sum(k[1]*p for k,p in dist.items())==val
            return path,dist
        vstar,optimal,fee,menu=ask(root,t,True)
        assert set(menu)==set(op.segments(a,root[0],root[1],e,d))
        def analyze(seq):
            p=word(seq);assert p[-1]=='E'
            c,u,h=menu[p];assert u==h
            x,bs,den=step(op,a,root,p)
            assert x==c and all(y is not None for k,y in bs)
            dist=Counter()
            strata={}
            for w,y in bs:
                rr=F(w,den)
                nxt,dis=play(y,t-1)
                for k,v in dis.items():dist[k]+=rr*v
                key=(y[0][5],op.hand(y[1]),op.hand(y[2]))
                assert key not in strata
                strata[key]=dict(p=str(rr),pay=str(sum(k[1]*v for k,v in dis.items())),pick=' '.join(nxt),kill1=str(sum(v for k,v in dis.items()if k[0]==1)))
            future=sum(k[1]*v for k,v in dist.items())
            assert future+c==F(u)
            zero=sum(v for (m,h),v in dist.items()if h==0)
            return dict(seq=seq,now=c,future=str(future),total=str(F(u)),zero=str(zero),fail_mean=str(future/(1-zero))if zero<1 else None,
                schedule=[[k,h,str(v)]for(k,h),v in sorted(dist.items())],
                kill_by=[str(sum(v for (k,_),v in dist.items()if k<=d))for d in range(1,6)]),strata
        x,u=analyze(r['x'])
        y,z=analyze(r['y'])
        assert u.keys()==z.keys()
        outcomes=[]
        for k in u:
            left,right=u[k],z[k]
            assert left['p']==right['p']
            gain=x['now']-y['now']+F(left['pay'])-F(right['pay'])
            outcomes.append(dict(intent=k[0],hand=k[1],bag=k[2],x=left,y=right,x_minus_y=str(gain)))
        assert sum(F(d['x_minus_y'])*F(d['x']['p'])for d in outcomes)==F(x['total'])-F(y['total'])
        result=dict(name=name,condition=r,depth=t,engine=digest(op.K/f'build/{label}/dp.exe'),exact=str(vstar),opt=' '.join(optimal),x=x,y=y,by=outcomes,n=play.cache_info().misses)
        print(name,'n',result['n'],float(vstar),result['opt'],[(c['now'],*(round(float(F(c[k])),5)for k in ('future','zero'))) for c in (x,y)],'gap',float(F(x['total'])-F(y['total'])),flush=True)
        dump(W/f'witness-{name}.json',result)
if __name__=='__main__':
    if len(sys.argv)>1:solve(sys.argv[1])
    else:
        for label in cases:
            if (W/f'witness-{label}.json').exists():continue
            ret=subprocess.run([sys.executable,'-B',__file__,label])
            if ret.returncode:print('failed',label,ret.returncode,flush=True)

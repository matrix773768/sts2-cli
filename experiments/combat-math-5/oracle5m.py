"""Independent physical multiplicities, exhaustive primitive paths and G for the scoped decks."""
from ctx5 import *
from functools import lru_cache
from math import prod
def G(g,b,omit=False):
    if not any(g[1:3]):return 0.
    eff=[max(1.,g[j+1]+.82*g[j+8]-5.3*g[j+3])if g[j+1]else 0. for j in range(2)]
    n=sum(b);total=max(1.,sum(eff)-((b[0]*5./n-2.)*2 if n>=5 else 0))
    rate=13.6;out=0.
    for k in range(10):
        alive=min(1.,max(0.,.5+(total-rate*(k+.91))/(rate*1.2)))
        if not alive:break
        hit,(y,)=rules4.end(g,0)
        if all(eff):
            hit-=max(min(1.,max(0.,.5+(rate*(k+1)-eff[j])/(rate*1.3)))*prod(rules4.attack(g,j))for j in range(2))
        if k or not omit:out+=alive*max(.5,hit-3.4-1.65)
        g=y
    return out+total*.012
def stock(a):return (5,4,1,0,0,0,0,1,int(a==12),0)
def discard(a,h):return tuple(v-(h[j]if j!=3 else 0)for j,v in enumerate(stock(a)))
def deals(a,b):
    n=sum(b);pool=b if n>=5 else discard(a,b)
    pre=dp.Z if n>=5 else b
    cards=[j for j,m in enumerate(pool)for _ in range(m)]
    out=Counter()
    for hand in rules4.combinations(cards,5-sum(pre)):
        h=list(pre);left=list(pool)
        for j in hand:h[j]+=1;left[j]-=1
        out[tuple(h),tuple(left)]+=1
    return out
def moves(g,h,e):
    for j,fee,word in [(0,1,'S'),(1,1,'D'),(2,2,'B'),(7,1,'R'),(8,0,'L')]:
        if h[j]and e>=fee:
            if j in (0,2):
                for k in range(2):
                    if g[k+1]:yield word+str(k)
            else:yield word
def sequences(g,h,e,d,path=()):
    yield path+('E',),g,h,e,d
    for k in moves(g,h,e):
        if k=='L':y,r,ee,dd=g,dp.change(h,8,-1),e+2,d
        else:y,r,ee,dd,_=rules4.step(4,g,h,e,d,k)
        if k=='R'or rules4.dead(y):yield path+(k,),y,r,ee,dd
        else:yield from sequences(y,r,ee,dd,path+(k,))
def node(a,st):
    g,h,b,e,d=st
    def amount(policy,t):return sum(w[t]*w['p']for w in policy)
    def best(policies,t):
        return min(policies,key=lambda q:(amount(q,t),amount(q,'S'),amount(q,'K')))
    def inner(g,h,b,e,d,can_draw):
        deterministic={};rolls=[];paths=0
        for path,y,r,ee,dd in sequences(g,h,e,d):
            paths+=1;paid=3*path.count('L')
            if path[-1]=='R':
                assert can_draw
                pool=b if sum(b)else dp.change(discard(a,r),7,-1)
                assert min(pool)>=0 and sum(pool)>0
                choices={k:[]for k in 'KS'}
                for j,w in enumerate(pool):
                    if not w:continue
                    rr=dp.change(r,j,1);left=dp.change(pool,j,-1)
                    more,_,_=inner(y,rr,left,ee,dd,False)
                    for t in 'KS':
                        single=more[t][0]
                        choices[t].append(dict(single,p=F(w,sum(pool)),path=path+single['path'],
                            K=paid+single['K'],S=paid+single['S'],blood=single['blood']+paid,draw=j))
                rolls.append(choices);continue
            death=sum(1<<j for j in range(2)if g[j+1]and not y[j+1])
            if any(y[1:3]):
                loss,(s,)=rules4.end(y,dd);tail=G(s,b)
            else:loss=0;s=None;tail=0.
            z=dict(p=F(1),path=path,death=death,blood=paid,hit=loss,energy=ee,guard=dd,survivors=s,left=b,
                tail=tail,K=paid+loss,S=paid+loss+tail,draw=-1)
            deterministic.setdefault((s,loss,paid),[z])
        plain=list(deterministic.values())
        masks={}
        for i in range(4):
            opts=[q for q in plain if q[0]['death']==i]
            if opts:masks[str(i)]={t:best(opts,t)[0]for t in 'KS'}
        return {t:best(plain+[v[t]for v in rolls],t)for t in 'KS'},masks,paths
    opt,masks,paths=inner(g,h,b,e,d,True)
    for t,policy in opt.items():
        assert sum(x['p']for x in policy)==1
        assert len({z['path'][:z['path'].index('R')+1]for z in policy if 'R'in z['path']})<=1
    vals={t:float(amount(opt[t],t))for t in 'KS'}
    for w in [*opt.values(),*[list(q.values())for q in masks.values()]]:
        for x in w:x['p']=str(x['p'])
    return dict(values=vals,opt=opt,masks=masks,paths=paths)
def test_known(u,a,st):
    o=node(a,st)
    for k,t in enumerate('KS'):
        v=float(u.ask(trial4.query(st,64,a,2,20+k)))
        assert abs(v-o['values'][t])<1e-9,(v,o,t,st)
    return o
def diff():
    u=Engine5('joint')
    try:
        data={r['name']:r for r in read(Z5/'dev.gz')+read(Z5/'new.gz')}
        for name in ['P10','976065','961382','955071','959483','P03','N01','N05','N02']:
            path=f'windows/{name}.gz'
            if (Z5/path).exists():continue
            r=data[name];a=r['mask']
            def fetch(k):
                q=read(Z5/(f'study/{name}-{k}1.gz'if name.startswith('N')else f'pilot/{name}-{k}.gz'))
                return {raw([g,b]):v for g,b,v in q['events']}
            k=fetch('K');s=fetch('S')
            # Deterministic selection in common support. Span different bag sizes and HP.
            vals=sorted(k.keys()&s.keys(),key=lambda t:(sum(json.loads(t)[1]),sum(json.loads(t)[0][1:3]),t))
            out=[]
            for pos in sorted(set([0,len(vals)//2,len(vals)-1])):
                key=vals[pos];g,b=map(tuple,json.loads(key))
                hands=deals(a,b);den=sum(hands.values());results=[];expect={'K':G(g,b,True),'S':0.}
                for (h,left),w in hands.items():
                    st=(g,h,left,3,0);ans=test_known(u,a,st)
                    for t in 'KS':expect[t]+=w/den*ans['values'][t]
                    results.append(dict(h=h,b=left,w=w,**ans))
                assert abs(expect['K']-k[key])<1e-9 and abs(expect['S']-s[key])<1e-9,(name,g,b,expect,k[key],s[key])
                out.append(dict(a=a,g=g,b=b,den=den,original=G(g,b),rest=G(g,b,True),k=k[key],s=s[key],hands=results))
            print(name,len(vals),len(out),sum(len(w['hands'])for w in out))
            put5(path,out)
    finally:u.close()
if __name__=='__main__':diff()

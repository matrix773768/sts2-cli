"""Controlled values only. Never feed unobserved results to physical play."""
from wire6 import *
import math,statistics
from fractions import Fraction as F
SHIFTS=(0,104729,1013,32749,8191,1657,173,15731,9929,3169,5113)
def menu_at(ticket):
    a,rem=divmod(ticket,32*31);b,c=divmod(rem,31)
    pool=list(range(1,34))
    return [pool.pop(i)for i in (a,b,c)]
def ranks(total,n,shift):
    assert total%n==0
    size=total//n
    return [j*size+(size//2+shift)%size for j in range(n)]
def bench(u,g,s,act):
    return list(map(float,u.call(g,'bench',s,act,12000)))
def value(u,g,t):
    q,_=u.plan(g,t,1)
    assert 'value'in q
    return [q['value'],q['edges'],q['ns']]
def root(u,g):
    s=g.init;direct=bool(g.count[76])
    a=next(t for t in u.menu(g,s)if isdrink(s,t)or 1<=t<=64 and g.data[(t-1)//4][0]==76)
    profiles=[];u.shift=0
    for i in range(3):
        for act in [a,next(k for k in u.menu(g,s)if k and k<=64 and k!=a)]:
            profiles.append([act,bench(u,g,s,act)])
    start=clock2(u)
    if direct:
        price,_,_,d,steps=u.step(g,s,a)
        assert price==0 and d==33 and len(steps)==d
        vals={t[139]:value(u,g,t)for w,t in steps}
    else:
        def post(opts,p):
            ticket,d,*x=map(int,u.call(g,'offer',s,a,*opts))
            assert d==32736 and menu_at(ticket)==opts and u.menu(g,x)==[98,99,100,101]
            fee,_,_,den,[(w,t)]=u.step(g,x,98+p)
            assert w==den==1 and fee==0
            return t
        vals={}
        for i in range(1,34):
            others=[k for k in range(1,34)if k!=i]
            t=post([i,*others[:2]],0)
            assert t==post([others[-1],i,others[-2]],1)
            vals[i]=value(u,g,t)
        skip=post([1,2,3],3);assert skip==post([3,4,5],3)
        vals[0]=value(u,g,skip)
    result=cost2(start,clock2(u))
    q={i:F(v[0]) for i,v in vals.items()}
    assert len(q)==33+int(not direct)
    if direct:
        total=33;truth=sum(q.values())/33
        choose=lambda i:q[i+1]
    else:
        total=32736;choose=lambda i:min(q[k]for k in [0,*menu_at(i)])
        ordered=sorted(min(q[0],q[i])for i in range(1,34))
        truth=sum(v*math.comb(32-i,2)for i,v in enumerate(ordered))/math.comb(33,3)
        assert truth==sum(choose(i)for i in range(total))/total
    sample=[];real=[]
    for offset in SHIFTS:
        group=ranks(total,3,offset);approx=sum(map(choose,group))/3
        sample.append([offset,group,float(approx),float(approx-truth)])
        u.shift=offset;t=clock2(u)
        w,rep=u.plan(g,s,1);elapsed=cost2(t,clock2(u))
        real.append([offset,w['path'],w['value'],w['edges'],w['generated'],elapsed['cpu'],elapsed['wall']])
    u.shift=0
    return dict(action=a,direct=direct,truth=str(truth),value=float(truth),q=vals,totals=result,total=total,
        approx=sample,real=real,micro=profiles,mae=statistics.mean(abs(t[-1])for t in sample),
        changed=sum(v[1][0]!=real[0][1][0]for v in real[1:]))
def run(tag):
    sub=[r for r in cases()if r['case']in ('G06','G08','G11','G17')]
    data=actual(sub)
    out={}
    with worker(tag)as u:
        for r in sub:
            g=Game6(data[r['entry']]['f']);v=root(u,g)
            out[r['case']]=v
            print(r['case'],v['action'],v['value'],v['mae'],v['changed'],v['real'][0],v['approx'][0])
    save('integration/'+tag+'.gz',out)
if __name__=='__main__':run(sys.argv[1])

"""Evaluate the unchanged v30/G1 decision function under all physical public outcomes.
The policy, the SOLVE-8 transition service and the independent OP reader are separate.
"""
from tlink import *
from math import comb
from collections import Counter
def slim(s):return [(i,v)for i,v in enumerate(s)if v]
def word(q):
    return list(q[2].to_bytes(q[3],'little'))
def bits(n):return sum(n.to_bytes(16,'little'))
def first(g):
    c=g.init[0]+g.init[1]
    v=list(c.to_bytes(16,'little'))
    ids=[1<<(8*j)for j,k in enumerate(v) for _ in range(k)]
    cnt=Counter(map(sum,itertools.combinations(ids,5)))
    den=comb(len(ids),5)
    assert cnt[g.init[0]]>0 and den==sum(cnt.values())
    return [((k,c-k,0,*g.init[3:]),w,den)for k,w in cnt.items()]
def open_g(i,a,hp,h,obs):
    for j in range(410001,411001):
        k,s=opt(i,a,j);req=dict(seed=s,init=True)
        f=ma.m.open_live(obs,req)
        if f['board']['enemies'][0]['hp']!=hp:continue
        gate=ma.live_gate(f,h.u)
        if gate:raise ValueError((i,a,hp,gate))
        g=ma.m.Game8(f)
        assert g.x[121]==0 and not g.init[124] and g.init[3]==hp
        assert ma.m.compare8(g,g.init,h.u,f)
        return g,s
    raise ValueError('HP')
def transitions(h,g,s,path):
    paid=0
    for k,a in enumerate(path):
        c,d,t,den,ys=h.u.step(g,s,a)
        assert sum(w for w,z in ys)==den and den>0
        paid+=c
        if k+1<len(path):
            assert len(ys)==1 and ys[0][1][3]>0,(slim(s),path,k,c,d,t,den,len(ys))
            s=ys[0][1]
        else:return paid,d,t,den,ys
    raise ValueError('empty')
def visit(h,g,s):
    q,_=ma.decide(h.h,g,s,h.u,'S',0)
    path=q['path']
    menu=[word(r)for r in q['report']['F'] if r[0]==0]
    assert len(menu)==q['m'] and menu[q['j']]==path,(q['m'],q['j'],path,menu)
    paid,d,t,den,ys=transitions(h,g,s,path)
    assert paid==q['fee'],(paid,q['fee'])
    return [path,menu,paid,t,den,ys,q['quote'],q['ns']]
def runone(i,a,hp,h,obs,tag,limit):
    ready()
    name=W/f'{tag}-{i}-{a}-{hp}'
    path=name.with_suffix('.json')
    if path.exists():return read(path)
    g,m=open_g(i,a,hp,h,obs)
    records={}
    states={};order=[]
    def ident(s):
        if s not in states:
            states[s]=len(states)
            order.append(s)
        return states[s]
    opens=[(ident(s),w,d)for s,w,d in first(g)]
    todo=Counter({j:w/d for j,w,d in opens})
    info=dict(i=i,a=a,hp=hp,tag=tag,master=m,code=g.code,initial=slim(g.init),deck=g.tags,opens=opens,start=now())
    cost=0.;won=0.;quote=0.;ns=0;count=0
    zero=0;menus=0;rounds=[]
    st=time.perf_counter();time1=0
    with gzip.open(name.with_suffix('.gz'),'xb',compresslevel=2)as f:
        f.write(orjson.dumps(info)+b'\n')
        for j in range(1,35):
            if not todo:break
            if limit>0 and len(records)>=limit:break
            after=Counter()
            for en in range(3,-1,-1):
                act=Counter()
                for x,p in todo.items():
                    s=order[x]
                    assert s[21]<=en and p>0 and s[3]>0
                    if s[21]<en:act[x]+=p;continue
                    if x not in records:
                        ab,mn,c,t0,d,ys,raw,dur=visit(h,g,s)
                        out=[(k,-1 if u[3]==0 else ident(u))for k,u in ys]
                        line=[x,slim(s),ab,mn,c,t0,d,out,raw]
                        f.write(orjson.dumps(line)+b'\n')
                        records[x]=(c,t0,d,out)
                        menus+=len(mn)
                        ns+=dur
                        if len(records)%1000==0:
                            ready(False)
                            if time.perf_counter()>time1+40:
                                time1=time.perf_counter()
                                print('T',i,a,hp,j,len(records),len(order),round(cost,6),round(won,6),round(time1-st,1),flush=True)
                    c,end,d,out=records[x]
                    count+=1
                    cost+=p*c
                    for weight,x2 in out:
                        if x2<0:won+=p*weight/d
                        elif end:after[x2]+=p*weight/d
                        else:
                            assert order[x2][21]<en,(slim(s),x2,slim(order[x2]))
                            act[x2]+=p*weight/d
                todo=act
            assert not todo
            todo=after
            assert abs(won+sum(todo.values())-1)<1e-8
            rounds.append([j,cost,won,len(records),len(order),len(todo),ns])
            print('turn',i,a,hp,j,len(records),len(order),round(cost,7),round(won,6),round(time.perf_counter()-st,2),flush=True)
    info.update(J=cost,won=won,mass=sum(todo.values()),n=len(records),menus=menus,segments=count,cpu_actor_ns_wall=ns,
        end=now(),wall=time.perf_counter()-st,rounds=rounds,sha=digest(name.with_suffix('.gz')))
    dump(path,info)
    return info
def run(tag,i,a,lim=0,only=0):
    i,a,lim,only=map(int,(i,a,lim,only))
    verify()
    with closing(ma.E58()) as h,closing(Live(opt(i,a,0)[0])) as obs:
        for hp in map(int,health(i,a).split(',')):
            if only and only!=hp:continue
            runone(i,a,hp,h,obs,tag,lim)
if __name__=='__main__':run(*sys.argv[1:])

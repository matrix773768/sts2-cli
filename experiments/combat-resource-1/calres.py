"""Answer-free proposal enumeration on a previously published calibration root only."""
from resourceenv import *
from fractions import Fraction as Q
from functools import lru_cache
def run():
    sys.path.insert(0,str(HOME.parent/'combat-solve-9'))
    import common9 as c
    from policyread8 import terminal,subject
    v=next(v for v in c.eligible().values()if str(v['rank'])=='21585')
    g,s=subject(v);n=g.code[1]
    with c.worker8('end8')as u:
        @lru_cache(None)
        def base(t):
            w,k=map(int,u.call(g,'greedy',t,180,2))
            return tuple(w.to_bytes(k,'little'))
        @lru_cache(None)
        def edge(t,a):
            h,draw,end,d,rows=u.step(g,t,a)
            assert sum(w for w,z in rows)==d>0 and all(w>0 for w,z in rows)
            return h,draw,end,d,rows
        @lru_cache(None)
        def actions(t):return u.menu(g,t)
        @lru_cache(None)
        def work(t,path):
            fee=0
            for i,a in enumerate(path):
                if a not in actions(t):return None
                h,draw,end,d,rows=edge(t,a);fee+=h
                if i+1<len(path):
                    if end or draw or len(rows)!=1 or terminal(rows[0][1]):return None
                    t=rows[0][1]
            return fee,d,rows
        @lru_cache(None)
        def tail(t):return Q() if terminal(t)else value(t,base(t))
        @lru_cache(None)
        def value(t,path):
            row=work(t,path)
            if not row:return None
            h,d,edges=row
            return h+sum(w*tail(y)for w,y in edges)/d
        def paths(t,k):
            if not k:
                if 0 in actions(t):yield (0,)
                return
            for a in actions(t):
                if not a:continue
                _,draw,end,_,r=edge(t,a)
                if not draw and not end and len(r)==1 and not terminal(r[0][1]):
                    for suffix in paths(r[0][1],k-1):yield (a,)+suffix
        cards=len(base(s))-1
        heads=sorted(set(paths(s,cards))|{base(s)})
        starts={a:work(s,a)for a in heads}
        edges={z for a in heads for _,z in starts[a][2]if not terminal(z)}
        follows=sorted({p for z in edges for p in paths(z,cards)})
        @lru_cache(None)
        def price(a,b,j):
            h,d,rows=starts[a];mass=0;cost=Q()
            for w,t in rows:
                q=value(t,b)if not terminal(t)and (j==-1 or not ((t[0]>>(j*8))&255))else None
                cost+=w*(tail(t)if q is None else q)
                if q is not None:mass+=w
            return h+cost/d,Q(mass,d)
        rows=[]
        for a in heads:
            if a==base(s):continue
            for b in follows:
                for j in range(-1,n):
                    x,l=price(base(s),b,j);y,r=price(a,b,j)
                    z,t=value(s,base(s)),value(s,a)
                    rows.append(dict(a=a,b=b,absent=j,price=list(map(str,[z,t,x,y])),
                           hit=list(map(str,[l,r])),both=(t>z and x>z>y),gain=float(z-y)))
        rows.sort(key=lambda x:-x['gain'])
        res=dict(base=base(s),heads=heads,follows=follows,blind=rows,states=tail.cache_info().misses,
             steps=edge.cache_info().misses,strict=sum(x['both']for x in rows))
        info(save('answers.gz',orjson.dumps(res)),len(heads),len(follows),len(rows),res['strict'],res['states'],res['steps'])
        # Only now compare generated rows to the reference.
        reference=read(SOLVE)
        a,b=reference['phases'][1]['start'],reference['phases'][0]['start']
        found=[]
        for i,x in enumerate(rows):
            if list(x['a'])==a and list(x['b'])==b:
                check=next(y for y in reference['samples']if y['absent']==x['absent'])
                assert x['price']==reference['base']+check['values']
                if x['absent']==-1 or x['hit']==['5/21']*2:found.append([i+1,x])
        info(found,rows[0])
        assert len(found)>=2
        save('cal.json',dict(found=found,first=rows[0],answers=digest(OUT/'answers.gz')))
if __name__=='__main__':run()

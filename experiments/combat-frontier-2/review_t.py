"""Independent OP3/4 physical count reader for public v30 policy graphs."""
from lab import *
from collections import Counter
import orjson
def engine(i):
    v=3 if i<5 else 4
    sys.path.insert(0,str(E.parent/f'combat-optimal-{v}'))
    if v==3:import rules3 as op
    else:import rules4 as op
    assert op.X.name==f'combat-optimal-{v}'
    return op
def entry(i,a,hp,op):
    ix=i if i<5 else (0,4)[i-5]
    [g]=[g for g in op.roots(ix)if g[1]==hp]
    return g
def coords(key):
    g,h,b,e,d=key
    return [g[k]for k in (1,5,6,7,8,3,10)]+list(h)+list(b)+[e,d]
def asnum(path):
    n=0
    for x in path:
        n=n*16+('','S0','S1','B0','B1','D','E','H0','H1','I0','I1','P0','P1','R','F','V').index(x)
    return n
def decode(q,ids,op):
    def move(a):
        if not a:return 'E'
        k=ids[(a-1)//4]
        assert (a-1)%4==0
        return op.LET[k]+('0'if k in (0,2,4,5,6)else '')
    return tuple(map(move,q))
def related(g,h,b,e,d,record,ids):
    x=dict(record[1])
    def mask(y):return sum(y[k]<<(8*j)for j,k in enumerate(ids))
    assert sum(h)==sum(h[k]for k in ids)
    assert sum(b)==sum(b[k]for k in ids)
    return (mask(h),mask(b),g[1],g[3],e,d)==tuple(x.get(k,0)for k in [0,1,3,9,21,22]) and (g[0] not in (4,) or g[5]==x.get(15,0))
def physical(op,a,g,b):
    hs,den=op.draws(a,g[-1],b)
    return [(w,(g,h,r,3,0))for h,r,w in hs],den
def step(op,a,s,seq):
    fee,ns,n,l=op.boundary(a,*s,seq)
    assert l==len(seq),(s,seq,l)
    if not ns:return fee,[(1,None)],1
    data=[];norm=1
    for nxt,g,b,h,e,d,w in ns:
        if nxt:
            hands,k=physical(op,a,g,b)
            if data:assert norm==k
            norm=k
            data.extend((u*w,z)for u,z in hands)
        else:data.append((w,(g,h,b,e,d)))
    return fee,data,n*norm
def verify(i,a,hp,tag,export=False):
    stem=W/f'{tag}-{i}-{a}-{hp}'
    j=read(stem.with_suffix('.json'))
    p=stem.with_suffix('.gz');assert digest(p)==j['sha']
    with gzip.open(p)as f:
        h=orjson.loads(next(f));records={r[0]:r for r in map(orjson.loads,f)}
    assert (h['i'],h['a'],h['hp'])==(i,a,hp) and len(records)==j['n']
    op=engine(i)
    ids=[z[0]for z in h['deck']]
    assert len(ids)==len(set(ids)) and all(0<=k<10 and lv==0 for k,lv in h['deck'])
    g=entry(i,a,hp,op)
    obligations={};q=[];edges=0
    def match(rows,den,true,scale):
        nonlocal edges
        assert sum(x for x,_ in true)==scale and sum(x for x,_ in rows)==den
        def small(s):
            if s is None:return None
            gg,hh,bb,e,d=s
            return (hh,bb,gg[1],gg[3],e,d,gg[5] if i in (4,6)else 0)
        remaining={small(z):[n,z]for n,z in true}
        assert len(remaining)==len(true)
        for w,y in rows:
            if y<0:k=None
            else:
                r=records[y];m=dict(r[1])
                def unbag(val):
                    v=[0]*10
                    for t,kind in enumerate(ids):v[kind]=(val>>(8*t))&255
                    return tuple(v)
                k=(unbag(m.get(0,0)),unbag(m.get(1,0)),m[3],m.get(9,0),m.get(21,0),m.get(22,0),m.get(15,0) if i in (4,6)else 0)
            n,z=remaining.pop(k)
            assert n*den==w*scale and n>0
            if y>=0:
                if y in obligations:assert obligations[y]==z,(y,obligations[y],z)
                else:obligations[y]=z;q.append(y)
            edges+=1
        assert not remaining
    opens=h['opens']
    match([(w,y)for y,w,d in opens],opens[0][2],*physical(op,a,g,op.deck(a)))
    mapped={}
    for x in q:
        s=obligations[x]
        _,_,ab,mn,c,turn,d,out,_=records[x]
        chosen=decode(ab,ids,op)
        menu=[decode(m,ids,op)for m in mn]
        assert chosen in menu
        cost,true,den=step(op,a,s,chosen)
        assert c==cost
        match(out,d,true,den)
        mapped[x]=(s,chosen,menu)
    assert len(q)==len(records)
    from functools import lru_cache
    @lru_cache(None)
    def price(x):
        if x<0:return F(0)
        _,_,_,_,c,t,d,out,_=records[x]
        return c+sum(k*price(y)for k,y in out)/d
    J=sum(F(w,d)*price(y)for y,w,d in opens)
    assert abs(float(J)-j['J'])<1e-8 and j['mass']==0
    opt=F(next(x['lower']for x in roots(i,a)if int(x['root'].split('.')[1])==hp))
    assert J>=opt
    if export:
        with gzip.open(stem.with_suffix('.keys.gz'),'wb',compresslevel=2)as o:
            for x,(s,k,m)in mapped.items():o.write(orjson.dumps([x,coords(s),asnum(k),list(map(asnum,m))])+b'\n')
    result=dict(i=i,a=a,hp=hp,version=tag,n=len(records),edges=edges,weighted=str(J),gap=str(J-opt),R=float(J-opt),maxdiff=abs(float(J)-j['J']))
    dump(stem.with_suffix('.audit'),result)
    print(i,a,hp,len(records),edges,float(J),float(J-opt),flush=True)
    return result
if __name__=='__main__':
    tag,i,a,*hp=sys.argv[1:]
    for u in hp:verify(int(i),int(a),int(u),tag,True)

"""Uniform hand-off to the live policy at every observed stop. The value
reference is read separately and never passed as a feature."""
from roll8 import *
from fractions import Fraction
from types import SimpleNamespace
from itertools import combinations
from math import comb
DIR=R/'docs/combat-optimal-4'
def read4(p):
    with (DIR/p).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
@lru_cache(None)
def curves():
    out=defaultdict(dict)
    for r in read4('ACTION.csv'):
        i,a=int(r['i']),int(r['a'])
        if i not in (7,19)or a not in (4,7):continue
        assert int(r['s'])=={7:1663850,19:1162033}[i]
        t=int(r['t']);k=f'{i}-{a}'
        z=out[k].setdefault(t,{})
        z[r['action']]=r
    assert len(out)==4
    return out
def witness(k):
    h=curves()[k]
    rows=[next(iter(h[t].values()))for t in sorted(h)]
    ref=rows[-1];assert ref['L']==ref['U']and ref['mass']=='0'
    first=next(r for r in rows if r['U']!='inf')
    two=next(r for r in rows if r['U']!='inf' and Fraction(r['U'])-Fraction(r['L'])<=2)
    w=next(r for r in read4('ONLINE.csv')if (r['i'],r['a'],r['master'],r['level'])==(ref['i'],ref['a'],ref['s'],'P'))
    old=next(r for r in reversed(rows)if float(r['cumulative_ms'])<=20*float(w['wall_ms']))
    return dict(case=k,master=ref['s'],roster=ref['root'],hand=ref['hand'],bag=ref['remaining'],exact=ref['L'],
        first_finite=[first['t'],first['cumulative_ms']],two=[two['t'],two['cumulative_ms'],two['L'],two['U']],
        exact_at=[ref['t'],ref['cumulative_ms']],costlimit=[old['t'],old['mass'],float(Fraction(ref['L'])-Fraction(old['L']))],prior_P=w['wall_ms'])
def position(k):
    data=witness(k);i,left,right,phase=map(int,data['roster'].split('.'))
    letter='R'if k.endswith('-4')else'H'
    names='SDBC'+letter
    assert Counter(data['hand']+data['bag'])==Counter('SSSSSDDDDBC'+('R'if letter=='R'else'HH'))
    pack=lambda s:sum(1<<(8*names.index(c))for c in s)
    data=[(0,0,1,6,0,1),(1,0,1,0,5,0),(2,0,2,8,0,1),(3,0,0,0,0,0),
          (7,0,1,0,8,0)if letter=='R'else(4,0,3,32,0,1)]
    g=SimpleNamespace(code=[i,5,5,*sum(map(list,data),[])],data=data,enemy=i,names=names)
    x=bytearray(KEYS);x[0]=left;x[1]=right;x[12]=phase;x[18]=3
    r=witness(k)
    return g,(pack(r['hand']),pack(r['bag']),0,*x)
def shorts(s):
    return (*s[:3],*s[3:5],*s[6:8],*s[9:11],s[15],s[16],s[21],s[22])
def letter(g,a):
    if a==0:return 'E'
    c=g.names[(a-1)//4]
    return c+(str((a-1)%4)if c in 'SBH'else'')
def add(b,j,n=1):
    return b+(n<<(8*j))
def cards(b):
    return [k for k,n in enumerate(b.to_bytes(5,'little')) for _ in range(n)]
def physical(g,key,a):
    h,b,r,l,m,sl,sr,vl,vr,t,k,e,d=key
    y=[l,m];shield=[sl,sr];v=[vl,vr]
    n=0;lost=0;after=0
    if a:
        j,o=divmod(a-1,4);code=letter(g,a)[0]
        assert j in cards(h) and code!='C'and (y[o]if code in 'SBH'else not o)
        h=add(h,j,-1);e-={'B':2,'H':3}.get(code,1);assert e>=0
        if code in 'SBH':
            damage={'B':8,'S':6,'H':32}[code]
            if v[o]:damage=3*damage//2
            y[o]=max(0,y[o]-max(damage-shield[o],0));shield[o]=max(0,shield[o]-damage)
            v[o]=v[o]+(2 if code=='B'else 0) if y[o]else 0
        elif code=='D':d+=5
        else:
            assert code=='R'
            d+=8;n=1;after=1<<(8*j)
        if not after:r=add(r,j)
    else:
        if g.enemy==7:
            raw=[(7,0,13)[t],(0,16,7)[t]];hits=[raw[j]+k if raw[j]else 0 for j in range(2)]
            shield=[6*int(t==0 and l>0),6*int(t==2 and m>0)]
            k+=3*(t==1);t=(t+1)%3
        else:
            hits=[9+2*t if t else 0,(13+2*(t//3),8+8*(t//3),0)[t%3]]
            shield=[0,8*int(t%3==2 and m>0)]
            t+=1
        lost=max(0,sum(q for j,q in enumerate(hits)if y[j])-d)
        v=[max(q-1,0)for q in v]
        r+=sum(1<<(8*j)for j in cards(h)if j!=3)
        h=0;e=3;d=0;n=5
    if not any(y):return 0,1,{None:1}
    if len(cards(b))<n:
        h+=b;n-=len(cards(b));b,r=r,0
    pool=cards(b);n=min(n,len(pool));den=comb(len(pool),n);out=Counter()
    for row in combinations(pool,n):
        picked=sum(1<<(8*j)for j in row)
        out[(h+picked,b-picked,r+after,*y,*shield,*v,t,k,e,d)]+=1
    return lost,den,out
def next4(g,u,s,a):
    cost,draw,turn,d,edges=u.step(g,s,a)
    native=Counter()
    for w,t in edges:
        assert not t[124]
        native[shorts(t)if t[3]or t[4]else None]+=w
    c,e,ref=physical(g,shorts(s),a)
    assert (cost,d,native)==(c,e,ref),(shorts(s),a,cost,d,c,e,list(native.items())[:1],list(ref.items())[:1])
    return cost,turn,d,[(w,t if t[3]or t[4]else None) for w,t in edges]
def pack(s):
    return (*s[:3],bytes(s[3:]))
class Opaque(Exception):pass
def price(tag,name,k,arm,budget):
    g,root=position(k)
    cache={};graph={};on=set();stats=Counter();cap=int(budget)
    at=NS();early=None
    def rec(s):
        nonlocal early
        if s is None:return Fraction(),0,0
        key=pack(s)
        if key in cache:
            stats['hits']+=1
            return cache[key]
        if key in on:raise Opaque('cycle')
        if len(on)>=80:raise Opaque('depth')
        if len(graph)>=cap:raise Opaque('nodes')
        on.add(key)
        q,_=quote(g,s,u,arm,0)
        if early is None:early=q
        stats['ns']+=q['ns'];stats['nodes']+=1;stats['search']+=q['edges']
        # Wire with sparse persistent attributes, independent of reference ordering.
        node=[*s[:3],[[j,b]for j,b in enumerate(s[3:])if b],q['path']]
        graph[key]=node
        bill=0
        for i,a in enumerate(q['path']):
            paid,turn,d,rows=next4(g,u,s,a)
            stats['moves']+=1;bill+=paid
            if i+1<len(q['path']):
                assert not turn and len(rows)==1 and rows[0][1]
                s=rows[0][1]
        stats['atoms']+=len(rows)
        value=Fraction(bill);worst=0;depth=0
        for w,t in rows:
            v,b,h=rec(t);value+=w*v/d
            worst=max(worst,b);depth=max(depth,h)
        on.remove(key)
        cache[key]=(value,bill+worst,int(turn)+depth)
        return cache[key]
    with worker8(tag)as u:
        try:
            price,maximum,turns=rec(root)
            state='complete'
        except Opaque as e:state=str(e)
    ref=witness(k)
    info=dict(tag=tag,name=name,case=k,witness=ref,arm=arm,cap=cap,elapsed=(NS()-at)/1e9,state=state,stats=dict(stats),
            first=early,action=letter(g,early['path'][0]),finished=len(cache),open=len(on))
    if state=='complete':
        gap=price-Fraction(ref['exact']);assert gap>=0
        info.update(value=str(price),gap=str(gap),loss=float(price),error=float(gap),worst=maximum,max_end=turns)
    print(k,arm,state,len(graph),len(cache),round(info['elapsed'],3),round(stats['ns']/1e9,3),info['action'],info.get('error'),timestamp(),flush=True)
    save(f'gold/{name}-{k}.gz',dict(info=info,policy=list(graph.values())))
def run(tag,name,arm,budget='600',*cases):
    for k in cases or ('7-4','7-7','19-4','19-7'):price(tag,name,k,arm,budget)
if __name__=='__main__':run(*sys.argv[1:])

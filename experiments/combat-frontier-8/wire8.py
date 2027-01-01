"""Public rules only. No panel scores or case identifiers cross the wire."""
from typing import NamedTuple
from collections import Counter
class Card(NamedTuple):
    cost:int
    hit:int=0
    block:int=0
    count:int=1
    expose:int=0
    power:int=0
    burn:bool=False
    draw:bool=False
    pin:bool=False
    area:bool=False
    conditional:bool=False
    bill:int=0
    temporary:bool=False
def pack(seq):return sum(1<<(6*j)for j in seq)
def counts(b,k):return tuple(b>>(6*j)&63 for j in range(k))
def order(seq):return sum((j+1)<<(5*i)for i,j in enumerate(seq))
def cards(word):
    x=int(word);out=[]
    while x:
        out.append(divmod((x&63)-1,2));x>>=6
    return out[::-1]
def line(pool,pressure,hp,active,bag,*,top=(),bottom=(),v=(0,0),power=0,z=0,energy=3,weak=0,frail=0,dex=0,dual=None,
         detail=2,draws=1,tail=.9,fixed=3.,freeze=False,blur=False,samples=0,shift=32768,
         cache=True,limit=0,vanish=0,mode='cost',extra=(),reverse=False):
    assert 0<len(pool)<=21 and len(top)+len(bottom)<=12 and 0<=draws<=detail
    assert len(pressure)<250 and 0<=z<len(pressure)
    args=[len(pool),energy,weak,frail,dex,hp[1]>0 if dual is None else dual,detail,draws,len(pressure),tail,fixed,
          freeze,blur,samples,shift,cache,limit,vanish]
    for c in pool:args.extend(c)
    for p in pressure:args.extend(p)
    args.extend([reverse,mode,active,bag,order(top),order(bottom),*hp,*v,power,z,*extra])
    return ' '.join(str(k).lower()for k in args)+'\n'
DUAL=(Card(1,6),Card(1,0,5),Card(2,8,expose=2),Card(99),Card(3,32),Card(1,5,5),Card(1,9,draw=True),Card(1,0,8,draw=True),Card(1,power=2,burn=True),Card(2,0,30,burn=True))
PIN=(Card(1,6),Card(1,0,5),Card(1,9,pin=True),Card(1,9,draw=True),Card(1,0,8,draw=True))
def sea(k=13):return [(0 if i==0 else 9+2*i,(13+2*(i//3),4*(2+2*(i//3)),0)[i%3],0,8*int(i%3==0 and i>0),0)for i in range(k)]
def request(deck,pairs,arm='D21',**opts):
    hp,*rest=pairs
    b=sum(v<<(6*j)for j,v in enumerate(deck))
    return line(DUAL,sea(),hp,b-(1<<18),b,detail=int(arm[1]),draws=int(arm[2]),freeze=arm[0]=='F',blur=arm[0]=='K',
                vanish=63<<18,mode='loop',extra=[v for pair in rest for v in pair],**opts)
def pinrow(deck,hp,z,detail=2,**opts):
    b=sum(((deck>>(4*j))&15)<<(6*j)for j in range(5))
    wave=[(0 if i%3==1 else 6+7*((i+1)//3),0,0,0,0)for i in range(z+7)]
    return line(PIN,wave,(hp,0),b,b,z=z,detail=detail,draws=detail,mode='loop',tail=1.1,fixed=10,**opts)

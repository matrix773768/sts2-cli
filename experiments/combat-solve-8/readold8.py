"""Cold reprice using a separate two-opponent count-vector reader.
Does not import a policy, a game simulator or the Rust request adapter."""
from ctx8 import *
from fractions import Fraction as F
from math import comb,prod
from itertools import product
from collections import Counter
def refs():
    path=R/'docs/combat-optimal-4/ACTION.csv'
    with path.open(encoding='utf-8-sig',newline='')as f:
        v=list(csv.DictReader(f))
    return v
A=(0,)*5
def hand(x):
    a=tuple((x>>(8*j))%256 for j in range(5))
    assert x<1<<40
    return a
def plus(x,y):return tuple(a+b for a,b in zip(x,y))
def sub(x,y):return tuple(a-b for a,b in zip(x,y))
@lru_cache(None)
def draw(b,r,k):
    if k>sum(b):first=b;pool=r;remain=A;k-=sum(b)
    else:first=A;pool=b;remain=r
    assert k<=sum(pool)
    d=comb(sum(pool),k)
    v=[]
    for part in product(*(range(min(t,k)+1)for t in pool)):
        if sum(part)!=k:continue
        w=prod(comb(x,y)for x,y in zip(pool,part))
        v.append((plus(first,part),sub(pool,part),remain,F(w,d)))
    assert sum(p for *_,p in v)==1
    return v
def read_table(archive,k,table):
    f=Z/'gold'/f'{archive}-{k}.gz'
    a=read(f);z=a['info'];assert z['state']=='complete'and z['case']==k
    enemy,deck=map(int,k.split('-'))
    assert enemy in (7,19)and deck in (4,7)
    signs='SDBC'+('R'if deck==4 else'H')
    table=[v for v in table if (int(v['i']),int(v['a']))==(enemy,deck)]
    t=max(int(c['t'])for c in table);last=[v for v in table if int(v['t'])==t]
    first=last[0];_,l,r,ph=map(int,first['root'].split('.'))
    assert ph==0
    pack=lambda t:tuple(t.count(c)for c in signs)
    start=(pack(first['hand']),pack(first['remaining']),A,(l,r),(0,0),(0,0),0,0,3,0)
    pi={}
    for h,b,p,x,path in a['policy']:
        x=dict(x)
        assert set(x)<={0,1,3,4,6,7,12,13,18,19}
        pair=lambda t:(x.get(t,0),x.get(t+1,0))
        node=hand(h),hand(b),hand(p),pair(0),pair(3),pair(6),*pair(12),*pair(18)
        assert node not in pi and path;pi[node]=path
    totals={};stack=set()
    def visit(node):
        if node in totals:return totals[node]
        assert node not in stack
        stack.add(node)
        h,b,r,y,sh,v,phase,grow,e,block=node
        path=pi[node];amount=0
        for index,a0 in enumerate(path):
            last_move=index+1==len(path)
            if a0==0:
                assert last_move
                h=list(h);h[3]=0;r=plus(r,h);h=A
                v=tuple(max(0,n-1)for n in v)
                if enemy==7:
                    swing=[(7+grow,0),(0,16+grow),(13+grow,7+grow)][phase]
                    sh=(6*int(bool(y[0])and phase==0),6*int(bool(y[1])and phase==2))
                    grow+=3 if phase==1 else 0;phase=(phase+1)%3
                else:
                    div,q=divmod(phase,3)
                    swing=(0 if phase==0 else 9+phase*2,[13+2*div,(2+2*div)*4,0][q])
                    sh=(0,8*int(bool(y[1])and q==2));phase+=1
                amount=max(0,sum(m for n,m in zip(y,swing)if n)-block)
                kdraw=5;reserve=A;e=3;block=0
                break
            slot,target=divmod(a0-1,4);name=signs[slot]
            assert h[slot]>0 and name!='C'
            e-=dict(S=1,B=2,D=1,R=1,H=3)[name];assert e>=0
            unit=tuple(int(j==slot) for j in range(5));h=sub(h,unit)
            if name in 'DR':
                assert target==0;block+=8 if name=='R'else 5
                if name=='R':
                    assert last_move
                    kdraw=1;reserve=unit
                    break
            else:
                assert y[target]>0
                y,sh,v=map(list,(y,sh,v))
                damage=dict(S=6,B=8,H=32)[name]
                damage+=damage//2*int(bool(v[target]))
                guard=min(damage,sh[target]);sh[target]-=guard
                y[target]=max(0,y[target]-damage+guard)
                if not y[target]:
                    v[target]=0;sh[target]=0
                elif name=='B':v[target]+=2
                y,sh,v=map(tuple,(y,sh,v))
                if not any(y):
                    assert last_move
                    stack.remove(node);totals[node]=F(),0,0
                    return totals[node]
            r=plus(r,unit)
        else:raise ValueError('prefix does not stop')
        ev=F(amount);hi=0;dmax=0
        for added,deck,disc,prob in draw(b,r,kdraw):
            nv=plus(h,added),deck,plus(disc,reserve),y,sh,v,phase,grow,e,block
            price,worst,ends=visit(nv)
            ev+=price*prob;hi=max(hi,worst);dmax=max(dmax,ends)
        stack.remove(node);totals[node]=ev,hi+amount,dmax+int(kdraw==5)
        return totals[node]
    value,hi,depth=visit(start)
    assert len(pi)==len(totals)==z['finished']
    assert (str(value),hi,depth)==(z['value'],z['worst'],z['max_end'])
    ref=F(first['L']);assert first['U']==first['L']
    action=pi[start][0]
    if action:
        j,q=divmod(action-1,4);code=signs[j]+(str(q)if signs[j]in 'SBH'else'')
    else:code='E'
    assert code==z['action']
    choice,=[r for r in last if r['action']==code]
    lower=F(choice['lower'])-ref
    upper=None if choice['upper']=='inf'else F(choice['upper'])-ref
    assert value>=ref and value>=F(choice['lower'])
    return dict(case=k,version=z['tag'],arm=z['arm'],source=hashfile(f),size=len(pi),price=str(value),min=str(ref),
        selected=code,first_lower=str(lower),first_upper=str(upper),gap=str(value-ref),max_loss=hi,max_end=depth,
        ls=float(lower),us=None if upper is None else float(upper),excess=float(value-ref))
def run(archive,*cases):
    table=refs()
    checked=[]
    for k in cases or ('7-4','7-7','19-4','19-7'):
        v=read_table(archive,k,table);checked.append(v)
        print(k,v['size'],v['max_end'],v['max_loss'],v['selected'],v['ls'],v['us'],v['excess'],flush=True)
    save('gold/reader-'+archive+'.json',checked)
if __name__=='__main__':run(*sys.argv[1:])

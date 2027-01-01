"""Independent four-window invoice in a finite defence encounter. 3 energy;
today two other energy already committed, 1 left. Later reveal before choosing."""
from lab8 import *
from functools import lru_cache
import wire8 as w
@lru_cache(None)
def deals(total,b):
    rows=Counter()
    z=min(sum(b),5)
    for x in range(min(b[0],z)+1):
        y=z-x
        if y>b[1]:continue
        m=F(math.comb(b[0],x)*math.comb(b[1],y),math.comb(sum(b),z))
        if z==5:rows[x,b[0]-x,b[1]-y]+=m;continue
        s=total[0]-x;d=total[1]-y
        for k in range(min(s,5-z)+1):
            if 5-z-k<=d:
                rows[x+k,s-k,d-(5-z-k)]+=m*F(math.comb(s,k)*math.comb(d,5-z-k),math.comb(s+d,5-z))
    assert sum(rows.values())==1
    return rows
@lru_cache(None)
def opt(total,b,hp,p):
    average=F(0);plans={}
    if hp<=0 or not p:return average,plans
    for (s,x,y),m in deals(total,b).items():
        q=[]
        for u in range(min(s,3)+1):
            d=min(5-s,3-u);r=max(0,hp-6*u)
            if u>math.ceil(hp/6):continue
            loss=max(0,p[0]-d*5)if r else 0
            v=loss+opt(total,(x,y),r,p[1:])[0]
            q.append((v,r,loss,u,d))
        item=min(q);plans[s,x,y]=item;average+=m*item[0]
    return average,plans
def evaluate(deck,hp,p):
    return F(5)+opt(deck,deck,hp-6,p)[0]-opt(deck,deck,hp,p)[0]
def sign(v):return (v>0)-(v<0)
def prepare():
    # Scan in a public deterministic order. Two hands identical in law.
    grid=[];chosen={}
    for hp in range(19,67,6):
        for x,y in [(5,5),(10,5),(5,10),(10,10),(0,10)]:
            for i,j in [(0,18),(8,25),(15,30)]:
                a,b=[evaluate((4,3),hp,(x,y,k,10))for k in [i,j]]
                hit='turn'if a*b<0 else 'stay'if a*b>0 else 'tie'
                grid.append([hp,x,y,i,j,str(a),str(b),hit])
                if hit!='tie' and hit not in chosen and min(abs(a),abs(b))>F(1,4):chosen[hit]=grid[-1]
    assert set(chosen)=={'turn','stay'}
    log(W/'choices.json',grid)
    pin('FAR',dict(selected=chosen,scan=len(grid),validation='each selected pair: vary deck to 3S4D or 5S3D, hp +-3, last attack 6/16. Fixed 4 windows then departure, no tail.'),
        [E/'exchange8.py',W/'choices.json',D/'EXTEND.json'])
    print(chosen)
def invoice(deck,hp,p):
    mass=Counter({(hp,deck):F(1)});fees=[];cancel=[]
    for j,hit in enumerate(p):
        other=Counter();paid=gone=F(0)
        for (life,b),m in mass.items():
            if not life:other[life,b]+=m;gone+=m;continue
            policy=opt(deck,b,life,p[j:])[1]
            for k,t in deals(deck,b).items():
                _,r,loss,u,d=policy[k]
                other[r,k[1:]]+=m*t;paid+=m*t*loss
                if not r:gone+=m*t
        assert sum(other.values())==1
        fees.append(paid);cancel.append(gone);mass=other
    assert sum(fees)==opt(deck,deck,hp,p)[0]
    return fees,cancel
def run():
    plan=verify('FAR')
    from windows8 import ask
    result=[];events=[]
    for key,(hp,x,y,a,b,*_)in plan['selected'].items():
        for deck,life,last in [((4,3),hp,10)]+list(itertools.product([(3,4),(5,3)],[hp-3,hp+3],[6,16])):
            for attack in [a,b]:
                p=(x,y,attack,last);cost=evaluate(deck,life,p)
                n=len(result);stock=deck[0]+deck[1]*64
                qs=ask([w.line(w.DUAL[:2],[(k,0,0,0,0)for k in p],(life-h,0),stock,stock,
                       detail=4,draws=0,tail=0,fixed=0,cache=c,reverse=not c)for c in [True,False]for h in (6,0)])
                assert qs[:2]==qs[2:]
                assert abs(5+qs[0]-qs[1]-float(cost))<1e-9
                row=dict(n=n,group=key,dev=int(last==10),strike=deck[0],defend=deck[1],hp=life,p=' '.join(map(str,p)),
                        total=str(cost),forecast=5+qs[0]-qs[1],today=5)
                fees=[];cancels=[]
                for h in (life-6,life):
                    v,g=invoice(deck,h,p);fees.append(v);cancels.append(g)
                for i in range(4):
                    row[f'd{i+1}']=str(fees[0][i]-fees[1][i]);row[f'cancel{i+1}']=str(cancels[0][i]-cancels[1][i])
                result.append(row)
                for k,t in deals(deck,deck).items():
                    u,v=[opt(deck,deck,h,p)[1][k]for h in [life-6,life]]
                    events.append(dict(n=n,strikes=k[0],prob=str(t),rushAtk=u[3],rushBlock=u[4],defAtk=v[3],defBlock=v[4],
                        rushHP=u[1],defHP=v[1],rush=str(u[0]),defence=str(v[0]),gap=str(5+u[0]-v[0])))
                if last==10:print(row)
    table('EXCHANGE',result);table('ARRIVALS',events)
if __name__=='__main__':prepare()if sys.argv[1]=='lock'else run()

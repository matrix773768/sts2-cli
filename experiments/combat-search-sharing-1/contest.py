"""Open development comparison. Only the pair selected using the 24 common
R12 columns (or two complete R12 choices) is evaluated on extra tickets.
"""
from matrixss import *
from riskss import gate
from statistics import mean
from effects import price
def first(data,b,cost,adj,arm,prior):
    if len(data[0][0])!=24:return b,0
    rows=data[0][0]
    if any(None in row for row in rows):return b,0
    n=24;best=b;top=-1e50;added=0
    def clamp(x,r):return min(r,max(-r,x))
    for j in range(len(cost)):
        if j==b:continue
        v=[u(row[j])-u(row[b])for row in rows]
        if max(v)==min(v)==0:continue
        d=sum(v)/n;se=math.sqrt(max(0,sum(x*x for x in v)/n-d*d)/(n-1))
        # Positive for an alternative with a lower forecasted cost.
        evidence=clamp(cost[j]-adj[j]-cost[b]+adj[b],9)
        extra=prior*evidence
        p=clamp(cost[b]-cost[j],9.)
        if arm==2:val=d
        elif arm==3:val=d-.18*se
        elif arm==4:val=d+.35*se
        elif arm==5:val=d-.18*se+.13*p
        elif arm==6:val=d+.35*se+.13*p
        elif arm==7:val=d+.75*se
        elif arm==8:val=d+.1*se
        else:raise ValueError(arm)
        val+=extra
        if val>top+1e-10:best=j;top=val;added=evidence
    return best,added
def evaluate(series,mat,book,label,settings):
    rows=[];c=Counter()
    for f in sorted((OUT/'matrix'/mat).glob('*.gz')):
        p=OUT/'fixed'/series/f.name
        if not p.exists():continue
        x=read(p);v=read(f);s=x['s'];r=x['r']
        assert v['r']==r
        risk=confirm(v['table'],x)
        data=v['table']['stages']
        y=get(f'price/{book}/{f.name}')
        assert menu(x)==menu(y)
        quotes=price(y)
        if quotes is None:c['incomplete']+=1;continue
        a,b,base=risk[2];h=ledger(x)
        c['n']+=1
        for m,arm,weight,n in settings:
            cost,adj=h[2][3],h[m][3]
            support=len(base)>0
            if not support:w=b;added=0
            else:w,added=first(data,b,cost,adj,arm,weight)
            pick,extra=gate(data,b,w,n)
            charged=base|extra
            ns=sum(data[stage][1][k][j][0] for stage,k,j in charged)
            steps=sum(data[stage][1][k][j][1] for stage,k,j in charged)
            rows.append(dict(key=f.stem,donor=r['donor'],cell=r['cell'],mode=m,policy=arm,tau=weight,n=n,
                pre=a,choose=pick,anchor=b,alt=w,signal=added,changed=int(pick!=b),cols=len(charged),ns=ns,
                steps=steps,u=quotes[pick],du=quotes[pick]-quotes[b],regret=max(quotes)-quotes[pick],
                potential=max(quotes[b],quotes[w])-quotes[b]))
    save('score/'+label+'.gz',orjson.dumps(dict(series=series,mat=mat,book=book,rows=rows,counts=c)))
    info(label,c)
    for m,a,w,n in settings:
        if n!=48:continue
        sub=[t for t in rows if (t['mode'],t['policy'],t['tau'],t['n'])==(m,a,w,n)]
        print(m,a,w,sum(t['changed']for t in sub),*[round(mean(t[k]for t in sub),4)for k in ('du','potential','steps')])
def policies():
    yield from ((2,a,0,n)for a in (2,3,4,5,6,7,8)for n in (24,48,96))
    yield from ((m,4,.15,n)for m in (3,4,6,7,12,13,15)for n in (24,48,96))
    yield from ((m,8,.15,n)for m in (4,12,13)for n in (24,48,96))
if __name__=='__main__':evaluate(*sys.argv[1:],list(policies()))

"""Run without the game, NumPy or the local experiment archive.
Replay the root backup and R12, given already paid child prices in EXAMPLE.json."""
from pathlib import Path
import json,math,sys

def back(row,mode):
    if not row['children']:return row['base']
    active=[z for z in row['children']if z['ready']]
    total=row['spent']
    mass=0.
    for z in row['children']:
        b=z['base']
        point=z['value'][str(mode)]-b
        tail=max(-3.,min(3.,point))
        if mode==12 and active and z['receive']:
            change=sum(v['value']['12']-v['base']for v in active)/len(active)
            change-=.5*(b-sum(v['base']for v in active)/len(active))
            upper=z['high'] if z['high'] is not None else math.inf
            point=tail=min(upper,max(z['low'],b+change))-b
        p=z['p'];g=z['proxy']
        assert p>=0. and g>=-1e-9
        mass+=p+g
        total+=p*(z['via']+b+point)+g*(z['via']+b+tail)
    assert abs(mass-1.)<1.e-8
    return total

def select(prices):
    choice=0
    for i,value in enumerate(prices):
        if value<prices[choice]-1.e-11:choice=i
    return choice

def verify(price,initial,rows,won):
    if len(price)<2 or won:return initial
    def u(x):return x+48 if x>0 else 0
    def score(stage,idx):
        data=rows[stage][: [24,48,64][stage]]
        n=len(data)
        if any(r[j]is None for r in data for j in idx):return {}
        values={}
        for j in idx[1:]:
            dx=[u(q[j])-u(q[initial])for q in data]
            d=sum(dx)/n
            var=max(0.,sum(v*v for v in dx)/n-d*d)
            values[j]=d-.18*math.sqrt(var/(n-1))-.28-.13*min(12.,max(0.,price[j]-price[initial]))
        return values
    ids=list(range(len(price)))
    ids[0],ids[initial]=ids[initial],ids[0]
    s=score(0,ids)
    keep=sorted((j for j in s if s[j]>0),key=lambda j:-s[j])[:3]
    if not keep:return initial
    s=score(1,[initial]+keep)
    if not s:return initial
    pick=max(keep,key=lambda k:(s[k],keep.index(k)))
    if s[pick]<=0:return initial
    return pick if score(2,[initial,pick]).get(pick,0)>0 else initial

def run(raw):
    for case in raw:
        print(case['key'])
        for mode in (2,12):
            prices=[back(a,mode)for a in case['arms']]
            start=select(prices)
            prices=[math.floor(v*1.e9+.5)*1.e-9 for v in prices]
            j=verify(prices,start,case['stages'],case['arms'][start]['terminal_win'])
            expect=case['expected'][str(mode)]
            assert max(abs(x-y)for x,y in zip(prices,expect['quotes']))<2e-9
            assert (start,j)==(expect['initial'],expect['commit'])
            print(' mode',mode,'start',start,'commit',j,'price',round(prices[j],4),
                  'path',case['arms'][j]['path'])
        print(' paired outcomes',case['outcome'])
if __name__=='__main__':
    p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'docs'/'combat-search-sharing-1'/'EXAMPLE.json'
    run(json.loads(p.read_text(encoding='utf8')))

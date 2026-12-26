"""Independent sequential aggregation. Compare a legal single-offer
ranking with a legal ranking that anticipates the distribution of offer two.
No revealed outcome is visible at the time of the first commitment."""
from opt import *
from fractions import Fraction as F
from itertools import combinations
from math import comb
import choose5
def run(pub):
    table={}
    for name in ('CASCADE-MENU','NEUTRAL','SEVEN','LATE'):
        for v in spec.read(DOC/(name+'.csv')):
            k=(v.get('attack','Skip'),v.get('white',v.get('card')))
            y=tuple(F(v[c])for c in ('lower','upper'))
            if k in table:assert table[k][0]<=y[0]<=y[1]<=table[k][1]
            table[k]=y
    assert len(table)==1047 and sum(x==y for x,y in table.values())==1045
    menus={k:sorted(choose5.static_cards(v))for k,v in [('A','AttackPotion'),('C','ColorlessPotion')]}
    rows=[];detail=[]
    for order in ('AC','CA'):
        first,second=map(menus.get,order)
        s='Skip'
        data={k if order=='AC'else k[::-1]:pair for k,pair in table.items()}
        def mean_for(x,j):
            # survival function of minimum of three without replacement
            skip=data[x,s][j]
            z=sorted(min(skip,data.get((x,n),(skip,skip))[j])for n in second)
            m=len(z);prev=F();area=F()
            for i,price in enumerate(z):
                area+=(price-prev)*comb(m-i,3)
                prev=price
            return area/comb(m,3)
        offered={k:(mean_for(k,0),mean_for(k,1)) for k in [s,*first]if (k,s)in data}
        snap=next(v for v in read(DOC/'ORDER39-PROOF.json')if v['phase']=='gold'and v['order']==order and not v['relax'])
        for k,(l,u)in offered.items():
            assert l==F(snap['lower']['conditional'][k]['value'])and u==F(snap['upper']['conditional'][k]['value'])
        freq=Counter()
        for q in combinations(first,3):
            options=[s]+[k for k in q if k in offered]
            lower=min(options,key=lambda k:(offered[k][0],k==s,k))
            choice=min(options,key=lambda k:(offered[k][1],k==s,k))
            single=min(options,key=lambda k:(data[k,s][1],k==s,k))
            freq[lower,choice,single]+=1
        total=sum(freq.values())
        l=sum(n*offered[a][0]for (a,b,c),n in freq.items())/total
        u=sum(n*offered[b][1]for (a,b,c),n in freq.items())/total
        cheap=[sum(n*offered[c][j]for (a,b,c),n in freq.items())/total for j in [0,1]]
        different=sum(n for (a,b,c),n in freq.items()if b!=c)
        strict=sum(n for (a,b,c),n in freq.items()if offered[c][0]>offered[b][1])
        assert l==F(snap['lower']['value'])and u==F(snap['upper']['value'])
        rows.append(dict(order=order,triples=total,different=different,strict=strict,lo=float(l),hi=float(u),
            myopic_lower=float(cheap[0]),myopic_upper=float(cheap[1]),saving_lo=float(cheap[0]-u),saving_hi=float(cheap[1]-l)))
        for (a,b,c),n in sorted(freq.items()):
            detail.append(dict(order=order,count=n,lower=a,choice=b,myopic=c,anticipate=str(offered[b][1]),myopic_lo=str(offered[c][0]),myopic_hi=str(offered[c][1])))
        print(rows[-1],now())
    if pub:sheet('SEQUENTIAL',rows);sheet('SEQUENTIAL-DETAIL',detail)
if __name__=='__main__':run('publish'in sys.argv)

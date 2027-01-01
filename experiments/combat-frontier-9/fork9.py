"""First changed decision at an identical prefix, no resampling and no policy calls."""
from f9 import *
import gc,orjson
def world(arm,k):
    return orjson.loads(gzip.decompress((W/'forward'/arm/(k+'.gz')).read_bytes()))['result']['world']
def main():
    gc.disable()
    records=[]
    for r in rows(D/'VERSUS.csv'):
        if not int(r['move']):continue
        j=int(r['step']);k=r['id']
        one=dict(id=k,step=j,cell=r['cell'],hpDelta=int(r['delta']),real=int(r['real']))
        def obtain(m):
            a=world(m,k)
            item=next(l for l in a['search_log']if l['step']==j)
            return item['f6']['result7'],item['f6']['offer']['words'],a['settled'][0]['hp'],a['tape'][:j]
        (x,u,h1,p),(y,v,h2,q)=[obtain(m) for m in ('Joint','Both')]
        assert u==v and p==q and x['values']==y['values'] and h2-h1==one['hpDelta']
        i=x['pick'];n=y['pick'];old=x['join8']['previous']
        assert i!=n and y['join8']['previous']==old
        one.update(plan=old,old=i,new=n,first=int(u[i][0]!=u[n][0]),jointHP=h1,bothHP=h2,preDelta=x['values'][n]-x['values'][i])
        for z,m in ((x,'J'),(y,'B')):
            o=z['join8'];g=o['differences']
            why={w['reason']for c in o['columns']for w in c.values()if w['score']==None}
            assert bool(g)!=bool(why)
            one[m+'miss']='+'.join(sorted(why))
            one[m+'prev']=g.get(str(i));one[m+'next']=g.get(str(n))
        one['cause']='fallback'if one['Bmiss']else 'restored'if one['Jmiss']else 'both usable'
        records.append(one)
    table('FORK',records)
    print(Counter(r['cause']for r in records))
    for z in sorted({x['cause']for x in records}):
        g=[x for x in records if x['cause']==z]
        print(z,len(g),sum(x['hpDelta']for x in g),sum(x['first']for x in g),sum(x['real']for x in g))
if __name__=='__main__':main()

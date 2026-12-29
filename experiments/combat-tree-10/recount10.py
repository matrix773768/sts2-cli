"""Reprice saved grids from raw terminal HP, with no engine, network or selector."""
from statistics import mean,stdev
from math import isclose,sqrt
from collections import Counter
def verify_vec(x,y):
    assert len(x)==len(y)
    assert all(isclose(a,b,abs_tol=1e-7,rel_tol=1e-8)for a,b in zip(x,y)),(x,y)
def recompute(e,c):
    g=e['grid'];op=e['options']
    assert len(g)==len(op) and len(g)>=2 and e['clipped'] in (0,1)
    assert all(len(a)==e['n'] and all(isinstance(h,int) and h>=0 for h in a) for a in g)
    assert len({tuple(x[0]) for x in op})==len(op) and op[0][1:]==[0.,-1]
    if e['clipped']:
        assert e['best']==0 and e['teststat'] is None
        if e['n']<c['pilot']:
            assert e['test']==[[],[]] and e['challenger']==0 and not e['stats']
            return op[0][0]
        assert e['challenger']>0 and len(e['test'][0])==len(e['test'][1])<c['samples']-c['pilot']
    assert len(g)==len(e['stats'])
    def price(i,b,a,holdout=False):
        def u(h):return h+c['win'] if h>0 else 0.
        delta=[u(h)-u(k) for h,k in zip(a,b,strict=True)]
        prior=op[i][1]
        penalty=c['margin']+c['z']*stdev(delta)/sqrt(len(a))
        if op[i][2]<0 or e['agreed'] is None:penalty+=c['extra_cost']
        if holdout:prior=min(0.,prior)
        elif 'challenger' in e:penalty*=c['screen_cost']
        if not i:penalty=0
        return (mean(delta),stdev(delta)/sqrt(len(a)),penalty,mean(delta)+c['prior']*prior-penalty)
    ratings=[price(i,g[0],a)for i,a in enumerate(g)]
    for s,t in zip(ratings,e['stats']):verify_vec(s,t)
    if 'challenger' in e:
        assert e['n']==c['pilot']
        i=max([0]+[j for j,q in enumerate(ratings) if q[0]>0],key=lambda j:ratings[j][-1])
        assert i==e['challenger']
        if e['clipped']:return op[0][0]
        if i:
            a,b=e['test']
            assert all(isinstance(h,int)and h>=0 for h in a+b) and len(a)==len(b)==c['samples']-c['pilot']
            r=price(i,a,b,True);verify_vec(r,e['teststat'])
            assert e['best']==(i if r[3]>0 else 0)
        else:assert e['test']==[[],[]] and e['best']==0
    else:
        assert e['n'] in (c['pilot'],c['samples'])
        assert e['best']==max(range(len(op)),key=lambda j:e['stats'][j][-1])
    return op[e['best']][0]
def tree(x,c):
    s=Counter();expected=0
    for j,t,n,size,e in x['log']:
        assert 0<=n<=c['cap'] and j>=expected and t>=1
        s.update(roots=1,proposals=size,attempts=n)
        if 'grid'in e:
            path=recompute(e,c['look'])
            s.update(grids=1,clipped=e['clipped'],challenge=int(e.get('challenger',0)>0),swaps=int(e['best']!=0),edges=e['steps'],
                 trials=e['n']*len(e['grid'])+sum(map(len,e.get('test',[]))))
        elif e['skip']=='win':
            s['lethal']+=1
            assert x['won'] and e['hp']==x['settled']
            path=x['tape'][j:]
            assert path in (e['base'],e['path'])
        else:
            assert e['skip'] in ('forced','single'),e
            s[e['skip']]+=1;path=x['tape'][j:j+1]
        assert path and x['tape'][j:j+len(path)]==path
        expected=j+len(path)
    return s
def anchor(x,y):
    assert x['backend']=='v30'
    assert all(x[k]==y[k]for k in ['tape','paid','fees','settled','won','projection'])
    a,b=x['math'],y['math']
    assert all(a[k]==b[k]for k in ['codes','tape','law','paid','settled','death','off'])
    for r,q in zip(a['quotes'],b['quotes'],strict=True):
        assert all(r[k]==q[k]for k in ['j','quote','word','state','path','fee','m'])
        assert all(r['report'][k]==q['report'][k]for k in ['F','L','M'])
    return sum(q['m'] for q in a['quotes'])

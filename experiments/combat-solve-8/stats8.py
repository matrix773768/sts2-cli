"""Predeclared descriptive endpoints and original-opening clustered intervals."""
from ctx8 import *
from collections import Counter,defaultdict
import random,statistics,math
from statistics import mean,median
SEED=2512719
REPS=10000
def nearest(v,p,q=100):
    v=sorted(v);return v[math.ceil(len(v)*p/q)-1]if v else None
def interval(series):
    return [nearest(series,25,1000),nearest(series,975,1000)]
def details(row,source,new,j):
    return dict(rank=row['rank'],key=row['key'],j=j,area=row['area'],room=row['room'],donor=row['donor'],old=row['old'],new=new,source=source)
def take(source,new,prior=None):
    p=Z/f'paired/{source}';document=read(p/'0.gz')
    v=read(Z/f"schedule/{document['schedule']}.json")
    for j,r in enumerate(v['rows']):
        if j==0:continue
        item=details(r,source,new,j)
        arms={}
        for folder in (prior,source):
            if not folder:continue
            x=Z/f'paired/{folder}/{j}.gz'
            if not x.exists():continue
            data=read(x);assert data['key']==item['key']
            arms.update(data['results'])
        for key in ('P','W',new):
            z=arms.get(key)
            if z and not z.get('error')and z.get('settled')is not None and 'loss'in z:
                assert sum(z['bills'])==z['loss']
                item[key]=dict(loss=z['loss'],dead=int(z['death']),drink=z['drink'],discard=z['discard'],
                    steps=len(z['tape']),wall=z['clock']['wall'],cpu=z['clock']['cpu'],limited=int(z.get('limit',False)))
        item['common']=all(k in item for k in ('P','W',new))
        if new in item and 'P'in item and item['P']['wall']>0 and item[new]['wall']>0:
            item['ratio']=item[new]['wall']/item['P']['wall']
        yield item
def counts(items,k):
    rows=[x[k]for x in items if k in x]
    return dict(n=len(rows),miss=len(items)-len(rows),**{y:sum(t[y]for t in rows)for y in ('loss','dead','drink','discard','steps','wall','cpu')})
def mean0(seq):
    seq=list(seq);return mean(seq)if seq else None
def comparison(rows,base,arm):
    v=[r for r in rows if arm in r and base in r]
    if not v:return dict(n=0)
    gaps=[r[base]['loss']-r[arm]['loss']for r in v]
    paired=[gap for gap,r in zip(gaps,v)if not r[arm]['dead']and not r[base]['dead']]
    lift=mean(gaps)
    return dict(n=len(v),delta=sum(gaps),improve=lift,wins=sum(t>0 for t in gaps),ties=gaps.count(0),worse=sum(t<0 for t in gaps),
         tier=max((t for t in [0,1,2,3]if lift>=t),default=0),
         best=[max(gaps),v[gaps.index(max(gaps))]['rank']],worst=[min(gaps),v[gaps.index(min(gaps))]['rank']],
         rescued=sum(r[base]['dead']and not r[arm]['dead']for r in v),reversed=sum(r[arm]['dead']and not r[base]['dead']for r in v),
         jointly_alive=len(paired),alive_lift=mean0(paired),net_drink=sum(r[arm]['drink']-r[base]['drink']for r in v),
         net_discard=sum(r[arm]['discard']-r[base]['discard']for r in v))
def summary(items,arm):
    common=[r for r in items if r['common']]
    ret=dict(selected=len(items),pairs=len(common),donors=len({r['donor']for r in common}),new=sum(not r['old']for r in common),
          counts={k:counts(common,k)for k in ('P','W',arm)})
    for base in 'PW':ret[base]=comparison(common,base,arm)
    return ret
def bootstrap(items,arm,seed=SEED,reps=REPS):
    # Resample donors with replacement. Their full sets of selected entries
    # are repeated together. Ratios below give equal weight to each entry.
    by=defaultdict(lambda:[0]*6)
    for r in items:
        if not r['common']:continue
        p=by[r['donor']];i=0 if r['room']=='Normal'else 3
        p[i]+=1
        p[i+1]+=r['P']['loss']-r[arm]['loss']
        p[i+2]+=r['W']['loss']-r[arm]['loss']
    def values(x):
        n,a,b,m,c,d=x
        out={}
        if n:out['Normal']=(a/n,b/n)
        if m:out['Weak']=(c/m,d/m)
        if n+m:out['All']=((a+c)/(n+m),(b+d)/(n+m))
        if n and m:out['Half']=((a/n+c/m)/2,(b/n+d/m)/2)
        return out
    rng=random.Random(seed);group=[by[k]for k in sorted(by)]
    result=defaultdict(lambda:([],[]))
    def combine(rows):return [sum(z)for z in zip(*rows)]
    if not group:return {}
    for i in range(reps):
        x=combine(rng.choices(group,k=len(group)))
        for key,lifts in values(x).items():
            for j in (0,1):result[key][j].append(lifts[j])
    estimates=values(combine(group))
    return {k:{b:dict(estimate=estimates[k][j],ci=interval(v[j]),n=len(v[j])) for j,b in enumerate('PW')}for k,v in result.items()}
def times(items,arm):
    ok=[r for r in items if 'ratio'in r]
    if not ok:return dict(n=0)
    over=[r['rank']for r in ok if r['ratio']>20]
    worst=max(ok,key=lambda r:r['ratio'])
    slow=max(ok,key=lambda r:r[arm]['wall'])
    ratios=[r['ratio']for r in ok]
    def column(v):
        return [median(v),nearest(v,95),max(v),sum(v)]
    return dict(n=len(ok),missing=len(items)-len(ok),over=over,
        pass_all=not over and len(ok)==len(items)and all(r['common']and not r[arm]['limited']and r.get('fast',1)for r in items),
        wall={k:column([r[k]['wall']for r in ok if k in r])for k in ('P','W',arm)if any(k in r for r in ok)},
        cpu={k:column([r[k]['cpu']for r in ok if k in r])for k in ('P','W',arm)if any(k in r for r in ok)},
        slow=[slow['rank'],slow[arm]['wall']],ratio=[median(ratios),nearest(ratios,95),max(ratios)],
        peak=[worst['rank'],worst[arm]['wall'],worst['P']['wall']])
def analyze(items,arm):
    areas=defaultdict(list);groups=defaultdict(list)
    for x in items:
        areas[x['area']].append(x);groups[x['room']].append(x)
    return dict(arm=arm,n=len(items),seed=SEED,reps=REPS,cluster=bootstrap(items,arm),timing=times(items,arm),
        group={k:summary(v,arm)for k,v in dict(groups,All=items).items()},area={k:summary(v,arm)for k,v in areas.items()},
        by_history={name:summary([x for x in groups['Normal']if x['old']==v],arm)for name,v in [('old',True),('new',False)]},
        pair_only={k:{b:comparison(v,b,arm)for b in 'PW'}for k,v in dict(groups,All=items).items()},
        totals={k:counts(items,k)for k in ('P','W',arm)},items=items)
def run(label,arms,*source):
    for arm in arms:
        items=[v for pair in source for v in take(*pair.split('+')[:1],arm,*pair.split('+')[1:])]
        data=analyze(items,arm)
        save(f'study/stats-{label}-{arm}.gz',data)
        print(label,arm,'selected',len(items),'common',data['group']['All']['pairs'],'donors',data['group']['All']['donors'])
        for k in ['Normal','Weak']:
            print(k,[(b,round(v['estimate'],3),[round(x,3)for x in v['ci']])for b,v in data['cluster'].get(k,{}).items()])
        print(data['timing'].get('peak'),data['timing'].get('ratio'),data['timing'].get('over'))
if __name__=='__main__':run(*sys.argv[1:])

"""Measures, with all losses and no-op rows retained."""
from branchbudget import *
from collections import defaultdict
from statistics import mean,median
from fractions import Fraction
import math,random
def U(x):return x+46*(x>0)
def contrasts(row):
    a,b,c,d=row
    return dict(early=b-a,late=c-a,G=d-a,extra=d-b,over_late=d-c,I=d-b-c+a)
def average(rows):
    return [mean(x)for x in zip(*rows,strict=True)]
def units(rows,field):
    v=defaultdict(list)
    for row in rows:v[row['donor']].append(row[field])
    return [mean(v[k])for k in sorted(v)]
def ci(a):
    if not a:return {}
    a=list(map(float,a));x=mean(a);n=len(a)
    if n>1:
        rnd=random.Random(342731)
        v=sorted(sum(rnd.choices(a,k=n))/n for _ in range(8192))if len(set(a))>1 else [x]*8192
        lo,hi=v[204],v[7987]
        drop=[(sum(a)-y)/(n-1)for y in a]
    else:lo=hi=x;drop=[x]
    return dict(n=n,avg=x,win=sum(y>0 for y in a),loss=sum(y<0 for y in a),tie=a.count(0.),low=lo,high=hi,
                min_drop=min(drop),max_drop=max(drop))
def costs(x):return dict(mean=mean(x),p95=sorted(x)[math.ceil(.95*len(x))-1],maximum=max(x))

def pickdev(tag,n,label='mechanism'):
    # First transferable anchor and, when available, one distinct later anchor.
    # No gates on observed utility, POR acceptance, death or original actions.
    cases=[];data=[]
    for r,y in pilotdata(tag):
        alltrials=trials(y)
        eligible=[t for t in alltrials if t['source'] is not None]
        data.append(dict(id=r['id'],donor=r['i'],decisions=len(y['result'].get('log',[])),
            draw=len(alltrials),moves=len(eligible),anchor=sum(t['anchor']is not None for t in eligible)))
        for t in eligible[:2]:cases.append(case(r,y,t['at'],NAMES))
    assert len(data)==36
    print('all',len(cases),Counter(g['r']['i']for g in cases))
    if len(cases)>40:cases=cases[:40]
    print('offers',sum(len(set(g['index'].values()))for g in cases),Counter(j for g in cases for j in g['index']))
    info(save(label+'.gz',orjson.dumps(dict(cases=cases,count=int(n),data=data,at=now(),tag=tag))))
def describe(g,m,arm=None):
    x=g['head'];n=x.get('resource',{});r=g['r']
    i=g['index'].get(m)
    ref=n.get('source');anchor=n.get('anchor')
    row=dict(id=g['id'],donor=r['i'],cell=r['cell'],at=g['at'],method=m,
        pool=len(n.get('pool',[])),anchor=anchor,source=ref,AA=n.get('aa'),j=i,ok=int(m in g['ok']))
    if i is not None:
        p=n['pool'][int(i)];base=n['pool'][ref]if ref is not None else None
        z=n['methods'][m]['quote']
        row.update(BB=p['path'],words=' '.join(p['words']),old=int(p['old']),covered=int(p['covered']),
          samelead=int(p['path'][0]==n['aa'][0]),charge=p['charge'],left=p['left'],discovery=z['discover'][0],
          confirm=z['confirm'][0],se=z['confirm'][1],profit=n['gain'],draw=p['event']['kind'])
        if base:
            row.update(reference=' '.join(base['words']),reserve=p['left']-base['left'],
                cost=base['score']-p['score'],direct=int(ref==anchor),
                deletion=int(any(p['words']==base['words'][:k]+base['words'][k+1:] for k in range(len(base['words'])-1))))
        if arm is not None:
            d=arm[i]
            row.update(t=mean(d['t']),st=stdev(d['t'])/len(d['t'])**.5,
                p=mean(d['p'])if None not in d['p']else None,
                real=mean(d['t'])if row['ok']else 0,positive=sum(z>0 for z in d['t']),negative=sum(z<0 for z in d['t']))
    if arm is not None and i is None:row['real']=0
    return row
def raw(label,names,partial=False):
    d=get(label+'.gz')
    rows=[]
    for g in d['cases']:
        try:a=collect(g,label,d['count'])
        except FileNotFoundError:
            if partial:continue
            raise
        rows.extend(describe(g,m,a) for m in names)
    return rows
def grid(rows,names):
    for name in names:
        whole=[r for r in rows if r['method']==name];b=[r for r in whole if r['j']is not None]
        if b:
            avg=lambda key:round(mean(units([z for z in b if z.get(key)!=None],key)),3)
            print(name,len(b),'old',sum(x['old']for x in b),'new',sum(1-x['covered']for x in b),'accepted',sum(x['ok']for x in b),
                'signed',Counter((x['t']>0)-(x['t']<0)for x in b),'d,c,p,t,real',[avg(k)for k in ('discovery','confirm','p','t','real')],
                'all',round(mean(units(whole,'real')),3))
def dump(name,rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    flat=lambda x:orjson.dumps(x).decode()if isinstance(x,(list,dict))else x
    export(name,[{k:flat(row.get(k))for k in fields}for row in rows])
def results(label):
    rows=raw(label,NAMES)
    grid(rows,NAMES)
    dump('DEV.csv' if label=='mechanism'else 'REVISED.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])

"""Donor-level paired inference. Default statistic is a mean per observation,
with the paired numerator and denominator resampled together by donor."""
import os
os.environ['OMP_NUM_THREADS']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
from envss import *
from functools import lru_cache
from statistics import mean
import numpy as np
@lru_cache(maxsize=8)
def draws(n):
    return np.random.default_rng(177111+n).multinomial(n,[1/n]*n,size=8192).astype(np.float64)
def ci(r,k):
    if not r:return (None,None,None)
    d={}
    for x in r:
        key=x['donor']
        a,b=d.get(key,(0,0))
        d[key]=(a+x[k],b+1)
    values=np.array([d[key]for key in sorted(d)])
    s=draws(len(d))@values
    lo,hi=np.quantile(s[:,0]/s[:,1],[.025,.975])
    return (float(values[:,0].sum()/len(r)),float(lo),float(hi))
def fmt(x,k=4):return None if x is None else round(x,k)
def interval(r,k):
    v,l,h=map(fmt,ci(r,k))
    return {k:v,k+'_lo':l,k+'_hi':h}
def tail(a):
    return float(np.quantile(a,.95))if a else None
def pk(a,k):
    if not a:return None
    return max(x[k]for x in a)
def native(path):
    data=[]
    for f in sorted((OUT/'native'/path).glob('*.gz')):
        d=read(f);p=d['runs']['P'];base=d['runs']['b7'];r=d['r']
        for a,x in sorted(d['runs'].items()):
            z=x.get('result')
            assert x['status']!='complete'or z
            data.append(dict(id=f.stem,donor=r['donor'],cell=r['cell'],room=r['cell'][1:],enc=d['enc'],entry=d['entry'],
                 code=base.get('result',{}).get('arm','gap'),method=a,status=x['status'],pos=d['order'].index(a),
                 ms=x['ns']/1e6,ns=x['ns'],rel=x['ns']/p['ns'],win=int(z['won'])if z else None,
                 hp=z['settled']if z else None,paid=z['paid']if z else None,pots=z['drink']if z else None,
                 toss=z['discard']if z else None,acts=len(z['tape'])if z else None,tape=sha(raw(z['tape']))if z else None))
    return data
def part(data,group):
    if group=='all':return data
    if group=='short':return [x for x in data if x['room']!='Boss']
    if group=='H-Boss':return [x for x in data if x['room']=='Boss'and x['code']=='H']
    if group=='H-short':return [x for x in data if x['room']!='Boss'and x['code']=='H']
    return [x for x in data if group in (x['cell'],x['room'],x['code'])]
def combat_tables(data,pairs,groups):
    absolute=[];paired=[];diffs=[]
    for group in groups:
        raw=part(data,group)
        if not raw:continue
        index={(x['id'],x['method']):x for x in raw}
        for name in sorted({q['method']for q in raw}):
            ok=[x for x in raw if x['method']==name and x['status']=='complete']
            if not ok:continue
            t=[x for x in raw if x['method']==name]
            top=max(t,key=lambda x:x['rel'])
            row=dict(group=group,method=name,n=len(t),ok=len(ok),donors=len(set(q['donor']for q in ok)),
                win=sum(x['win']for x in ok),hp=fmt(mean(x['hp']for x in ok)),paid=fmt(mean(x['paid']for x in ok)),
                pots=sum(x['pots']for x in ok),toss=sum(x['toss']for x in ok),mean_ms=fmt(mean(x['ms']for x in t),2),
                p95=fmt(tail([x['ms']for x in t]),2),worst=fmt(pk(t,'ms'),2),slowest=max(t,key=lambda x:x['ms'])['id'],
                vsP=fmt(sum(x['ns']for x in t)/sum(index[x['id'],'P']['ns']for x in t)),
                exceed=sum(x['rel']>20 for x in t),maxP=fmt(top['rel']),where=top['id'])
            absolute.append(row)
        for baseline,alt in pairs:
            z=[];failure=0
            for x in raw:
                if x['method']!=baseline:continue
                y=index[x['id'],alt]
                if x['status']!='complete'or y['status']!='complete':
                    failure+=1;continue
                r=dict(old=baseline,new=alt,id=x['id'],cell=x['cell'],group=group,donor=x['donor'],code=x['code'],
                    enc=x['enc'],won=y['win']-x['win'],hp=y['hp']-x['hp'],paid=y['paid']-x['paid'],
                    both=x['win']*y['win'],pot=y['pots']-x['pots'],tape=int(y['tape']!=x['tape']),
                    elapsed=y['ms']-x['ms'],prev=x['ms'],curr=y['ms'])
                if group=='all':diffs.append(r)
                z.append(r)
            if not z:continue
            live=[x for x in z if x['both']]
            paired.append(dict(group=group,old=baseline,new=alt,n=len(z),donors=len({p['donor']for p in z}),
                gap=failure,changed=sum(x['tape']for x in z),rescue=sum(x['won']>0 for x in z),lost=sum(x['won']<0 for x in z),
                **interval(z,'won'),**interval(z,'hp'),positive=sum(x['hp']>0 for x in z),negative=sum(x['hp']<0 for x in z),
                total=sum(x['hp']for x in z),largest=pk(z,'hp'),lowest=min(x['hp']for x in z),
                alive=len(live),**interval(live,'paid'),pots=sum(x['pot']for x in z),
                **interval(z,'elapsed'),cost=fmt(sum(x['curr']for x in z)/sum(x['prev']for x in z))))
    return absolute,paired,diffs
def show(series):
    d=native(series)
    m=sorted({x['method']for x in d})
    rows,both,_=combat_tables(d,[('same',k)for k in m if k!='same'],['all','H'])
    for x in rows:
        if x['group']=='all':print(*[x[k]for k in ('method','n','ok','win','hp','paid','mean_ms','maxP')])
    for x in both:
        if x['group']=='H':print(*[x[k]for k in ('new','n','changed','rescue','lost','hp','hp_lo','hp_hi','alive','paid','cost')])
if __name__=='__main__':show(sys.argv[1])

from lock import *
import numpy as np
from functools import lru_cache
def avg(v,k):return mean(float(r[k])for r in v)
def p95(v):return sorted(v)[math.ceil(.95*len(v))-1]
@lru_cache(None)
def mult(n):
    return np.random.default_rng(711301+n).multinomial(n,[1/n]*n,size=20000)
def bounds(out,domain,name,metric,z):
    # For conditional means keep the entire resampled donor as the unit.
    keys=sorted(z)
    wt=mult(len(keys));v=np.array([z[k]for k in keys],float)
    w=(wt*v[:,1]).sum(axis=1);q=(wt*v[:,0]).sum(axis=1)
    l,h=np.percentile(q[w>0]/w[w>0],[2.5,97.5])
    out.append(dict(domain=domain,contrast=name,metric=metric,n=int(v[:,1].sum()),donors=len(keys),
        point=v[:,0].sum()/v[:,1].sum(),low=float(l),high=float(h),valid=int((w>0).sum())))
def compare(z,metric,sign=1):
    u=defaultdict(lambda:[0.,0.])
    for x,y in z:
        assert x['donor']==y['donor']
        v=u[x['donor']];v[0]+=sign*(float(y[metric])-float(x[metric]));v[1]+=1
    return u
def pair(data,base,arm):
    v={x['key']:x for x in data if x['arm']==base}
    w={x['key']:x for x in data if x['arm']==arm}
    assert v.keys()==w.keys()
    return [(v[k],w[k])for k in v]
def run():
    locked();ci=[];times=[];summary=[];fights=[];strength=[]
    clock=table(DOC/'HELD_CLOCK.csv');depth=table(DOC/'DEPTH.csv');choice=table(DOC/'CHOICE.csv')
    for arm in ARMS:
        z=[q for q in clock if q['arm']==arm];t=[float(x['ns'])/1e6 for x in z]
        times.append(dict(arm=arm,n=len(t),ms=mean(t),cpu=avg(z,'cpu')/1e6,outer=avg(z,'outer')/1e6,
            p50=median(t),p95=p95(t),max=max(t),slow=z[t.index(max(t))]['key'],menu=avg(z,'menu_ns')/1e6,
            rules=avg(z,'rule_ns')/1e6,network=avg(z,'net_ns')/1e6,nodes=avg(z,'nodes'),queries=avg(z,'net')))
        if arm not in ['archive','deep','fast','suffix']:continue
        for stage in ['all','open','mid','1','2']:
            for rank in ['1','2']:
                v=[x for x in depth if x['arm']==arm and x['rank']==rank and stage in ('all',x['stage'],x['cell'][0])]
                summary.append(dict(arm=arm,stage=stage,rank=rank,n=len(v),flips=sum(int(q['flip'])for q in v),
                    **{k:avg(v,k)if v[0][k]!=''else '' for k in list(v[0])[10:]}))
        v=[x for x in choice if x['arm']==arm]
        strength.append(dict(arm=arm,n=len(v),changed=sum(int(x['change'])for x in v),first=sum(int(x['first'])for x in v),
             better=sum(float(q['saved'])>0 for q in v),worse=sum(float(q['saved'])<0 for q in v),
             positive=sum(max(0,float(q['saved']))for q in v),negative=sum(min(0,float(q['saved']))for q in v),
             **{k:avg(v,k)for k in 'regret cv_gap saved paid_saved potion_saved price'.split()}))
    for base,arm in [('archive','deep'),('archive','fast'),('fast','deep'),('archive','suffix'),('deep','suffix')]:
        name=arm+'-'+base
        for metric in ('cross','D1','D2','D3','terminal','rep','unopened'):
            bounds(ci,'root',name,metric,compare(pair([v for v in depth if v['rank']=='1'],base,arm),metric))
        for metric in ('price','paid_saved','potion_saved','regret','cv_gap'):
            bounds(ci,'price',name,metric,compare(pair(choice,base,arm),metric,-1 if metric=='price'else 1))
    for base,arm in [('archive','direct'),('direct','shared'),('archive','shared'),('archive','deep'),('deep','suffix'),('fast','deep')]:
        xs=[dict(x,key=x['key']+'-'+x['tick'])for x in clock]
        bounds(ci,'time',arm+'-'+base,'ns',compare(pair(xs,base,arm),'ns'))
    full=[dict(x,key=x['id'])for x in table(DOC/'FULL.csv')]
    assert len(full)==96 and all(x['status']=='FULL'for x in full)
    for a in FULL:
        v=[x for x in full if x['arm']==a];t=[float(x['ns'])/1e6 for x in v];mx=max(float(x['ratio'])for x in v)
        fights.append(dict(arm=a,n=len(v),wins=sum(int(x['won'])for x in v),hp=avg(v,'hp'),drink=avg(v,'drink'),discard=avg(v,'discard'),
            ms=mean(t),cpu=avg(v,'cpu')/1e6,p50=median(t),p95=p95(t),max=max(t),slow=v[t.index(max(t))]['key'],worst=mx,
            ratio_case=next(x['key']for x in v if float(x['ratio'])==mx),over=sum(float(x['ratio'])>20 for x in v)))
    for base,arm in [('P','archive'),('P','fast'),('P','deep'),('archive','fast'),('archive','deep'),('fast','deep')]:
        name=arm+'-'+base;z=pair(full,base,arm)
        for metric in ('hp','won','drink','discard','ns'):bounds(ci,'fight',name,metric,compare(z,metric))
        for event in ['saved','lost','both']:
            bounds(ci,'fight',name,event,{a['donor']:[int((a['won'],b['won'])=={'saved':('0','1'),'lost':('1','0'),'both':('1','1')}[event]),1]for a,b in z})
        bounds(ci,'fight',name,'paid_joint',{a['donor']:[int(b['paid'])-int(a['paid']),1]if a['won']==b['won']=='1'else[0,0]for a,b in z})
    for fn,v in [('CI',ci),('CLOCK',times),('MASS',summary),('COMBAT',fights),('SCORES',strength)]:export(fn+'.csv',v)
    info('bootstrap',len(ci),fights)
if __name__=='__main__':run()

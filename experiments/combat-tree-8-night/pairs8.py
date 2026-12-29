"""Entry-weighted differences with whole-donor percentile intervals. No row independence assumed."""
from night8 import *
import numpy as np
def ci(obs,seed=80829,count=4999):
    """One record = (original donor, entry outcome vector); NaN values omit that entry for that metric only."""
    if not obs:return []
    ids=sorted(set(r[0]for r in obs))
    first=np.asarray(obs[0][1],dtype=float)
    a=np.zeros((len(ids),len(first)));n=np.zeros_like(a)
    ix={k:i for i,k in enumerate(ids)}
    for donor,v in obs:
        q=np.asarray(v,dtype=float);z=np.isfinite(q)
        a[ix[donor],z]+=q[z];n[ix[donor],z]+=1
    totals=a.sum(0);sizes=n.sum(0);nc=(n>0).sum(0)
    rng=np.random.default_rng(seed)
    data=[]
    with np.errstate(invalid='ignore'):
        left=count
        while left:
            k=min(192,left);left-=k
            if len(ids)>1:
                w=rng.multinomial(len(ids),np.full(len(ids),1/len(ids)),size=k)
            else:w=np.ones((k,1))
            data.append((w@a)/(w@n))
    d=np.concatenate(data,axis=0)
    res=[]
    for j,e in enumerate(sizes):
        v=d[:,j];valid=v[np.isfinite(v)]
        if e>0:
            lo,hi=np.quantile(valid,[.025,.975])if nc[j]>=2 else(float('nan'),)*2
            res.append((float(totals[j]/e),float(lo),float(hi),int(e),int(nc[j])))
        else:res.append((float('nan'),)*3+(0,0))
    return res
def clean(n,d=5):return round(n,d)if math.isfinite(n)else''
def flat(labels,calc):
    return {k+suffix:clean(x)for k,items in zip(labels,calc,strict=True)for suffix,x in zip(('', '_lo','_hi','_n','_donors'),items)}
def pct(values,f=.95):
    if not values:return 0.
    s=sorted(values)
    return s[max(0,math.ceil(f*len(s))-1)]
def combat(data,count=4999):
    # triples of donor, test, control. Includes every common physical finish, deaths at zero.
    obs=[];nan=float('nan');rescued=lost=better=worse=changed=0;ratios=[];a=b=0
    for donor,x,y in data:
        won=int(x['won'])-int(y['won']);h=x['settled']-y['settled']
        won2=x['won']and y['won']
        rescued+=won>0;lost+=won<0;better+=h>0;worse+=h<0
        changed+=x['tape']!=y['tape']
        rr=x['whole']/y['whole']
        ratios.append(rr);a+=x['whole'];b+=y['whole']
        obs.append((donor,[won,h,x['paid']-y['paid']if won2 else nan,x['drink']-y['drink']if won2 else nan,
                x['drink']-y['drink'],(x['whole']-y['whole'])/1e6,(x['cpu']-y['cpu'])/1e6]))
    assert obs
    return dict(n=len(data),donors=len(set(k for k,*_ in data)),rescued=rescued,lost=lost,more=better,less=worse,changed=changed,
       **flat(['win','hp','paid_surv','drink_surv','drink_all','ms','cpu_ms'],ci(obs,count=count)),
       ratio=round(a/b,5),max_ratio=round(max(ratios),5),over20=sum(t>20 for t in ratios))
def tip(t):
    return {k:t[k]for k in ('won','settled','paid','drink','whole','cpu','tape')}
def study(label):
    base='study/'+label
    lock=get(base+'/study.json')
    assert lock['access']=='DEV'
    store=[];gaps=Counter()
    for cell,j,i,u in lock['targets']:
        r=get(f'{base}/{cell}/{j:04}.gz')
        if any('gap'in t for t in r['arms'].values()):gaps[cell]+=1;continue
        store.append((cell,r['donor'],{k:tip(a)for k,a in r['arms'].items()}))
    print(label,len(store),gaps)
    for a in lock['order']:
        v=[q[a]for _,_,q in store]
        print(a,round(mean(x['whole']/1e6 for x in v),1),sum(x['won']for x in v),round(mean(x['settled']for x in v),3),round(mean(x['drink']for x in v),3))
    if 'U'in lock['order']and'E'in lock['order']:
        for a,b in [('E','U'),('E','R'),('E','P'),('J','U'),('A','U')]:
            if a not in lock['order']or b not in lock['order']:continue
            p=combat([(d,x[a],x[b])for _,d,x in store])
            print(a,b,*[p[k]for k in ('donors','rescued','lost','more','less','changed','hp','hp_lo','hp_hi','paid_surv','drink_all','ratio','max_ratio')])
if __name__=='__main__':study(sys.argv[1])

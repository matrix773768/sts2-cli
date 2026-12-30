"""Join registered treatments with independent outcomes. No decision process imports this module."""
from payoff import get,loc,OUT,digest,Counter,defaultdict
import math,random,statistics
def util(v,bonus=48):
    assert v is not None and v>=0
    return v+bonus if v else 0
def load(study,check=True):
    r=get(study+'-bound.json');n=r['n']
    for t in r['items']:
        totals=[]
        if check:assert digest(OUT/study/(t['key']+'.gz'))==t['input']
        for b,cnt in enumerate(n):
            by={j:[]for j in t['ids']}
            if t['ids']:
                for off in range(0,cnt,4):
                    z=get(loc(study,'score',t['key'],b,off))
                    assert z['ids']==t['ids']and z['start']==t['starts'][b]+(off<<12)and not z['roll']
                    for row in z['runs']:
                        for j,col in zip(t['ids'],row,strict=True):
                            by[j].append(util(col[0]))
            assert all(len(x)==cnt for x in by.values())
            totals.append(by)
        t['totals']=totals
        base=t['post']['same']
        subset=['same','stop','mass','fit','state','action','joint','open']
        subset+=[m for m in ('known','blank')if m in r['modes']]
        t['single']=list(dict.fromkeys(t['post'][m]for m in subset))
        t['pre_single']=list(dict.fromkeys(t['pre'][m]for m in subset))
        for b,name in enumerate(['offline','optimistic']):
            t['post'][name]=max(t['single'],key=lambda j:sum(totals[b].get(j,[])))
        t['delta']={}
        t['pick']={}
        for m,j in t['post'].items():
            for b,name in enumerate(['pick','delta']):
                if base==j:t[name][m]=0
                else:t[name][m]=(sum(totals[b][j])-sum(totals[b][base]))/n[b]
    return r['items']
def interval(rows,x,seed=451907,N=8192):
    import numpy as np
    data=defaultdict(list)
    for t,v in zip(rows,x,strict=True):data[t['r']['donor']].append(v)
    donors=sorted(data)
    d=len(data);assert d>=2
    nums=np.array([sum(data[k])for k in donors],float);den=np.array([len(data[k])for k in donors])
    idx=np.random.default_rng(seed).integers(0,d,(N,d))
    b=nums[idx].sum(1)/den[idx].sum(1)
    lo,hi=np.quantile(b,[.025,.975])
    loo=(nums.sum()-nums)/(den.sum()-den)
    return dict(n=len(x),donors=d,mean=float(nums.sum()/den.sum()),lo=float(lo),hi=float(hi),donor=float((nums/den).mean()),
        loo_min=float(loo.min()),loo_max=float(loo.max()),pos=sum(v>0 for v in x),neg=sum(v<0 for v in x))
def report(study):
    rows=load(study)
    print('different',sum(len(t['pre_single'])>1 for t in rows),sum(len(t['single'])>1 for t in rows),len(rows))
    print('changed',[(t['key'],t['ids'],[(b,round(sum(y)/len(y),2))for b,y in t['totals'][1].items()])for t in rows if t['ids']])
    for m in rows[0]['post']:
        a=interval(rows,[t['delta'][m]for t in rows])
        print(m,sum(t['post'][m]!=t['post']['same']for t in rows),*[round(a[x],3)for x in ('mean','lo','hi','pos','neg')])
if __name__=='__main__':
    import sys
    report(sys.argv[1])

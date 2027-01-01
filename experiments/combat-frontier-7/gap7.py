"""Pairwise comparisons. New independent windows for assessment, no per-result policy stitching."""
from pairs7 import *
from math import sqrt,ceil
def raw_est(i,label):
    z=get(W/label/f'{i:04}.gz')
    assert z['o']['index']==i
    y=z['samples']
    return ([x[1]['hp']-x[0]['hp']for x in y],sum(t['wall']for a in y for t in a)*1e9)
def costpack(i,label):
    z=get(W/label/f'{i:04}.gz')
    p={};cost={}
    for x in z['measurements']:
        job=x['job']
        what=('R' if job['depth']==0 else 'C' if job['depth']==1 else 'D')+str(job['policy'])
        a,b=x['evidence'];assert len(a)==len(b)
        assert not any('error'in t for t in a+b)
        p[what]=[y['score']-q['score']for q,y in zip(a,b)]
        cost[what]=x['time'][0][4]+x['time'][1]
    return p,cost
def direction(x):return (x>1.e-5)-(x< -1.e-5)
def rates(truth,decisions):
    assert decisions
    # A tie keeps the first (orientation randomized before independent pricing).
    action2=st.fmean(1 if x>1.e-5 else 0 for x in decisions)
    regret=max(0.,truth)-action2*truth
    return action2,regret,st.fmean(1 if direction(x)==direction(truth)else 0 for x in decisions)
def corr(a,b):
    if len(a)<2 or min(st.pstdev(a),st.pstdev(b))<1e-12:return 0.
    return st.correlation(a,b)
def price(o,oracle,costs,fast=''):
    i=o['index']
    d,total=raw_est(i,oracle)
    approx,clocks=costpack(i,costs)
    if fast:approx['Fast'],clocks['Fast']=raw_est(i,fast)
    return dict(o=o,truth=st.fmean(d),sd=st.stdev(d),stderr=st.stdev(d)/sqrt(len(d)),
        count=len(d),d=d,ref_ns=total,p=approx,cost=clocks)
def row(x,k,block,pred,cost):
    o=x['o'];t=x['truth']
    decision,regret,hit=rates(t,pred)
    return dict(idx=o['index'],id=o['id'],scope=o['scope'],j=o['j'],cell=o['cell'],method=k,block=block,
        truth=t,se=x['stderr'],clear=int(abs(t)>1.96*x['stderr']+1e-6),score=st.fmean(pred),choose=decision,
        regret=regret,hits=hit,sd=st.pstdev(pred),ns=round(cost,3))
def blocks(vals,n):
    return [st.fmean(vals[k:k+n])for k in range(0,len(vals)-n+1,n)]
def rows_for(x,unit=8,modal=None,cost_equal=None):
    # Approximate iso-time projections priced at measured throughput of the same sample block.
    # A separate panel performs the actual equal-dose measurements.
    units=cost_equal or {}
    ret=[]
    for method,vals in x['p'].items():
        n=units.get(method,min(len(vals),unit))
        n=min(n,len(vals))
        pred=blocks(vals,n)
        if not pred:continue
        cost=x['cost'][method]*n/len(vals)
        ret.append(row(x,method,n,pred,cost))
        if method.startswith('R')and 'C0'in x['p']:
            head=x['p']['C0'];m=min(len(head),4)
            headprice=x['cost']['C0']*m/len(head)
            net=blocks(head,m)
            combo=[.4*net[j%len(net)]+.6*y for j,y in enumerate(pred)]
            ret.append(row(x,'Mix'+method[1:],n,combo,cost+headprice))
    return ret
def aggregate(records):
    by=defaultdict(list)
    for rec in records:by[rec['method']].append(rec)
    results=[]
    for k,group in by.items():
        c=[x for x in group if x['clear']]
        nz=[x for x in group if abs(x['truth'])>1.e-5]
        cols=lambda m:[v[m]for v in group]
        results.append(dict(method=k,n=len(group),block=group[0]['block'],avgNs=round(st.fmean(cols('ns'))),
            regret=st.fmean(cols('regret')),clearerr=st.fmean(y['regret']for y in c)if c else '',
            count=len(nz),clear=len(c),hit=st.fmean(y['hits']for y in nz)if nz else 0,
            dir=st.fmean(y['hits']for y in c)if c else 0,corr=corr(cols('truth'),cols('score')),
            rmse=sqrt(st.fmean((p-q)**2 for p,q in zip(cols('truth'),cols('score')))),
            scatter=st.fmean(cols('sd'))))
    return results
def compute(group,oracle,costs,fast='',unit='8',n='0'):
    inputs=load(group)
    if int(n):inputs=inputs[:int(n)]
    return [price(o,oracle,costs,fast)for o,_,_ in inputs]
def tableview(data,unit=8):
    a=[t for x in data for t in rows_for(x,unit)]
    for x in aggregate(a):
        print(x['method'],x['block'],round(x['avgNs']*1.e-6,3),*[round(x[k],3)if x[k]!=''else 'na'for k in ['regret','dir','hit','corr','rmse']])
    print('n',len(data),'informative',sum(abs(x['truth'])>1.e-5 for x in data),'clear',sum(abs(x['truth'])>1.96*x['stderr']+1.e-6 for x in data))
if __name__=='__main__':
    d=compute(*sys.argv[1:])
    tableview(d,int(sys.argv[5])if len(sys.argv)>5 else 8)

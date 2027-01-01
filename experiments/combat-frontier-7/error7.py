"""Finite-sample sensitivity. Candidate-pair prices use the same *two* actions throughout.
All blocks chosen after nomination, separate worlds for cheap probes and independent reference."""
from hub7 import *
from math import sqrt
from gap7 import corr
from fusion7 import budget
def load_pair(o):
    i=o['index']
    z=get(W/'varyingPrice'/f'{i:04}.gz');y=get(W/'varyingCost'/f'{i:04}.gz')
    assert z['o']==o==y['item']and z['cfg'][1]==41
    d=[b['hp']-a['hp']for a,b in z['samples']];assert len(d)==96
    costs={};scores={};times={}
    for r in y['measurements']:
        j=r['job'];key='RCDT'[j['depth']]+str(j['policy'])
        assert key not in costs
        x=[b['score']-a['score']for a,b in zip(*r['evidence'],strict=True)]
        assert len(x)==len(j['keys'])
        scores[key]=x
        times[key]=(r['time'][0][-1]+r['time'][1])
        costs[key]=times[key]/len(x)
    return d,costs,scores,times

def blocks(series,n,start=0):
    return [(st.fmean(v),st.stdev(v)/sqrt(n))for j in range(start,len(series)-n+1,n)if len(v:=series[j:j+n])==n]
def variants(s,cost):
    for method,x in s.items():
        n=6 if method[0]=='R'else 4
        yield method,[v for v,_ in blocks(x,n)],cost[method]*n
    # Probe and neural blocks use different ticket indices, as in production.
    net=blocks(s['C0'],4)
    for recipe in ['usual','fixed','shrink','switch','D2','vote','paired']:
        pieces={'switch':[('R0',3),('R14',3)],'paired':[('R0',3),('R14',3)],
                'vote':[('R0',4),('D0',2)],'D2':[('D0',3)]}.get(recipe,[('R0',6)])
        k=sum(n for _,n in pieces)
        scores=[]
        for j,(neural,ec)in enumerate(net):
            d=[];off=j*k
            if any(len(s[method])<off+k for method,n in pieces):break
            for method,n in pieces:
                d+=s[method][off:off+n];off+=n
            # Swap to a disjoint C block when this R block overlaps.
            if j*k<j*4+4 and j*4<(j+1)*k:neural,ec=net[(j+12)%len(net)]
            er=st.stdev(d)/sqrt(len(d))
            lam=budget(recipe,ec,er)
            scores.append((1.-lam)*neural+lam*st.fmean(d))
        yield recipe,scores,sum(cost[m]*n for m,n in pieces)+cost['C0']*4
    for dose in [12,24,48]:
        ar=blocks(s['R0'],dose)
        prices=[]
        for i,(v,sd)in enumerate(ar):
            index=next(j for j in reversed(range(len(net)))if (j+1)*4<=i*dose or j*4>=(i+1)*dose)
            prices.append(.6*v+.4*net[index][0])
        yield f'usual{dose}',prices,cost['R0']*dose+cost['C0']*4

def estimate(o):
    ys,cs,s,times=load_pair(o)
    d=st.fmean(ys);se=st.stdev(ys)/sqrt(96)
    threshold=int(o['indices'][0]==0)-int(o['indices'][1]==0)
    rows=[]
    for k,p,ns in variants(s,cs):
        prob=st.fmean(t>1.e-5 for t in p)
        price=st.fmean(p)
        biased=st.fmean(t>threshold+1.e-5 for t in p)
        rows.append(dict(index=o['index'],id=o['id'],step=o['j'],donor=o['donor'],cell=o['cell'],
             method=k,mean=d,se=se,upper=int(abs(d)>1.96*se+1e-6),blocks=len(p),quoted=price,noise=st.pstdev(p),
             regret=max(0.,d)-prob*d,withMargin=max(0.,d)-biased*d,limit=max(0.,d)-float(price>1.e-5)*d,
             accuracy=(prob if d>0 else 1-prob)if abs(d)>1.e-5 else '',ns=round(ns)))
    z={'index':o['index'],'id':o['id'],'step':o['j'],'wordA':'.'.join(map(str,o['words'][0])),
       'wordB':'.'.join(map(str,o['words'][1])),'tagA':o['tags'][0],'tagB':o['tags'][1],
       'nA':o['support'][0],'nB':o['support'][1],'initialOther':o['breadth']-2,
       'mean':d,'se':se,'settledSD':st.stdev(ys),'splitA':st.fmean(ys[::2]),'splitB':st.fmean(ys[1::2])}
    for k in sorted(s):
        z[k]=st.fmean(s[k]);z[k+'SD']=st.stdev(s[k]);z[k+'ns']=times[k]
    return rows,z

def summarize(rows):
    out=[];kinds=dict.fromkeys(x['method']for x in rows)
    for m in kinds:
        q=[r for r in rows if r['method']==m]
        clear=[r for r in q if r['upper']]
        f=lambda k:st.fmean(x[k]for x in q)
        out.append(dict(method=m,n=len(q),clear=len(clear),hit=st.fmean(r['accuracy']for r in q if r['accuracy']!=''),
          clearHit=st.fmean(r['accuracy']for r in clear),regret=f('regret'),withMargin=f('withMargin'),
          averaged=f('limit'),noise=f('noise'),projectedNs=round(f('ns')),
          correlation=corr([x['mean']for x in q],[x['quoted']for x in q])))
    return out
def main():
    assert get(H/'jobs/checkvaryingPrice.json')['states']['samples']==189*96*2
    result=[];pairs=[]
    for o in get(H/'varying.json')['rows']:
        a,b=estimate(o);result.extend(a);pairs.append(b)
    report=summarize(result)
    for x in report:print(x['method'],*(round(x[k],3)for k in ('regret','withMargin','averaged','clearHit','noise','correlation')))
    table('VOLATILE',pairs);table('VOLATILE_METHOD',report)
    log(H/'rolling.gz',result)
if __name__=='__main__':main()
